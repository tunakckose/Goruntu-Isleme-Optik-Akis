"""Geçici arşivle yerel tarayıcı sınamaları. Çalışan Tempo sunucusunu kullanmaz."""
import argparse
import os
from pathlib import Path
import socket
import secrets
import httpx
import subprocess
import tempfile
import threading
import time

import uvicorn

import api


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tam", action="store_true", help="Dört parkuru ve 4K düzeltmelerini de çalıştır")
    parser.add_argument("--salon", action="store_true", help="Yalnızca dört yeni salon videosunu çalıştır")
    parser.add_argument("--sunum", action="store_true", help="Yalnızca sunum akışını çalıştır")
    parser.add_argument("--oturum",action="store_true",help="Giriş, roller ve demo oturumunu sına")
    args = parser.parse_args()
    dizin = Path(__file__).resolve().parent / "frontend"
    subprocess.run(["node", "build.mjs"], cwd=dizin, check=True)
    with tempfile.TemporaryDirectory() as d, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        ortam = dict(os.environ, TEMPO_URL=f"http://127.0.0.1:{sock.getsockname()[1]}")
        if args.tam:
            ortam.update(TUM_TESTLER="1", DUBA_TEST="1", TEST_DUZELTME="1")
        onceki = api.SONUCLAR
        api.SONUCLAR = Path(d)
        server = uvicorn.Server(uvicorn.Config(api.app, log_level="error", timeout_graceful_shutdown=5))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(150):
                if server.started:
                    break
                time.sleep(.1)
            else:
                raise RuntimeError("Geçici sunucu başlatılamadı.")
            ortam["TEMPO_TEST_PASSWORD"] = secrets.token_urlsafe(24)
            testler = ["oturum.test.mjs","gelisim.test.mjs", "arsiv.test.mjs", "spider.test.mjs",
                       "yon.test.mjs", "kontrol.mjs", "onizleme.test.mjs", "salon.test.mjs", "sunum.test.mjs"]
            if args.sunum or args.salon:
                httpx.post(ortam["TEMPO_URL"]+"/api/kurulum", json={
                    "email":"browser@example.org","sifre":ortam["TEMPO_TEST_PASSWORD"]}).raise_for_status()
            for test in (["oturum.test.mjs"] if args.oturum else ["sunum.test.mjs"] if args.sunum else ["salon.test.mjs"] if args.salon else testler):
                print(test, flush=True)
                subprocess.run(["node", test], cwd=dizin, env=ortam, check=True, timeout=480)
        finally:
            server.should_exit = True
            thread.join()
            api.SONUCLAR = onceki


if __name__ == "__main__":
    main()
