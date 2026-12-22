const $ = (id) => document.getElementById(id);

const state = {
  micAktif: false,
  surekli: false,
  sesliYanit: true,
  durum: "Hazır",
  energy: 0,
  apiKey: (localStorage.getItem("mami_api_key") || "").trim(),
  model: localStorage.getItem("mami_model") || "gemini-2.0-flash",
  notlar: JSON.parse(localStorage.getItem("mami_notlar") || "[]"),
  chatHistory: JSON.parse(localStorage.getItem("mami_chat") || "[]"),
  recognition: null,
  synth: window.speechSynthesis || null,
  listening: false,
};

// ---------- Core animation ----------
const canvas = $("core");
const ctx = canvas.getContext("2d");
let t = 0;
let particles = [];
for (let i = 0; i < 40; i++) {
  particles.push({ a: Math.random() * Math.PI * 2, r: 60 + Math.random() * 40, sp: 0.002 + Math.random() * 0.004, sz: 1 + Math.random() * 2 });
}

function coreColor() {
  switch (state.durum) {
    case "Dinliyor": return "#00ff9d";
    case "Düşünüyor": return "#7c4dff";
    case "Konuşuyor": return "#00e5ff";
    default: return "#00e5ff";
  }
}

function drawCore() {
  const w = canvas.width, h = canvas.height;
  const cx = w / 2, cy = h / 2;
  ctx.clearRect(0, 0, w, h);
  t += 0.02;
  const c = coreColor();
  const pulse = 1 + state.energy * 0.15 * Math.sin(t * 6);
  // rings
  for (let i = 0; i < 5; i++) {
    ctx.beginPath();
    ctx.arc(cx, cy, (40 + i * 18) * pulse, 0, Math.PI * 2);
    ctx.strokeStyle = c + (i % 2 === 0 ? "55" : "22");
    ctx.lineWidth = 1.5;
    ctx.stroke();
  }
  // rotating arcs
  for (let i = 0; i < 3; i++) {
    ctx.beginPath();
    const r = 50 + i * 22;
    const start = t * (1 + i * 0.3) + i;
    ctx.arc(cx, cy, r, start, start + Math.PI * 1.2);
    ctx.strokeStyle = c;
    ctx.lineWidth = 2;
    ctx.shadowColor = c;
    ctx.shadowBlur = 12;
    ctx.stroke();
    ctx.shadowBlur = 0;
  }
  // particles
  particles.forEach(p => {
    p.a += p.sp * (1 + state.energy * 2);
    const x = cx + Math.cos(p.a) * p.r;
    const y = cy + Math.sin(p.a) * p.r;
    ctx.beginPath();
    ctx.arc(x, y, p.sz, 0, Math.PI * 2);
    ctx.fillStyle = c;
    ctx.shadowColor = c;
    ctx.shadowBlur = 6;
    ctx.fill();
    ctx.shadowBlur = 0;
  });
  // center core
  const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, 30);
  grad.addColorStop(0, c);
  grad.addColorStop(1, "transparent");
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.arc(cx, cy, 28 * pulse, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#fff";
  ctx.font = "bold 12px system-ui";
  ctx.textAlign = "center";
  ctx.fillText("MAMI", cx, cy + 4);
  requestAnimationFrame(drawCore);
}
drawCore();

function setDurum(d) {
  state.durum = d;
  $("durum").textContent = d;
}

// ---------- Chat ----------
function addMsg(text, type) {
  const el = document.createElement("div");
  el.className = "msg " + type;
  el.textContent = text;
  $("chat").appendChild(el);
  $("chat").scrollTop = $("chat").scrollHeight;
  if (type === "bot" || type === "sys") {
    state.chatHistory.push({ t: type, x: text });
    if (state.chatHistory.length > 60) state.chatHistory.shift();
    localStorage.setItem("mami_chat", JSON.stringify(state.chatHistory));
  }
}
function renderHistory() {
  $("chat").innerHTML = "";
  state.chatHistory.forEach(m => addMsg(m.x, m.t));
}
renderHistory();

// ---------- Memory ----------
function notEkle(not) {
  state.notlar.push(not);
  if (state.notlar.length > 50) state.notlar.shift();
  localStorage.setItem("mami_notlar", JSON.stringify(state.notlar));
}
function notlariListele() {
  if (state.notlar.length === 0) return "Hafızada not yok.";
  return "Hafıza:\n" + state.notlar.map((n, i) => (i + 1) + ". " + n).join("\n");
}

// ---------- Gemini ----------
async function geminiSor(mesaj) {
  state.apiKey = (state.apiKey || "").trim();
  if (!state.apiKey) {
    return "API anahtarı girilmedi. Ayarlar (⚙) bölümünden kendi Gemini anahtarını ekle. Muhammet Emir Erikci tarafından üretilen.";
  }
  setDurum("Düşünüyor");
  state.energy = 0.6;
  const system = "Sen MamiAI'sin. Türkçe cevap ver. Kısa ve net ol. Kullanıcının hafıza notları:\n" + (state.notlar.join("\n") || "(yok)") + "\nMuhammet Emir Erikci tarafından üretilen bir asistansın.";
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${state.model}:generateContent?key=${encodeURIComponent(state.apiKey)}`;
  try {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: system }] },
        contents: [{ role: "user", parts: [{ text: mesaj }] }],
        generationConfig: { temperature: 0.7, maxOutputTokens: 512 },
      }),
    });
    if (!res.ok) {
      const err = await res.text();
      setDurum("Hazır");
      state.energy = 0;
      let msg = "Gemini hatası (" + res.status + ")";
      const low = (err || "").toLowerCase();
      if (res.status === 400 && (low.includes("api_key_invalid") || low.includes("api key not valid") || low.includes("invalid api key"))) {
        msg = "API anahtarı geçersiz. Ayarlar (⚙) bölümünden anahtarını kontrol et.";
      } else if (res.status === 401 || res.status === 403) {
        msg = "API anahtarı yetkisiz veya kota aşıldı (" + res.status + ").";
      } else if (res.status === 404) {
        msg = "Seçilen model bulunamadı (" + res.status + "). Ayarlar'dan modeli değiştir.";
      } else if (res.status === 429) {
        msg = "Çok sık istek gönderildi, biraz bekle (" + res.status + ").";
      } else if (res.status >= 500) {
        msg = "Gemini servisi şu an kullanılamıyor (" + res.status + ").";
      } else {
        msg = msg + ": " + (err || "").slice(0, 160);
      }
      return msg + "\nAyrıntı: HTTP " + res.status + " " + (err || "").slice(0, 120);
    }
    const data = await res.json();
    const txt = data?.candidates?.[0]?.content?.parts?.map(p => p.text).join("") || "Yanıt alınamadı.";
    setDurum("Konuşuyor");
    state.energy = 0.8;
    konus(txt);
    setTimeout(() => { setDurum("Hazır"); state.energy = 0; }, 1200);
    return txt;
  } catch (e) {
    setDurum("Hazır");
    state.energy = 0;
    const detail = (e && e.message) ? e.message : String(e);
    if (/failed to fetch|networkerror|network request failed/i.test(detail)) {
      return "İnternet bağlantısı yok veya istek engellendi.\nAyrıntı: " + detail;
    }
    return "Bağlantı hatası: " + detail;
  }
}

// ---------- Speech synthesis ----------
function konus(metin) {
  if (!state.sesliYanit || !state.synth) return;
  try {
    const u = new SpeechSynthesisUtterance(metin);
    u.lang = "tr-TR";
    u.rate = 1.0;
    const voices = state.synth.getVoices();
    const tr = voices.find(v => v.lang && v.lang.toLowerCase().startsWith("tr"));
    if (tr) u.voice = tr;
    state.synth.speak(u);
  } catch (e) {}
}

// ---------- Komut işleme ----------
async function komutIsle(metin) {
  const m = metin.trim();
  if (!m) return;
  addMsg(m, "user");
  const lower = m.toLowerCase();
  if (lower.startsWith("hatırla:") || lower.startsWith("not al:")) {
    const not = m.split(":").slice(1).join(":").trim();
    if (not) { notEkle(not); addMsg("Not kaydedildi: " + not, "sys"); }
    setDurum("Hazır"); state.energy = 0;
    return;
  }
  if (lower === "hafıza" || lower === "hafızayı göster") {
    const r = notlariListele();
    addMsg(r, "bot");
    konus(r);
    setDurum("Hazır"); state.energy = 0;
    return;
  }
  if (lower === "yardım") {
    const r = "MamiAI Android. Komut yaz veya mikrofona bas. Örnekler: 'saat kaç', 'tarih ne', 'hatırla: yarın toplantı', 'hafıza'. Gemini için Ayarlar'dan API anahtarı gir. Muhammet Emir Erikci tarafından üretilen.";
    addMsg(r, "bot");
    konus(r);
    setDurum("Hazır"); state.energy = 0;
    return;
  }
  if (lower === "saat kaç") {
    const r = "Saat: " + new Date().toLocaleTimeString("tr-TR");
    addMsg(r, "bot"); konus(r); setDurum("Hazır"); state.energy = 0; return;
  }
  if (lower === "tarih ne") {
    const r = "Tarih: " + new Date().toLocaleDateString("tr-TR", { weekday: "long", year: "numeric", month: "long", day: "numeric" });
    addMsg(r, "bot"); konus(r); setDurum("Hazır"); state.energy = 0; return;
  }
  const yanit = await geminiSor(m);
  addMsg(yanit, "bot");
}

// ---------- Mic ----------
function dugmeMetni() {
  if (state.micAktif) {
    if (state.surekli) return "MİKROFON: AÇIK • SÜREKLİ";
    return "MİKROFON: AÇIK • DİNLİYOR";
  }
  return "MİKROFON: KAPALI";
}
function dugmeGuncelle() {
  const btn = $("btnMic");
  btn.textContent = dugmeMetni();
  btn.classList.toggle("active", state.micAktif);
  btn.classList.toggle("ghost", !state.micAktif);
}

function micDestekliMi() {
  return !!(window.SpeechRecognition || window.webkitSpeechRecognition);
}

function micBaslat() {
  if (!micDestekliMi()) {
    addMsg("Bu tarayıcı sesli komut desteklemiyor. Chrome kullanın.", "sys");
    return false;
  }
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const rec = new SR();
  rec.lang = "tr-TR";
  rec.continuous = false;
  rec.interimResults = true;
  rec.onstart = () => {
    state.listening = true;
    setDurum("Dinliyor");
    state.energy = 0.4;
  };
  rec.onresult = (e) => {
    let interim = "", final = "";
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const tr = e.results[i][0].transcript;
      if (e.results[i].isFinal) final += tr; else interim += tr;
    }
    if (interim) {
      $("giris").value = interim;
    }
    if (final) {
      $("giris").value = final;
      state.listening = false;
      rec.stop();
      komutIsle(final);
    }
  };
  rec.onerror = (e) => {
    state.listening = false;
    if (e.error === "not-allowed") addMsg("Mikrofon izni verilmedi.", "sys");
    else if (e.error !== "no-speech") addMsg("Ses hatası: " + e.error, "sys");
  };
  rec.onend = () => {
    state.listening = false;
    state.energy = 0;
    if (state.micAktif && state.surekli) {
      setTimeout(() => { if (state.micAktif) micBaslat(); }, 300);
    } else if (state.micAktif) {
      setDurum("Hazır");
    }
  };
  state.recognition = rec;
  try { rec.start(); return true; }
  catch (e) { addMsg("Mikrofon başlatılamadı: " + e.message, "sys"); return false; }
}

function micDurdur() {
  if (state.recognition) { try { state.recognition.stop(); } catch (e) {} state.recognition = null; }
  state.listening = false;
  setDurum("Hazır");
  state.energy = 0;
}

function micToggle() {
  state.micAktif = !state.micAktif;
  if (state.micAktif) {
    micBaslat();
  } else {
    micDurdur();
  }
  dugmeGuncelle();
}

// ---------- Events ----------
$("btnMic").addEventListener("click", micToggle);
$("btnGonder").addEventListener("click", () => {
  const v = $("giris").value;
  $("giris").value = "";
  komutIsle(v);
});
$("giris").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("btnGonder").click(); }
});
document.querySelectorAll(".quick button").forEach(b => {
  b.addEventListener("click", () => komutIsle(b.dataset.cmd));
});
$("btnAyarlar").addEventListener("click", () => $("ayarPanel").classList.remove("hidden"));
$("btnKapat").addEventListener("click", () => $("ayarPanel").classList.add("hidden"));
$("btnKaydet").addEventListener("click", () => {
  state.apiKey = $("apiKey").value.trim();
  state.model = $("model").value;
  state.sesliYanit = $("sesliYanit").checked;
  state.surekli = $("surekliDinleme").checked;
  localStorage.setItem("mami_api_key", state.apiKey);
  localStorage.setItem("mami_model", state.model);
  localStorage.setItem("mami_sesli", state.sesliYanit ? "1" : "0");
  localStorage.setItem("mami_surekli", state.surekli ? "1" : "0");
  dugmeGuncelle();
  $("ayarPanel").classList.add("hidden");
  addMsg("Ayarlar kaydedildi.", "sys");
});

// load settings
$("apiKey").value = state.apiKey;
$("model").value = state.model;
state.sesliYanit = localStorage.getItem("mami_sesli") !== "0";
state.surekli = localStorage.getItem("mami_surekli") === "1";
$("sesliYanit").checked = state.sesliYanit;
$("surekliDinleme").checked = state.surekli;
dugmeGuncelle();

// ---------- PWA ----------
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  });
}
