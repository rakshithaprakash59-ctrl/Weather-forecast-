import tkinter as tk
from tkinter import ttk, messagebox
import requests
from PIL import Image, ImageTk, ImageFilter
from datetime import datetime
from io import BytesIO
import threading

API_KEY = "73fe6bf6e8c19f2e2d0af56e26bc875d"   # <-- put your key here
DEFAULT_CITY = "London"

# ---------- THEMES ----------
THEMES = {
    "dark": {
        "bg": "#0f172a", "card": "#1e293b", "fg": "#f1f5f9",
        "muted": "#94a3b8", "accent": "#38bdf8", "entry": "#334155",
        "bg_img": "https://images.unsplash.com/photo-1502082553048-f009c37129b9?w=1200"
    },
    "light": {
        "bg": "#e0f2fe", "card": "#ffffff", "fg": "#0f172a",
        "muted": "#475569", "accent": "#0284c7", "entry": "#f1f5f9",
        "bg_img": "https://images.unsplash.com/photo-1601297183305-6df142704ea2?w=1200"
    },
}

class WeatherApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Weather Forecast")
        self.root.geometry("900x600")
        self.root.minsize(800, 550)
        self.mode = "dark"
        self.icon_frames = []
        self.icon_index = 0
        self.bg_photo = None

        self.canvas = tk.Canvas(root, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.draw_background())

        self.build_ui()
        self.apply_theme()
        self.update_clock()
        self.fetch_weather(DEFAULT_CITY)

    # ---------- UI ----------
    def build_ui(self):
        self.container = tk.Frame(self.canvas, bd=0)
        self.canvas.create_window(0, 0, anchor="nw", window=self.container,
                                  width=self.root.winfo_screenwidth(),
                                  height=self.root.winfo_screenheight())

        # Top bar
        top = tk.Frame(self.container)
        top.pack(fill="x", padx=30, pady=20)
        self.top = top

        self.title_lbl = tk.Label(top, text="⛅  Weather Dashboard",
                                  font=("Segoe UI", 20, "bold"))
        self.title_lbl.pack(side="left")

        self.mode_btn = tk.Button(top, text="🌙 Dark", command=self.toggle_mode,
                                  bd=0, cursor="hand2", font=("Segoe UI", 11, "bold"),
                                  padx=14, pady=6)
        self.mode_btn.pack(side="right")

        # Search
        search = tk.Frame(self.container)
        search.pack(padx=30, pady=(0, 15), fill="x")
        self.search_frame = search

        self.entry = tk.Entry(search, font=("Segoe UI", 13), bd=0, relief="flat")
        self.entry.insert(0, DEFAULT_CITY)
        self.entry.pack(side="left", ipady=10, ipadx=12, fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.on_search())

        self.search_btn = tk.Button(search, text="Search", command=self.on_search,
                                    bd=0, cursor="hand2", font=("Segoe UI", 11, "bold"),
                                    padx=20, pady=8)
        self.search_btn.pack(side="left", padx=(10, 0))

        # Main card
        self.card = tk.Frame(self.container, bd=0)
        self.card.pack(padx=30, pady=10, fill="both", expand=True)

        # Left: main weather
        left = tk.Frame(self.card)
        left.pack(side="left", fill="both", expand=True, padx=30, pady=25)
        self.left = left

        self.city_lbl = tk.Label(left, text="—", font=("Segoe UI", 22, "bold"))
        self.city_lbl.pack(anchor="w")

        self.datetime_lbl = tk.Label(left, text="", font=("Segoe UI", 11))
        self.datetime_lbl.pack(anchor="w", pady=(2, 20))

        self.icon_lbl = tk.Label(left)
        self.icon_lbl.pack(anchor="w")

        self.temp_lbl = tk.Label(left, text="--°", font=("Segoe UI", 60, "bold"))
        self.temp_lbl.pack(anchor="w")

        self.desc_lbl = tk.Label(left, text="—", font=("Segoe UI", 14))
        self.desc_lbl.pack(anchor="w")

        # Right: stats grid
        right = tk.Frame(self.card)
        right.pack(side="right", fill="both", expand=True, padx=30, pady=25)
        self.right = right

        self.stats = {}
        for i, (key, label, icon) in enumerate([
            ("humidity", "Humidity", "💧"),
            ("wind", "Wind", "🌬️"),
            ("feels", "Feels Like", "🌡️"),
            ("pressure", "Pressure", "📊"),
            ("visibility", "Visibility", "👁️"),
            ("sunset", "Sunset", "🌇"),
        ]):
            f = tk.Frame(right, bd=0)
            f.grid(row=i // 2, column=i % 2, sticky="nsew", padx=8, pady=8)
            right.grid_columnconfigure(i % 2, weight=1)
            right.grid_rowconfigure(i // 2, weight=1)

            tk.Label(f, text=icon, font=("Segoe UI", 22)).pack(anchor="w", padx=15, pady=(12, 0))
            tk.Label(f, text=label, font=("Segoe UI", 10)).pack(anchor="w", padx=15)
            val = tk.Label(f, text="—", font=("Segoe UI", 16, "bold"))
            val.pack(anchor="w", padx=15, pady=(0, 12))
            self.stats[key] = (f, val)

    # ---------- THEME ----------
    def apply_theme(self):
        t = THEMES[self.mode]
        self.root.configure(bg=t["bg"])
        self.canvas.configure(bg=t["bg"])
        self.container.configure(bg=t["bg"])
        for w in (self.top, self.search_frame):
            w.configure(bg=t["bg"])
        self.title_lbl.configure(bg=t["bg"], fg=t["fg"])
        self.mode_btn.configure(bg=t["accent"], fg="#fff",
                                text="☀️ Light" if self.mode == "dark" else "🌙 Dark",
                                activebackground=t["accent"])
        self.entry.configure(bg=t["entry"], fg=t["fg"], insertbackground=t["fg"])
        self.search_btn.configure(bg=t["accent"], fg="#fff", activebackground=t["accent"])

        self.card.configure(bg=t["card"])
        self.left.configure(bg=t["card"])
        self.right.configure(bg=t["card"])
        for lbl in (self.city_lbl, self.temp_lbl, self.desc_lbl, self.icon_lbl):
            lbl.configure(bg=t["card"], fg=t["fg"])
        self.datetime_lbl.configure(bg=t["card"], fg=t["muted"])

        for key, (f, val) in self.stats.items():
            f.configure(bg=t["bg"])
            for child in f.winfo_children():
                child.configure(bg=t["bg"], fg=t["fg"] if child is val else t["muted"])

        threading.Thread(target=self.load_background, daemon=True).start()

    def toggle_mode(self):
        self.mode = "light" if self.mode == "dark" else "dark"
        self.apply_theme()

    # ---------- BACKGROUND ----------
    def load_background(self):
        try:
            r = requests.get(THEMES[self.mode]["bg_img"], timeout=10)
            self.bg_src = Image.open(BytesIO(r.content))
            self.root.after(0, self.draw_background)
        except Exception as e:
            print("bg load failed:", e)

    def draw_background(self):
        if not hasattr(self, "bg_src"):
            return
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 10 or h < 10:
            return
        img = self.bg_src.resize((w, h)).filter(ImageFilter.GaussianBlur(4))
        overlay = Image.new("RGBA", (w, h),
                            (15, 23, 42, 160) if self.mode == "dark" else (224, 242, 254, 140))
        img = img.convert("RGBA")
        img.alpha_composite(overlay)
        self.bg_photo = ImageTk.PhotoImage(img)
        self.canvas.delete("bg")
        self.canvas.create_image(0, 0, image=self.bg_photo, anchor="nw", tags="bg")
        self.canvas.tag_lower("bg")
        # keep container sized to canvas
        self.canvas.itemconfigure("all")
        self.canvas.coords(self.canvas.find_withtag("all")[-1], 0, 0)
        self.canvas.itemconfig(self.canvas.find_all()[-1], width=w, height=h)

    # ---------- CLOCK ----------
    def update_clock(self):
        now = datetime.now().strftime("%A, %d %B %Y  •  %H:%M:%S")
        self.datetime_lbl.configure(text=now)
        self.root.after(1000, self.update_clock)

    # ---------- WEATHER ----------
    def on_search(self):
        city = self.entry.get().strip()
        if city:
            self.fetch_weather(city)

    def fetch_weather(self, city):
        threading.Thread(target=self._fetch, args=(city,), daemon=True).start()

    def _fetch(self, city):
        try:
            url = "https://api.openweathermap.org/data/2.5/weather"
            r = requests.get(url, params={"q": city, "appid": API_KEY, "units": "metric"}, timeout=10)
            data = r.json()
            if data.get("cod") != 200:
                self.root.after(0, lambda: messagebox.showerror("Error", data.get("message", "Unknown error")))
                return
            self.root.after(0, lambda: self.update_ui(data))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))

    def update_ui(self, d):
        self.city_lbl.config(text=f"{d['name']}, {d['sys']['country']}")
        self.temp_lbl.config(text=f"{round(d['main']['temp'])}°C")
        self.desc_lbl.config(text=d['weather'][0]['description'].title())
        self.stats["humidity"][1].config(text=f"{d['main']['humidity']}%")
        self.stats["wind"][1].config(text=f"{d['wind']['speed']} m/s")
        self.stats["feels"][1].config(text=f"{round(d['main']['feels_like'])}°C")
        self.stats["pressure"][1].config(text=f"{d['main']['pressure']} hPa")
        self.stats["visibility"][1].config(text=f"{d.get('visibility',0)/1000:.1f} km")
        self.stats["sunset"][1].config(
            text=datetime.fromtimestamp(d['sys']['sunset']).strftime("%H:%M"))
        self.load_icon(d['weather'][0]['icon'])

    # ---------- ANIMATED ICON ----------
    def load_icon(self, code):
        def worker():
            try:
                url = f"https://openweathermap.org/img/wn/{code}@4x.png"
                img = Image.open(BytesIO(requests.get(url, timeout=10).content)).convert("RGBA")
                img = img.resize((130, 130))
                # build "breathing" animation frames
                self.icon_frames = []
                for scale in (1.0, 1.05, 1.1, 1.05, 1.0, 0.95, 0.9, 0.95):
                    s = int(130 * scale)
                    frame = img.resize((s, s))
                    canvas = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
                    canvas.paste(frame, ((150 - s) // 2, (150 - s) // 2), frame)
                    self.icon_frames.append(ImageTk.PhotoImage(canvas))
                self.icon_index = 0
                self.animate_icon()
            except Exception as e:
                print("icon err:", e)
        threading.Thread(target=worker, daemon=True).start()

    def animate_icon(self):
        if not self.icon_frames:
            return
        self.icon_lbl.config(image=self.icon_frames[self.icon_index])
        self.icon_index = (self.icon_index + 1) % len(self.icon_frames)
        self.root.after(120, self.animate_icon)


if __name__ == "__main__":
    root = tk.Tk()
    WeatherApp(root)
    root.mainloop()
