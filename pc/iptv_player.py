"""KuzansIPTV für Windows: Xtream-Codes-Player, Live-TV deutsch, Filme und Serien deutsch und englisch, mit eingebautem VLC."""
import base64, hashlib, io, json, math, os, re, subprocess, sys, textwrap, threading, time, webbrowser
import queue
import tkinter as tk
from tkinter import ttk, messagebox
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from types import SimpleNamespace

VERSION = 9
UPDATE = "https://raw.githubusercontent.com/iMKuzan/Kuzan/HEAD/"

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
if getattr(sys, "frozen", False) and (BASE / "libvlc.dll").exists():
    os.environ["PYTHON_VLC_LIB_PATH"] = str(BASE / "libvlc.dll")
    os.environ["PYTHON_VLC_MODULE_PATH"] = str(BASE)
    os.environ["VLC_PLUGIN_PATH"] = str(BASE / "plugins")
    os.add_dll_directory(str(BASE))
try:
    import vlc
except (ImportError, OSError):
    vlc = None
from PIL import Image, ImageDraw, ImageTk

CONFIG = Path.home() / ".iptv_player.json"
CACHE = Path.home() / ".iptv_player_cache"
UPDATE_FILE = Path.home() / ".kuzan_update" / "iptv_player.py"
AGENT = "IPTVSmartersPro"

# Der Kategoriename muss so beginnen (wie in der Fire-TV-App). Englisch gilt nur für Filme und Serien.
GERMAN = re.compile(r"^(?!.*\(TR\))\W*(?:GERMANY|GERMAN|DEUTSCHLAND|DEUTSCH|DE)(?![A-Za-z])", re.I)
ENGLISH = re.compile(r"^(?!.*\(TR\))\W*(?:ENGLISH|ENGLISCH|ENGLAND|ENG|EN|USA|US|UK)(?![A-Za-z])", re.I)
PREFIX = re.compile(r"^\W*(?:DE|NL|ENG|EN|USA|US|UK)(?![A-Za-z])\s*[^\w\s]+\s*|\s*[\[(|](?:DE|NL|EN)[\])|]\s*$")
EN_TAG = "  ·  EN"  # steht hinter jedem englischen Titel
LANGUAGES = {"german": "Deutsch", "english": "Englisch", "french": "Französisch", "spanish": "Spanisch",
             "italian": "Italienisch", "turkish": "Türkisch", "dutch": "Niederländisch", "polish": "Polnisch",
             "russian": "Russisch", "arabic": "Arabisch", "portuguese": "Portugiesisch"}

BG, PANEL, ICE, ACCENT, FOCUS = "#0a1422", "#101f33", "#9fe3ff", "#2d6f9e", "#1ea4e4"
TEXT, MUTED, HEART, GREEN = "#e6f4ff", "#7f93ab", "#ff3355", "#5dff9a"
KEY = "#ff00fe"  # diese Farbe wird im Overlay durchsichtig
CLEAR = "#010203"  # ebenso in der Vollbild-Leiste (fast schwarz, damit keine bunten Ränder bleiben)
FONT = ("Segoe UI", 10)
LIMIT = 3000
DAYS = "Montag Dienstag Mittwoch Donnerstag Freitag Samstag Sonntag".split()
MONTHS = "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split()
KINDS = {"Live-TV": "live", "Filme": "vod", "Serien": "series"}

ICON = (
    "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"
    "vGP5/P8Fdn8Y8JL4w3EAAAAASUVORK5CYII="
)


def clean(name):
    return PREFIX.sub("", str(name)).strip() or str(name)


def is_english(e):
    return any(str(e.get(k) or "").endswith(EN_TAG) for k in ("raw", "name", "show_name"))


def subtitle_names(tracks):
    """Aus „Track 1 - [German]“ wird „Deutsch“; doppelte Namen bekommen eine Nummer."""
    out, used = [], {}
    for id, name in tracks:
        name = name.decode("utf-8", "replace") if isinstance(name, bytes) else str(name)
        if id < 0:
            continue
        found = re.match(r"(.*?)\s*-?\s*\[(.+)\]\s*$", name)
        extra, label = (found[1], found[2]) if found else ("", name)
        label = LANGUAGES.get(label.lower(), label)
        if extra and not re.match(r"(?:Track|Spur|Untertitel|Subtitle)\s*\d*$", extra, re.I):
            label += f" ({extra})"
        used[label] = used.get(label, 0) + 1
        out.append((id, label if used[label] == 1 else f"{label} {used[label]}"))
    return out


def item(kind, id, name, ext="mp4", img="", plot="", **more):
    return dict(kind=kind, id=str(id), name=clean(name), ext=ext or "mp4",
                img=img or "", plot=plot or "", **more)


def clock(ms):
    h, rest = divmod(int(max(0, ms)) // 1000, 3600)
    return f"{h}:{rest // 60:02}:{rest % 60:02}"


def finished(pos, dur):
    return dur > 0 and pos > dur * 0.92


def online():
    if os.name != "nt":
        return True
    import ctypes
    return bool(ctypes.windll.wininet.InternetGetConnectedState(ctypes.byref(ctypes.c_ulong()), 0))


def button(master, text, command, accent=False, **kw):
    b = tk.Button(master, text=text, command=command, font=FONT, fg="white",
                  bg=ACCENT if accent else PANEL, activebackground=FOCUS, activeforeground="white",
                  relief="flat", bd=0, padx=14, pady=6, cursor="hand2", takefocus=1,
                  highlightthickness=2, highlightbackground=BG, highlightcolor="white", **kw)
    b.bind("<Enter>", lambda e: b.config(bg=FOCUS))
    b.bind("<Leave>", lambda e: b.config(bg=ACCENT if getattr(b, "accent", accent) else PANEL))
    b.bind("<Return>", lambda e: b.invoke())
    return b


def bare_button(master, text, command):
    """Nur das Zeichen, ohne Feld dahinter (für die Leiste im Vollbild)."""
    b = tk.Button(master, text=text, command=command, font=("Segoe UI Semibold", 13), fg="white", bg=CLEAR,
                  activebackground=CLEAR, activeforeground=ICE, relief="flat", overrelief="flat", bd=0,
                  highlightthickness=0, padx=14, pady=6, cursor="hand2", takefocus=0)
    b.bind("<Enter>", lambda e: b.config(fg=ICE))
    b.bind("<Leave>", lambda e: b.config(fg="white"))
    return b


class Slider(tk.Canvas):
    """Schlanker Regler mit rundem Knopf, Werte von 0 bis 1."""
    def __init__(self, master, command, value=0.0, width=160, live=False, bg=BG):
        super().__init__(master, width=width, height=24, bg=bg, highlightthickness=0, cursor="hand2")
        self.command, self.value, self.dragging, self.live = command, value, False, live
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", self.drag)
        self.bind("<B1-Motion>", self.drag)
        self.bind("<ButtonRelease-1>", self.release)

    def drag(self, event):
        self.dragging = True
        self.value = min(1, max(0, (event.x - 10) / max(1, self.winfo_width() - 20)))
        self.draw()
        if self.live:
            self.command(self.value)

    def release(self, event):
        self.dragging = False
        self.command(self.value)

    def set(self, value):
        if not self.dragging:
            self.value = min(1, max(0, value))
            self.draw()

    def draw(self):
        self.delete("all")
        end = max(20, self.winfo_width() - 10)
        x = 10 + (end - 10) * self.value
        self.create_line(10, 12, end, 12, width=8, fill="#8c8c8c" if self["bg"] == CLEAR else "#24384f", capstyle="round")
        if self.value > 0:
            self.create_line(10, 12, x, 12, width=8, fill=FOCUS, capstyle="round")
        self.create_oval(x - 8, 4, x + 8, 20, fill="white", outline="")


class Overlay:
    """Durchsichtiges Fensterchen über dem Video (Pause, Ladekreis, Meldung)."""
    def __init__(self, app, width, height, alpha):
        self.win = tk.Toplevel(app)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.transient(app)
        self.canvas = tk.Canvas(self.win, width=width, height=height, bg=KEY, highlightthickness=0)
        self.canvas.pack()
        for option, value in (("-transparentcolor", KEY), ("-alpha", alpha)):
            try:
                self.win.attributes(option, value)
            except tk.TclError:
                pass
        self.width, self.height, self.shown = width, height, False

    def show(self, x, y):
        self.win.geometry(f"{self.width}x{self.height}+{x}+{y}")
        if not self.shown:
            self.win.deiconify()
            self.shown = True
        self.win.lift()

    def hide(self):
        if self.shown:
            self.win.withdraw()
            self.shown = False


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("KuzansIPTV")
        self.geometry("1350x780")
        self.minsize(1100, 650)
        self.configure(bg=BG)
        if os.name == "nt":
            self.set_icon()
        try:
            self.cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.cfg = {}
        for key, empty in (("favs", []), ("recent", []), ("seen", [])):
            self.cfg.setdefault(key, empty)
        CACHE.mkdir(exist_ok=True)
        self.jobs, self.pool = queue.Queue(), ThreadPoolExecutor(8)
        self.covers, self.wanted, self.account = {}, set(), {}
        self.data, self.source, self.shown, self.names = {}, [], [], []
        self.kind, self.screen, self.page, self.series_back = "Filme", "home", None, None
        self.playing = None
        self.full, self.paused, self.mouse, self.moved_at = False, False, None, 0
        self.volume, self.angle, self.ticks = 0.8, 0, 0
        self.player, self.vlc = None, None
        try:
            self.vlc = vlc and vlc.Instance(["--http-reconnect", "--quiet", "--no-video-title-show"])
        except Exception:
            self.vlc = None
        try:
            self.background_image = Image.open(BASE / "hintergrund.jpg").convert("RGB")
        except OSError:
            self.background_image = Image.new("RGB", (1280, 720), BG)
        self.style()
        self.subtitles, self.subtitle, self.subtitle_set, self.subtitle_wish = [], None, False, {}
        self.cc_icons = [ImageTk.PhotoImage(self.draw_cc_icon(color)) for color in ("#7a7a7a", "white", FOCUS)]
        self.build_home()
        self.build_browse()
        self.center = Overlay(self, 130, 130, 0.7)
        self.center.canvas.bind("<Button-1>", lambda e: self.toggle_pause())
        self.banner = Overlay(self, 380, 46, 0.9)
        self.bind("<Escape>", lambda e: self.back())
        self.bind("<F11>", lambda e: self.fullscreen())
        self.bind("<space>", self.space)
        self.bind("<Left>", lambda e: self.jump(-10) if self.full else None)
        self.bind("<Right>", lambda e: self.jump(30) if self.full else None)
        for window in (self.osd, self.catcher, self.center.win):
            window.bind("<Escape>", lambda e: self.back())
            window.bind("<F11>", lambda e: self.fullscreen())
            window.bind("<space>", self.space)
            window.bind("<Left>", lambda e: self.jump(-10))
            window.bind("<Right>", lambda e: self.jump(30))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.show_home()
        self.after(50, self.poll)
        self.after(250, self.tick)
        self.after(300, self.load_covers)
        if self.cfg.get("server"):
            self.refresh_account()
        else:
            self.after(400, self.login)
        self.after(1500, self.check_update)

    # ------------------------------------------------------------ Grundgerüst
    def set_icon(self):
        """Symbol liegt im Programmcode, damit auch ein Update es ändern kann."""
        file = UPDATE_FILE.parent / "icon.ico"
        try:
            file.parent.mkdir(exist_ok=True)
            file.write_bytes(base64.b64decode(ICON))
            self.iconbitmap(default=str(file))
        except (OSError, tk.TclError):
            pass

    def style(self):
        st = ttk.Style()
        st.theme_use("clam")
        st.configure(".", background=BG, foreground=TEXT, font=FONT, borderwidth=0, bordercolor=BG,
                     lightcolor=BG, darkcolor=BG, troughcolor=PANEL, fieldbackground=PANEL,
                     insertcolor=TEXT, arrowcolor=TEXT)
        for name, height in (("Treeview", 96), ("Ep.Treeview", 90), ("Live.Treeview", 34)):
            st.configure(name, background=PANEL, fieldbackground=PANEL, foreground=TEXT,
                         rowheight=height, font=("Segoe UI", 11))
            st.map(name, background=[("selected", "#1279b5")], foreground=[("selected", "white")])
            st.layout(name, [("Treeview.treearea", {"sticky": "nswe"})])
        st.configure("Vertical.TScrollbar", background="#2b4461", lightcolor="#2b4461", darkcolor="#2b4461", gripcount=0)
        st.map("Vertical.TScrollbar", background=[("active", ACCENT)])
        st.layout("Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
        st.configure("TEntry", padding=6)
        st.configure("TCombobox", padding=6)
        st.map("TCombobox", fieldbackground=[("readonly", PANEL)], foreground=[("readonly", TEXT)])
        self.dark_titlebar(self)

    def dark_titlebar(self, window):
        if os.name != "nt":
            return
        import ctypes
        window.update_idletasks()
        handle = ctypes.windll.user32.GetParent(window.winfo_id())
        on = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, 20, ctypes.byref(on), 4)

    def cover_background(self, canvas):
        w, h = max(2, canvas.winfo_width()), max(2, canvas.winfo_height())
        src = self.background_image
        scale = max(w / src.width, h / src.height)
        big = src.resize((int(src.width * scale) + 1, int(src.height * scale) + 1))
        canvas.image = ImageTk.PhotoImage(big.crop((0, 0, w, h)))
        canvas.delete("bg")
        canvas.create_image(0, 0, image=canvas.image, anchor="nw", tags="bg")
        canvas.tag_lower("bg")

    # ------------------------------------------------------------ Startseite
    def build_home(self):
        self.home = tk.Canvas(self, bg=BG, highlightthickness=0)
        self.home.bind("<Configure>", lambda e: self.draw_home())

    def show_home(self):
        self.leave_video()
        self.close_page()
        self.screen = "home"
        self.browse.place_forget()
        self.home.place(x=0, y=0, relwidth=1, relheight=1)

    def tile_image(self, kind, w, h, hover):
        top, bottom = {"Live-TV": ((23, 107, 140), (13, 36, 64)), "Filme": ((36, 90, 143), (16, 28, 58)),
                       "Serien": ((58, 79, 154), (20, 26, 60))}[kind]
        if hover:
            top, bottom = (43, 179, 240), (22, 143, 208)
        line = Image.new("RGB", (1, 2))
        line.putpixel((0, 0), top)
        line.putpixel((0, 1), bottom)
        size = (w * 2, h * 2)
        mask = Image.new("L", size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), 40, fill=235)
        image = Image.new("RGBA", size, (0, 0, 0, 0))
        image.paste(line.resize(size, Image.BILINEAR), (0, 0), mask)
        d = ImageDraw.Draw(image)
        d.rounded_rectangle((3, 3, size[0] - 4, size[1] - 4), 40,
                            outline=(255, 255, 255) if hover else (90, 150, 180), width=8 if hover else 3)
        x, y, u = w, int(h * (0.8 if kind == "Live-TV" else 0.68)), min(w, h) / 100
        white, width = (245, 250, 255), max(4, int(3 * u))
        if kind == "Live-TV":
            d.rounded_rectangle((x - 30 * u, y - 16 * u, x + 30 * u, y + 26 * u), 8 * u, outline=white, width=width)
            d.line([(x - 15 * u, y - 34 * u), (x, y - 17 * u), (x + 15 * u, y - 34 * u)], fill=white, width=width)
        elif kind == "Filme":
            d.ellipse((x - 27 * u, y - 27 * u, x + 27 * u, y + 27 * u), outline=white, width=width)
        else:
            d.rounded_rectangle((x - 28 * u, y - 18 * u, x + 28 * u, y + 22 * u), 6 * u, outline=white, width=width)
            d.line([(x - 18 * u, y - 28 * u), (x + 18 * u, y - 28 * u)], fill=white, width=width)
        d.polygon([(x - 7 * u, y - 7 * u), (x - 7 * u, y + 13 * u), (x + 11 * u, y + 3 * u)], fill=white)
        return image.resize((w, h), Image.LANCZOS)

    def draw_home(self):
        c = self.home
        w, h = c.winfo_width(), c.winfo_height()
        if w < 300 or h < 300:
            return
        c.delete("all")
        self.cover_background(c)
        c.create_text(48, 50, text="KUZANS", anchor="w", fill="white", font=("Segoe UI Light", 26))
        c.create_text(232, 50, text="IPTV", anchor="w", fill=ICE, font=("Segoe UI Semibold", 26))
        c.create_text(w - 210, 50, tags="clock", anchor="e", fill=TEXT, font=("Segoe UI", 12))
        c.create_rectangle(w - 180, 32, w - 48, 68, outline=ICE, fill=PANEL, tags="account")
        c.create_text(w - 114, 50, text="👤  Konto", fill="white", font=("Segoe UI", 11), tags="account")
        c.tag_bind("account", "<Button-1>", lambda e: self.account_window())
        width, height = min(w - 96, 1150), min(h - 190, 540)
        left, top, gap = (w - width) // 2, 90 + (h - 90 - height) // 2 - 10, 22
        third = (width - 2 * gap) // 3
        big, small = width - third - gap, (height - gap) // 2
        places = {"Live-TV": (left, top, big, height), "Filme": (left + big + gap, top, third, small),
                  "Serien": (left + big + gap, top + small + gap, third, height - small - gap)}
        for kind, (x, y, tw, th) in places.items():
            images = [ImageTk.PhotoImage(self.tile_image(kind, tw, th, hover)) for hover in (False, True)]
            picture = c.create_image(x, y, image=images[0], anchor="nw", tags=kind)
            c.create_text(x + tw // 2, y + int(th * (0.66 if kind == "Live-TV" else 0.76)), tags=kind,
                          text=kind.upper().replace("-", " "), fill="white",
                          font=("Segoe UI Light", 32 if kind == "Live-TV" else 20))
            c.tag_bind(kind, "<Enter>", lambda e, i=picture, p=images: (
                c.itemconfig(i, image=p[1]), c.config(cursor="hand2")))
            c.tag_bind(kind, "<Leave>", lambda e, i=picture, p=images: (
                c.itemconfig(i, image=p[0]), c.config(cursor="")))
            c.tag_bind(kind, "<Button-1>", lambda e, k=kind: self.open(k))
        self.draw_status()
        self.draw_clock()

    def draw_status(self):
        c = self.home
        w, h = c.winfo_width(), c.winfo_height()
        c.delete("status")
        c.create_text(48, h - 30, anchor="w", fill=MUTED, font=FONT, tags="status",
                      text=f"Abo gültig bis: {self.expiry()}          Angemeldet als: {self.cfg.get('user') or '–'}")
        c.create_text(w - 48, h - 30, anchor="e", fill=MUTED, font=FONT, tags="status", text=f"Version {VERSION}")

    def draw_clock(self):
        n = time.localtime()
        self.home.itemconfig("clock", text=f"{n.tm_hour:02}:{n.tm_min:02}   ·   "
                             f"{DAYS[n.tm_wday]}, {n.tm_mday}. {MONTHS[n.tm_mon - 1]} {n.tm_year}")

    # ------------------------------------------------------------ Konto
    def expiry(self):
        if not self.account:
            return "–"
        try:
            return time.strftime("%d.%m.%Y", time.localtime(int(self.account["exp_date"])))
        except (KeyError, TypeError, ValueError):
            return "unbegrenzt"

    def refresh_account(self):
        cfg = dict(self.cfg)

        def done(result):
            if cfg.get("user") == self.cfg.get("user"):
                self.account = result.get("user_info") or {}
                self.draw_status()

        self.background(lambda: self.api(cfg, ""), done, quiet=True)

    def dialog(self, title):
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg=BG, padx=20, pady=16)
        win.resizable(False, False)
        win.transient(self)
        self.dark_titlebar(win)
        win.geometry(f"+{self.winfo_rootx() + self.winfo_width() // 2 - 220}"
                     f"+{self.winfo_rooty() + self.winfo_height() // 2 - 130}")
        win.wait_visibility()
        win.grab_set()
        return win

    def account_window(self):
        win = self.dialog("Kontoverwaltung")
        status = self.account.get("status")
        rows = [("Benutzer", self.cfg.get("user") or "–"), ("Status", "Aktiv" if status == "Active" else status or "–"),
                ("Gültig bis", self.expiry()),
                ("Verbindungen", f"{self.account.get('active_cons', '–')} von {self.account.get('max_connections', '–')}")]
        for row, (label, value) in enumerate(rows):
            tk.Label(win, text=label, bg=BG, fg=MUTED).grid(row=row, column=0, sticky="w", pady=3)
            tk.Label(win, text=value, bg=BG, fg=TEXT).grid(row=row, column=1, sticky="w", padx=20)

        def logout():
            if not messagebox.askyesno("Abmelden", "Wirklich abmelden?", parent=win):
                return
            for key in ("server", "user", "pw"):
                self.cfg[key] = ""
            self.cfg.update(favs=[], recent=[], seen=[])
            self.account = {}
            self.save()
            self.clear_cache()
            self.draw_status()
            win.destroy()
            self.login()

        buttons = tk.Frame(win, bg=BG)
        buttons.grid(row=len(rows), column=0, columnspan=2, pady=(16, 0))
        for text, action in (("Zugang ändern", lambda: (win.destroy(), self.login())),
                             ("Listen neu laden", lambda: (win.destroy(), self.clear_cache(), self.refresh_account())),
                             ("Abmelden", logout)):
            button(buttons, text, action).pack(side="left", padx=3)

    def login(self):
        win = self.dialog("Xtream-Zugang")
        fields = {}
        for row, (key, label) in enumerate((("server", "Server (http://…:Port)"), ("user", "Benutzer"), ("pw", "Passwort"))):
            tk.Label(win, text=label, bg=BG, fg=TEXT).grid(row=row, column=0, sticky="w", pady=4)
            entry = ttk.Entry(win, width=40, show="*" if key == "pw" else "")
            entry.insert(0, self.cfg.get(key, ""))
            entry.grid(row=row, column=1, padx=8)
            fields[key] = entry

        def ok():
            for key, entry in fields.items():
                self.cfg[key] = entry.get().strip()
            server = self.cfg["server"].rstrip("/")
            if server and "://" not in server:
                server = "http://" + server
            self.cfg["server"] = server
            self.save()
            win.destroy()
            self.clear_cache()
            self.refresh_account()
            if self.screen == "browse":
                self.open(self.kind)

        button(win, "Speichern", ok, accent=True).grid(row=3, column=1, pady=10, sticky="e")

    # ------------------------------------------------------------ Daten
    def api(self, cfg, action, **extra):
        query = {"username": cfg["user"], "password": cfg["pw"], **extra}
        if action:
            query["action"] = action
        request = Request(f"{cfg['server']}/player_api.php?{urlencode(query)}", headers={"User-Agent": AGENT})
        with urlopen(request, timeout=90) as response:
            return json.load(response)

    def try_api(self, cfg, action, **extra):
        try:
            result = self.api(cfg, action, **extra)
        except (OSError, ValueError):
            return {}
        return result if isinstance(result, dict) else {}

    def background(self, work, done, quiet=False):
        def run():
            try:
                result = work()
                self.jobs.put(lambda: done(result))
            except Exception as error:
                text = str(error)
                if not quiet:
                    self.jobs.put(lambda: self.status.set(f"Fehler beim Laden: {text}"))
        threading.Thread(target=run, daemon=True).start()

    def poll(self):
        while not self.jobs.empty():
            self.jobs.get()()
        self.after(50, self.poll)

    def clear_cache(self):
        self.data = {}
        for file in CACHE.glob("*.json"):
            file.unlink(missing_ok=True)

    def fetch_list(self, cfg, kind):
        type = KINDS[kind]
        file = CACHE / f"{type}-2.json"
        try:
            return json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
        found = self.api(cfg, f"get_{type}_categories")
        cats, english = [], []
        for c in found:
            id, name = str(c["category_id"]), str(c.get("category_name") or "")
            if GERMAN.match(name):
                cats.append([id, clean(name)])
            elif type != "live" and ENGLISH.match(name):
                english.append([id, "EN · " + clean(name)])
        cats += english  # erst alles Deutsche, dann Englisch
        if not cats:
            examples = " | ".join(str(c.get("category_name")) for c in found[:6])
            raise ValueError(f"Keine passende Kategorie gefunden. Beim Anbieter heißen sie z. B.: {examples}")
        ids, foreign = {c[0] for c in cats}, {c[0] for c in english}
        raw = self.api(cfg, "get_series" if type == "series" else f"get_{type}_streams")
        rows = [[str(r.get("category_id")), str(r.get("series_id" if type == "series" else "stream_id")),
                 str(r.get("name") or "?"), r.get("container_extension") or "mp4",
                 "" if type == "live" else r.get("cover" if type == "series" else "stream_icon") or "",
                 str(r.get("plot") or "")[:600]]
                for r in raw if str(r.get("category_id")) in ids]
        for row in rows:
            if row[0] in foreign:
                row[2] = clean(row[2]) + EN_TAG
        rows.sort(key=lambda row: row[0] in foreign)
        if rows:
            file.write_text(json.dumps([cats, rows]), encoding="utf-8")
        return [cats, rows]

    # ------------------------------------------------------------ Bereichsansicht
    def build_browse(self):
        root = self.browse = tk.Frame(self, bg=BG)
        root.columnconfigure(0, weight=2, minsize=210, uniform="c")
        root.columnconfigure(1, weight=4, uniform="c")
        root.columnconfigure(2, weight=5, uniform="c")
        root.rowconfigure(1, weight=1)
        self.top = tk.Frame(root, bg=BG)
        self.top.grid(row=0, column=0, columnspan=3, sticky="ew", padx=8, pady=6)
        button(self.top, "⌂ Start", self.show_home).pack(side="left", padx=(0, 10))
        self.tabs = {}
        for name in (*KINDS, "Favoriten"):
            self.tabs[name] = button(self.top, name, lambda n=name: self.open(n))
            self.tabs[name].pack(side="left", padx=2)
        button(self.top, "Zugang", self.login).pack(side="right", padx=2)
        button(self.top, "Neu laden", lambda: (self.clear_cache(), self.open(self.kind))).pack(side="right", padx=2)
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *_: self.filter())
        tk.Label(self.top, text="  Suche:", bg=BG, fg=MUTED).pack(side="left")
        ttk.Entry(self.top, textvariable=self.search, width=28).pack(side="left", padx=4)

        self.cats = tk.Listbox(root, bg=PANEL, fg=TEXT, font=FONT, bd=0, highlightthickness=1,
                               highlightbackground=PANEL, highlightcolor=ICE, activestyle="none",
                               selectbackground="#1279b5", selectforeground="white", exportselection=False)
        self.cats.grid(row=1, column=0, sticky="nsew", padx=(8, 0))
        self.cats.bind("<<ListboxSelect>>", lambda e: self.pick_category())

        middle = self.middle = tk.Frame(root, bg=PANEL)
        middle.grid(row=1, column=1, sticky="nsew", padx=6)
        self.items = ttk.Treeview(middle, show="tree", selectmode="browse")
        bar = ttk.Scrollbar(middle, command=self.items.yview)
        self.hearts = tk.Canvas(middle, width=52, bg=PANEL, highlightthickness=0, cursor="hand2")

        def scrolled(first, last):
            bar.set(first, last)
            self.after_idle(self.draw_hearts)

        self.items.config(yscrollcommand=scrolled)
        bar.pack(side="right", fill="y")
        self.hearts.pack(side="right", fill="y")
        self.items.pack(fill="both", expand=True)
        self.hearts.bind("<Button-1>", self.heart_click)
        self.hearts.bind("<MouseWheel>", lambda e: self.items.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.items.bind("<ButtonRelease-1>", self.click)
        self.items.bind("<Return>", lambda e: self.ok())
        self.items.bind("<<TreeviewSelect>>", lambda e: self.describe())
        self.items.bind("<Button-3>", self.right_click)

        right = self.right = tk.Frame(root, bg=BG)
        right.grid(row=1, column=2, sticky="nsew", padx=(0, 8))
        self.bar = tk.Frame(right, bg=BG)
        self.controls_below = self.build_controls(self.bar, BG)
        self.build_osd()
        self.build_catcher()
        self.stage = tk.Frame(right, bg=BG)
        self.stage.pack(side="top", fill="both", expand=True)
        self.video = tk.Frame(self.stage, bg="black")
        self.video.bind("<Double-Button-1>", lambda e: self.fullscreen())
        self.video.bind("<Button-1>", lambda e: self.video.focus_set())
        self.preview = tk.Frame(self.stage, bg=PANEL)
        self.poster = tk.Label(self.preview, bg=PANEL)
        self.poster.pack(pady=(12, 6))
        self.info = tk.Text(self.preview, wrap="word", font=("Segoe UI", 11), bg=PANEL, fg=TEXT, bd=0,
                            highlightthickness=0, padx=14, pady=8, state="disabled", height=6)
        self.info.pack(fill="both", expand=True)
        self.preview.pack(fill="both", expand=True)

        self.status = tk.StringVar()
        self.footer = tk.Label(root, textvariable=self.status, bg=BG, fg=MUTED, anchor="w")
        self.footer.grid(row=2, column=0, columnspan=3, sticky="ew", padx=8, pady=3)

    def build_controls(self, master, bg):
        c = SimpleNamespace(buttons=[])
        bare = bg == CLEAR
        make = bare_button if bare else button
        label_bg = CLEAR if bare else BG
        line = tk.Frame(master, bg=bg)
        line.pack(fill="x")
        c.elapsed = tk.Label(line, text="0:00:00", bg=label_bg, fg="white", padx=6)
        c.elapsed.pack(side="left")
        c.total = tk.Label(line, text="0:00:00", bg=label_bg, fg="white", padx=6)
        c.total.pack(side="right")
        c.timeline = Slider(line, self.seek, bg=bg)
        c.timeline.pack(side="left", fill="x", expand=True, padx=6)
        buttons = tk.Frame(master, bg=bg)
        buttons.pack(fill="x", pady=(4, 0))
        for text, action in (("⏯", self.toggle_pause), ("⏹", self.stop_button),
                             ("-10 s", lambda: self.jump(-10)), ("+30 s", lambda: self.jump(30))):
            b = make(buttons, text, action)
            b.pack(side="left", padx=2)
            c.buttons.append(b)
        c.full_button = make(buttons, "⛶ Vollbild", self.fullscreen)
        c.full_button.pack(side="right")
        c.buttons.append(c.full_button)
        c.cc = make(buttons, "", self.subtitle_menu)
        c.cc.config(image=self.cc_icons[0])
        c.cc.pack(side="right", padx=6)
        c.buttons.append(c.cc)
        sound = tk.Frame(master, bg=bg)
        sound.pack(fill="x", pady=(4, 0))
        tk.Label(sound, text="🔊", bg=label_bg, fg="white", padx=4).pack(side="left")
        c.loudness = Slider(sound, self.set_volume, self.volume, 200, live=True, bg=bg)
        c.loudness.pack(side="left", padx=6)
        return c

    def build_osd(self):
        self.osd = tk.Toplevel(self)
        self.osd.withdraw()
        self.osd.overrideredirect(True)
        self.osd.transient(self)
        self.osd.configure(bg=CLEAR)
        try:
            self.osd.attributes("-transparentcolor", CLEAR)
        except tk.TclError:
            pass
        inner = tk.Frame(self.osd, bg=CLEAR)
        inner.pack(fill="both", expand=True, padx=20, pady=(0, 14))
        self.full_controls = self.build_controls(inner, CLEAR)
        self.shrink_icon = ImageTk.PhotoImage(self.draw_shrink_icon())
        self.full_controls.full_button.config(image=self.shrink_icon)

    def build_catcher(self):
        """Fast unsichtbare Fläche hinter der Leiste. Durchsichtige Stellen lassen Klicks durch;
        hier werden sie aufgefangen, damit man nicht genau das Zeichen treffen muss."""
        self.catcher = tk.Toplevel(self)
        self.catcher.withdraw()
        self.catcher.overrideredirect(True)
        self.catcher.transient(self)
        self.catcher.configure(bg="black")
        try:
            self.catcher.attributes("-alpha", 0.01)
        except tk.TclError:
            pass
        self.pressed = None
        self.catcher.bind("<ButtonPress-1>", self.catch_press)
        self.catcher.bind("<B1-Motion>", self.catch_drag)
        self.catcher.bind("<ButtonRelease-1>", self.catch_release)
        self.catcher.bind("<Motion>", self.catch_hover)

    def target(self, event):
        c = self.full_controls
        for widget in (*c.buttons, c.timeline, c.loudness):
            if not widget.winfo_ismapped():
                continue
            x, y = event.x_root - widget.winfo_rootx(), event.y_root - widget.winfo_rooty()
            if 0 <= x < widget.winfo_width() and 0 <= y < widget.winfo_height():
                return widget
        return None

    def catch_press(self, event):
        self.pressed = self.target(event)
        self.catch_drag(event)

    def catch_drag(self, event):
        if isinstance(self.pressed, Slider):
            self.pressed.drag(SimpleNamespace(x=event.x_root - self.pressed.winfo_rootx()))

    def catch_release(self, event):
        widget, self.pressed = self.pressed, None
        if isinstance(widget, Slider):
            widget.release(event)
        elif widget is not None and widget is self.target(event):
            widget.invoke()

    def catch_hover(self, event):
        over = self.target(event)
        for b in self.full_controls.buttons:
            b.config(fg=ICE if b is over else "white")
        self.catcher.config(cursor="hand2" if over else "")

    def hide_osd(self):
        self.osd.withdraw()
        self.catcher.withdraw()

    def show_osd(self):
        x, y = self.video.winfo_rootx(), self.video.winfo_rooty()
        w, h = self.video.winfo_width(), self.video.winfo_height()
        height = self.osd.winfo_reqheight()
        place = f"{w}x{height}+{x}+{y + h - height}"
        self.catcher.geometry(place)
        self.osd.geometry(place)
        if self.osd.state() == "withdrawn":
            for window in (self.catcher, self.osd):  # Fangfläche zuerst, Leiste darüber
                window.deiconify()
                window.lift()

    def controls(self):
        return self.controls_below, self.full_controls

    @staticmethod
    def draw_cc_icon(color):
        """Kästchen mit CC."""
        image = Image.new("RGBA", (240, 176), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((8, 8, 231, 167), 30, outline=color, width=14)
        for x in (46, 130):
            draw.arc((x, 52, x + 66, 124), 50, 310, fill=color, width=15)
        return image.resize((30, 22), Image.LANCZOS)

    @staticmethod
    def draw_shrink_icon():
        """Vier Winkel zur Mitte: das Zeichen für „Vollbild beenden“."""
        image = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        for x in (0, 1):
            for y in (0, 1):
                flip = lambda a, b: (95 - a if x else a, 95 - b if y else b)
                for box in (((28, 6), (39, 39)), ((6, 28), (39, 39))):
                    (ax, ay), (bx, by) = flip(*box[0]), flip(*box[1])
                    draw.rectangle((min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)), fill="white")
        return image.resize((16, 16), Image.LANCZOS)

    def open(self, kind):
        self.leave_video()
        self.close_page()
        self.kind, self.screen, self.series_back = kind, "browse", None
        self.home.place_forget()
        self.browse.place(x=0, y=0, relwidth=1, relheight=1)
        for name, tab in self.tabs.items():
            tab.accent = name == kind
            tab.config(bg=ACCENT if name == kind else PANEL)
        self.search.set("")
        self.cats.delete(0, "end")
        self.source, self.names = [], []
        self.filter()
        self.describe()
        self.panel()
        if kind == "Favoriten":
            self.cats.grid_remove()
            return self.show([item(**f) for f in self.cfg["favs"]])
        self.cats.grid()
        if kind in self.data:
            return self.fill()
        self.status.set(f"Lade {kind} …")
        cfg, data = dict(self.cfg), self.data

        def done(result):
            data[kind] = result
            if data is self.data and self.screen == "browse" and self.kind == kind:
                self.fill()

        self.background(lambda: self.fetch_list(cfg, kind), done)

    def fill(self):
        cats, rows = self.data[self.kind]
        live = self.kind == "Live-TV"
        both = {c[1].startswith("EN · ") for c in cats} == {True, False}
        self.names = ([] if live else ["recent"]) + [None] + (["de", "en"] if both else []) + [c[0] for c in cats]
        labels = (([] if live else ["▶ Zuletzt angesehen"]) + ["Alle"]
                  + (["Alle deutschen", "Alle englischen"] if both else []) + [c[1] for c in cats])
        self.cats.delete(0, "end")
        self.cats.insert("end", *labels)
        start = 0
        if not live and not self.recent_items(self.kind):
            start = 1
        self.cats.selection_set(start)
        self.pick_category()

    def entries(self, category=None):
        rows = self.data[self.kind][1]
        if category in ("de", "en"):
            rows = [r for r in rows if r[2].endswith(EN_TAG) == (category == "en")]
            category = None
        return [item(self.kind, r[1], r[2], r[3], r[4], r[5]) for r in rows if category in (None, r[0])]

    def pick_category(self):
        selected = self.cats.curselection()
        if not selected or self.kind not in self.data:
            return
        self.series_back = None
        choice = self.names[selected[0]]
        self.show(self.recent_items(self.kind) if choice == "recent" else self.entries(choice))

    def show(self, items):
        self.source = items
        self.filter()

    def filter(self):
        term = self.search.get().lower()
        source = self.source
        if term and self.kind in self.data:
            source = self.entries()  # Suche läuft über alle Kategorien
        hits = [e for e in source if term in e["name"].lower()]
        self.shown = hits[:LIMIT]
        self.items.delete(*self.items.get_children())
        pictures = any(e["img"] for e in self.shown)
        self.items.config(style="Treeview" if pictures else "Live.Treeview")
        if not hasattr(self, "blank"):
            self.blank = tk.PhotoImage(width=60, height=90)
        for index, e in enumerate(self.shown):
            self.items.insert("", "end", iid=str(index), text="  " + e["name"],
                              image=self.blank if e["img"] else "")
        self.status.set(f"{len(hits)} Einträge   ·   Klick: öffnen   ·   ♡ oder Rechtsklick: Favorit")
        self.after_idle(self.draw_hearts)

    def current(self):
        selected = self.items.selection()
        return self.shown[int(selected[0])] if selected else None

    # ------------------------------------------------------------ Favoriten, Gesehen, Zuletzt
    def save(self):
        CONFIG.write_text(json.dumps(self.cfg, ensure_ascii=False), encoding="utf-8")

    def is_fav(self, e):
        return any((f["kind"], str(f["id"])) == (e["kind"], e["id"]) for f in self.cfg["favs"])

    def toggle_fav(self, e):
        rest = [f for f in self.cfg["favs"] if (f["kind"], str(f["id"])) != (e["kind"], e["id"])]
        if len(rest) == len(self.cfg["favs"]):
            rest.append({**{k: e[k] for k in ("kind", "id", "ext", "img", "plot")}, "name": e.get("raw") or e["name"]})
        self.cfg["favs"] = rest
        self.save()
        self.draw_hearts()

    def draw_hearts(self):
        self.hearts.delete("all")
        rows = {self.items.identify_row(y) for y in range(2, self.items.winfo_height(), 10)}
        for row in rows - {""}:
            box = self.items.bbox(row)
            if box and int(row) < len(self.shown):
                fav = self.is_fav(self.shown[int(row)])
                self.hearts.create_text(26, box[1] + box[3] // 2, text="♥" if fav else "♡",
                                        fill=HEART if fav else MUTED,
                                        font=("Segoe UI Symbol", 18 if box[3] < 50 else 28))

    def heart_click(self, event):
        row = self.items.identify_row(event.y)
        if row:
            self.toggle_fav(self.shown[int(row)])

    def right_click(self, event):
        self.heart_click(event)

    @staticmethod
    def recent_key(e):
        if e["kind"] == "Episode":
            return "S" + e["show_id"] if e.get("show_id") else "E" + e["id"]
        return "F" + e["id"]

    def recent_entry(self, e):
        return next((r for r in self.cfg["recent"]
                     if r["key"] == self.recent_key(e) and r["id"] == e["id"]), None)

    def remember(self, e, pos, dur):
        if not e or e["kind"] == "Live-TV":
            return
        old = self.recent_entry(e)
        entry = dict(e, key=self.recent_key(e), pos=int(pos), dur=int(dur or (old or {}).get("dur", 0)))
        entry["name"] = e.get("raw") or e["name"]
        rest = [r for r in self.cfg["recent"] if r["key"] != entry["key"]]
        self.cfg["recent"] = [entry, *rest][:40]
        self.save()

    def resume_at(self, e):
        r = self.recent_entry(e)
        if r and r["pos"] > 30000 and not finished(r["pos"], r["dur"]):
            return r["pos"]
        return 0

    def recent_items(self, section):
        out = []
        for r in self.cfg["recent"]:
            episode = r["kind"] == "Episode"
            if episode != (section == "Serien"):
                continue
            done = finished(r["pos"], r["dur"])
            if done and not episode:
                continue
            state = "   ·   ✓ fertig" if done else f"   ·   bei {max(1, r['pos'] // 60000)} Min" if r["pos"] > 30000 else ""
            show = r.get("show_name") or ""
            title = (f"{show}   ·   S{r.get('season', '')} " if show else "") + r["name"] + state
            e = {k: v for k, v in r.items() if k not in ("key", "pos", "dur")}
            e.update(name=title, raw=r["name"], img=r["img"] or r.get("show_img", ""), resume=True)
            out.append(e)
        return out

    def mark_seen(self, id):
        if id not in self.cfg["seen"]:
            self.cfg["seen"].append(id)
            self.save()

    # ------------------------------------------------------------ OK / Klick
    def click(self, event):
        if self.items.identify_row(event.y):
            self.ok()

    def ok(self):
        e = self.current()
        if not e:
            return
        same = self.playing and (self.playing["kind"], self.playing["id"]) == (e["kind"], e["id"])
        if same:
            self.fullscreen()
        elif e.get("resume"):
            r = self.recent_entry(e)
            if e.get("show_id") and r and finished(r["pos"], r["dur"]):
                self.series_page(item("Serien", e["show_id"], e["show_name"], img=e.get("show_img", "")))
            else:
                self.play(e)
                self.fullscreen()
        elif e["kind"] == "Serien":
            self.series_page(e)
        elif e["kind"] == "Filme":
            self.film_page(e)
        else:
            self.play(e)
            if e["kind"] == "Episode":
                self.fullscreen()

    # ------------------------------------------------------------ Vorschau rechts
    def panel(self):
        video = self.playing is not None or self.kind == "Live-TV"
        if video:
            self.preview.pack_forget()
            self.video.pack(fill="both", expand=True)
        else:
            self.video.pack_forget()
            self.preview.pack(fill="both", expand=True)
        if self.playing and not self.full:
            self.bar.pack(side="bottom", fill="x", before=self.stage, pady=4)
        else:
            self.bar.pack_forget()

    def set_info(self, title, text=""):
        self.info.config(state="normal")
        self.info.delete("1.0", "end")
        self.info.insert("end", f"{title}\n\n{text}" if title else "")
        self.info.config(state="disabled")

    def describe(self):
        e = self.current()
        if not e:
            self.poster.config(image="")
            return self.set_info("")
        self.set_info(e["name"], e["plot"])
        self.big_cover(e["img"], self.poster, (260, 370))

    def big_cover(self, url, label, size):
        label.url = url
        label.config(image="")
        if not url:
            return

        def work():
            image = self.download_image(url)
            image.thumbnail(size)
            return image

        def done(image):
            if label.winfo_exists() and label.url == url:
                label.picture = ImageTk.PhotoImage(image)
                label.config(image=label.picture)

        self.background(work, done, quiet=True)

    def download_image(self, url):
        file = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".jpg")
        if not file.exists():
            with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=10) as response:
                image = Image.open(io.BytesIO(response.read())).convert("RGB")
            image.thumbnail((440, 620))
            image.save(file)
        image = Image.open(file)
        image.load()
        return image

    def load_covers(self):
        """Lädt nur die Cover der sichtbaren Zeilen."""
        lists = []
        if self.screen == "browse":
            lists.append((self.items, self.shown, (60, 90)))
        if self.page is not None and getattr(self.page, "episodes", None) is not None:
            lists.append((self.page.tree, self.page.episodes, (128, 72)))
        for tree, entries, size in lists:
            rows = {tree.identify_row(y) for y in range(5, tree.winfo_height(), 20)}
            for row in rows - {""}:
                if int(row) >= len(entries):
                    continue
                url = entries[int(row)]["img"] or entries[int(row)].get("show_img", "")
                key = (url, size)
                if not url:
                    continue
                if key in self.covers:
                    tree.item(row, image=self.covers[key])
                elif key not in self.wanted:
                    self.wanted.add(key)
                    self.pool.submit(self.fetch_cover, key)
        self.after(300, self.load_covers)

    def fetch_cover(self, key):
        try:
            image = self.download_image(key[0])
            image.thumbnail(key[1])
        except Exception:
            return
        self.jobs.put(lambda: self.covers.__setitem__(key, ImageTk.PhotoImage(image)))

    # ------------------------------------------------------------ Film- und Serienfenster
    def new_page(self):
        self.leave_video()
        self.close_page()
        page = self.page = tk.Canvas(self, bg=BG, highlightthickness=0)
        page.episodes = None
        page.place(x=0, y=0, relwidth=1, relheight=1)
        page.bind("<Configure>", lambda e: self.cover_background(page))
        return page

    def close_page(self):
        if self.page is not None:
            self.page.destroy()
            self.page = None

    def trailer(self, source, title):
        match = re.search(r"(?:v=|youtu\.be/|embed/|^)([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])", (source or "").strip())
        if match:
            webbrowser.open("https://www.youtube.com/watch?v=" + match[1])
        else:
            webbrowser.open("https://www.youtube.com/results?search_query=" + quote(
                title.replace(EN_TAG, "") + (" Trailer" if title.endswith(EN_TAG) else " Trailer deutsch")))

    def start_from_page(self, e, from_start=False):
        if from_start:
            self.remember(e, 0, 0)
        page = self.page
        page.place_forget()
        self.play(e)
        self.fullscreen()

    def film_page(self, film):
        page = self.new_page()
        cover = tk.Label(page, bg=PANEL)
        cover.place(x=60, y=60, width=300, height=440)
        self.big_cover(film["img"], cover, (300, 440))
        box = tk.Frame(page, bg=BG)
        box.place(x=400, y=60, relwidth=1, width=-460, relheight=1, height=-100)
        button(box, "‹ Zurück", self.back).pack(anchor="w")
        tk.Label(box, text=film["name"], bg=BG, fg="white", font=("Segoe UI Light", 28), anchor="w",
                 justify="left", wraplength=800).pack(fill="x", pady=(10, 0))
        facts = tk.Label(box, bg=BG, fg=ICE, anchor="w", font=FONT)
        facts.pack(fill="x")
        buttons = tk.Frame(box, bg=BG)
        buttons.pack(side="bottom", fill="x", pady=10)
        about = tk.Text(box, wrap="word", bg=BG, fg=TEXT, bd=0, highlightthickness=0, font=("Segoe UI", 12), height=8)
        about.pack(fill="both", expand=True, pady=10)
        about.insert("end", film["plot"] or "Lade Beschreibung …")
        about.config(state="disabled")
        resume = self.resume_at(film)
        play = button(buttons, f"▶  Weiter ab {resume // 60000} Min" if resume else "▶  Abspielen",
                      lambda: self.start_from_page(film), accent=True)
        play.pack(side="left", padx=(0, 10))
        if resume:
            button(buttons, "↺  Von vorne", lambda: self.start_from_page(film, True)).pack(side="left", padx=(0, 10))
        source = {"id": ""}
        button(buttons, "🎞  Trailer ansehen", lambda: self.trailer(source["id"], film["name"])).pack(side="left")
        play.focus_set()
        cfg = dict(self.cfg)

        def done(result):
            if self.page is not page:
                return
            info = result.get("info") or {}
            if not isinstance(info, dict):
                info = {}
            source["id"] = info.get("youtube_trailer") or ""
            film["plot"] = info.get("plot") or info.get("description") or film["plot"]
            facts.config(text="   ·   ".join(str(info[k]) for k in ("genre", "releasedate", "duration") if info.get(k)))
            about.config(state="normal")
            about.delete("1.0", "end")
            about.insert("end", film["plot"] or "Keine Beschreibung vorhanden.")
            about.config(state="disabled")

        self.background(lambda: self.try_api(cfg, "get_vod_info", vod_id=film["id"]), done)

    def series_page(self, show):
        page = self.new_page()
        head = tk.Frame(page, bg=BG)
        head.place(x=40, y=20, relwidth=1, width=-80, height=210)
        cover = tk.Label(head, bg=PANEL)
        cover.pack(side="left", anchor="n")
        self.big_cover(show["img"], cover, (140, 200))
        words = tk.Frame(head, bg=BG)
        words.pack(side="left", fill="both", expand=True, padx=20)
        button(words, "‹ Zurück", self.back).pack(anchor="w")
        tk.Label(words, text=show["name"], bg=BG, fg="white", font=("Segoe UI Light", 22), anchor="w").pack(fill="x")
        about = tk.Label(words, text=textwrap.shorten(show["plot"], 320), bg=BG, fg="#c8e8fa", anchor="w",
                         justify="left", wraplength=850)
        about.pack(fill="x")
        row = tk.Frame(words, bg=BG)
        row.pack(side="bottom", anchor="w")
        season = ttk.Combobox(row, state="readonly", width=16)
        season.pack(side="left", padx=(0, 12))
        source = {"id": ""}
        button(row, "🎞  Trailer ansehen", lambda: self.trailer(source["id"], show["name"])).pack(side="left")
        holder = tk.Frame(page, bg=PANEL)
        holder.place(x=40, y=245, relwidth=1, width=-80, relheight=1, height=-285)
        tree = page.tree = ttk.Treeview(holder, show="tree", selectmode="browse", style="Ep.Treeview")
        scroll = ttk.Scrollbar(holder, command=tree.yview)
        tree.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        tree.pack(fill="both", expand=True)
        note = page.create_text(40, 0, anchor="sw", fill=MUTED, text="Lade Folgen …")
        page.bind("<Configure>", lambda e: (self.cover_background(page), page.coords(note, 40, e.height - 10),
                                            page.tag_raise(note)))
        seasons = {}

        def fill(event=None):
            page.episodes = seasons[season.get()]
            tree.delete(*tree.get_children())
            if not hasattr(self, "wide_blank"):
                self.wide_blank = tk.PhotoImage(width=128, height=72)
            for index, ep in enumerate(page.episodes):
                lines = textwrap.wrap(ep["plot"] or "Keine Beschreibung vorhanden.", 110)
                if len(lines) > 2:
                    lines = [lines[0], lines[1] + " …"]
                seen = "     ✓ Gesehen" if ep["id"] in self.cfg["seen"] else ""
                tree.insert("", "end", iid=str(index), image=self.wide_blank,
                            text="   " + ep["name"] + seen + "".join("\n   " + l for l in lines))

        def play(event=None):
            selected = tree.selection()
            if selected:
                self.start_from_page(page.episodes[int(selected[0])])

        page.refill = lambda: fill() if seasons else None
        season.bind("<<ComboboxSelected>>", fill)
        tree.bind("<ButtonRelease-1>", lambda e: play() if tree.identify_row(e.y) else None)
        tree.bind("<Return>", play)
        cfg = dict(self.cfg)

        def done(result):
            if self.page is not page:
                return
            info = result.get("info") if isinstance(result.get("info"), dict) else {}
            source["id"] = info.get("youtube_trailer") or ""
            if not show["plot"]:
                about.config(text=textwrap.shorten(str(info.get("plot") or ""), 320))
            raw = result.get("episodes") or {}
            groups = raw.values() if isinstance(raw, dict) else raw
            found = {}
            for group in groups:
                for ep in group:
                    extra = ep.get("info") if isinstance(ep.get("info"), dict) else {}
                    number = int(ep.get("season") or 1)
                    found.setdefault(number, []).append(item(
                        "Episode", ep["id"], f"Folge {ep.get('episode_num')}  ·  {clean(ep.get('title') or '')}",
                        ep.get("container_extension"), extra.get("movie_image"), extra.get("plot"),
                        show_id=show["id"], show_name=show["name"], show_img=show["img"], season=number))
            if not found:
                return page.itemconfig(note, text="Keine Folgen gefunden oder keine Verbindung.   Esc: zurück")
            for number in sorted(found):
                seasons[f"Staffel {number}"] = found[number]
            season.config(values=list(seasons))
            season.current(0)
            page.itemconfig(note, text="Klick auf eine Folge: ansehen   ·   Esc: zurück")
            fill()

        self.background(lambda: self.try_api(cfg, "get_series_info", series_id=show["id"]), done)

    # ------------------------------------------------------------ Wiedergabe
    def stream_url(self, e, ext):
        folder = {"Live-TV": "live", "Filme": "movie", "Episode": "series"}[e["kind"]]
        return (f"{self.cfg['server']}/{folder}/{quote(self.cfg['user'], safe='')}/"
                f"{quote(self.cfg['pw'], safe='')}/{e['id']}.{ext}")

    def play(self, e):
        if not self.vlc:
            return messagebox.showerror("VLC fehlt", "Der VLC-Player konnte nicht geladen werden.")
        self.stop()
        live = e["kind"] == "Live-TV"
        self.playing = e
        self.url = self.stream_url(e, "ts" if live else e["ext"])
        self.fallback = self.stream_url(e, "m3u8") if live else None
        self.good = 0 if live else self.resume_at(e)
        self.duration, self.retries, self.ever = 0, 0, False
        self.remember(e, self.good, 0)
        self.panel()
        self.connect()

    def connect(self):
        """Neuen Player starten; bei Filmen ab der zuletzt gesehenen Stelle."""
        self.release_player()
        self.paused, self.moved, self.broken, self.last_time = False, False, 0, 0
        self.last_move = self.connected = time.monotonic()
        self.subtitles, self.subtitle, self.subtitle_set = [], None, False
        self.show_cc()
        self.player = self.vlc.media_player_new()
        options = [":network-caching=6000", f":http-user-agent={AGENT}", ":audio-language=" + ("eng,en" if is_english(self.playing) else "deu,ger,de")]
        if self.good and self.playing["kind"] != "Live-TV":
            options.append(f":start-time={self.good / 1000:.0f}")
        self.player.set_media(self.vlc.media_new(self.url, *options))
        self.update_idletasks()
        handle = self.video.winfo_id()
        if os.name == "nt":
            self.player.set_hwnd(handle)
        else:
            self.player.set_xwindow(handle)
        self.player.video_set_mouse_input(False)
        self.player.video_set_key_input(False)
        self.player.play()
        self.player.audio_set_volume(int(self.volume * 100))

    # Untertitel: der CC-Knopf ist grau ohne Untertitel, weiß bei vorhandenen, blau bei eingeschalteten
    def find_subtitles(self):
        found = subtitle_names(self.player.video_get_spu_description() or [])
        if found and not self.subtitle_set:
            self.subtitle_set = True
            wanted = self.subtitle_wish.get(is_english(self.playing))  # gilt auch für die nächste Folge
            if wanted is not None:
                self.player.video_set_spu(next((id for id, name in found if name == wanted), -1))
        on = self.player.video_get_spu()
        chosen = on if any(id == on for id, _ in found) else None
        if (found, chosen) != (self.subtitles, self.subtitle):
            self.subtitles, self.subtitle = found, chosen
            self.show_cc()

    def show_cc(self):
        for c in self.controls():
            c.cc.config(image=self.cc_icons[0 if not self.subtitles else 1 if self.subtitle is None else 2])

    def choose_subtitle(self, id, name):
        if self.player:
            self.subtitle_wish[is_english(self.playing)] = name
            self.player.video_set_spu(id)
            self.find_subtitles()

    def subtitle_menu(self):
        menu = tk.Menu(self, tearoff=0, bg=PANEL, fg=TEXT, activebackground=FOCUS, activeforeground="white",
                       disabledforeground=TEXT, font=("Segoe UI", 12), bd=0)
        if not self.subtitles:
            menu.add_command(label="Keine Untertitel vorhanden", state="disabled")
        for id, name in [(-1, ""), *self.subtitles] if self.subtitles else []:
            mark = "●  " if id == (self.subtitle if self.subtitle is not None else -1) else "     "
            menu.add_command(label=mark + (name or "Untertitel aus"),
                             command=lambda i=id, n=name: self.choose_subtitle(i, n))
        button = self.controls()[self.full].cc
        try:
            menu.tk_popup(button.winfo_rootx(), button.winfo_rooty() - 34 * (len(self.subtitles) + 1))
        finally:
            menu.grab_release()

    def release_player(self):
        old, self.player = self.player, None
        if old:
            # im Hintergrund beenden: bei toter Verbindung kann das hängen
            threading.Thread(target=lambda: (old.stop(), old.release()), daemon=True).start()

    def stop(self):
        if self.playing:
            self.remember(self.playing, self.good, self.duration)
        self.playing = None
        self.paused = False
        self.subtitles, self.subtitle = [], None
        self.show_cc()
        self.release_player()
        self.center.hide()
        self.banner.hide()

    def leave_video(self):
        if self.full:
            self.fullscreen()
        self.stop()

    def stop_button(self):
        self.end_playback()

    def end_playback(self):
        """Wiedergabe beenden und dorthin zurück, wo man herkam."""
        if self.full:
            self.fullscreen()
        self.stop()
        if self.screen == "browse":
            self.panel()
        if self.page is not None:
            self.page.place(x=0, y=0, relwidth=1, relheight=1)
            if getattr(self.page, "refill", None):
                self.page.refill()

    def toggle_pause(self):
        if not self.playing or not self.player:
            return
        self.paused = not self.paused
        self.player.set_pause(1 if self.paused else 0)
        self.last_move = time.monotonic()

    def space(self, event):
        if self.playing and not isinstance(event.widget, (tk.Entry, ttk.Entry, tk.Button)):
            self.toggle_pause()

    def seek(self, value):
        if self.playing and self.duration > 0:
            self.seek_to(value * self.duration)

    def jump(self, seconds):
        if self.playing and self.duration > 0:
            self.seek_to(self.player.get_time() + seconds * 1000)

    def seek_to(self, ms):
        self.good = int(max(0, min(self.duration - 1000, ms)))
        self.player.set_time(self.good)
        self.last_move = time.monotonic()

    def set_volume(self, value):
        self.volume = value
        for c in self.controls():
            c.loudness.set(value)
        if self.player:
            self.player.audio_set_volume(int(value * 100))

    def watch(self):
        """Zeit anzeigen, Stillstand erkennen und neu verbinden."""
        if not self.playing or not self.player:
            self.center.hide()
            self.banner.hide()
            return
        now = time.monotonic()
        state = self.player.get_state()
        pos, length = self.player.get_time(), self.player.get_length()
        live = self.playing["kind"] == "Live-TV"
        if length > 0 and not live:
            self.duration = length
        if not self.paused and pos > 0 and pos != self.last_time:
            if 0 < self.last_time < pos:
                self.moved = self.ever = True
                self.good, self.last_move, self.retries = pos, now, 0
            self.last_time = pos
        if self.paused:
            self.last_move = now
        net = online()
        if self.ticks % 4 == 0 and state in (vlc.State.Playing, vlc.State.Paused):
            self.find_subtitles()
        if state == vlc.State.Playing and self.player.audio_get_volume() not in (-1, int(self.volume * 100)):
            self.player.audio_set_volume(int(self.volume * 100))
        if state == vlc.State.Ended and not self.broken:
            if not live and self.duration and self.good > self.duration - 60000:
                self.good = self.duration
                self.mark_seen(self.playing["id"])
                return self.end_playback()
            self.broken = now
        if state == vlc.State.Error and not self.broken:
            if self.fallback and not self.ever:
                self.url, self.fallback = self.fallback, None
                return self.connect()
            if not self.ever and self.retries >= 3 and net:
                self.end_playback()
                return messagebox.showerror("KuzansIPTV", "Dieses Video lässt sich nicht abspielen.")
            self.broken = now
        if not live and finished(self.good, self.duration):
            self.mark_seen(self.playing["id"])
        stalled = not self.paused and (bool(self.broken) or (self.moved and now - self.last_move > 1.5)
                                       or (not self.moved and (state != vlc.State.Playing or now - self.connected < 6)))
        dead = not self.paused and (now - self.broken > 3 if self.broken else
                                    stalled and now - self.last_move > (12 if self.moved else 25))
        self.draw_signs(stalled, "Keine Verbindung" if not net else
                        "Verbindung instabil, ich verbinde neu …" if stalled and self.retries else "")
        if dead and net:
            self.retries += 1
            self.connect()
            return
        now_at = pos if pos > 0 else self.good
        for c in self.controls():
            c.elapsed.config(text=clock(now_at))
            c.total.config(text=clock(self.duration) if self.duration else "Live")
            c.timeline.set(now_at / self.duration if self.duration else 0)

    def draw_signs(self, stalled, message):
        visible = self.video.winfo_ismapped() and self.state() != "iconic" and bool(str(self.tk.call("focus", "-displayof", ".")))
        if self.page is not None and self.page.winfo_ismapped():
            visible = False
        x, y = self.video.winfo_rootx(), self.video.winfo_rooty()
        w, h = self.video.winfo_width(), self.video.winfo_height()
        c = self.center.canvas
        if visible and (self.paused or stalled):
            c.delete("all")
            if self.paused:
                c.create_oval(5, 5, 125, 125, fill="#000000", outline="")
                c.create_rectangle(44, 38, 58, 92, fill="white", outline="")
                c.create_rectangle(72, 38, 86, 92, fill="white", outline="")
            else:
                self.angle = (self.angle - 40) % 360
                c.create_oval(25, 25, 105, 105, outline="#24384f", width=9)
                c.create_arc(25, 25, 105, 105, start=self.angle, extent=100, style="arc", outline=ICE, width=9)
            self.center.show(x + w // 2 - 65, y + h // 2 - 65)
        else:
            self.center.hide()
        if visible and message:
            c = self.banner.canvas
            c.delete("all")
            c.create_rectangle(1, 1, 378, 44, fill=PANEL, outline=ICE)
            c.create_text(190, 23, text=message, fill="white", font=("Segoe UI", 11))
            above = self.osd.winfo_reqheight() + 50 if self.full else 70
            self.banner.show(x + w // 2 - 190, y + h - above)
        else:
            self.banner.hide()

    # ------------------------------------------------------------ Vollbild und Takt
    def fullscreen(self):
        if not self.full and (self.screen != "browse" and self.page is None):
            return
        if not self.full and not (self.playing or self.kind == "Live-TV"):
            return
        self.full = not self.full
        parts = (self.top, self.cats, self.middle, self.footer)
        if self.full:
            for part in parts:
                part.grid_remove()
            self.right.grid(row=0, column=0, rowspan=3, columnspan=3, sticky="nsew", padx=0)
            self.bar.pack_forget()
            self.mouse = None
        else:
            self.right.grid(row=1, column=2, rowspan=1, columnspan=1, sticky="nsew", padx=(0, 8))
            for part in parts:
                part.grid()
            if self.kind == "Favoriten":
                self.cats.grid_remove()
            self.hide_osd()
            self.video.config(cursor="")
            self.panel()
        self.fill_screen(self.full)
        self.video.focus_set()

    def monitor(self):
        """Lage und Größe des Bildschirms, auf dem das Fenster gerade ist (nur Windows)."""
        import ctypes
        from ctypes import wintypes

        class Info(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("full", wintypes.RECT), ("work", wintypes.RECT), ("flags", wintypes.DWORD)]

        user32 = ctypes.WinDLL("user32")
        user32.MonitorFromWindow.argtypes, user32.MonitorFromWindow.restype = [wintypes.HWND, wintypes.DWORD], wintypes.HANDLE
        user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Info)]
        info = Info(size=ctypes.sizeof(Info))
        user32.GetMonitorInfoW(user32.MonitorFromWindow(int(self.frame(), 16), 2), ctypes.byref(info))
        box = info.full
        return box.left, box.top, box.right - box.left, box.bottom - box.top

    def move_to(self, box):
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32")
        user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT]
        user32.SetWindowPos(int(self.frame(), 16), None, *box, 0x0014)  # Reihenfolge und Fokus lassen

    def fill_screen(self, on):
        """Vollbild auf dem Bildschirm, auf dem das Fenster ist. Tk allein nähme immer den Hauptbildschirm."""
        if os.name != "nt":
            return self.attributes("-fullscreen", on)
        if on:
            box = self.monitor()
            zoomed = self.state() == "zoomed"
            if zoomed:
                self.state("normal")
                self.update_idletasks()
            geometry = self.geometry()
            x, y = self.winfo_rootx() + self.winfo_width() // 2, self.winfo_rooty() + self.winfo_height() // 2
            if not (box[0] <= x < box[0] + box[2] and box[1] <= y < box[1] + box[3]):
                # war auf einem anderen Bildschirm maximiert: nach dem Vollbild trotzdem hier bleiben
                geometry = f"{self.winfo_width()}x{self.winfo_height()}+{box[0] + 40}+{box[1] + 40}"
            self.before_full = (geometry, zoomed)
            self.attributes("-fullscreen", True)
            self.update_idletasks()
            self.move_to(box)
        else:
            self.attributes("-fullscreen", False)
            geometry, zoomed = self.before_full
            self.geometry(geometry)
            self.update_idletasks()
            if zoomed:
                self.state("zoomed")

    def back(self):
        if self.full:
            self.fullscreen()
            if self.page is not None:
                self.end_playback()
        elif self.page is not None:
            self.leave_video()
            self.close_page()
        elif self.screen == "browse":
            self.show_home()

    def update_osd(self):
        """Im Vollbild: Leiste bei Mausbewegung zeigen, nach 5 Sekunden ausblenden."""
        mouse = self.winfo_pointerxy()
        shown = self.osd.state() != "withdrawn"
        over = shown and mouse[1] >= self.osd.winfo_rooty()
        c = self.full_controls
        if mouse != self.mouse or over or self.paused or c.timeline.dragging or c.loudness.dragging:
            self.mouse, self.moved_at = mouse, time.monotonic()
        wanted = time.monotonic() - self.moved_at < 5
        active = self.state() != "iconic" and bool(str(self.tk.call("focus", "-displayof", ".")))
        if wanted and active:
            self.show_osd()
        elif shown:
            self.hide_osd()
        self.video.config(cursor="" if wanted else "none")

    def tick(self):
        self.ticks += 1
        self.watch()
        if self.ticks % 40 == 0:
            self.draw_clock()
            if self.playing:
                self.remember(self.playing, self.good, self.duration)
        if self.full:
            self.update_osd()
        self.after(250, self.tick)

    # ------------------------------------------------------------ Updates
    def check_update(self):
        def work():
            with urlopen(UPDATE + "version_pc.json", timeout=15) as response:
                return json.load(response)

        def done(info):
            if int(info.get("version", 0)) > VERSION and messagebox.askyesno(
                    "Update verfügbar", "Ein Update ist verfügbar. Jetzt installieren?"):
                self.install_update()

        self.background(work, done, quiet=True)

    def install_update(self):
        def work():
            with urlopen(UPDATE + "pc/iptv_player.py", timeout=60) as response:
                code = response.read().decode("utf-8")
            compile(code, "update", "exec")  # nur vollständige Dateien übernehmen
            UPDATE_FILE.parent.mkdir(exist_ok=True)
            temp = UPDATE_FILE.with_suffix(".neu")
            temp.write_text(code, encoding="utf-8")
            temp.replace(UPDATE_FILE)

        def done(_):
            messagebox.showinfo("Update", "Das Update ist geladen. KuzansIPTV startet jetzt neu.")
            self.leave_video()
            command = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, sys.argv[0]]
            subprocess.Popen(command, env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"})
            self.destroy()

        def failed():
            messagebox.showerror("Update", "Das Update konnte nicht geladen werden. Versuch es später noch einmal.")

        def run():
            try:
                work()
                self.jobs.put(lambda: done(None))
            except Exception:
                self.jobs.put(failed)

        threading.Thread(target=run, daemon=True).start()

    def close(self):
        self.stop()
        self.destroy()


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
