import io
import tempfile
import av
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
import cv2
import numpy as np

import api


class ApiTesti(unittest.IsolatedAsyncioTestCase):
    async def test_onizleme(self):
        yol = api.SONUCLAR/"ornek.avi"
        writer = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"MJPG"), 120, (1280,720))
        for i in range(12):
            writer.write(np.full((720,1280,3), i*16, np.uint8))
        writer.release()
        for bicim in ("mp4","webm"):
            r = await self.c.post("/api/onizleme?bicim="+bicim, files={"video":(yol.name,yol.read_bytes())})
            self.assertEqual(r.status_code,200)
            self.assertEqual(r.headers["content-type"],"video/"+bicim)
            with av.open(io.BytesIO(r.content)) as c:
                kareler = list(c.decode(video=0))
                self.assertEqual(len(kareler),12)
                self.assertEqual((kareler[0].width,kareler[0].height),(960,540))
                self.assertAlmostEqual(kareler[-1].time,11/120,delta=.001)
        self.assertEqual(set(api.SONUCLAR.iterdir()),{yol,api.SONUCLAR/"tempo.sqlite3"})

    async def test_on_kontrol_ve_referans(self):
        yol = api.SONUCLAR/"on.avi"
        writer = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"MJPG"), 20, (320,240))
        for i in range(50):
            f = np.full((240,320,3),200,np.uint8)
            for x in (30,160,290):
                cv2.fillConvexPoly(f,np.int32([[x,100],[x-9,130],[x+9,130]]),(0,0,255))
            writer.write(cv2.GaussianBlur(f,(15,15),4) if i else f)
        writer.release()
        files = {"video":(yol.name,yol.read_bytes())}
        r = await self.c.post("/api/on-kontrol/sprint",files=files)
        self.assertEqual(r.status_code,200,r.text)
        q = r.json()
        self.assertEqual((q["fps"],q["w"],q["h"],len(q["t"])),(20,320,240,50))
        self.assertEqual(len(q["koniler"]),3)
        self.assertEqual(q["durum"],"Kontrol gerekli")
        self.assertTrue(any("bulanık" in u for u in q["uyarilar"]))
        self.assertFalse(list(api.SONUCLAR.glob("*/ozet.json")))
        data = dict(koniler="30 130 160 130 290 130",kareler="1 21 41",mesafe="10")
        for ref in ["0","-1"]:
            r = await self.c.post("/api/analiz/sprint",files=files,data=data|dict(referans=ref))
            self.assertEqual(r.status_code,422)
        r = await self.c.post("/api/analiz/sprint",files=files,data=data|dict(referans="2.5"))
        self.assertEqual(r.status_code,201,r.text)
        ozet = (await self.c.get(r.json()["dosyalar"]["ozet.json"])).json()
        self.assertAlmostEqual(ozet["mutlak_fark_s"],.5)
        self.assertAlmostEqual(ozet["yuzde_fark"],20)
        self.assertEqual(ozet["guvenilirlik"],"Kontrol gerekli")

    async def test_titresimli_pist(self):
        yol = api.SONUCLAR/"titresim.avi"
        arka = np.random.default_rng(4).integers(150,235,(240,320,3),dtype=np.uint8)
        veri = dict(mesafe="10", pist="60 125 60 195 260 125 260 195",
                    pist_fps="25", pist_onay="true", pist_otomatik="true")
        for genlik in (4, 9):
            writer = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"MJPG"), 25, (320,240))
            for i in range(61):
                f = arka.copy()
                cv2.rectangle(f, (30+4*i,100), (49+4*i,159), (180,60,40), -1)
                dx = 0 if not i else genlik*(-1)**i
                writer.write(cv2.warpAffine(f,np.float32([[1,0,dx],[0,1,0]]),(320,240),
                                            borderMode=cv2.BORDER_REPLICATE))
            writer.release()
            r = await self.c.post("/api/analiz/sprint", data=veri, files={"video":(yol.name,yol.read_bytes())})
            if genlik == 9:
                self.assertEqual(r.status_code,422)
                self.assertIn("Kamera hareketi",r.text)
                continue
            self.assertEqual(r.status_code,201,r.text)
            sonuc = r.json()["sonuc"]
            self.assertAlmostEqual(sonuc["pist_kayma_px"],4,delta=.4)
            self.assertAlmostEqual(sonuc["sure_s"],2,delta=.041)
            iz = (await self.c.get(r.json()["dosyalar"]["iz.json"])).json()
            self.assertAlmostEqual(iz["matrisler"]["5"][4],-4,delta=.4)

    async def test_otomatik_pist(self):
        yol = api.SONUCLAR/"kosu.avi"
        writer = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"MJPG"), 25, (320,240))
        for i in range(61):
            f = np.full((240,320,3), 200, np.uint8)
            cv2.rectangle(f, (30+4*i,100), (49+4*i,159), (180,60,40), -1)
            writer.write(f)
        writer.release()
        dosya = {"video":("kosu.avi", yol.read_bytes())}
        veri = dict(mesafe="10", pist="60 125 60 195 260 125 260 195",
                    pist_fps="25", pist_onay="true", pist_otomatik="true")
        for ek in (dict(kareler="5 30 55"), dict(pist_otomatik="false"),
                   dict(pist="60 10 60 55 260 10 260 55")):
            r = await self.c.post("/api/analiz/sprint", data=veri|ek, files=dosya)
            self.assertEqual(r.status_code, 422, r.text)
        r = await self.c.post("/api/analiz/sprint", data=veri, files=dosya)
        self.assertEqual(r.status_code, 201, r.text)
        sonuc = r.json()["sonuc"]
        for i,k in enumerate([5,30,55]):
            self.assertAlmostEqual(sonuc["kareler"][i], k, delta=1)
        self.assertAlmostEqual(sonuc["sure_s"], 2, delta=.041)
        self.assertIn("takip.csv", r.json()["dosyalar"])
        self.assertFalse(sonuc["kamera_kontrolu"])

    async def test_pist_kalibrasyonu(self):
        yol = api.SONUCLAR/"pist.avi"
        writer = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"MJPG"), 24, (320,240))
        for _ in range(60):
            writer.write(np.zeros((240,320,3), np.uint8))
        writer.release()
        dosya = {"video":("pist.avi", yol.read_bytes())}
        veri = dict(mesafe="10", pist="40 200 280 200 100 50 220 50",
                    pist_fps="24", pist_onay="true", kareler="3 27 51")
        for ek in (dict(pist_onay="false"), dict(pist_fps="30"), dict(kareler="3 51 27"),
                   dict(pist="40 200 280 200 220 50 100 50"), dict(pist="40 200 320 200 100 50 220 50"),
                   dict(kutu="20 20 30 30"), dict(pist="10 10 20 10 30 10 40 10")):
            with self.subTest(ek=ek):
                r = await self.c.post("/api/analiz/sprint", data=veri|ek, files=dosya)
                self.assertEqual(r.status_code, 422, r.text)
        r = await self.c.post("/api/analiz/sprint", data=veri, files=dosya)
        self.assertEqual(r.status_code, 201, r.text)
        sonuc = r.json()["sonuc"]
        self.assertEqual(sonuc["pist_cizgileri"][1], [[80,100],[240,100]])
        self.assertEqual(sonuc["sure_s"], 2)
        self.assertEqual(sonuc["ortalama_m_s"], 5)
        self.assertEqual(sonuc["kareler"], [3,27,51])

    async def asyncSetUp(self):
        klasor = tempfile.TemporaryDirectory()
        self.addCleanup(klasor.cleanup)
        self.enterContext(patch.object(api, "SONUCLAR", Path(klasor.name)))
        self.c = httpx.AsyncClient(transport=httpx.ASGITransport(app=api.app),
                                   base_url="http://localhost")
        self.addAsyncCleanup(self.c.aclose)
        api.oturum.kur(api.SONUCLAR)
        login = await self.c.post("/api/kurulum",json={"email":"test@example.org","sifre":"yalniz-test-123"})
        self.assertEqual(login.status_code,200,login.text)

    async def test_serbest_arsiv_ve_yedek(self):
        video = api.SONUCLAR/"serbest.avi"
        yaz = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 25, (160,120))
        for i in range(30):
            yaz.write(np.full((120,160,3), 6*i, np.uint8))
        yaz.release()
        dosya = {"video": (video.name, video.read_bytes())}
        profil = dict(ad="A", yas=21, boy_cm=170, kilo_kg=68.5, brans="Tenis")
        sporcu = (await self.c.post("/api/sporcular", json=profil)).json()
        for k, v in profil.items():
            self.assertEqual(sporcu[k],v)
        url = "/api/analiz/serbest"
        veri = dict(kareler="0 4 10 15 25", sporcu_id=sporcu["id"], mesafe=5)
        cevap = await self.c.post(url, files=dosya, data=veri)
        self.assertEqual(cevap.status_code,201,cevap.text)
        ilk = cevap.json()
        self.assertAlmostEqual(ilk["sonuc"]["toplam_s"],1)
        self.assertAlmostEqual(ilk["sonuc"]["ortalama_m_s"],5)
        cevap = await self.c.post(url,files=dosya,data=dict(onceki=ilk["id"],kareler="1 4 10 15 25"))
        self.assertEqual(cevap.status_code,201,cevap.text)
        for sil in (True,False):
            cevap = await self.c.put("/api/analiz/"+ilk["id"]+"/cop",params={"sil":sil})
            self.assertEqual(cevap.status_code,200,cevap.text)
            for sec in (True,False):
                liste = await self.c.get("/api/gecmis",params={"silinen":sec})
                self.assertEqual(len(liste.json()),2 if sec==sil else 0)
        cevap = await self.c.post("/api/yedek")
        self.assertEqual(cevap.status_code,200,cevap.text)
        self.assertTrue((api.SONUCLAR/"yedekler"/cevap.json()["dosya"]).exists())

    async def test_iptal(self):
        from uuid import uuid4
        islem = uuid4()
        anahtar = ((await self.c.get("/api/oturum")).json()["kullanici"]["id"],islem)
        token = api.ilerleme.basla(anahtar)
        try:
            api.ilerleme.bildir("Takip",2,10)
            yol = "/api/islem/"+str(islem)
            self.assertEqual((await self.c.get(yol)).json()["kare"],2)
            self.assertTrue((await self.c.delete(yol)).json()["iptal"])
            with self.assertRaises(api.ilerleme.Iptal):
                api.ilerleme.bildir("Kaydediliyor")
        finally:
            api.ilerleme.bitir(anahtar,token)
        self.assertIsNone((await self.c.get(yol)).json())

    async def test_dort_test_ve_dosyalar(self):
        yol = api.SONUCLAR/"test.avi"
        writer = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"MJPG"), 10, (64,64))
        for _ in range(2):
            writer.write(np.zeros((64,64,3), np.uint8))
        writer.release()
        video_verisi = yol.read_bytes()
        def analiz(video, hedef, args, zaman):
            self.assertEqual(video.read_bytes(), video_verisi)
            self.assertEqual(zaman, [0, .1])
            hedef.mkdir()
            (hedef/"gecisler.jpg").write_bytes(b"resim")
            return {"toplam_s":1.2, "video":str(video), "metre":args.mesafe}

        testler = (await self.c.get("/api/testler")).json()["testler"]
        self.assertEqual(set(testler), {"sprint","505","mekik","spider","cmj","lateral","kombine","shuttle","serbest"})
        for test in testler:
            with patch.object(api.TESTLER[test], "analiz", analiz):
                r = await self.c.post("/api/analiz/"+test,
                    data={"mesafe":"10"} if test=="sprint" else {"kareler":"0 1"} if test=="serbest" else {},
                    files={"video":("../deneme.mp4",video_verisi), "zaman":("z.json",b"[0,0.1]")})
            self.assertEqual(r.status_code,201,r.text)
            j = r.json()
            self.assertEqual(j["sonuc"]["video"],"deneme.mp4")
            self.assertEqual(j["sonuc"]["metre"],10 if test in ("sprint","505") else None)
            yol = "/api/analiz/"+j["id"]
            self.assertEqual((await self.c.get(yol)).json(),j)
            self.assertEqual((await self.c.get(j["dosyalar"]["gecisler.jpg"])).content,b"resim")
            self.assertEqual((await self.c.get(yol+"/dosya/video.mp4")).status_code,404)
            if test=="505":
                csv_url = j["dosyalar"]["parkur.csv"]
                self.assertNotIn("video", (await self.c.get(csv_url)).text)
                (api.SONUCLAR/j["id"]/"parkur.csv").write_text("video,sure\nprivate/path,3\n")
                self.assertNotIn("private/path", (await self.c.get(csv_url)).text)
        self.assertFalse(list(api.SONUCLAR.rglob("*.mp4")))

    async def test_sporcu_ve_analiz(self):
        url = "/api/sporcular"
        self.assertEqual((await self.c.post(url,json={"ad":"  "})).status_code,422)
        r = await self.c.post(url,json={"ad":"  Ada   Kaya ", "takim":"Genç"})
        self.assertEqual(r.status_code,201,r.text)
        kimlik = r.json()["id"]
        profil = url+"/"+kimlik
        tekrar = await self.c.post(url,json={"ad":"ada kaya","takim":"Genç"})
        self.assertEqual(tekrar.status_code,409)

        def analiz(fn, video, hedef, args, zaman):
            hedef.mkdir()
            return {"sure_s":2.5}

        with patch.object(api,"calistir",analiz):
            r = await self.c.post("/api/analiz/505",data={"sporcu_id":kimlik},
                                  files={"video":("a.mp4",b"video")})
        self.assertEqual(r.status_code,201,r.text)
        self.assertEqual(r.json()["sporcu"]["ad"],"Ada Kaya")
        sonuc = "/api/analiz/"+r.json()["id"]
        await self.c.put(profil,json={"ad":"Ada Deniz"})
        self.assertEqual((await self.c.get(url)).json()[0]["adet"],1)
        gecmis = "/api/gecmis?sporcu_id="+kimlik
        self.assertEqual((await self.c.get(gecmis)).json()[0]["ad"],"Ada Deniz")
        await self.c.put(sonuc+"/sporcu",json={"sporcu_id":None})
        self.assertEqual((await self.c.get(gecmis)).json(),[])
        await self.c.put(sonuc+"/sporcu",json={"sporcu_id":kimlik})
        self.assertEqual((await self.c.delete(profil)).status_code,204)
        self.assertIsNone((await self.c.get(sonuc)).json()["sporcu"])
        self.assertEqual(len((await self.c.get("/api/gecmis")).json()),1)
        self.assertEqual((await self.c.put(sonuc+"/sporcu",json={"sporcu_id":kimlik})).status_code,404)

    async def test_eski_rapor_aktarimi(self):
        klasor = api.SONUCLAR/str(api.uuid4())
        klasor.mkdir()
        api.ozet_yaz({"video":"eski.mp4","test":"mekik","toplam_s":6,
                      "nominal_mesafe_m":20,"rota":"5-10-5"},klasor/"ozet.json")
        async with api.baslat(api.app):
            self.assertIsNone((await self.c.get("/api/gecmis")).json()[0]["sporcu_id"])
            sporcu = (await self.c.post("/api/sporcular",json={"ad":"Deniz"})).json()
            await self.c.put("/api/analiz/"+klasor.name+"/sporcu",json={"sporcu_id":sporcu["id"]})
        with api.baglanti(api.SONUCLAR) as db:
            db.execute("DROP TABLE parkur")
        async with api.baslat(api.app):
            rows = (await self.c.get("/api/gecmis")).json()
            self.assertEqual([r["sporcu_id"] for r in rows],[sporcu["id"]])
            self.assertEqual((rows[0]["mesafe_m"],rows[0]["rota"]),(20,"5-10-5"))

    async def test_surumler_ve_dosya_dogrulama(self):
        video = api.SONUCLAR/"deneme.avi"
        yaz = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 25, (160,120))
        for i in range(30):
            yaz.write(np.full((120,160,3), 6*i, np.uint8))
        yaz.release()
        dosya = {"video": (video.name, video.read_bytes())}
        sporcu = (await self.c.post("/api/sporcular", json={"ad":"Ada"})).json()
        yol = "/api/analiz/sprint"
        veri = dict(iki_kare=True, kareler="0 25", sporcu_id=sporcu["id"], referans=1, mesafe=10)
        with_zaman = dosya | {"zaman": ("t.json", str([i*.042 for i in range(30)]).encode())}
        cevap = await self.c.post(yol, files=with_zaman, data=veri)
        self.assertEqual(cevap.status_code, 201, cevap.text)
        ilk = cevap.json()
        self.assertAlmostEqual(ilk["sonuc"]["sure_s"], 1.05)
        self.assertNotIn("kaynak.json", ilk["dosyalar"])
        self.assertEqual(len(ilk["video_ozeti"]),64)
        degis = dict(onceki=ilk["id"], kareler="1 25")
        yanlis = {"video": (video.name, video.read_bytes()+b"x")}
        for ek, dosyalar in [({}, yanlis), ({"kareler":"0 1 2"},dosya),
                             ({"kareler":"25 25"},dosya), ({"kareler":"25 30"},dosya),
                             ({},with_zaman)]:
            r = await self.c.post(yol,files=dosyalar,data=degis|ek)
            self.assertEqual(r.status_code,422,r.text)
        self.assertEqual(len((await self.c.get("/api/gecmis")).json()),1)
        cevap = await self.c.post(yol,files=dosya,data=degis)
        self.assertEqual(cevap.status_code,201,cevap.text)
        yeni = cevap.json()
        self.assertEqual(yeni["onceki"],ilk["id"])
        self.assertEqual(yeni["sporcu"],sporcu)
        self.assertAlmostEqual(yeni["sonuc"]["sure_s"],24*.042)
        self.assertAlmostEqual(yeni["sonuc"]["ortalama_m_s"],10/(24*.042))
        self.assertAlmostEqual(yeni["sonuc"]["mutlak_fark_s"],.008)
        self.assertEqual((await self.c.post(yol,files=dosya,data=degis)).status_code,409)
        atama = "/api/analiz/"+ilk["id"]+"/sporcu"
        self.assertEqual((await self.c.put(atama,json={"sporcu_id":None})).status_code,409)
        async with api.baslat(api.app):
            self.assertEqual((await self.c.get("/api/sporcular")).json()[0]["adet"],1)
            rows = (await self.c.get("/api/gecmis")).json()
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[1]["sonraki"],yeni["id"])
            self.assertEqual(rows[1]["deneme_tarihi"],rows[0]["deneme_tarihi"])
            self.assertEqual(rows[0]["rota"],"İki kare")

    async def test_spider_mesafe_ve_sira(self):
        url = "/api/analiz/spider"
        video = api.SONUCLAR/"s.avi"
        yaz = cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*"MJPG"),25,(160,120))
        for i in range(51):
            yaz.write(np.full((120,160,3), i*4, np.uint8))
        yaz.release()
        files = {"video": (video.name, video.read_bytes())}
        data = dict(spider_mod="yon", ters=True, kareler="0 5 10 15 20 25 30 35 40")
        for gecersiz in ["1 2 3", "1 2 nan 4 5", "1 2 3 4 0"]:
            r = await self.c.post(url,files=files,data=data|{"yon_metre":gecersiz})
            self.assertEqual(r.status_code,422)
        r = await self.c.post(url,files=files,data=data|{"yon_metre":"1 2,5 3 4 5"})
        self.assertEqual(r.status_code,201,r.text)
        tur = r.json()["sonuc"]["turlar"][0]
        self.assertEqual(tur["yon"],"Uzak çapraz")
        self.assertAlmostEqual(tur["gidis_m_s"],12.5)
        rows = (await self.c.get("/api/gecmis")).json()
        self.assertEqual(rows[0]["turlar"][0]["tek_yon_m"],2.5)
        self.assertEqual(rows[0]["mesafe_m"],29)
        r = await self.c.post(url,files=files,data=dict(onceki=r.json()["id"],kareler="0 4 10 15 20 25 30 35 40"))
        self.assertEqual(r.status_code,201,r.text)
        self.assertEqual(r.json()["sonuc"]["turlar"][0]["yon"],"Uzak çapraz")
        self.assertAlmostEqual(r.json()["sonuc"]["turlar"][0]["gidis_m_s"],2.5/.16)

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
        with patch.object(api,"calistir",side_effect=ValueError("Geçiş belirsiz")):
            r = await self.c.post("/api/analiz/505",files={"video":("a.mp4",b"video")})
        self.assertEqual(r.status_code,422)
        self.assertFalse(api.KILIT.locked())
        self.assertEqual(list(api.SONUCLAR.iterdir()),[api.SONUCLAR/"tempo.sqlite3"])
