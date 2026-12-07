"""pvfOne GUI：tkinter 原生窗口，方便人工查看 PVF。"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from pvf_core import PVFFile


class PvfOneGUI:
    def __init__(self, root: tk.Tk, initial: str | None = None):
        self.root = root
        self.root.title('pvfOne - PVF 查看器')
        self.root.geometry('1200x760')
        self.pvf: PVFFile | None = None
        self.tree_items: list[str] = []
        self._build_ui()
        if initial:
            self.open_pvf(initial)

    def _build_ui(self):
        # 顶部工具栏
        bar = ttk.Frame(self.root, padding=6)
        bar.pack(fill=tk.X)
        ttk.Button(bar, text='打开 PVF', command=self.on_open).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(bar, text='另存为', command=self.on_save_as).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Label(bar, text='搜索:').pack(side=tk.LEFT, padx=(12, 4))
        self.search_var = tk.StringVar()
        self.search_box = ttk.Entry(bar, textvariable=self.search_var, width=32)
        self.search_box.pack(side=tk.LEFT)
        self.search_box.bind('<Return>', lambda e: self.on_search())
        ttk.Button(bar, text='查找', command=self.on_search).pack(side=tk.LEFT, padx=4)
        self.status = ttk.Label(bar, text='未打开')
        self.status.pack(side=tk.RIGHT)

        # 主体：左树 + 右内容
        main = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 6))

        left = ttk.Frame(main)
        self.tree = ttk.Treeview(left, show='tree', selectmode='browse')
        vsb = ttk.Scrollbar(left, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        main.add(left, weight=1)

        right = ttk.Frame(main)
        self.text = tk.Text(right, wrap=tk.NONE, font=('Consolas', 10))
        tsb_y = ttk.Scrollbar(right, orient=tk.VERTICAL, command=self.text.yview)
        tsb_x = ttk.Scrollbar(right, orient=tk.HORIZONTAL, command=self.text.xview)
        self.text.configure(yscrollcommand=tsb_y.set, xscrollcommand=tsb_x.set)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tsb_y.pack(side=tk.RIGHT, fill=tk.Y)
        tsb_x.pack(side=tk.BOTTOM, fill=tk.X)
        main.add(right, weight=2)

    def on_open(self):
        p = filedialog.askopenfilename(title='选择 PVF', filetypes=[('PVF', '*.pvf'), ('All', '*.*')])
        if p:
            self.open_pvf(p)

    def open_pvf(self, path: str):
        try:
            self.pvf = PVFFile(path)
        except Exception as e:
            messagebox.showerror('打开失败', str(e))
            return
        self.tree.delete(*self.tree.get_children())
        self.tree_items = self.pvf.list_files()
        for item in self.tree_items:
            self.tree.insert('', tk.END, text=item, iid=item)
        self.status.config(text=f'{Path(path).name} | {len(self.tree_items)} 文件')
        self.text.delete('1.0', tk.END)
        self.text.insert('1.0', f'已打开 {path}\n共 {len(self.tree_items)} 个文件。\n点击左侧文件查看内容。')

    def on_select(self, event):
        if not self.pvf:
            return
        sel = self.tree.selection()
        if not sel:
            return
        path = sel[0]
        try:
            content = self.pvf.read_text(path)
        except Exception as e:
            content = f'<读取失败: {e}>'
        self.text.delete('1.0', tk.END)
        self.text.insert('1.0', content)

    def on_search(self):
        if not self.pvf:
            return
        kw = self.search_var.get().strip()
        if not kw:
            return
        results = self.pvf.search(kw, limit=300)
        self.tree.delete(*self.tree.get_children())
        for item in results:
            self.tree.insert('', tk.END, text=item, iid=item)
        self.status.config(text=f'搜索 "{kw}" -> {len(results)} 结果')

    def on_save_as(self):
        if not self.pvf:
            messagebox.showinfo('提示', '请先打开 PVF')
            return
        if not self.pvf._dirty_entries:
            messagebox.showinfo('提示', '没有待保存的修改')
            return
        p = filedialog.asksaveasfilename(title='另存为', defaultextension='.pvf', filetypes=[('PVF', '*.pvf')])
        if not p:
            return
        try:
            out = self.pvf.save(p)
            messagebox.showinfo('成功', f'已保存: {out}')
        except Exception as e:
            messagebox.showerror('保存失败', str(e))


def main(initial: str | None = None):
    root = tk.Tk()
    PvfOneGUI(root, initial)
    root.mainloop()


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else None)
