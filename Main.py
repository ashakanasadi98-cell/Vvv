import os, re, json, time, shutil, threading
import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.checkbox import CheckBox

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    def fa(t):
        return get_display(arabic_reshaper.reshape(str(t)))
except Exception:
    def fa(t):
        return str(t)

FONT_FILE = os.path.join(
    os.path.dirname(__file__),
    "NotoNaskhArabic-Regular.ttf"
)
if os.path.exists(FONT_FILE):
    LabelBase.register(name="Fa", fn_regular=FONT_FILE)
    FONT = "Fa"
else:
    FONT = "Roboto"

KEY_DEF = (
    "AQ.Ab8RN6Kp7n0oHBC9UgIAe_"
    "aZoKr1wlpENhAWc82h-lllsh2kbQ"
)
MODEL = "gemini-3.5-flash-lite"
BASE = "https://generativelanguage.googleapis.com"
STORE = "sheep_goat_store"
MAXB = 98 * 1024 * 1024
PARTB = 65 * 1024 * 1024
PUB_DIR = (
    "/storage/emulated/0/Download/"
    "sheep_goat_books"
)
TR = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩،٫",
    "01234567890123456789,."
)
S = requests.Session()

def en(s):
    return str(s).translate(TR)

def num(s):
    t = en(s).strip()
    if not t:
        return "N/A"
    for c in (t, t.replace(",", ".")):
        try:
            float(c)
            return c
        except ValueError:
            pass
    return "N/A"

SP = ["Sheep", "Goat", "Mixed"]
PUR = ["Meat", "Dairy", "Wool", "Breed", "Pet"]
SEX = [
    "Ram/Buck", "Wether", "Ewe/Doe",
    "Pregnant", "Lactating"
]
ONS = [
    "Peracute <24h", "Acute 1-3d",
    "Subacute 4-14d", "Chronic >2w",
    "Herd"
]
VAC = ["CDT Up", "Partial/None", "Unknown"]
MEN = [
    "BAR", "QAR", "Depressed",
    "Obtunded", "Recumbent/Coma"
]
MMS = [
    "Pink/Moist", "Pale/Anemic", "Icteric",
    "Cyanotic", "Toxic", "Petechiae"
]
DEH = [
    "<5% Normal", "5-6% Mild",
    "7-8% Mod", "10-12% Sev"
]

SECS = [
    ("1. Head/EENT", [
        "Head tilt/Nystagmus", "Blindness",
        "Corneal opacity", "Conjunctivitis",
        "Nasal d/c", "Oral ulcers",
        "Dental malocclusion",
        "Bottle jaw", "Ear mites",
        "Lymphadenopathy",
    ]),
    ("2. Thorax/Lungs", [
        "Cough", "Dyspnea", "Open-mouth",
        "Nasal flaring", "Crackles/Wheezes",
        "Murmur", "Jugular distension",
        "Muffled heart",
    ]),
    ("3. Abdomen/Rumen", [
        "Bloat/Ping", "Rumen stasis",
        "Abdominal pain", "Bruxism",
        "Diarrhea", "Melena",
        "Regurg/Choke", "Rectal prolapse",
        "Sour rumen odor",
    ]),
    ("4. Urogenital/Udder", [
        "Dysuria", "Hematuria",
        "Preputial swell", "Vaginal d/c",
        "Vaginal prolapse", "Mastitis",
        "Udder hot/pain", "Flystrike",
    ]),
    ("5. Musculoskeletal/Skin", [
        "Lameness", "Foot rot", "Joint swell",
        "Recumbency", "Tremors", "Ataxia",
        "Pruritus/Alopecia", "Wool loss",
        "Ticks/Keds/Lice", "Petechiae",
    ]),
    ("6. Neurologic", [
        "Isolation", "Anorexia",
        "Fever/Hypothermia", "Circling",
        "Seizures", "Stiff neck", "Paddling",
    ]),
    ("7. Labs/Tests", [
        "Anemia/FAMACHA4-5", "Leukocytosis",
        "Leukopenia", "Thrombocytopenia",
        "Azotemia", "High liver enzymes",
        "Hyperbilirubinemia", "Hypoglycemia",
        "Hypocalcemia/Mg", "Ketones+",
        "Acidosis/K+", "High FEC/Coccidia",
        "Blood parasite", "Urolith/Imaging",
    ]),
]

def req(m, url, **kw):
    for i in range(4):
        try:
            r = S.request(m, url, **kw)
        except requests.exceptions.RequestException:
            time.sleep(5)
            continue
        if r.status_code == 400:
            if "location" in r.text.lower():
                raise RuntimeError(
                    "VPN America/Europe required"
                )
        if r.status_code in (429, 503):
            time.sleep(8)
            continue
        return r
    raise RuntimeError("Connection failed")

def load_j(p, dft):
    try:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return dft

def save_j(p, obj):
    try:
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)
        os.replace(tmp, p)
    except OSError:
        pass

def get_store(key, info):
    if info.get("store_name"):
        return info["store_name"]
    h = {
        "Content-Type": "application/json",
        "x-goog-api-key": key,
    }
    u = f"{BASE}/v1beta/fileSearchStores"
    r = req("GET", u, headers=h, timeout=30)
    if r.status_code == 200:
        for st in r.json().get(
            "fileSearchStores", []
        ):
            if st.get("displayName") == STORE:
                return st["name"]
    r = req(
        "POST", u, headers=h,
        json={"displayName": STORE},
        timeout=30
    )
    if r.status_code != 200:
        raise RuntimeError(
            f"Store {r.status_code}: {r.text}"
        )
    return r.json()["name"]

def upload_pdf(key, store, path, name):
    sz = os.path.getsize(path)
    if sz > MAXB:
        raise RuntimeError("Over 98MB")
    HL = "X-Goog-Upload-Header-Content"
    r2 = None
    for i in range(3):
        h1 = {
            "x-goog-api-key": key,
            "X-Goog-Upload-Protocol": "resumable",
            "X-Goog-Upload-Command": "start",
            f"{HL}-Length": str(sz),
            f"{HL}-Type": "application/pdf",
            "Content-Type": "application/json",
        }
        u = f"{BASE}/upload/v1beta/{store}"
        u += ":uploadToFileSearchStore"
        r1 = req(
            "POST", u, headers=h1,
            json={"displayName": name},
            timeout=30
        )
        if r1.status_code != 200:
            raise RuntimeError(
                f"Start {r1.status_code}"
            )
        up = r1.headers.get(
            "X-Goog-Upload-URL"
        )
        if not up:
            raise RuntimeError("No upload URL")
        h2 = {
            "x-goog-api-key": key,
            "Content-Length": str(sz),
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": (
                "upload, finalize"
            ),
        }
        try:
            with open(path, "rb") as f:
                r2 = S.post(
                    up, headers=h2,
                    data=f, timeout=300
                )
        except (
            requests.exceptions.RequestException
        ):
            time.sleep(5)
            continue
        if r2.status_code == 200:
            break
        if r2.status_code in (429, 503):
            time.sleep(8)
            continue
        raise RuntimeError(
            f"Upload {r2.status_code}"
        )
    if r2 is None or r2.status_code != 200:
        raise RuntimeError("Upload failed")
    op = r2.json()["name"]
    ph = {"x-goog-api-key": key}
    while True:
        o = req(
            "GET", f"{BASE}/v1beta/{op}",
            headers=ph, timeout=30
        ).json()
        if o.get("done"):
            if "error" in o:
                raise RuntimeError(str(o["error"]))
            break
        time.sleep(3)

def sync_books(key, folder, info_file, log):
    try:
        os.makedirs(folder, exist_ok=True)
        entries = []
        with os.scandir(folder) as it:
            for e in it:
                n = e.name.lower()
                if (
                    e.is_file()
                    and n.endswith(".pdf")
                    and not n.startswith(".t_")
                ):
                    entries.append(
                        (e.name, e.stat().st_size)
                    )
    except OSError as ex:
        log(f"Folder error: {ex}")
        return ""
    if not entries:
        log(fa("هیچ PDF یافت نشد"))
        return ""
    info = load_j(
        info_file,
        {"store_name": "", "uploaded": {}}
    )
    names = {n for n, _ in entries}
    uf = info.get("uploaded") or {}
    up = []
    for n, s in entries:
        if (
            uf.get(n) is None
            or uf[n].get("size") != s
        ):
            up.append((n, s))
    info["uploaded"] = {
        k: v for k, v in uf.items()
        if k in names
    }
    if not up and info.get("store_name"):
        log(fa("کتاب‌ها آماده هستند"))
        return info["store_name"]
    store = get_store(key, info)
    info["store_name"] = store
    save_j(info_file, info)
    if not up:
        return store
    log(fa("ارسال کتاب‌های جدید..."))
    for n, _ in up:
        p = os.path.join(folder, n)
        sz = os.path.getsize(p)
        try:
            if sz <= MAXB:
                upload_pdf(key, store, p, n)
            else:
                from pypdf import (
                    PdfReader, PdfWriter
                )
                rd = PdfReader(p)
                tp = len(rd.pages)
                per = max(1, int(PARTB / (sz / tp)))
                tot = (tp + per - 1) // per
                for i in range(tot):
                    s = i * per
                    e = min(tp, s + per)
                    if s >= tp:
                        break
                    tmp = os.path.join(
                        folder, f".t_{i+1}.pdf"
                    )
                    w = PdfWriter()
                    for x in range(s, e):
                        w.add_page(rd.pages[x])
                    with open(tmp, "wb") as f:
                        w.write(f)
                    upload_pdf(
                        key, store, tmp,
                        f"{n} [{i+1}/{tot}]"
                    )
                    os.remove(tmp)
            info["uploaded"][n] = {"size": sz}
            save_j(info_file, info)
            log(f"{n} OK")
        except Exception as ex:
            log(f"{n}: {ex}")
    return store

def call_ai(key, sys_p, user_p, store=None):
    h = {
        "Content-Type": "application/json",
        "x-goog-api-key": key,
    }
    pl = {
        "systemInstruction": {
            "parts": [{"text": sys_p}]
        },
        "contents": [
            {"parts": [{"text": user_p}]}
        ],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 1200,
        },
    }
    if store:
        pl["tools"] = [{
            "fileSearch": {
                "fileSearchStoreNames": [store]
            }
        }]
    u = f"{BASE}/v1beta/models/{MODEL}"
    u += ":generateContent"
    r = req(
        "POST", u, headers=h,
        json=pl, timeout=120
    )
    if r.status_code != 200:
        raise RuntimeError(
            f"API {r.status_code}: {r.text[:200]}"
        )
    c = r.json()["candidates"][0]
    parts = c["content"].get("parts", [])
    txt = "\n".join(
        p.get("text", "") for p in parts
    )
    srcs = []
    gm = c.get("groundingMetadata", {})
    for ch in gm.get("groundingChunks", []):
        rc = ch.get("retrievedContext", {})
        t = rc.get("title") or rc.get("uri")
        if t and t not in srcs:
            srcs.append(t)
    return txt, srcs

class VetApp(App):
    def build(self):
        Window.clearcolor = (0.96, 0.97, 0.99, 1)
        self.title = fa("دستیار گوسفند و بز")
        self.checks = {}
        self.inputs = {}
        self.store = ""
        root = BoxLayout(
            orientation="vertical",
            padding=dp(6), spacing=dp(4)
        )
        self.status = Label(
            text=fa("در حال آماده‌سازی..."),
            font_name=FONT, size_hint_y=None,
            height=dp(30), color=(0.05, 0.4, 0.1, 1)
        )
        root.add_widget(self.status)

        row_k = BoxLayout(
            size_hint_y=None, height=dp(38),
            spacing=dp(4)
        )
        self.key_in = TextInput(
            text=KEY_DEF, multiline=False,
            size_hint_x=0.72, font_size=dp(11)
        )
        btn_imp = Button(
            text=fa("افزودن PDF"),
            size_hint_x=0.28
        )
        btn_imp.bind(
            on_release=lambda *a: self.pick_pdf()
        )
        row_k.add_widget(self.key_in)
        row_k.add_widget(btn_imp)
        root.add_widget(row_k)

        bar = BoxLayout(
            size_hint_y=None, height=dp(40),
            spacing=dp(4)
        )
        b1 = Button(
            text=fa("⚡ سریع"),
            background_color=(0.12, 0.53, 0.9, 1)
        )
        b1.bind(
            on_release=lambda *a: self.run_ai("t")
        )
        b2 = Button(
            text=fa("📚 با کتاب"),
            background_color=(0.1, 0.6, 0.3, 1)
        )
        b2.bind(
            on_release=lambda *a: self.run_ai("v")
        )
        bar.add_widget(b1)
        bar.add_widget(b2)
        root.add_widget(bar)

        sc = ScrollView()
        fm = BoxLayout(
            orientation="vertical",
            size_hint_y=None, spacing=dp(4),
            padding=dp(4)
        )
        fm.bind(
            minimum_height=fm.setter("height")
        )

        def add_sp(lbl, opts, k):
            r = BoxLayout(
                size_hint_y=None, height=dp(36),
                spacing=dp(4)
            )
            l = Label(
                text=fa(lbl), font_name=FONT,
                size_hint_x=0.4
            )
            sp = Spinner(
                text=opts[0], values=opts,
                size_hint_x=0.6, font_size=dp(12)
            )
            r.add_widget(l)
            r.add_widget(sp)
            self.inputs[k] = sp
            fm.add_widget(r)

        def add_en(lbl, k, hint=""):
            r = BoxLayout(
                size_hint_y=None, height=dp(36),
                spacing=dp(4)
            )
            l = Label(
                text=fa(lbl), font_name=FONT,
                size_hint_x=0.4
            )
            ti = TextInput(
                hint_text=hint, multiline=False,
                size_hint_x=0.6, font_size=dp(12)
            )
            r.add_widget(l)
            r.add_widget(ti)
            self.inputs[k] = ti
            fm.add_widget(r)

        add_sp("گونه:", SP, "sp")
        add_sp("کاربری:", PUR, "pu")
        add_sp("جنس:", SEX, "sx")
        add_en("سن:", "ag", "3y")
        add_en("وزن kg:", "wt", "55")
        add_sp("شروع:", ONS, "on")
        add_sp("واکسن:", VAC, "vc")
        add_sp("هوشیاری:", MEN, "mn")
        fm.add_widget(Label(
            text=fa("— علائم حیاتی —"),
            font_name=FONT, size_hint_y=None,
            height=dp(28), bold=True
        ))
        add_en("دمای C:", "tp", "38.5")
        add_en("ضربان HR:", "hr", "80")
        add_en("تنفس RR:", "rr", "20")
        add_en("BCS 1-5:", "bc", "3")
        add_en("CRT s:", "cr", "2")
        add_en("FAMACHA:", "fm", "2")
        add_en("شکمبه /min:", "rm", "2")
        add_sp("مخاط:", MMS, "mm")
        add_sp("کم‌آبی:", DEH, "dh")

        for idx, (title, items) in enumerate(
            SECS, 1
        ):
            fm.add_widget(Label(
                text=title, font_name=FONT,
                size_hint_y=None, height=dp(26),
                color=(0.1, 0.2, 0.5, 1),
                bold=True
            ))
            lst = []
            for it in items:
                r = BoxLayout(
                    size_hint_y=None,
                    height=dp(32), spacing=dp(4)
                )
                cb = CheckBox(
                    size_hint_x=None, width=dp(34)
                )
                lb = Label(
                    text=it, font_name=FONT,
                    halign="left", valign="middle",
                    size_hint_x=1, font_size=dp(12)
                )
                lb.bind(
                    size=lambda ins, val:
                    setattr(ins, "text_size", val)
                )
                r.add_widget(cb)
                r.add_widget(lb)
                fm.add_widget(r)
                lst.append((it, cb))
            self.checks[idx] = lst

        fm.add_widget(Label(
            text=fa("توضیحات/گله:"),
            font_name=FONT, size_hint_y=None,
            height=dp(26), bold=True
        ))
        self.notes = TextInput(
            multiline=True, size_hint_y=None,
            height=dp(70), font_size=dp(12)
        )
        fm.add_widget(self.notes)
        sc.add_widget(fm)
        root.add_widget(sc)

        self.out = TextInput(
            readonly=True, multiline=True,
            size_hint_y=None, height=dp(150),
            font_name=FONT, font_size=dp(12),
            background_color=(0.99, 0.99, 0.99, 1)
        )
        root.add_widget(self.out)

        Clock.schedule_once(
            lambda dt: self.init_books(), 0.4
        )
        return root

    def books_dir(self):
        try:
            os.makedirs(PUB_DIR, exist_ok=True)
            if os.access(PUB_DIR, os.W_OK):
                return PUB_DIR
        except Exception:
            pass
        p = os.path.join(
            self.user_data_dir, "books"
        )
        os.makedirs(p, exist_ok=True)
        return p

    def init_books(self):
        def work():
            try:
                d = self.books_dir()
                inf = os.path.join(d, "store.json")
                self.store = sync_books(
                    self.key_in.text.strip(),
                    d, inf,
                    lambda m: Clock.schedule_once(
                        lambda dt: setattr(
                            self.status,
                            "text", fa(m)
                        ), 0
                    )
                )
                Clock.schedule_once(
                    lambda dt: setattr(
                        self.status, "text",
                        fa("آماده ✓")
                        if self.store
                        else fa("کتاب اضافه کنید")
                    ), 0
                )
            except Exception as ex:
                Clock.schedule_once(
                    lambda dt: setattr(
                        self.status, "text",
                        f"{fa('خطا:')} {ex}"
                    ), 0
                )
        threading.Thread(
            target=work, daemon=True
        ).start()

    def pick_pdf(self):
        try:
            from plyer import filechooser
            filechooser.open_file(
                multiple=True,
                on_selection=self.after_pick
            )
        except Exception as ex:
            self.status.text = (
                f"{fa('انتخاب فایل ممکن نشد:')} {ex}"
            )

    def after_pick(self, sel):
        if not sel:
            return
        d = self.books_dir()
        for p in sel:
            try:
                shutil.copy2(
                    p, os.path.join(
                        d, os.path.basename(p)
                    )
                )
            except Exception as ex:
                self.status.text = str(ex)
        self.init_books()

    def build_case(self):
        v = self.inputs
        def sel(k):
            return v[k].text
        case = (
            f"Species={sel('sp')}, "
            f"Purpose={sel('pu')}, "
            f"Sex={sel('sx')}, "
            f"Age={en(v['ag'].text) or 'N/A'}, "
            f"Wt={num(v['wt'].text)}kg\n"
            f"Onset={sel('on')}, "
            f"Vacc={sel('vc')}, "
            f"Ment={sel('mn')}\n"
            f"T={num(v['tp'].text)}C, "
            f"HR={num(v['hr'].text)}, "
            f"RR={num(v['rr'].text)}, "
            f"BCS={num(v['bc'].text)}/5, "
            f"CRT={num(v['cr'].text)}s, "
            f"FAMACHA={num(v['fm'].text)}, "
            f"Rumen={num(v['rm'].text)}/min\n"
            f"MM={sel('mm')}, "
            f"Dehyd={sel('dh')}\n"
            f"Notes={self.notes.text.strip()}\n"
        )
        for idx, (title, _) in enumerate(
            SECS, 1
  
