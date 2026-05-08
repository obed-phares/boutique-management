import os
import sys
import threading
import webbrowser
from pathlib import Path
from wsgiref.simple_server import make_server


def get_base_dir():
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


BASE_DIR = get_base_dir()

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.settings")


def open_browser():
    webbrowser.open("http://127.0.0.1:8000")


if __name__ == "__main__":
    from backend.wsgi import application

    threading.Timer(2, open_browser).start()

    with make_server("127.0.0.1", 8000, application) as server:
        server.serve_forever()