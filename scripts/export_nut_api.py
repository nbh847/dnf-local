#!/usr/bin/env python3
"""从 pvfStudio2 的 Squirrel API 注释库导出清单。

源库（项目内工具的 db）：
    S2A3单机版/ReleasePvfStudio2/data/db/nut-api-comments.db
表 nut_api(name, note, remark, completion_template)，约 1166 条。

用法：
    python scripts/export_nut_api.py
    python scripts/export_nut_api.py --out docs/research/11-Squirrel-API清单.md
"""

import argparse
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = PROJECT_ROOT / "S2A3单机版" / "ReleasePvfStudio2" / "data" / "db" / "nut-api-comments.db"
DEFAULT_OUT = PROJECT_ROOT / "docs" / "research" / "11-Squirrel-API清单.md"


def classify(note: str) -> str:
    if not note:
        return "无注释"
    m = re.match(r"属于(.+?) 类", note)
    if m:
        return m.group(1).strip()
    if note.startswith("全局函数"):
        return "全局函数"
    if "constructor" in note.split("\n")[0]:
        return "构造器"
    return "其他"


def first_line(note: str) -> str:
    """取 note 第一行里的函数签名，用于清单显示。"""
    if not note:
        return ""
    line = note.split("\n")[0]
    m = re.search(r"[\w]+\([^)]*\)", line)
    return m.group(0) if m else line.strip()


def description(note: str) -> str:
    """取 note 第二行起的中文说明。"""
    if not note:
        return ""
    parts = note.split("\n")
    return " ".join(p.strip() for p in parts[1:] if p.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    conn = sqlite3.connect(str(args.db))
    rows = list(conn.execute(
        "select name, note, remark, completion_template from nut_api order by name COLLATE NOCASE"
    ))
    conn.close()

    groups = defaultdict(list)
    for name, note, remark, completion in rows:
        groups[classify(note)].append((name, note, remark, completion))

    lines = [
        "# Squirrel / NUT API 清单",
        "",
        f"> 从 `{args.db.relative_to(PROJECT_ROOT)}` 导出，共 {len(rows)} 条。",
        "> 这些是 DNF 脚本（`.nut`）里调用的 Squirrel 运行时函数，用于代码补全和查签名。",
        "> 注意：这不是 pvfStudio2 的 HTTP Web API，两者无关。Web API 只有 ImportFile/ImportFiles 两个端点。",
        "",
        "## 分类概览",
        "",
    ]
    for cls in sorted(groups, key=lambda c: -len(groups[c])):
        lines.append(f"- {cls}：{len(groups[cls])} 条")
    lines.append("")

    for cls in sorted(groups, key=lambda c: -len(groups[c])):
        lines += [f"## {cls}（{len(groups[cls])} 条）", ""]
        for name, note, remark, completion in groups[cls]:
            sig = first_line(note) or completion or name
            desc = description(note)
            line = f"- `{sig}`" + (f" -- {desc}" if desc else "")
            lines.append(line)
        lines.append("")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"导出 {len(rows)} 条到 {args.out}")


if __name__ == "__main__":
    main()
