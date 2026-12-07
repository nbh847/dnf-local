"""pvfOne 统一入口。

默认启动 GUI；带子命令时走 CLI；--api 启动 HTTP 服务。
"""

from __future__ import annotations

import sys


def main():
    # CLI 输出强制 UTF-8，避免 Windows 终端 code page 导致中文乱码
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8')
            sys.stderr.reconfigure(encoding='utf-8')
        except Exception:
            pass
    args = sys.argv[1:]
    if not args:
        from webui import main as webui_main
        webui_main()
        return

    if args[0] == '--gui-tk':
        # 保留旧的 tkinter GUI 作为备选
        from gui import main as gui_main
        gui_main(args[1] if len(args) > 1 else None)
        return

    if args[0] == '--api':
        from api import main as api_main
        sys.argv = ['pvfOne-api'] + args[1:]
        api_main()
        return

    if args[0] in ('--help', '-h'):
        print('pvfOne - PVF 查看/定点修改工具')
        print('用法:')
        print('  pvfOne.exe                     启动 Web GUI（现代界面）')
        print('  pvfOne.exe <文件.pvf>          启动 Web GUI 并打开该 PVF')
        print('  pvfOne.exe --gui-tk [文件.pvf] 启动旧版 tkinter GUI（备选）')
        print('  pvfOne.exe --api [--port N]    启动 HTTP API 服务')
        print('  pvfOne.exe <cli子命令> ...     命令行操作（info/list/search/read/replace/patch-probability/diff）')
        print('  pvfOne.exe --help              显示本帮助')
        return

    CLI_COMMANDS = {'info', 'list', 'search', 'search-content', 'read', 'replace', 'patch-probability', 'diff'}
    if args[0] in CLI_COMMANDS:
        from cli import main as cli_main
        sys.argv = ['pvfOne'] + args
        cli_main()
        return

    # 其他参数视为 PVF 文件路径，启动 Web GUI 并打开
    from webui import main as webui_main
    webui_main(args[0])


if __name__ == '__main__':
    main()
