import os, json, time, threading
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
        try:
            return get_display(
                arabic_reshaper.reshape(str(t))
            )
        except Exception:
            return str(t)
except Exception:
    def fa(t):
        return str(t)

def fa_block(txt):
    lines = str(txt).splitlines()
    return "\n".join(fa(x) for x in lines)

def get_font():
    ps = [
        "/system/fonts/NotoNaskhArabic-Regular.ttf",
        "/system/fonts/DroidSansArabic.ttf",
        "/system/fonts/DroidSansFallback.ttf",
        os.path.join(
            os.path.dirname(__file__),
            "NotoNaskhArabic-Regular.ttf"
        ),
    ]
    for p in ps:
        if os.path.exists(p):
            try:
                LabelBase.register(
                    name="Fa", fn_regular=p
                )
                return "Fa"
            except Exception:
                pass
    return "Roboto"

FONT = get_font()
MODEL = "gemini-3.5-flash-lite"
BASE = (
    "https://generativelanguage"
    ".googleapis.com"
)
STORE_NAME = "sheep_goat_store"
CFG_STORE_PATHS = [
    "/storage/emulated/0/Download/"
    "sheep_goat_books/store.json",
]
TR = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩،٫",
    "01234567890123456789,."
)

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
    "Obtunded", "Coma/Recumb"
]
MMS = [
    "Pink/Moist", "Pale/Anemic",
    "Icteric", "Cyanotic",
    "Toxic", "Petechiae"
]
DEH = [
    "<5% Normal", "5-6% Mild",
    "7-8% Mod", "10-12% Sev"
]

SECS = [
    ("1. Head/EENT", [
        "Head tilt", "Blindness",
        "Corneal ulcer", "Conjunctivitis",
        "Nasal discharge", "Oral ulcers",
        "Malocclusion", "Bottle jaw",
        "Ear mites", "Lymphadenopathy",
    ]),
    ("2. Thorax/Lungs", [
        "Cough", "Dyspnea",
        "Open-mouth", "Nasal flaring",
        "Crackles/Wheezes", "Murmur",
        "Jugular distension",
        "Muffled heart",
    ]),
    ("3. Abdomen/Rumen", [
        "Bloat/Ping", "Rumen stasis",
        "Abdominal pain", "Bruxism",
        "Diarrhea", "Melena",
        "Regurg/Choke", "Rectal prolapse",
        "Sour rumen",
    ]),
    ("4. Urogenital/Udder", [
        "Dysuria", "Hematuria",
        "Preputial swell", "Vaginal d/c",
        "Vaginal prolapse", "Mastitis",
        "Udder hot/pain", "Flystrike",
    ]),
    ("5. Musculoskeletal/Skin", [
        "Lameness", "Foot rot",
        "Joint swell", "Recumbency",
        "Tremors", "Ataxia",
        "Pruritus/Alopecia", "Wool loss",
        "Ticks/Keds", "Petechiae",
    ]),
    ("6. Neurologic", [
        "Isolation", "Anorexia",
        "Fever/Hypothermia", "Circling",
        "Seizures", "Stiff neck",
        "Paddling",
    ]),
    ("7. Labs/Tests", [
        "Anemia/FAMACHA", "Leukocytosis",
        "Leukopenia", "Thrombocytopenia",
        "Azotemia", "Liver enzymes",
        "Hyperbilirubin", "Hypoglycemia",
        "Hypocalcemia/Mg", "Ketones+",
        "Acidosis/K+", "FEC/Coccidia",
        "Blood parasite", "Urolith/Imaging",
    ]),
]

def req(m, url, **kw):
    for i in range(4):
        try:
            r = requests.request(m, url, **kw)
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

def api_call(key, sys_p, user_p, store=None):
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
    u = (
        f"{BASE}/v1beta/models/"
        f"{MODEL}:generateContent"
    )
    r = req("POST", u, headers=h, json=pl, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(
            f"API {r.status_code}: {r.text[:180]}"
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
        self.cfg_path = os.path.join(
            self.user_data_dir, "cfg.json"
        )
        cfg = self.load_cfg()

        root = BoxLayout(
            orientation="vertical",
            padding=dp(6), spacing=dp(4)
        )
        self.status = Label(
            text=fa("آماده"),
            font_name=FONT,
            size_hint_y=None, height=dp(28),
            color=(0.05, 0.4, 0.1, 1)
        )
        root.add_widget(self.status)

        row_k = BoxLayout(
            size_hint_y=None, height=dp(38),
            spacing=dp(4)
        )
        lk = Label(
            text="API:", font_name=FONT,
            size_hint_x=0.18
        )
        self.key_in = TextInput(
            text=cfg.get("key", ""),
            multiline=False,
            size_hint_x=0.82,
            font_size=dp(11)
        )
        row_k.add_widget(lk)
        row_k.add_widget(self.key_in)
        root.add_widget(row_k)

        bar = BoxLayout(
            size_hint_y=None, height=dp(42),
            spacing=dp(6)
        )
        b1 = Button(
            text=fa("⚡ سریع"),
            font_name=FONT,
            background_color=(0.12, 0.53, 0.9, 1)
        )
        b1.bind(
            on_release=lambda *a: self.run_ai("t")
        )
        b2 = Button(
            text=fa("📚 با کتاب"),
            font_name=FONT,
            background_color=(0.1, 0.6, 0.3, 1)
        )
        b2.bind(
            on_release=lambda *a: self.run_ai("b")
        )
        bar.add_widget(b1)
        bar.add_widget(b2)
        root.add_widget(bar)

        sc = ScrollView()
        fm = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(4), padding=dp(4)
        )
        fm.bind(
            minimum_height=fm.setter("height")
        )

        def add_sp(lbl, opts, k):
            r = BoxLayout(
                size_hint_y=None,
                height=dp(36), spacing=dp(4)
            )
            l = Label(
                text=fa(lbl), font_name=FONT,
                size_hint_x=0.42
            )
            sp = Spinner(
                text=opts[0], values=opts,
                size_hint_x=0.58,
                font_size=dp(12)
            )
            r.add_widget(l)
            r.add_widget(sp)
            self.inputs[k] = sp
            fm.add_widget(r)

        def add_en(lbl, k, hint=""):
            r = BoxLayout(
                size_hint_y=None,
                height=dp(36), spacing=dp(4)
            )
            l = Label(
                text=fa(lbl), font_name=FONT,
                size_hint_x=0.42
            )
            ti = TextInput(
                hint_text=hint,
                multiline=False,
                size_hint_x=0.58,
                font_size=dp(12)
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
            font_name=FONT,
            size_hint_y=None, height=dp(26),
            bold=True
        ))
        add_en("دمای C:", "tp", "38.5")
        add_en("ضربان:", "hr", "80")
        add_en("تنفس:", "rr", "20")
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
                size_hint_y=None, height=dp(24),
                color=(0.1, 0.2, 0.5, 1),
                bold=True
            ))
            lst = []
            for it in items:
                r = BoxLayout(
                    size_hint_y=None,
                    height=dp(30), spacing=dp(4)
                )
                cb = CheckBox(
                    size_hint_x=None, width=dp(32)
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
            font_name=FONT,
            size_hint_y=None, height=dp(24),
            bold=True
        ))
        self.notes = TextInput(
            multiline=True,
            size_hint_y=None,
            height=dp(64), font_size=dp(12)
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

        if cfg.get("store"):
            self.store = cfg["store"]
        Clock.schedule_once(
            lambda dt: self.init_store(), 0.3
        )
        return root

    def load_cfg(self):
        try:
            if os.path.exists(self.cfg_path):
                with open(
                    self.cfg_path,
                    "r", encoding="utf-8"
                ) as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def save_cfg(self):
        try:
            d = {
                "key": self.key_in.text.strip(),
                "store": self.store,
            }
            with open(
                self.cfg_path,
                "w", encoding="utf-8"
            ) as f:
                json.dump(d, f)
        except Exception:
            pass

    def init_store(self):
        def work():
            try:
                for p in CFG_STORE_PATHS:
                    if os.path.exists(p):
                        with open(
                            p, "r", encoding="utf-8"
                        ) as f:
                            d = json.load(f)
                        s = d.get("store_name", "")
                        if s:
                            self.store = s
                            self.save_cfg()
                            Clock.schedule_once(
                                lambda dt:
                                setattr(
                                    self.status,
                                    "text",
                                    fa("استور آماده ✓")
                                ), 0
                            )
                            return
                key = self.key_in.text.strip()
                if not key:
                    return
                h = {
                    "Content-Type":
                    "application/json",
                    "x-goog-api-key": key,
                }
                u = f"{BASE}/v1beta/fileSearchStores"
                r = req(
                    "GET", u, headers=h, timeout=30
                )
                if r.status_code == 200:
                    for st in r.json().get(
                        "fileSearchStores", []
                    ):
                        if st.get("displayName") == (
                            STORE_NAME
                        ):
                            self.store = st["name"]
                            self.save_cfg()
                            Clock.schedule_once(
                                lambda dt:
                                setattr(
                                    self.status,
                                    "text",
                                    fa("استور آماده ✓")
                                ), 0
                            )
                            return
            except Exception as ex:
                Clock.schedule_once(
                    lambda dt: setattr(
                        self.status, "text",
                        fa("استور پیدا نشد: ") + str(ex)
                    ), 0
                )
        threading.Thread(
            target=work, daemon=True
        ).start()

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
        ):
            ch = [
                it for it, cb
                in self.checks[idx]
                if cb.active
            ]
            r = ", ".join(ch) if ch else "None"
            case += f"{title}: {r}\n"
        return case

    def run_ai(self, mode):
        key = self.key_in.text.strip()
        if not key:
            self.out.text = fa("کلید API را وارد کنید")
            return
        self.save_cfg()
        if mode == "b" and not self.store:
            self.out.text = fa("استور کتاب پیدا نشد")
            return
        case = self.build_case()
        self.out.text = fa("در حال تحلیل...")
        self.status.text = fa("در حال پردازش...")

        def work():
            try:
                sys_p = (
                    "Vet small ruminant assistant. "
                    "Use file_search on sheep/goat "
                    "books. Cite book/page. "
                    "Never invent. Reply Persian."
                )
                if mode == "t":
                    pr = (
                        f"CASE:\n{case}\n\n"
                        "کوتاه: ۴ تشخیص افتراقی، "
                        "سندرم، ۶ کلیدواژه انگلیسی."
                    )
                    res, _ = api_call(
                        key, sys_p, pr
                    )
                    msg = (
                        "⚡ Triage:\n\n" + res
                    )
                else:
                    pr = (
                        f"CASE:\n{case}\n\n"
                        "با کتاب‌ها: ۱) تشخیص‌ها + منبع "
                        "۲) آزمایش ۳) درمان و هشدار."
                    )
                    ans, src = api_call(
                        key, sys_p, pr,
                        store=self.store
                    )
                    msg = "📋 Result:\n\n" + ans
                    if src:
                        msg += (
                            "\n\n📚: "
                            + ", ".join(src)
                        )
                Clock.schedule_once(
                    lambda dt: self.set_out(msg), 0
                )
            except Exception as ex:
                Clock.schedule_once(
                    lambda dt: self.set_out(
                        f"Error: {ex}"
                    ), 0
                )
        threading.Thread(
            target=work, daemon=True
        ).start()

    def set_out(self, txt):
        self.out.text = fa_block(txt)
        self.status.text = fa("آماده ✓")

if __name__ == "__main__":
    VetApp().run()
