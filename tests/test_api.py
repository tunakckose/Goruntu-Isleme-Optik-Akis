import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

import api


class ApiTesti(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        klasor = tempfile.TemporaryDirectory()
        self.addCleanup(klasor.cleanup)
        self.enterContext(patch.object(api, "SONUCLAR", Path(klasor.name)))
        self.c = httpx.AsyncClient(transport=httpx.ASGITransport(app=api.app),
                                   base_url="http://localhost")
        self.addAsyncCleanup(self.c.aclose)

    async def test_dort_test_ve_dosyalar(self):
        def analiz(video, hedef, args, zaman):
            self.assertEqual(video.read_bytes(), b"deneme")
            self.assertEqual(zaman, [0, .1])
            hedef.mkdir()
            (hedef/"gecisler.jpg").write_bytes(b"resim")
            return {"toplam_s":1.2, "video":str(video), "metre":args.mesafe}

        testler = (await self.c.get("/api/testler")).json()["testler"]
        self.assertEqual(set(testler), {"sprint","505","mekik","spider"})
        for test in testler:
            with patch.object(api.TESTLER[test], "analiz", analiz):
                r = await self.c.post("/api/analiz/"+test,
                    data={"mesafe":"10"} if test=="sprint" else {},
                    files={"video":("../deneme.mp4",b"deneme"), "zaman":("z.json",b"[0,0.1]")})
            self.assertEqual(r.status_code,201,r.text)
            j = r.json()
            self.assertEqual(j["sonuc"]["video"],"deneme.mp4")
            self.assertEqual(j["sonuc"]["metre"],10 if test in ("sprint","505") else None)
            yol = "/api/analiz/"+j["id"]
            self.assertEqual((await self.c.get(yol)).json(),j)
            self.assertEqual((await self.c.get(j["dosyalar"]["gecisler.jpg"])).content,b"resim")
            self.assertEqual((await self.c.get(yol+"/dosya/video.mp4")).status_code,404)
        self.assertFalse(list(api.SONUCLAR.rglob("*.mp4")))

    async def test_gecersiz_yukleme(self):
        for test, dosya, veri, kod in [
            ("sprint","a.mp4",{},422), ("505","a.txt",{},415),
            ("spider","a.mp4",{"kareler":"1 2"},422),
            ("mekik","a.mp4",{"koniler":"1 2"},422),
            ("505","a.mp4",{"mesafe":"-2"},422),
            ("yok","a.mp4",{},422)]:
            r = await self.c.post("/api/analiz/"+test, files={"video":(dosya,b"x")},data=veri)
            self.assertEqual(r.status_code,kod)
        with patch.object(api, "SINIR", 1):
            r = await self.c.post("/api/analiz/505", files={"video":("a.mp4",b"xx")})
            self.assertEqual(r.status_code,413)

    async def test_hata_sonrasi_temizlik(self):
        with patch.object(api.yeni_505,"analiz",side_effect=ValueError("Geçiş belirsiz")):
            r = await self.c.post("/api/analiz/505",files={"video":("a.mp4",b"video")})
        self.assertEqual(r.status_code,422)
        self.assertFalse(api.KILIT.locked())
        self.assertFalse(list(api.SONUCLAR.iterdir()))
