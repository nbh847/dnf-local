"""pvfOne GUI：tkinter 原生窗口，美化层级文件树 + 内容查看。

侧边栏参考 pvfStudio2/pvfUtility：层级目录、中文说明、图标、颜色、tooltip。
224573 个文件用懒加载（展开目录时才建子节点），避免一次性建 22 万节点卡顿。
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from pvf_core import PVFFile
from dir_names import dir_display, file_display, ext_color, DIR_NAMES, SUBDIR_NAMES, EXT_NAMES

FOLDER_ICON = '📁'
FILE_ICON = '📄'


class ToolTip:
    """简易 hover 提示。"""
    def __init__(self, widget):
        self.widget = widget
        self.tip = None
        self.text = ''
        widget.bind('<Motion>', self._on_motion)
        widget.bind('<Leave>', self._hide)

    def set_text(self, text):
        self.text = text

    def _on_motion(self, event):
        row = self.widget.identify_row(event.y)
        if not row:
            self._hide()
            return
        tip = self.widget.item(row, 'text')
        if tip != self.text:
            self.text = tip
        self._hide()
        x, y = self.widget.winfo_pointerxy()
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f'+{x+14}+{y+14}')
        tk.Label(self.tip, text=self.text, justify=tk.LEFT,
                 background='#ffffe0', relief=tk.SOLID, borderwidth=1,
                 font=('Microsoft YaHei', 9)).pack(padx=4, pady=2)

    def _hide(self):
        if self.tip:
            self.tip.destroy()
            self.tip = None


class PvfOneGUI:
    def __init__(self, root: tk.Tk, initial: str | None = None):
        self.root = root
        self.root.title('pvfOne - PVF 查看器')
        self.root.geometry('1400x860')
        self.pvf: PVFFile | None = None
        self._children_cache: dict[str, list[str]] = {}
        self._dir_nodes: dict[str, str] = {}
        self._hex_mode = False
        self._build_style()
        self._build_ui()
        if initial:
            self.open_pvf(initial)

    def _build_style(self):
        st = ttk.Style()
        try:
            st.theme_use('clam')
        except tk.TclError:
            pass
        st.configure('Treeview',
                     font=('Microsoft YaHei', 10), rowheight=24,
                     background='#ffffff', fieldbackground='#ffffff',
                     foreground='#222222')
        st.configure('Treeview.Heading',
                     font=('Microsoft YaHei', 10, 'bold'),
                     background='#e8eef5', foreground='#1a3a5a')
        st.map('Treeview', background=[('selected', '#2f6fb5')],
               foreground=[('selected', '#ffffff')])

    def _build_ui(self):
        # 菜单栏
        menubar = tk.Menu(self.root)
        fmenu = tk.Menu(menubar, tearoff=0)
        fmenu.add_command(label='打开 PVF...', command=self.on_open)
        fmenu.add_command(label='另存为...', command=self.on_save_as)
        fmenu.add_separator()
        fmenu.add_command(label='导出选中文件...', command=self.on_export_file)
        fmenu.add_command(label='退出', command=self.root.quit)
        menubar.add_cascade(label='文件', menu=fmenu)
        vmenu = tk.Menu(menubar, tearoff=0)
        vmenu.add_command(label='文本视图', command=lambda: self._set_view(False))
        vmenu.add_command(label='十六进制视图', command=lambda: self._set_view(True))
        menubar.add_cascade(label='视图', menu=vmenu)
        hmenu = tk.Menu(menubar, tearoff=0)
        hmenu.add_command(label='关于 pvfOne', command=self.on_about)
        menubar.add_cascade(label='帮助', menu=hmenu)
        self.root.config(menu=menubar)

        # 顶部工具栏
        bar = ttk.Frame(self.root, padding=(8, 7))
        bar.pack(fill=tk.X)
        ttk.Button(bar, text='打开 PVF', command=self.on_open).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(bar, text='另存为', command=self.on_save_as).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(bar, text='导出文件', command=self.on_export_file).pack(side=tk.LEFT, padx=(0, 14))
        ttk.Label(bar, text='搜索:').pack(side=tk.LEFT, padx=(0, 4))
        self.search_var = tk.StringVar()
        self.search_box = ttk.Entry(bar, textvariable=self.search_var, width=34)
        self.search_box.pack(side=tk.LEFT)
        self.search_box.bind('<Return>', lambda e: self.on_search())
        ttk.Button(bar, text='查找', command=self.on_search).pack(side=tk.LEFT, padx=4)
        ttk.Button(bar, text='搜内容', command=self.on_search_content).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(bar, text='清除', command=self.on_clear_search).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(bar, text='类型:').pack(side=tk.LEFT, padx=(0, 4))
        self.type_var = tk.StringVar(value='全部')
        self.type_combo = ttk.Combobox(bar, textvariable=self.type_var, width=9,
                                       values=['全部', '.equ', '.skl', '.etc', '.mob', '.lst', '.ani', '.tbl', '.twn', '.nut'])
        self.type_combo.pack(side=tk.LEFT)
        self.type_combo.bind('<<ComboboxSelected>>', lambda e: self.on_type_filter())
        self.hex_btn = ttk.Button(bar, text='HEX', command=self.on_toggle_hex)
        self.hex_btn.pack(side=tk.LEFT, padx=(8, 0))

        # 主体
        main = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main.pack(fill=tk.BOTH, expand=True, padx=6, pady=(0, 4))

        # 左侧文件树（带两列：名称 / 说明）
        left = ttk.Frame(main)
        hdr = ttk.Frame(left)
        hdr.pack(fill=tk.X)
        ttk.Label(hdr, text='文件资源浏览器', font=('Microsoft YaHei', 10, 'bold'),
                  foreground='#1a3a5a').pack(side=tk.LEFT, anchor=tk.W)

        tree_frame = ttk.Frame(left)
        tree_frame.pack(fill=tk.BOTH, expand=True)
        self.tree = ttk.Treeview(tree_frame, columns=('desc',), show='tree headings',
                                 selectmode='browse')
        self.tree.heading('#0', text='路径')
        self.tree.heading('desc', text='说明')
        self.tree.column('#0', width=420, anchor=tk.W, stretch=True)
        self.tree.column('desc', width=150, anchor=tk.W, stretch=False)
        vsb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind('<<TreeviewSelect>>', self.on_select)
        self.tree.bind('<<TreeviewOpen>>', self.on_tree_open)
        self.tree.bind('<Button-3>', self.on_right_click)
        self.tooltip = ToolTip(self.tree)
        self.ctx_menu = tk.Menu(self.root, tearoff=0)
        self.ctx_menu.add_command(label='复制路径', command=self.on_copy_path)
        self.ctx_menu.add_command(label='导出文件...', command=self.on_export_file)
        self.ctx_menu.add_command(label='导出整个目录...', command=self.on_export_dir)
        main.add(left, weight=1)

        # 右侧内容区
        right = ttk.Frame(main)
        self.info_bar = ttk.Label(right, text='未选择文件', anchor=tk.W,
                                  foreground='#1a3a5a', font=('Microsoft YaHei', 9))
        self.info_bar.pack(fill=tk.X, pady=(0, 2))
        text_frame = ttk.Frame(right)
        text_frame.pack(fill=tk.BOTH, expand=True)
        self.text = tk.Text(text_frame, wrap=tk.NONE, font=('Consolas', 10))
        tsb_y = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.text.yview)
        tsb_x = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=self.text.xview)
        self.text.configure(yscrollcommand=tsb_y.set, xscrollcommand=tsb_x.set)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tsb_y.pack(side=tk.RIGHT, fill=tk.Y)
        tsb_x.pack(side=tk.BOTTOM, fill=tk.X)
        main.add(right, weight=2)

        self.status = ttk.Label(self.root, text='未打开 PVF', anchor=tk.W,
                                relief=tk.SUNKEN, padding=(6, 3),
                                font=('Microsoft YaHei', 9))
        self.status.pack(fill=tk.X, side=tk.BOTTOM)

    # ---------- 文件树 ----------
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
        self._children_cache.clear()
        self._dir_nodes.clear()
        self.tree.delete(*self.tree.get_children())
        # 顶层分两类：真目录（其下有 / 路径）和根文件（无 / 且独立存在）
        top_segments = sorted({e.path.split('/')[0] for e in self.pvf.entries})
        dirs = [s for s in top_segments if any(e.path.startswith(s + '/') for e in self.pvf.entries)]
        dir_set = set(dirs)
        for r in dirs:
            iid = f'dir:{r}'
            name = dir_display(r, 0)
            self.tree.insert('', tk.END, iid=iid, text=f'{FOLDER_ICON} {name}',
                             values=('目录 · 展开查看',), tags=('dir',))
            self._dir_nodes[r] = iid
        # 根文件（顶层但不是目录）
        for e in self.pvf.entries:
            if '/' not in e.path and e.path not in dir_set:
                self.tree.insert('', tk.END, iid=e.path, text=f'{FILE_ICON} {file_display(e.path)}',
                                 values=(EXT_NAMES.get(Path(e.path).suffix.lower(), '文件'),))
        self.tree.tag_configure('dir', foreground='#1a5a9a')
        self.status.config(text=f'{Path(path).name} | {len(self.pvf.entries)} 文件 | {len(dirs)} 顶层目录')
        self.info_bar.config(text=f'{Path(path).name} — 左侧目录可展开，顶部搜索/筛选，点击文件查看内容')
        self.text.delete('1.0', tk.END)
        self.text.insert('1.0', f'已打开 {path}\n共 {len(self.pvf.entries)} 个文件，{len(dirs)} 个顶层目录。\n\n展开左侧目录树浏览文件，或用顶部搜索框查找。')

    def _get_children(self, dir_path: str) -> list[str]:
        if dir_path in self._children_cache:
            return self._children_cache[dir_path]
        prefix = dir_path + '/' if dir_path else ''
        subs: set[str] = set()
        files: list[str] = []
        for e in self.pvf.entries:
            if not e.path.startswith(prefix):
                continue
            rest = e.path[len(prefix):]
            if '/' in rest:
                subs.add(rest.split('/')[0])
            else:
                files.append(e.path)
        result = [f'dir:{prefix}{s}' for s in sorted(subs)] + sorted(files)
        self._children_cache[dir_path] = result
        return result

    def on_tree_open(self, event):
        if not self.pvf:
            return
        iid = self.tree.focus()
        if not iid or not iid.startswith('dir:'):
            return
        dir_path = iid[4:]
        if self.tree.get_children(iid):
            return
        depth = dir_path.count('/') + 1
        for child in self._get_children(dir_path):
            if child.startswith('dir:'):
                sub = child[4:]
                name = sub.rsplit('/', 1)[-1]
                self.tree.insert(iid, tk.END, iid=child,
                                 text=f'{FOLDER_ICON} {dir_display(name, depth)}',
                                 values=('目录',), tags=('dir',))
                self._dir_nodes[sub] = child
            else:
                self.tree.insert(iid, tk.END, iid=child,
                                 text=f'{FILE_ICON} {file_display(child)}',
                                 values=(EXT_NAMES.get(Path(child).suffix.lower(), '文件'),))

    def on_select(self, event):
        if not self.pvf:
            return
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        if iid.startswith('dir:'):
            self.info_bar.config(text=f'目录: {iid[4:]}')
            return
        path = iid
        e = self.pvf.entry(path)
        if not e:
            return
        raw = self.pvf.read_bytes(path)
        desc = EXT_NAMES.get(Path(path).suffix.lower(), '文件')
        self.info_bar.config(text=f'{path} · {desc} | {e.file_len} 字节 | 编号 {e.file_no} | CRC {hex(e.file_crc)}')
        if self._hex_mode:
            self._show_hex(raw)
        else:
            self.text.delete('1.0', tk.END)
            self.text.insert('1.0', raw.decode('cp949', 'replace'))

    def _show_hex(self, raw: bytes):
        lines = []
        for i in range(0, min(len(raw), 200000), 16):
            chunk = raw[i:i + 16]
            hexs = ' '.join(f'{b:02X}' for b in chunk)
            asc = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
            lines.append(f'{i:08X}  {hexs:<47}  {asc}')
        self.text.delete('1.0', tk.END)
        self.text.insert('1.0', '\n'.join(lines))

    # ---------- 搜索 / 筛选 ----------
    def on_search(self):
        if not self.pvf:
            return
        kw = self.search_var.get().strip()
        if not kw:
            return
        results = self.pvf.search(kw, limit=500)
        self.tree.delete(*self.tree.get_children())
        for p in results:
            self.tree.insert('', tk.END, iid=p, text=f'{FILE_ICON} {file_display(p)}',
                             values=(EXT_NAMES.get(Path(p).suffix.lower(), '文件'),))
        self.status.config(text=f'搜索 "{kw}" -> {len(results)} 结果（点「清除」恢复目录树）')

    def on_search_content(self):
        """按文件内容搜索（pvfUtility 强项）。"""
        if not self.pvf:
            return
        kw = self.search_var.get().strip()
        if not kw:
            return
        self.status.config(text=f'正在搜索内容 "{kw}"...')
        self.root.update_idletasks()
        results = self.pvf.search_content(kw, limit=300)
        self.tree.delete(*self.tree.get_children())
        for p in results:
            self.tree.insert('', tk.END, iid=p, text=f'{FILE_ICON} {file_display(p)}',
                             values=(EXT_NAMES.get(Path(p).suffix.lower(), '文件'),))
        self.status.config(text=f'内容 "{kw}" -> {len(results)} 个文件匹配（点「清除」恢复）')

    def on_clear_search(self):
        self.search_var.set('')
        if self.pvf:
            self.open_pvf(str(self.pvf.path))

    def on_type_filter(self):
        if not self.pvf:
            return
        ext = self.type_var.get()
        if ext == '全部':
            self.on_clear_search()
            return
        results = [e.path for e in self.pvf.entries if e.path.endswith(ext)][:1000]
        self.tree.delete(*self.tree.get_children())
        for p in results:
            self.tree.insert('', tk.END, iid=p, text=f'{FILE_ICON} {file_display(p)}',
                             values=(EXT_NAMES.get(ext, '文件'),))
        self.status.config(text=f'类型 {ext} -> {len(results)} 文件（最多 1000）')

    def on_right_click(self, event):
        iid = self.tree.identify_row(event.y)
        if iid:
            self.tree.selection_set(iid)
            self.ctx_menu.tk_popup(event.x_root, event.y_root)

    def on_copy_path(self):
        sel = self.tree.selection()
        if not sel:
            return
        iid = sel[0]
        path = iid[4:] if iid.startswith('dir:') else iid
        self.root.clipboard_clear()
        self.root.clipboard_append(path)
        self.status.config(text=f'已复制路径: {path}')

    # ---------- 视图 / 导出 / 保存 ----------
    def _set_view(self, hex_mode: bool):
        self._hex_mode = hex_mode
        self.hex_btn.config(text='HEX✓' if hex_mode else 'HEX')
        sel = self.tree.selection()
        if sel and not sel[0].startswith('dir:'):
            self.on_select(None)

    def on_toggle_hex(self):
        self._set_view(not self._hex_mode)

    def on_export_file(self):
        if not self.pvf:
            messagebox.showinfo('提示', '请先打开 PVF')
            return
        sel = self.tree.selection()
        if not sel or sel[0].startswith('dir:'):
            messagebox.showinfo('提示', '请先选中一个文件')
            return
        p = sel[0]
        raw = self.pvf.read_bytes(p)
        out = filedialog.asksaveasfilename(title='导出文件', defaultextension=Path(p).suffix)
        if out:
            Path(out).write_bytes(raw)
            messagebox.showinfo('成功', f'已导出 {len(raw)} 字节到 {out}')

    def on_export_dir(self):
        """导出整个目录（pvfStudio2 的「提取」功能）。"""
        if not self.pvf:
            return
        sel = self.tree.selection()
        if not sel or not sel[0].startswith('dir:'):
            messagebox.showinfo('提示', '请右键选中一个目录')
            return
        dir_path = sel[0][4:]
        prefix = dir_path + '/'
        files = [e.path for e in self.pvf.entries if e.path.startswith(prefix)]
        if not files:
            messagebox.showinfo('提示', '该目录没有文件')
            return
        out_dir = filedialog.askdirectory(title=f'导出 {len(files)} 个文件到目录')
        if not out_dir:
            return
        ok = 0
        try:
            for f in files:
                rel = f[len(prefix):]
                dest = Path(out_dir) / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(self.pvf.read_bytes(f))
                ok += 1
        except Exception as e:
            messagebox.showerror('导出失败', f'已导出 {ok} 个，出错: {e}')
            return
        self.status.config(text=f'已导出 {ok} 个文件到 {out_dir}')
        messagebox.showinfo('成功', f'已导出 {ok} 个文件到 {out_dir}')

    def on_save_as(self):
        if not self.pvf:
            messagebox.showinfo('提示', '请先打开 PVF')
            return
        if not self.pvf._dirty_entries:
            messagebox.showinfo('提示', '没有待保存的修改（修改可经 API/CLI 完成）')
            return
        p = filedialog.asksaveasfilename(title='另存为', defaultextension='.pvf', filetypes=[('PVF', '*.pvf')])
        if not p:
            return
        try:
            out = self.pvf.save(p)
            messagebox.showinfo('成功', f'已保存: {out}')
        except Exception as e:
            messagebox.showerror('保存失败', str(e))

    def on_about(self):
        messagebox.showinfo('关于 pvfOne', 'pvfOne - 自研 PVF 查看/定点修改工具\n\nGUI + HTTP API + CLI\n详见 pvfOne/README.md')


def main(initial: str | None = None):
    root = tk.Tk()
    PvfOneGUI(root, initial)
    root.mainloop()


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else None)
