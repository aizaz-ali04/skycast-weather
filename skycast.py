import tkinter as tk
from tkinter import font as tkfont
import threading
import os
import requests
from datetime import datetime
from collections import defaultdict

# Get your own key from https://openweathermap.org/api and set it as an
# environment variable before running:
#   Windows (cmd):   set OWM_API_KEY=your_key_here
#   Windows (ps):    $env:OWM_API_KEY="your_key_here"
#   Linux/Mac:       export OWM_API_KEY=your_key_here
OWM_API_KEY = os.getenv("OWM_API_KEY", "")

BG_DARK      = "#0D1B2A"
BG_CARD      = "#152032"
BG_CARD2     = "#1C2E42"
BG_INPUT     = "#0F2336"
ACCENT_BLUE  = "#4FC3F7"
ACCENT_TEAL  = "#26C6DA"
ACCENT_AMBER = "#FFB74D"
TEXT_PRIMARY = "#E8F4FD"
TEXT_MUTED   = "#7FA8C9"
GREEN_OK     = "#66BB6A"
RED_WARN     = "#EF5350"

# Windows only renders colored emoji properly with this font
EMOJI_FONT    = ("Segoe UI Emoji", 14)
EMOJI_FONT_SM = ("Segoe UI Emoji", 11)

QUICK_CITIES = [
    ("🇵🇰", "Islamabad",   33.7294,  73.0931),
    ("🇵🇰", "Karachi",     24.8608,  67.0104),
    ("🇬🇧", "London",      51.5074,  -0.1278),
    ("🇺🇸", "New York",    40.7128, -74.0060),
    ("🇯🇵", "Tokyo",       35.6762, 139.6503),
    ("🇦🇪", "Dubai",       25.2048,  55.2708),
    ("🇫🇷", "Paris",       48.8566,   2.3522),
    ("🇦🇺", "Sydney",     -33.8688, 151.2093),
]

OWM_ICON_MAP = {
    "01": ("Clear Sky",        "☀️",  ACCENT_AMBER),
    "02": ("Few Clouds",       "🌤️", ACCENT_AMBER),
    "03": ("Scattered Clouds", "⛅",  TEXT_MUTED),
    "04": ("Broken Clouds",    "☁️",  TEXT_MUTED),
    "09": ("Shower Rain",      "🌧️", ACCENT_BLUE),
    "10": ("Rain",             "🌦️", ACCENT_BLUE),
    "11": ("Thunderstorm",     "⛈️",  RED_WARN),
    "13": ("Snow",             "❄️",  "#B0E0E6"),
    "50": ("Mist / Fog",       "🌫️", TEXT_MUTED),
}

def owm_info(icon_code):
    return OWM_ICON_MAP.get(icon_code[:2], ("Unknown", "🌡️", TEXT_MUTED))

def wind_compass(deg):
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return dirs[round(deg / 45) % 8]

def mps_to_kmh(mps):
    return round(mps * 3.6, 1)

def uv_label(uv):
    if uv < 3:    return ("Low",       GREEN_OK)
    elif uv < 6:  return ("Moderate",  ACCENT_AMBER)
    elif uv < 8:  return ("High",      "#FFA726")
    elif uv < 11: return ("Very High", RED_WARN)
    else:         return ("Extreme",   "#B71C1C")

def heat_label(temp):
    if temp < 0:    return "🥶 Freezing"
    elif temp < 10: return "🧊 Very Cold"
    elif temp < 20: return "🌬️ Cool"
    elif temp < 30: return "😊 Pleasant"
    elif temp < 38: return "🌡️ Hot"
    else:           return "🔥 Very Hot"


def geocode_city(city_name):
    # using Open-Meteo's free geocoding endpoint, no key needed here
    resp = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city_name, "count": 6, "language": "en", "format": "json"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json().get("results", [])

def fetch_current(lat, lon):
    resp = requests.get(
        "https://api.openweathermap.org/data/2.5/weather",
        params={"lat": lat, "lon": lon, "appid": OWM_API_KEY, "units": "metric"},
        timeout=12,
    )
    resp.raise_for_status()
    return resp.json()

def fetch_forecast(lat, lon):
    resp = requests.get(
        "https://api.openweathermap.org/data/2.5/forecast",
        params={"lat": lat, "lon": lon, "appid": OWM_API_KEY, "units": "metric"},
        timeout=12,
    )
    resp.raise_for_status()
    return resp.json()

def fetch_uv(lat, lon):
    try:
        resp = requests.get(
            "https://api.openweathermap.org/data/2.5/uvi",
            params={"lat": lat, "lon": lon, "appid": OWM_API_KEY},
            timeout=8,
        )
        resp.raise_for_status()
        return resp.json().get("value", 0)
    except Exception:
        return 0

def fetch_all(lat, lon):
    # kick off all three requests together instead of waiting on them one by one
    results = {}
    errors  = {}

    def _cur():
        try:    results["cur"] = fetch_current(lat, lon)
        except Exception as e: errors["cur"] = str(e)

    def _fc():
        try:    results["fc"] = fetch_forecast(lat, lon)
        except Exception as e: errors["fc"] = str(e)

    def _uv():
        results["uv"] = fetch_uv(lat, lon)

    threads = [threading.Thread(target=f) for f in (_cur, _fc, _uv)]
    for t in threads: t.start()
    for t in threads: t.join()

    if "cur" not in results:
        raise RuntimeError(f"Current weather failed: {errors.get('cur', 'unknown error')}")
    if "fc" not in results:
        raise RuntimeError(f"Forecast failed: {errors.get('fc', 'unknown error')}")

    return results["cur"], results["fc"], results.get("uv", 0)

def parse_daily(fc_data):
    # OWM's free forecast endpoint gives 3-hour slots, so group them by day
    days = defaultdict(lambda: {
        "highs": [], "lows": [], "icons": [], "descs": [],
        "pop": [], "wind": [], "rain": 0.0,
    })
    for item in fc_data["list"]:
        date = item["dt_txt"][:10]
        d = days[date]
        d["highs"].append(item["main"]["temp_max"])
        d["lows"].append(item["main"]["temp_min"])
        d["icons"].append(item["weather"][0]["icon"])
        d["descs"].append(item["weather"][0]["description"].title())
        d["pop"].append(item.get("pop", 0) * 100)
        d["wind"].append(mps_to_kmh(item["wind"]["speed"]))
        d["rain"] += item.get("rain", {}).get("3h", 0)

    result = []
    for date_str, d in sorted(days.items()):
        icon = max(set(d["icons"]), key=d["icons"].count)
        desc, emoji, color = owm_info(icon)
        result.append({
            "date":      date_str,
            "high":      round(max(d["highs"]), 1),
            "low":       round(min(d["lows"]),  1),
            "icon":      icon,
            "emoji":     emoji,
            "color":     color,
            "desc":      desc,
            "rain_prob": round(max(d["pop"])),
            "wind_max":  round(max(d["wind"]), 1),
            "rain_sum":  round(d["rain"], 1),
        })
    return result[:5]


def make_card(parent, bg=BG_CARD, padx=14, pady=12, **kw):
    return tk.Frame(parent, bg=bg, relief="flat", bd=0, padx=padx, pady=pady, **kw)

def section_title(parent, text):
    tk.Label(parent, text=text, font=("Segoe UI", 8, "bold"),
             fg=TEXT_MUTED, bg=parent["bg"]).pack(anchor="w")
    tk.Frame(parent, bg=ACCENT_BLUE, height=1).pack(fill="x", pady=(2, 8))

def emoji_label(parent, emoji_text, font=None, fg=TEXT_PRIMARY, bg=BG_CARD, **kw):
    f = font or EMOJI_FONT
    return tk.Label(parent, text=emoji_text, font=f, fg=fg, bg=bg, **kw)


class SkyCastApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🌍 SkyCast")
        self.geometry("1020x860")
        self.minsize(900, 700)
        self.configure(bg=BG_DARK)

        self._cache        = {}
        self._active_city  = None
        self._search_after = None

        self._build_ui()

        if not OWM_API_KEY:
            self.after(300, lambda: self._show_error(
                "No API key found. Set the OWM_API_KEY environment variable "
                "with your OpenWeatherMap key and restart the app."
            ))
            return

        default = QUICK_CITIES[0]
        self.after(300, lambda: self._load_city(
            default[1], default[2], default[3], f"{default[0]} {default[1]}"
        ))

    def _build_ui(self):
        top = tk.Frame(self, bg=BG_CARD, pady=10)
        top.pack(fill="x")
        tk.Label(top, text="  🌍 SkyCast",
                 font=("Segoe UI Emoji", 13, "bold"),
                 fg=ACCENT_BLUE, bg=BG_CARD).pack(side="left", padx=18)
        self._status_lbl = tk.Label(top, text="",
                 font=("Segoe UI", 8), fg=TEXT_MUTED, bg=BG_CARD)
        self._status_lbl.pack(side="right", padx=18)

        search_row = tk.Frame(self, bg=BG_DARK, pady=10)
        search_row.pack(fill="x", padx=18)
        tk.Label(search_row, text="🔍", font=("Segoe UI Emoji", 11),
                 bg=BG_DARK, fg=TEXT_MUTED).pack(side="left", padx=(0, 6))
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", self._on_search_type)
        self._search_entry = tk.Entry(
            search_row, textvariable=self._search_var,
            font=("Segoe UI", 11), fg=TEXT_PRIMARY, bg=BG_INPUT,
            insertbackground=ACCENT_BLUE, relief="flat", bd=0,
        )
        self._search_entry.pack(side="left", fill="x", expand=True, ipady=8, padx=(0, 8))
        self._search_entry.bind("<Return>", lambda e: self._do_search())
        self._search_entry.bind("<Escape>", lambda e: self._hide_dropdown())
        tk.Button(
            search_row, text="Search",
            font=("Segoe UI", 9, "bold"), fg=BG_DARK, bg=ACCENT_BLUE,
            activebackground=ACCENT_TEAL, relief="flat", bd=0,
            padx=14, pady=6, cursor="hand2", command=self._do_search,
        ).pack(side="left")
        tk.Button(
            search_row, text="↻ Refresh", font=("Segoe UI Emoji", 9),
            fg=ACCENT_TEAL, bg=BG_DARK, relief="flat", bd=0,
            padx=8, cursor="hand2", command=self._refresh,
        ).pack(side="left", padx=(6, 0))

        self._dropdown_frame = tk.Frame(self, bg=BG_CARD2, bd=0)
        self._dropdown_lb = tk.Listbox(
            self._dropdown_frame, font=("Segoe UI", 10),
            fg=TEXT_PRIMARY, bg=BG_CARD2,
            selectbackground=ACCENT_BLUE, selectforeground=BG_DARK,
            relief="flat", bd=0, activestyle="none", height=6,
        )
        self._dropdown_lb.pack(fill="both", expand=True)
        self._dropdown_lb.bind("<<ListboxSelect>>", self._on_dropdown_select)
        self._search_results = []

        quick_row = tk.Frame(self, bg=BG_DARK, pady=4)
        quick_row.pack(fill="x", padx=18)
        tk.Label(quick_row, text="Quick:", font=("Segoe UI", 8),
                 fg=TEXT_MUTED, bg=BG_DARK).pack(side="left", padx=(0, 8))
        for flag, name, lat, lon in QUICK_CITIES:
            btn = tk.Button(
                quick_row, text=f"{flag} {name}",
                font=("Segoe UI Emoji", 8), fg=TEXT_MUTED, bg=BG_CARD2,
                activebackground=ACCENT_BLUE, activeforeground=BG_DARK,
                relief="flat", bd=0, padx=8, pady=4, cursor="hand2",
            )
            btn.config(command=lambda n=name, la=lat, lo=lon, f=flag:
                       self._load_city(n, la, lo, f"{f} {n}"))
            btn.pack(side="left", padx=(0, 4))

        self._canvas = tk.Canvas(self, bg=BG_DARK, highlightthickness=0)
        self._scrollbar = tk.Scrollbar(self, orient="vertical", command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=self._scrollbar.set)
        self._scrollbar.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True, padx=(18, 0), pady=(6, 12))
        self._content = tk.Frame(self._canvas, bg=BG_DARK)
        self._canvas_window = self._canvas.create_window((0, 0), window=self._content, anchor="nw")
        self._content.bind("<Configure>", lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all")))
        self._canvas.bind("<Configure>", lambda e: self._canvas.itemconfig(self._canvas_window, width=e.width))
        self._canvas.bind_all("<MouseWheel>", lambda e: self._canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        self._show_placeholder()

    def _on_search_type(self, *_):
        if self._search_after:
            self.after_cancel(self._search_after)
        if len(self._search_var.get().strip()) >= 2:
            self._search_after = self.after(500, self._autocomplete)
        else:
            self._hide_dropdown()

    def _autocomplete(self):
        query = self._search_var.get().strip()
        if query:
            threading.Thread(target=self._geocode_thread, args=(query,), daemon=True).start()

    def _geocode_thread(self, query):
        try:
            results = geocode_city(query)
            self.after(0, lambda: self._show_dropdown(results))
        except Exception:
            pass

    def _show_dropdown(self, results):
        self._search_results = results
        self._dropdown_lb.delete(0, tk.END)
        if not results:
            self._hide_dropdown()
            return
        for r in results:
            country = r.get("country", "")
            admin1  = r.get("admin1", "")
            loc = r["name"]
            if admin1:  loc += f", {admin1}"
            if country: loc += f"  — {country}"
            self._dropdown_lb.insert(tk.END, f"  📍 {loc}")
        self._dropdown_frame.place(x=18, y=90, width=self.winfo_width() - 36)
        self._dropdown_frame.lift()

    def _hide_dropdown(self):
        self._dropdown_frame.place_forget()

    def _on_dropdown_select(self, event):
        sel = self._dropdown_lb.curselection()
        if not sel:
            return
        r = self._search_results[sel[0]]
        lat, lon = r["latitude"], r["longitude"]
        name     = r["name"]
        country  = r.get("country", "")
        display  = f"{name}, {country}" if country else name
        self._hide_dropdown()
        self._search_var.set("")
        self._load_city(name, lat, lon, display, country=country)

    def _do_search(self):
        query = self._search_var.get().strip()
        if not query:
            return
        self._hide_dropdown()
        self._show_loading(f"Searching for '{query}'...")
        threading.Thread(target=self._search_thread, args=(query,), daemon=True).start()

    def _search_thread(self, query):
        try:
            results = geocode_city(query)
            if results:
                r = results[0]
                lat, lon = r["latitude"], r["longitude"]
                name     = r["name"]
                country  = r.get("country", "")
                display  = f"{name}, {country}" if country else name
                self.after(0, lambda: (
                    self._search_var.set(""),
                    self._load_city(name, lat, lon, display, country=country)
                ))
            else:
                self.after(0, lambda: self._show_error(f"No results found for '{query}'."))
        except Exception as e:
            self.after(0, lambda: self._show_error(str(e)))

    def _load_city(self, name, lat, lon, display_name, country=""):
        self._active_city = {"name": name, "lat": lat, "lon": lon,
                             "display": display_name, "country": country}
        cache_key = (round(lat, 3), round(lon, 3))
        if cache_key in self._cache:
            cur, fc_days, uv = self._cache[cache_key]
            self._render(self._active_city, cur, fc_days, uv)
            return
        self._show_loading(f"Loading weather for {display_name}...")
        threading.Thread(target=self._fetch_thread,
                         args=(name, lat, lon, display_name, country), daemon=True).start()

    def _fetch_thread(self, name, lat, lon, display_name, country):
        try:
            cur_raw, fc_raw, uv = fetch_all(lat, lon)
            fc_days = parse_daily(fc_raw)
            cache_key = (round(lat, 3), round(lon, 3))
            self._cache[cache_key] = (cur_raw, fc_days, uv)
            city_info = {"name": name, "lat": lat, "lon": lon,
                         "display": display_name, "country": country}
            self.after(0, lambda: self._render(city_info, cur_raw, fc_days, uv))
        except Exception as e:
            self.after(0, lambda: self._show_error(str(e)))

    def _refresh(self):
        if self._active_city:
            key = (round(self._active_city["lat"], 3), round(self._active_city["lon"], 3))
            self._cache.pop(key, None)
            c = self._active_city
            self._load_city(c["name"], c["lat"], c["lon"], c["display"], c.get("country", ""))

    def _clear(self):
        for w in self._content.winfo_children():
            w.destroy()
        self._canvas.yview_moveto(0)

    def _show_placeholder(self):
        self._clear()
        tk.Label(self._content, text="🌍",
                 font=("Segoe UI Emoji", 48), fg=ACCENT_BLUE, bg=BG_DARK).pack(pady=(50, 8))
        tk.Label(self._content, text="SkyCast",
                 font=("Segoe UI", 22, "bold"), fg=ACCENT_BLUE, bg=BG_DARK).pack()
        tk.Label(self._content, text="Search for any city to get started",
                 font=("Segoe UI", 11), fg=TEXT_MUTED, bg=BG_DARK).pack(pady=(6, 0))

    def _show_loading(self, msg="Fetching weather data..."):
        self._clear()
        tk.Label(self._content, text="⏳",
                 font=("Segoe UI Emoji", 36), fg=ACCENT_TEAL, bg=BG_DARK).pack(pady=(70, 6))
        tk.Label(self._content, text=msg, font=("Segoe UI", 11),
                 fg=TEXT_MUTED, bg=BG_DARK).pack()
        self._status_lbl.config(text="⏳ Loading...")

    def _show_error(self, msg):
        self._clear()
        tk.Label(self._content, text="⚠️",
                 font=("Segoe UI Emoji", 36), fg=RED_WARN, bg=BG_DARK).pack(pady=(70, 6))
        tk.Label(self._content, text="Could not load weather",
                 font=("Segoe UI", 13, "bold"), fg=RED_WARN, bg=BG_DARK).pack()
        tk.Label(self._content, text=msg, font=("Segoe UI", 9),
                 fg=TEXT_MUTED, bg=BG_DARK, wraplength=500).pack(pady=(4, 0))
        self._status_lbl.config(text="⚠️ Error")

    def _render(self, city_info, cur, fc_days, uv):
        self._clear()
        tz_offset = cur.get("timezone", 0)
        local_dt  = datetime.utcfromtimestamp(cur["dt"] + tz_offset)
        tz_hours, tz_rem = divmod(abs(tz_offset), 3600)
        tz_mins = tz_rem // 60
        tz_sign = "+" if tz_offset >= 0 else "-"
        tz_str  = f"UTC{tz_sign}{tz_hours}" + (f":{tz_mins:02d}" if tz_mins else "")
        ts = local_dt.strftime(f"%I:%M %p  %d %b %Y  ({tz_str})")
        self._status_lbl.config(text=f"📍 {city_info['display']}  |  {ts}")

        row1 = tk.Frame(self._content, bg=BG_DARK)
        row1.pack(fill="x", pady=(0, 10))
        self._hero_card(row1, city_info, cur, uv, fc_days)
        self._stat_grid(row1, cur, uv)

        self._forecast_strip(self._content, fc_days)

        row3 = tk.Frame(self._content, bg=BG_DARK)
        row3.pack(fill="x", pady=(0, 6))
        self._sun_card(row3, cur, tz_offset, tz_str)
        self._tips_card(row3, cur, fc_days, uv)

    def _hero_card(self, parent, city_info, cur, uv, fc_days):
        card = make_card(parent, bg=BG_CARD)
        card.pack(side="left", fill="both", expand=True, padx=(0, 8))

        temp  = round(cur["main"]["temp"], 1)
        feels = round(cur["main"]["feels_like"], 1)
        icon  = cur["weather"][0]["icon"]
        desc, emoji, color = owm_info(icon)
        desc  = cur["weather"][0]["description"].title()
        today_high = fc_days[0]["high"] if fc_days else "--"
        today_low  = fc_days[0]["low"]  if fc_days else "--"

        tk.Label(card, text=emoji, font=("Segoe UI Emoji", 32),
                 fg=color, bg=BG_CARD).pack(pady=(6, 2))

        tk.Label(card, text=city_info["display"],
                 font=("Segoe UI", 13, "bold"), fg=ACCENT_BLUE, bg=BG_CARD).pack()
        if city_info.get("country"):
            tk.Label(card, text=city_info["country"],
                     font=("Segoe UI", 8), fg=TEXT_MUTED, bg=BG_CARD).pack()

        tk.Label(card, text=f"{temp}°C",
                 font=("Segoe UI", 36, "bold"), fg=TEXT_PRIMARY, bg=BG_CARD).pack()
        tk.Label(card, text=desc,
                 font=("Segoe UI", 11), fg=TEXT_MUTED, bg=BG_CARD).pack()

        tk.Label(card, text=f"Feels like {feels}°C  |  {heat_label(temp)}",
                 font=("Segoe UI Emoji", 9), fg=TEXT_MUTED, bg=BG_CARD).pack(pady=(2, 2))
        tk.Label(card, text=f"🔺 {today_high}°C    🔻 {today_low}°C",
                 font=("Segoe UI Emoji", 9, "bold"), fg=ACCENT_AMBER, bg=BG_CARD).pack(pady=(0, 4))
        tk.Label(card, text=f"📡 Station: {cur.get('name', '')}",
                 font=("Segoe UI Emoji", 7), fg=GREEN_OK, bg=BG_CARD).pack()

    def _stat_grid(self, parent, cur, uv):
        grid = make_card(parent, bg=BG_CARD2)
        grid.pack(side="left", fill="both")

        wind_speed = mps_to_kmh(cur["wind"].get("speed", 0))
        wind_dir   = cur["wind"].get("deg", 0)
        humidity   = cur["main"]["humidity"]
        pressure   = cur["main"]["pressure"]
        visibility = round(cur.get("visibility", 0) / 1000, 1)
        clouds     = cur["clouds"]["all"]
        precip     = round(cur.get("rain", {}).get("1h", 0), 1)
        uv_text, _ = uv_label(uv)
        day_night  = "☀️ Day" if cur["weather"][0]["icon"].endswith("d") else "🌙 Night"

        stats = [
            ("💧 Humidity",    f"{humidity}%"),
            ("💨 Wind",        f"{wind_speed} km/h {wind_compass(wind_dir)}"),
            ("🔵 Pressure",    f"{pressure} hPa"),
            ("🌧️ Precip. 1h", f"{precip} mm"),
            ("☀️ UV Index",   f"{uv} — {uv_text}"),
            ("☁️ Cloud Cover", f"{clouds}%"),
            ("👁️ Visibility",  f"{visibility} km"),
            (day_night,         ""),
        ]
        for i, (label_txt, val_txt) in enumerate(stats):
            r, c = divmod(i, 2)
            cell = tk.Frame(grid, bg=BG_CARD2, padx=14, pady=8)
            cell.grid(row=r, column=c, sticky="nsew", padx=2, pady=2)
            grid.columnconfigure(c, weight=1)
            tk.Label(cell, text=label_txt, font=("Segoe UI Emoji", 8),
                     fg=TEXT_MUTED, bg=BG_CARD2).pack(anchor="w")
            if val_txt:
                tk.Label(cell, text=val_txt, font=("Segoe UI", 11, "bold"),
                         fg=TEXT_PRIMARY, bg=BG_CARD2).pack(anchor="w")

    def _forecast_strip(self, parent, fc_days):
        section = make_card(parent, bg=BG_CARD, padx=14, pady=10)
        section.pack(fill="x", pady=(0, 10))
        section_title(section, "📅  5-DAY FORECAST")

        strip = tk.Frame(section, bg=BG_CARD)
        strip.pack(fill="x")

        for day in fc_days:
            col = tk.Frame(strip, bg=BG_CARD2, padx=10, pady=12)
            col.pack(side="left", fill="both", expand=True, padx=3)

            try:
                dt = datetime.strptime(day["date"], "%Y-%m-%d")
                day_str  = dt.strftime("%a")
                date_str = dt.strftime("%d %b")
            except Exception:
                day_str, date_str = day["date"], ""

            tk.Label(col, text=day_str,  font=("Segoe UI", 10, "bold"),
                     fg=ACCENT_BLUE, bg=BG_CARD2).pack()
            tk.Label(col, text=date_str, font=("Segoe UI", 8),
                     fg=TEXT_MUTED, bg=BG_CARD2).pack()

            tk.Label(col, text=day["emoji"], font=("Segoe UI Emoji", 20),
                     fg=day["color"], bg=BG_CARD2).pack(pady=6)
            tk.Label(col, text=day["desc"], font=("Segoe UI", 8),
                     fg=TEXT_MUTED, bg=BG_CARD2).pack()

            tk.Frame(col, bg=BG_CARD, height=1).pack(fill="x", pady=4)
            tk.Label(col, text=f"🔺 {day['high']}°C", font=("Segoe UI Emoji", 10, "bold"),
                     fg=ACCENT_AMBER, bg=BG_CARD2).pack()
            tk.Label(col, text=f"🔻 {day['low']}°C",  font=("Segoe UI Emoji", 9),
                     fg=TEXT_MUTED, bg=BG_CARD2).pack()
            tk.Frame(col, bg=BG_CARD, height=1).pack(fill="x", pady=4)

            rain_color = ACCENT_BLUE if day["rain_prob"] >= 50 else TEXT_MUTED
            tk.Label(col, text=f"🌧️ {int(day['rain_prob'])}%", font=("Segoe UI Emoji", 8, "bold"),
                     fg=rain_color, bg=BG_CARD2).pack()
            tk.Label(col, text=f"Total: {day['rain_sum']} mm", font=("Segoe UI", 8),
                     fg=TEXT_MUTED, bg=BG_CARD2).pack()
            tk.Label(col, text=f"💨 {day['wind_max']} km/h", font=("Segoe UI Emoji", 8),
                     fg=TEXT_MUTED, bg=BG_CARD2).pack(pady=(2, 0))

    def _sun_card(self, parent, cur, tz_offset=0, tz_str="UTC"):
        card = make_card(parent, bg=BG_CARD)
        card.pack(side="left", fill="both", expand=True, padx=(0, 8))
        section_title(card, f"🌅  SUNRISE & SUNSET  ({tz_str} Local)")

        sys_data = cur.get("sys", {})
        sr = datetime.utcfromtimestamp(sys_data.get("sunrise", 0) + tz_offset).strftime("%I:%M %p")
        ss = datetime.utcfromtimestamp(sys_data.get("sunset",  0) + tz_offset).strftime("%I:%M %p")

        row = tk.Frame(card, bg=BG_CARD)
        row.pack(fill="x")
        for emoji_txt, time_str, label_txt in [("🌅", sr, f"Sunrise  {tz_str}"),
                                                ("🌇", ss, f"Sunset   {tz_str}")]:
            cell = tk.Frame(row, bg=BG_CARD, padx=16)
            cell.pack(side="left", expand=True)
            tk.Label(cell, text=emoji_txt, font=("Segoe UI Emoji", 22),
                     fg=ACCENT_AMBER, bg=BG_CARD).pack()
            tk.Label(cell, text=time_str,  font=("Segoe UI", 13, "bold"),
                     fg=ACCENT_AMBER, bg=BG_CARD).pack()
            tk.Label(cell, text=label_txt, font=("Segoe UI", 8),
                     fg=TEXT_MUTED, bg=BG_CARD).pack()

    def _tips_card(self, parent, cur, fc_days, uv):
        card = make_card(parent, bg=BG_CARD)
        card.pack(side="left", fill="both", expand=True)
        section_title(card, "💡  TODAY'S TIPS")

        temp     = cur["main"]["temp"]
        rain_p   = fc_days[0]["rain_prob"] if fc_days else 0
        wind_max = fc_days[0]["wind_max"]  if fc_days else 0
        vis      = round(cur.get("visibility", 10000) / 1000, 1)

        tips = []
        if rain_p >= 50:   tips.append(("☂️",  "High rain chance — carry an umbrella!", ACCENT_BLUE))
        if temp >= 38:     tips.append(("🚨",  "Extreme heat — stay hydrated!",         RED_WARN))
        elif temp >= 30:   tips.append(("☀️",  "Hot day — avoid peak sun hours.",       ACCENT_AMBER))
        elif temp < 0:     tips.append(("🧣",  "Freezing temps — dress in layers!",     ACCENT_TEAL))
        if uv >= 8:        tips.append(("🕶️",  "High UV — apply sunscreen!",            ACCENT_AMBER))
        if wind_max >= 40: tips.append(("💨",  "Strong winds — drive carefully.",       TEXT_MUTED))
        if vis < 1:        tips.append(("🌫️",  f"Very low visibility ({vis} km)!",      TEXT_MUTED))
        if not tips:       tips.append(("✅",  "All looks good — enjoy your day!",      GREEN_OK))

        for emoji_txt, tip_txt, color in tips:
            row = tk.Frame(card, bg=BG_CARD)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=emoji_txt, font=("Segoe UI Emoji", 12),
                     fg=color, bg=BG_CARD).pack(side="left", padx=(0, 8))
            tk.Label(row, text=tip_txt, font=("Segoe UI", 9),
                     fg=color, bg=BG_CARD, wraplength=260, justify="left").pack(side="left")


if __name__ == "__main__":
    app = SkyCastApp()
    app.mainloop()
