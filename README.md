# MamiAI v10.5

<<<<<<< HEAD
<img src="assets/mamiai-core.gif" alt="MamiAI animasyonlu çekirdek" width="520">
=======
![MamiAI animasyonlu çekirdek](assets/mamiai-core.gif)
>>>>>>> origin/main

Muhammet Emir Erikci tarafından üretilen, Türkçe, tek dosyalık **bilgisayarı yöneten** masaüstü asistanı. Neon/HUD kimliği korunur; merkezde büyük, sürekli animasyonlu reaktif çekirdek bulunur.

## Çekirdek odaklı tasarım

- Merkez: boot ekranındaki çekirdek diliyle çalışan büyük HUD çekirdeği; katmanlı hale, dönen halkalar, tik çemberi, radyal çubuklar, yörünge parçacıkları, nabız halkaları ve durumla değişen renk/enerji. Çekirdek beklemede de canlıdır; konuşma ve dinleme sırasında genliğe göre nabız atar, hızlanır ve parçacıklarını hareketlendirir.
- Komut kutusu doğrudan çekirdeğin altında, merkezde ve çekirdekle bütünleşik durur; "Hazır" durum yazısı hemen altındadır.
- Çekirdek durumları: **Hazır / Uyuyor**, **Dinliyor**, **Düşünüyor**, **Konuşuyor**, **Hatırlatıcı**.
- Sol taraf tamamen temizdir; katmanlı koyu neon paneller, ince ızgara/köşe çizgileri, hareketli üst bar ışığı, animasyonlu logo ve yumuşak hover/pressed geçişleri kullanılır.
- Üst bar: MamiAI logosu, sürüm, API çipi, ses, araçlar ve ayarlar düğmeleri.
- Üstteki küçük "ARAÇLAR" düğmesi kompakt hızlı aksiyon şeridini animasyonla açar/kapatır (sistem, ekran görüntüsü, ses, medya, kilitleme, notlar, hafıza, hatırlatıcı, uygulama/dosya açma, web/YouTube).
- Alt HUD: kompakt komut/yanıt akışı. Dev sohbet listesi ve onboarding merkezli açılış yoktur; sol panel kaldırılmıştır.
- Açılış (boot) ekranı korunur; yükleme animasyonu, ilerleme çubuğu ve çekirdek görsel dili aynıdır.
- Ayarlar (API anahtarı, ses, tema, hafıza, hatırlatıcılar) sağdaki panelden açılır; açılışı engellemez.
- API anahtarı yokken de çekirdek, sistem komutları ve yerel bilgisayar komutları çalışır.
- **Sesli komut (v10.5):** Komut kutusunun hemen ÜSTÜNDE, ortalanmış **MİKROFON: KAPALI** düğmesi vardır. Tek tıkla aç: düğme **MİKROFON: AÇIK • DİNLİYOR** olur, çekirdek "Dinliyor / Dinliyorum..." durumuna geçer. Tekrar tıkla (veya Ctrl+M / Esc): kapanır. Söylediğin Türkçe cümle komut kutusuna yazılır ve otomatik gönderilir; yanıt normal şekilde sesli okunur. Düğme her zaman tıklanabilir; paket eksikse tıklayınca Türkçe uyarı verir.

## Yetenekler

- Uygulama/program açma, dosya/klasör açma, dosya bulma
- Ses artır/azalt/sessiz, medya oynat/duraklat, sonraki/önceki
- Ekran görüntüsü, ekran kilidi, pano okuma/yazma
- Sistem bilgisi (CPU, RAM, pil, disk), hava durumu
- Notlar, yapılacaklar, kalıcı hafıza, hatırlatıcı ve zamanlayıcı
- Hesap makinesi, birim/döviz çevirme, çeviri
- Web, YouTube ve Spotify araması açma
- Güvenli onay: uygulama kapatma, bilgisayarı kapatma/yeniden başlatma, dosya silme
- Gemini ile serbest sohbet ve çok adımlı görevler (API anahtarı varsa)
- 3 tema: Neon, Aurora, Kehribar

## Kurulum

```bash
pip install -r requirements.txt
```

Tkinter ve winsound Windows'ta hazır gelir. Linux'ta mantık testleri için `python3-tk` gerekir.

## Çalıştırma

```bash
python mami_gui-v10.5.py
```

## Sesli Komut (Mikrofon)

1. Komut kutusunun hemen üstündeki **MİKROFON: KAPALI** düğmesine bir kez bas (veya **Ctrl+M**). Düğme **MİKROFON: AÇIK • DİNLİYOR** olur ve çekirdek "Dinliyorum..." durumuna geçer.
2. Türkçe konuş: "Not defterini aç", "Ses artır", "Ekran görüntüsü al", "Not al: yarın toplantı", "Saat kaç", "Web'de ara: hava durumu" gibi tüm komutlar sesle çalışır.
3. Konuşma bitince metin komut kutusuna yazılır ve otomatik gönderilir. Yanıt normal şekilde sesli okunur.
4. Kapatmak için **MİKROFON** düğmesine tekrar bas (veya **Ctrl+M** / **Esc**). Düğme yine **MİKROFON: KAPALI** olur.

**Sürekli dinleme:** Ayarlar → Ses ve Konuşma bölümündeki **SÜREKLİ DİNLEME** düğmesiyle açılır (varsayılan: kapalı). Açıkken yanıt ve sesli okuma bitince mikrofon kendiliğinden tekrar dinlemeye başlar; düğme **MİKROFON: AÇIK • SÜREKLİ** gösterir.

**Gerekenler:** `SpeechRecognition` ve `sounddevice` paketleri kurulu olmalı, bilgisayarda çalışan bir mikrofon ve ses tanıma için internet bağlantısı gerekir (Google tanıma `tr-TR`). Kayıt öncelikle `sounddevice` (PortAudio içerir, Windows'ta sorunsuz kurulur) ile yapılır; kuruluysa `pyaudio` yedek olarak kullanılır. Kayıt arka plan thread'inde yapılır, arayüz donmaz.

**Mikrofon izni:** Windows'ta Ayarlar → Gizlilik ve güvenlik → Mikrofon bölümünden Masaüstü uygulamalarının mikrofon erişimine izin ver. Mikrofon, paket veya internet yoksa çökme olmaz; durum yazısında ve toast'ta Türkçe uyarı çıkar ("Mikrofon bulunamadı", "Ses tanıma için internet gerekli" gibi) ve yazılı komutlar çalışmaya devam eder. Eksik paket varsa MİKROFON düğmesine bastığında kurulum komutuyla birlikte uyarı görürsün.


## API anahtarı

API anahtarı dosyaya gömülmez. Ayarlar panelinden girin veya `mami_ayar.json` içindeki `gemini_api_key` alanını doldurun. `GEMINI_API_KEY` ortam değişkeni de desteklenir. Anahtar yoksa yerel komutlar çalışmaya devam eder.

## Kısayollar

- Enter: gönder
- Shift+Enter: yeni satır
- Esc: durdur/sustur (mikrofon açıksa kapatır)
- Ctrl+M: MİKROFON aç/kapa
- Ctrl+B: panel aç/kapa
- Ctrl+,: ayarlar
- Ctrl+L: girişe odaklan

## EXE Yapma (Windows)

1. Bu klasördeki `build_exe.bat` dosyasına çift tıkla.
2. İlk seferde Python paketleri indirilir (pip, pyinstaller, `SpeechRecognition`, `sounddevice` ve `requirements.txt` içindekiler); bu biraz sürebilir. Bir paket kurulamazsa bat uyarı verir ve devam eder.
3. Bitince `dist\MamiAI.exe` oluşur. Pencere sonunda bu yol yazılıdır ve kapanmadan bekler.
4. `MamiAI.exe` dosyasını istediğin yere kopyalayıp çalıştırabilirsin; konsol penceresi açılmaz (`--windowed`).

Bat dosyası ses ve sesli komut modüllerini exe'ye paketler: `--collect-all edge_tts`, `--collect-all google.genai`, `--collect-all speech_recognition`, `--collect-all sounddevice` ve `speech_recognition`, `sounddevice`, `psutil`, `PIL` hidden-import'ları. `pyaudio` yalnızca kuruluysa (`--collect-all pyaudio`, `--hidden-import pyaudio`) eklenir; kurulu değilse bat hata vermez, EXE yine oluşur. Böylece sesli yanıt ve sesli komut exe'de çalışır.

Ayar ve hafıza dosyaları (`mami_ayar.json`, `mami_hafiza.json`, vb.) exe'nin yanında / çalışma klasöründe oluşur.

Notlar:

- Python kurulu değilse `build_exe.bat` Türkçe bir uyarı gösterir ve bekler. Python 3'ü python.org'dan kurup kurulumda "Add python.exe to PATH" seçeneğini işaretle.
- İlk açılış biraz yavaş olabilir (tek dosya exe kendini geçici klasöre açar).
- Windows SmartScreen uyarısı çıkarsa **More info → Run anyway** seçilebilir (uygulama imzasız).

Elle üretmek istersen:

```bash
pyinstaller --onefile --windowed --name MamiAI --collect-all edge_tts --collect-all google.genai --collect-all speech_recognition --collect-all sounddevice --hidden-import speech_recognition --hidden-import sounddevice --hidden-import psutil --hidden-import PIL mami_gui-v10.5.py
```

## Testler

```bash
python -m pytest -q tests/test_mami_v9.py
python -m py_compile mami_gui-v10.5.py
```

## Bilinen sınırlar

- Bu ortamda Tkinter/xvfb kurulu olmadığı için arayüz görsel testi çalıştırılamadı; doğrulama py_compile, import, pytest, AST tabanlı self çağrı kontrolü ve statik grep ile yapıldı.
- Windows'a özgü ses, medya tuşları ve sistem çağrıları Linux'ta devre dışı kalır; program çökmez.
- Sesli komut (mikrofon) Windows'ta SpeechRecognition + sounddevice (veya PyAudio) + internet ister; Linux testlerinde bu modüller yoksa özellik sessizce kapalı kalır.
- Döviz kuru ve çeviri çevrimiçi servislere bağlıdır; ağ yoksa bağlantı önerilir.

## Android (Telefon) Sürümü

Muhammet Emir Erikci tarafından üretilen MamiAI'nin telefonda çalışan sürümü indirilebilir bir APK dosyasıdır.

- APK indir (Android): https://github.com/MuhammetEmirErikci/MamiAI/releases/download/v1.2-android/app-debug.apk
- PWA (yedek, tarayıcıdan): https://mamiai-android-1fkvrp.freebuff.site
- Windows linki: https://github.com/MuhammetEmirErikci/MamiAI/releases/latest/download/MamiAI.exe

Kurulum:
1. Android telefonda APK linkini aç ve dosyayı indir.
2. İndirilen dosyaya dokun; gerekirse "Bilinmeyen kaynaklardan kurulum" iznini ver.
3. Kurulumu tamamla, ana ekrandaki MamiAI simgesine dokun.

Kaynak kodu bu reponun `android/` (web) ve `mobile/` (Android sarmalayıcı) klasörlerindedir.
