import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx

import api
from hareket_analizi import oturum
from hareket_analizi.yedek import yedekle, geri_yukle


class OturumTesti(unittest.IsolatedAsyncioTestCase):
    def istemci(self):
        c = httpx.AsyncClient(transport=httpx.ASGITransport(app=api.app),base_url="http://localhost")
        self.addAsyncCleanup(c.aclose)
        return c

    async def asyncSetUp(self):
        dizin = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.object(api,"SONUCLAR",Path(dizin)))
        oturum.kur(api.SONUCLAR)
        self.c = self.istemci()
        self.admin = {"email":"admin@example.org","sifre":"oturum-test-123"}
        self.assertTrue((await self.c.get("/api/oturum")).json()["kurulum"])
        r = await self.c.post("/api/kurulum",json=self.admin)
        self.assertEqual(r.status_code,200)
        self.id = r.json()["id"]

    async def test_koruma(self):
        misafir = self.istemci()
        for yol in ("gecmis","sporcular","hesaplar","analiz/abc","ornek/cmj"):
            self.assertEqual((await misafir.get("/api/"+yol)).status_code,401)
        self.assertEqual((await misafir.post("/api/kurulum",json=self.admin)).status_code,409)
        self.assertEqual((await self.c.post("/api/cikis",headers={"Origin":"http://other.example"})).status_code,403)
        self.assertEqual((await self.c.put("/api/hesaplar/"+self.id,json={"etkin":False})).status_code,409)
        self.assertEqual((await misafir.post("/api/giris",json=self.admin|{"sifre":"yanlis"})).status_code,401)
        r = await misafir.post("/api/giris",json=self.admin|{"hatirla":True})
        self.assertIn("Max-Age=",r.headers["set-cookie"])
        self.assertIn("HttpOnly",r.headers["set-cookie"])
        self.assertNotIn("parola",r.json())
        r = await self.c.put("/api/parola",json={"mevcut":self.admin["sifre"],"yeni":"Yeni-Sifre-123"})
        self.assertEqual(r.status_code,200)
        self.assertEqual((await misafir.get("/api/gecmis")).status_code,401)
        self.assertEqual((await self.c.get("/api/gecmis")).status_code,200)
        with api.baglanti(api.SONUCLAR) as db:
            db.execute("UPDATE oturum SET bitis=0")
        self.assertEqual((await self.c.get("/api/gecmis")).status_code,401)

    async def test_sporcu(self):
        oturum.demo_verisi(api.SONUCLAR)
        a,b = (await self.c.get("/api/sporcular")).json()
        sporcu = self.istemci()
        bilgiler = {"email":"athlete@example.org","sifre":"sporcu-12345"}
        r = await self.c.post("/api/hesaplar",json=bilgiler|{"rol":"sporcu","sporcu_id":a["id"]})
        self.assertEqual(r.status_code,201,r.text)
        kid = r.json()["id"]
        self.assertEqual((await sporcu.post("/api/giris",json=bilgiler)).status_code,200)
        self.assertEqual((await sporcu.get("/api/sporcular")).json(),[a])
        self.assertEqual((await sporcu.get("/api/gecmis?sporcu_id="+b["id"])).status_code,403)
        rows = (await sporcu.get("/api/gecmis")).json()
        self.assertEqual(len(rows),3)
        diger = (await self.c.get("/api/gecmis?sporcu_id="+b["id"])).json()
        yol = "/api/analiz/"+rows[0]["id"]
        for ek in ("","/dosya/ozet.json"):
            self.assertEqual((await sporcu.get(yol+ek)).status_code,200)
            self.assertEqual((await sporcu.get("/api/analiz/"+diger[0]["id"]+ek)).status_code,404)
        for ep in ("sporcular","analiz/cmj","yedek","hesaplar","demo"):
            self.assertIn((await sporcu.post("/api/"+ep)).status_code,(403,409))
        self.assertEqual((await sporcu.put(yol+"/cop?sil=true")).status_code,403)
        await self.c.put(yol+"/cop?sil=true")
        self.assertEqual((await sporcu.get(yol)).status_code,404)
        self.assertEqual((await sporcu.get("/api/gecmis?silinen=true")).status_code,403)
        self.assertEqual((await self.c.delete("/api/sporcular/"+a["id"])).status_code,409)
        await self.c.put("/api/hesaplar/"+kid,json={"etkin":False})
        self.assertEqual((await sporcu.get("/api/gecmis")).status_code,401)
        self.assertEqual((await sporcu.post("/api/giris",json=bilgiler)).status_code,401)

    async def test_demo_ve_yedek(self):
        demo = self.istemci()
        await self.c.post("/api/sporcular",json={"ad":"Gerçek"})
        self.assertEqual((await demo.post("/api/demo")).status_code,200)
        self.assertEqual(len((await demo.get("/api/sporcular")).json()),2)
        self.assertEqual((await demo.get("/api/ornek/cmj")).status_code,403)
        self.assertEqual((await demo.post("/api/yedek")).status_code,403)
        await demo.post("/api/sporcular",json={"ad":"Geçici"})
        row = (await demo.get("/api/gecmis")).json()[0]
        self.assertEqual((await self.c.get("/api/analiz/"+row["id"])).status_code,404)
        self.assertEqual(len((await self.c.get("/api/sporcular")).json()),1)
        await demo.post("/api/cikis")
        self.assertEqual((await demo.get("/api/gecmis")).status_code,401)
        yedek = yedekle(api.SONUCLAR,elle=True)
        yeni = api.SONUCLAR/"geri"
        geri_yukle(yedek,yeni)
        with api.baglanti(yeni) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM oturum").fetchone()[0],0)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM hesap").fetchone()[0],1)
