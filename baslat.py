"""Windows sunumu için yerel sunucuyu ve tarayıcıyı aç."""
import json
import socket
import threading
import time
import webbrowser
from urllib.request import urlopen

import uvicorn

HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}"


def hazir():
    try:
        with urlopen(URL+"/api/testler", timeout=1) as cevap:
            if not {"serbest", "cmj", "sprint"}.issubset(json.load(cevap)["testler"]):
                return False
        with urlopen(URL+"/api/oturum", timeout=1) as cevap:
            return "kurulum" in json.load(cevap)
    except (OSError, KeyError, TypeError, ValueError):
        return False


def tarayici():
    for _ in range(120):
        if hazir():
            webbrowser.open(URL)
            return
        time.sleep(.5)
    print("Sunucu henüz hazır değil. Açılış tamamlanınca adresi açın.", URL)


if __name__ == "__main__":
    if hazir():
        webbrowser.open(URL)
    else:
        with socket.socket() as sock:
            try:
                sock.bind((HOST, PORT))
            except OSError:
                raise SystemExit("8000 portu kullanımda. Eski sunucuyu kapatıp tekrar deneyin.")
            threading.Thread(target=tarayici, daemon=True).start()
            server = uvicorn.Server(uvicorn.Config("api:app", host=HOST, port=PORT))
            server.run(sockets=[sock])
            if not server.started:
                raise SystemExit(1)
