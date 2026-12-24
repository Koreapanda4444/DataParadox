"""Shared source/frozen entry point. Worker mode never creates a GUI application."""

import sys


def main():
    from pathlib import Path
    if getattr(sys,'frozen',False) and Path(sys.executable).stem=='DataParadoxCLI':
        from dataparadox.cli import app
        app();return 0
    if '--worker' in sys.argv:
        from dataparadox.desktop.worker import main as worker_main
        return worker_main(sys.argv[sys.argv.index('--worker')+1:])
    from dataparadox.desktop.app import main as gui_main
    return gui_main(sys.argv[1:])


if __name__=='__main__':raise SystemExit(main())
