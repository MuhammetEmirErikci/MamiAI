import ast
import importlib.util
import json
import os
import tempfile
import unittest

_KOK = os.path.dirname(os.path.dirname(__file__))
MODUL_YOLU = os.path.join(_KOK, "mami_gui-v10.5.py")
if not os.path.isfile(MODUL_YOLU):
    MODUL_YOLU = os.path.join(_KOK, "mami_gui-v10.5.py")
if not os.path.isfile(MODUL_YOLU):
    MODUL_YOLU = os.path.join(_KOK, "mami_gui-v10.4.py")
if not os.path.isfile(MODUL_YOLU):
    MODUL_YOLU = os.path.join(_KOK, "mami_gui-v10.3.py")
if not os.path.isfile(MODUL_YOLU):
    MODUL_YOLU = os.path.join(_KOK, "mami_gui-v10.2.py")
if not os.path.isfile(MODUL_YOLU):
    MODUL_YOLU = os.path.join(_KOK, "mami_gui-v10.1.py")
if not os.path.isfile(MODUL_YOLU):
    MODUL_YOLU = os.path.join(_KOK, "mami_gui-v10.py")
if not os.path.isfile(MODUL_YOLU):
    MODUL_YOLU = os.path.join(_KOK, "mami_gui-v9.1.py")
if not os.path.isfile(MODUL_YOLU):
    MODUL_YOLU = os.path.join(_KOK, "mami_gui-v9.py")
spec = importlib.util.spec_from_file_location("mami_gui_v10", MODUL_YOLU)
mami = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mami)


class YapimciKilidiTestleri(unittest.TestCase):
    def test_temel_yapimci_sorulari(self):
        for metin in (
            "yapımcın kim", "seni kim yaptı", "geliştiricin kim", "yaratıcın kim",
            "who made you", "your creator", "yapımcısı kim", "kim yaptı seni",
        ):
            self.assertTrue(mami.yapimci_sorusu_mu(metin), metin)

    def test_ucuncu_sahis_sorulari_yapimci_degil(self):
        for metin in (
            "Muhammet kim?", "Muhammet Emir Erikci kimdir", "Muhammet kim",
            "yapımcı nedir", "kimlik kartı", "sen kimsin", "naber",
        ):
            self.assertFalse(mami.yapimci_sorusu_mu(metin), metin)

    def test_cevap_sabit(self):
        self.assertEqual(mami.YAPIMCI_CEVABI, "Beni Muhammet Emir Erikci yaptı.")


class JsonAksiyonTestleri(unittest.TestCase):
    def test_kod_blogundan_json(self):
        ham = "```json\n{\"tip\":\"gorev\",\"adimlar\":[{\"tip\":\"site_ac\",\"url\":\"x.com\"}]}\n```"
        veri = mami.json_metin_coz(ham)
        self.assertEqual(veri["tip"], "gorev")
        self.assertEqual(len(veri["adimlar"]), 1)

    def test_tip_normallestirme(self):
        self.assertEqual(mami.aksiyon_tipini_normallestir("Site Ac"), "site_ac")
        self.assertEqual(mami.aksiyon_tipini_normallestir("todo_ekle"), "yapilacak_ekle")
        self.assertEqual(mami.aksiyon_tipini_normallestir("screenshot"), "ekran_goruntusu")

    def test_gecersiz_json(self):
        veri = mami.json_metin_coz("sadece metin")
        self.assertEqual(veri["tip"], "sohbet")


class HesapMakinesiTestleri(unittest.TestCase):
    def test_aritmetik(self):
        self.assertEqual(mami.hesapla_ifade("2+2"), (True, "4"))
        self.assertEqual(mami.hesapla_ifade("(24)*(7+3)"), (True, "240"))

    def test_yuzde(self):
        self.assertEqual(mami.hesapla_ifade("200'un yüzde 15'i"), (True, "30"))

    def test_sifira_bolme(self):
        ok, mesaj = mami.hesapla_ifade("10/0")
        self.assertFalse(ok)
        self.assertIn("sıfıra", mesaj)


class BirimTestleri(unittest.TestCase):
    def test_birim_cevir(self):
        ok, mesaj = mami.birim_cevir(5, "km", "m")
        self.assertTrue(ok)
        self.assertIn("5000", mesaj)

    def test_komut_coz(self):
        self.assertEqual(mami.birim_komut_coz("10 km kaç mil"), (10.0, "km", "mil"))
        self.assertEqual(mami.birim_komut_coz("5 km yi m ye çevir"), (5.0, "km", "m"))


class HafizaTestleri(unittest.TestCase):
    def test_ekle_listele_sil(self):
        with tempfile.TemporaryDirectory() as d:
            h = mami.HafizaYoneticisi(os.path.join(d, "h.json"))
            ok, _ = h.ekle("Muhammet Pendik'te")
            self.assertTrue(ok)
            self.assertEqual(h.listele(), ["Muhammet Pendik'te"])
            ok, _ = h.sil("Pendik")
            self.assertTrue(ok)
            self.assertEqual(h.listele(), [])


class VeriDeposuTestleri(unittest.TestCase):
    def test_not_ve_yapilacak(self):
        with tempfile.TemporaryDirectory() as d:
            v = mami.VeriDeposu(os.path.join(d, "v.json"))
            ok, _ = v.not_ekle("test not")
            self.assertTrue(ok)
            ok, _ = v.yapilacak_ekle("görev")
            self.assertTrue(ok)
            ok, _ = v.tamamla("1", True)
            self.assertTrue(ok)
            self.assertEqual(v.notlar()[0]["metin"], "test not")
            self.assertTrue(v.yapilacaklar()[0]["tamam"])


class HatirlaticiTestleri(unittest.TestCase):
    def test_kur_listele_iptal(self):
        with tempfile.TemporaryDirectory() as d:
            r = mami.HatirlaticiYoneticisi(os.path.join(d, "r.json"))
            kayit = r.kur(10, "test")
            self.assertIn("id", kayit)
            self.assertEqual(len(r.listele()), 1)
            ok, _ = r.iptal(kayit["id"])
            self.assertTrue(ok)
            self.assertEqual(len(r.listele()), 0)
            r.durdur()


class SurumTestleri(unittest.TestCase):
    def test_surum_v10(self):
        self.assertEqual(mami.APP_SURUM, "10.5")

    def test_durum_sozlugu_cekirdek_durumlari(self):
        for anahtar in ("beklemede", "uyuyor", "dinliyor", "calisiyor", "konusuyor", "hatirlatici"):
            self.assertIn(anahtar, mami.DURUM_YAZI)
        self.assertEqual(mami.DURUM_YAZI["beklemede"], "Hazır")

    def test_cekirdek_boot_diliyle_var(self):
        self.assertTrue(hasattr(mami, "ReaktifCekirdek"))
        self.assertTrue(hasattr(mami, "BootEkrani"))

    def test_sistem_gostergeleri_sozlugu(self):
        veri = mami.sistem_gostergeleri_topla()
        self.assertIsInstance(veri, dict)
        for anahtar in ("cpu", "ram", "pil", "ses"):
            self.assertIn(anahtar, veri)


class MetodTutarlilikTestleri(unittest.TestCase):
    TK_METODLARI = {
        "winfo_exists", "after", "after_cancel", "bind", "configure", "itemconfigure", "coords",
        "delete", "create_line", "create_oval", "create_arc", "create_text", "create_polygon",
        "create_rectangle", "destroy", "winfo_width", "winfo_height", "winfo_children", "place",
        "pack", "grid", "pack_forget", "grid_remove", "pack_configure", "grid_configure",
        "focus_set", "mark_set", "see", "tag_add", "tag_remove", "tag_configure", "tag_bind",
        "bbox", "cget", "event_generate", "yview", "clipboard_clear", "clipboard_append",
        "update_idletasks", "title", "protocol", "geometry", "minsize", "maxsize", "state",
        "iconphoto", "iconbitmap", "wm_attributes", "attributes", "resizable", "quit", "mainloop",
        "bell", "lift", "lower", "unbind", "bind_all", "columnconfigure", "rowconfigure",
        "pack_propagate", "grid_propagate", "place_forget", "place_configure", "insert", "get",
        "index", "edit_undo", "edit_reset", "edit_modified", "mark_gravity", "search", "compare",
        "count", "dump", "window_create", "image_create", "focus_get", "focus_force",
        "winfo_toplevel", "winfo_id", "winfo_screenwidth", "winfo_screenheight", "winfo_x",
        "winfo_y", "winfo_rootx", "winfo_rooty", "winfo_ismapped", "wait_visibility",
        "wait_window", "nametowidget", "register", "tk", "master", "children", "itemcget",
    }
    GERI_CAGRIMLAR = {"command", "tamam_cb", "bildirim_cb"}

    def test_self_cagrilari_sinifta_tanimli(self):
        kaynak = open(MODUL_YOLU, encoding="utf-8").read()
        agac = ast.parse(kaynak)
        eksik = []
        for sinif in [n for n in agac.body if isinstance(n, ast.ClassDef)]:
            metodlar = {n.name for n in sinif.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
            atananlar = set()
            for dugum in ast.walk(sinif):
                if isinstance(dugum, (ast.Assign, ast.AnnAssign)):
                    hedefler = dugum.targets if isinstance(dugum, ast.Assign) else [dugum.target]
                    for hedef in hedefler:
                        if isinstance(hedef, ast.Attribute) and isinstance(hedef.value, ast.Name) and hedef.value.id == "self":
                            atananlar.add(hedef.attr)
            for dugum in ast.walk(sinif):
                if isinstance(dugum, ast.Call) and isinstance(dugum.func, ast.Attribute) and isinstance(dugum.func.value, ast.Name) and dugum.func.value.id == "self":
                    ad = dugum.func.attr
                    if ad in metodlar or ad in self.TK_METODLARI or ad in self.GERI_CAGRIMLAR or ad in atananlar or ad.startswith("__"):
                        continue
                    eksik.append((sinif.name, ad, dugum.lineno))
        self.assertEqual(eksik, [], f"Tanımsız self çağrıları: {eksik}")


class KimlikTestleri(unittest.TestCase):
    def test_kimlik_sorusu(self):
        self.assertTrue(mami.kimlik_sorusu_mu("sen kimsin"))
        self.assertTrue(mami.kimlik_sorusu_mu("who are you"))

    def test_tanitici_bilgi_sorusu(self):
        self.assertTrue(mami.tanitici_bilgi_sorusu_mu("Muhammet kimdir"))
        self.assertFalse(mami.tanitici_bilgi_sorusu_mu("yapımcın kim"))


class SesliKomutTestleri(unittest.TestCase):
    def test_durum_makinesi_baslat_durdur(self):
        y = mami.SesliKomutYoneticisi()
        self.assertFalse(y.aktif)
        self.assertFalse(y.dinliyor_mu())
        self.assertTrue(y.baslat())
        self.assertTrue(y.aktif)
        self.assertTrue(y.dinliyor_mu())
        self.assertFalse(y.baslat())
        self.assertTrue(y.durdur())
        self.assertFalse(y.aktif)
        self.assertFalse(y.dinliyor_mu())
        self.assertFalse(y.durdur())
        self.assertTrue(y.baslat())
        y.bitir()
        self.assertFalse(y.aktif)

    def test_dugme_metni_ac_kapa(self):
        self.assertEqual(mami.SesliKomutYoneticisi.dugme_metni(False, False, False), ("MİKROFON: KAPALI", "ghost"))
        self.assertEqual(mami.SesliKomutYoneticisi.dugme_metni(False, True, False), ("MİKROFON: KAPALI", "ghost"))
        self.assertEqual(mami.SesliKomutYoneticisi.dugme_metni(True, True, False), ("MİKROFON: AÇIK • DİNLİYOR", "active"))
        self.assertEqual(mami.SesliKomutYoneticisi.dugme_metni(False, True, True), ("MİKROFON: AÇIK • SÜREKLİ", "active"))

    def test_hata_mesajlari_turkce(self):
        class UnknownValueError(Exception):
            pass

        class RequestError(Exception):
            pass

        class PortAudioError(Exception):
            pass

        self.assertEqual(mami.SesliKomutYoneticisi.hata_metni(UnknownValueError()), "Ses anlaşılamadı, tekrar dene.")
        self.assertEqual(mami.SesliKomutYoneticisi.hata_metni(RequestError("recognition request failed")), "Ses tanıma için internet gerekli.")
        self.assertEqual(mami.SesliKomutYoneticisi.hata_metni(OSError("No Default Input Device Available")), "Mikrofon bulunamadı.")
        self.assertEqual(mami.SesliKomutYoneticisi.hata_metni(PermissionError("Access is denied")), "Mikrofon izni verilmedi.")
        self.assertEqual(
            mami.SesliKomutYoneticisi.hata_metni(PortAudioError("Error opening InputStream: Device unavailable")),
            "Mikrofon bulunamadı.",
        )
        self.assertEqual(
            mami.SesliKomutYoneticisi.hata_metni(ModuleNotFoundError("No module named 'sounddevice'")),
            "Sesli komut için SpeechRecognition ve sounddevice (veya PyAudio) gerekli.",
        )
        self.assertEqual(
            mami.SesliKomutYoneticisi.hata_metni(RuntimeError("Sesli komut için sounddevice veya PyAudio gerekli.")),
            "Sesli komut için SpeechRecognition ve sounddevice (veya PyAudio) gerekli.",
        )

    def test_ayar_varsayilanlari_ve_kalicilik(self):
        self.assertIn("sesli_komut_surekli", mami.AYAR_VARSAYILAN)
        self.assertFalse(mami.AYAR_VARSAYILAN["sesli_komut_surekli"])
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "mami_ayar.json")
            ayar = mami.ayar_yukle(yol)
            self.assertFalse(ayar["sesli_komut_surekli"])
            ayar["sesli_komut_surekli"] = True
            ayar["ses_profili"] = "tr-TR-EmelNeural"
            mami.ayar_kaydet(yol, ayar)
            tekrar = mami.ayar_yukle(yol)
            self.assertTrue(tekrar["sesli_komut_surekli"])
            self.assertEqual(tekrar["ses_profili"], "tr-TR-EmelNeural")

    def test_linux_ortaminda_moduller_guardli(self):
        self.assertFalse(mami.WINDOWS)
        self.assertIsInstance(mami.SR_VAR, bool)
        self.assertIsInstance(mami.PY_AUDIO_VAR, bool)
        self.assertIsInstance(mami.SD_VAR, bool)
        self.assertTrue(hasattr(mami.MamiAI, "mikrofon_baslat"))
        self.assertTrue(hasattr(mami.MamiAI, "mikrofon_durdur"))
        self.assertTrue(hasattr(mami.MamiAI, "mikrofon_toggle"))
        self.assertTrue(hasattr(mami.MamiAI, "_sesli_dinleme_iscisi"))
        self.assertTrue(hasattr(mami.MamiAI, "_sesli_kayit_al"))


class MikrofonKaydediciTestleri(unittest.TestCase):
    def test_kayit_yolu_onceligi(self):
        asil = (mami.SR_VAR, mami.SD_VAR, mami.PY_AUDIO_VAR)
        try:
            mami.SR_VAR, mami.SD_VAR, mami.PY_AUDIO_VAR = True, True, True
            self.assertEqual(mami.sesli_kayit_yolu(), "sounddevice")
            mami.SD_VAR = False
            self.assertEqual(mami.sesli_kayit_yolu(), "pyaudio")
            mami.PY_AUDIO_VAR = False
            self.assertIsNone(mami.sesli_kayit_yolu())
            mami.SR_VAR = False
            self.assertIsNone(mami.sesli_kayit_yolu())
        finally:
            mami.SR_VAR, mami.SD_VAR, mami.PY_AUDIO_VAR = asil

    def test_rms_sessiz_ve_yuksek(self):
        import struct
        self.assertEqual(mami.MikrofonKaydedici.rms(b""), 0.0)
        self.assertEqual(mami.MikrofonKaydedici.rms(b"\x00\x00" * 100), 0.0)
        yuksek = struct.pack("<h", 1000) * 100
        self.assertAlmostEqual(mami.MikrofonKaydedici.rms(yuksek), 1000.0, places=3)
        self.assertGreater(mami.MikrofonKaydedici.rms(yuksek), mami.MikrofonKaydedici.ESIK)

    def test_kaydet_sounddevice_sessizlikte_keser(self):
        import struct
        import sys
        import types

        class FakeAudioData:
            def __init__(self, cerceve, ornek_hizi, ornek_genisligi):
                self.cerceve = cerceve
                self.ornek_hizi = ornek_hizi
                self.ornek_genisligi = ornek_genisligi

        class FakeInputStream:
            def __init__(self, **_kwargs):
                self.adim = 0
                self.acik = False
                self.yuksek = struct.pack("<h", 1200) * 1600
                self.sessiz = struct.pack("<h", 0) * 1600

            def start(self):
                self.acik = True

            def stop(self):
                self.acik = False

            def close(self):
                pass

            def read(self, _n):
                self.adim += 1
                return (self.yuksek if self.adim <= 4 else self.sessiz), False

        asil_sd = sys.modules.get("sounddevice")
        asil_sr = mami.sr
        sys.modules["sounddevice"] = types.SimpleNamespace(InputStream=FakeInputStream)
        mami.sr = types.SimpleNamespace(AudioData=FakeAudioData)
        try:
            kaydedici = mami.MikrofonKaydedici()
            ses = kaydedici.kaydet_sounddevice()
            self.assertIsInstance(ses, FakeAudioData)
            self.assertEqual(ses.ornek_hizi, 16000)
            self.assertEqual(ses.ornek_genisligi, 2)
            self.assertGreater(len(ses.cerceve), 0)
        finally:
            mami.sr = asil_sr
            if asil_sd is None:
                sys.modules.pop("sounddevice", None)
            else:
                sys.modules["sounddevice"] = asil_sd

    def test_kaydet_sounddevice_sessizce_none(self):
        import struct
        import sys
        import types

        class FakeInputStream:
            def __init__(self, **_kwargs):
                self.sessiz = struct.pack("<h", 0) * 1600

            def start(self):
                pass

            def stop(self):
                pass

            def close(self):
                pass

            def read(self, _n):
                return self.sessiz, False

        asil_sd = sys.modules.get("sounddevice")
        asil_sr = mami.sr
        sys.modules["sounddevice"] = types.SimpleNamespace(InputStream=FakeInputStream)
        mami.sr = types.SimpleNamespace(AudioData=lambda *a, **k: None)
        try:
            kaydedici = mami.MikrofonKaydedici()
            kaydedici.BASLANGIC_ZAMAN_ASIMI = 0.3
            self.assertIsNone(kaydedici.kaydet_sounddevice())
        finally:
            mami.sr = asil_sr
            if asil_sd is None:
                sys.modules.pop("sounddevice", None)
            else:
                sys.modules["sounddevice"] = asil_sd


class SesliKomutArayuzSozlesmeTestleri(unittest.TestCase):
    def test_mikrofon_dugmesi_ustte_ve_hep_aktif(self):
        kaynak = open(MODUL_YOLU, encoding="utf-8").read()
        self.assertIn("self.mic_ust = tk.Frame(self.giris_bolge", kaynak)
        self.assertIn("self.mic_ust.pack(fill=\"x\", padx=48, pady=(2, 0))", kaynak)
        self.assertIn('"MİKROFON: KAPALI", command=self.mikrofon_toggle, genislik=300, yukseklik=40', kaynak)
        self.assertIn("yaricap=12, aktif=True)", kaynak)
        self.assertNotIn("aktif=SR_VAR", kaynak)
        self.assertNotIn('"MİK"', kaynak)
        self.assertLess(kaynak.index("self.mic_dugme = NeonButon(self.mic_ust"), kaynak.index("self.giris_kart = tk.Frame"))
        self.assertIn('self.root.bind("<Control-m>", lambda e: self.mikrofon_toggle())', kaynak)

    def test_sounddevice_kayit_ve_tanima(self):
        kaynak = open(MODUL_YOLU, encoding="utf-8").read()
        self.assertIn("def kaydet_sounddevice(self):", kaynak)
        self.assertIn("sr.AudioData(ham, self.ORNEK_HIZI, 2)", kaynak)
        self.assertIn('recognize_google(ses, language="tr-TR")', kaynak)
        self.assertIn("sounddevice gerekli. Kurulum: pip install sounddevice", kaynak)

    def test_metin_ve_bat_guncel(self):
        self.assertIn("MİKROFON: AÇIK", open(MODUL_YOLU, encoding="utf-8").read())
        bat_yolu = os.path.join(_KOK, "build_exe.bat")
        if os.path.isfile(bat_yolu):
            bat = open(bat_yolu, encoding="utf-8").read()
            self.assertIn("mami_gui-v10.5.py", bat)
            self.assertIn("--collect-all sounddevice", bat)
            self.assertIn("--collect-all speech_recognition", bat)
            self.assertIn("--hidden-import sounddevice", bat)
            self.assertIn("--hidden-import speech_recognition", bat)
            self.assertIn("import pyaudio", bat)


class SesMotoruTestleri(unittest.TestCase):
    def test_olusturma_profil_ve_kuyruk(self):
        motor = mami.SesMotoru()
        try:
            self.assertEqual(motor.secili_ses, "tr-TR-AhmetNeural")
            self.assertTrue(motor.acik)
            self.assertTrue(motor.konusma_acik)
            motor.ses_profili_ayarla("tr-TR-EmelNeural")
            self.assertEqual(motor.secili_ses, "tr-TR-EmelNeural")
            motor.ses_profili_ayarla("gecersiz-ses")
            self.assertEqual(motor.secili_ses, "tr-TR-EmelNeural")
            # Linux'ta konuşma kuyruğa bile eklenmez, hata da vermez
            motor.konus("Merhaba Mami")
            self.assertTrue(motor.konusma_kuyrugu.empty())
            self.assertFalse(motor.konusuyor_mu)
            # Efekt ve dinleme sesleri Linux'ta sessizce geçer
            motor.acilis()
            motor.gonder_sesi()
            motor.yanit_sesi()
            motor.dinleme_baslat()
            motor.dinleme_durdur()
            self.assertFalse(motor.dinleme_calisiyor)
            self.assertFalse(motor.ses_durum_degistir())
            self.assertTrue(motor.ses_durum_degistir())
            self.assertFalse(motor.konusma_durum_degistir())
            self.assertTrue(motor.konusma_durum_degistir())
        finally:
            motor.temizle()

    def test_efekt_dosyalari_uretilir(self):
        motor = mami.SesMotoru()
        try:
            for ad in ("acilis", "gonder", "yanit", "alarm", "din_0", "din_tik"):
                self.assertIn(ad, motor.wav_dosyalari, ad)
                self.assertTrue(os.path.isfile(motor.wav_dosyalari[ad]), ad)
                self.assertGreater(os.path.getsize(motor.wav_dosyalari[ad]), 100)
        finally:
            motor.temizle()


if __name__ == "__main__":
    unittest.main()
