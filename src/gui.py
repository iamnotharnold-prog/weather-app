# src/gui.py
"""
A small Tkinter wrapper around the existing weather_client module.
Copy this file over your current gui.py and run:

    python -m src.gui          # preferred – uses package imports
or

    python src/gui.py           # works if you add an empty __init__.py in src/
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import traceback
import json

# All cities supported by the weather provider for the combobox.
CITY_CITIES = [
    "London", "New York", "Tokyo", "Paris", "Sydney",
    "Berlin", "Moscow", "Mumbai", "Toronto", "Dubai",
    "Singapore", "Seoul", "Bangkok", "Madrid", "Rome"
]

# ------------------------------------------------------------------
# 1. Make sure the parent directory is on sys.path so that
#    "src" can be imported as a package when running "python gui.py".
#    If you run via `python -m src.gui` this step is unnecessary,
#    but it keeps the script usable from any location.
# ------------------------------------------------------------------
if __name__ == "__main__":
    # Resolve the absolute path to the repo root (the directory that
    # contains the "src" folder).  This allows relative imports
    # to succeed even when launching the script directly.
    repo_root = os.path.abspath(os.path.join(__file__, ".."))
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

# ------------------------------------------------------------------
# 2. Import the weather‑client logic.
#    The function may be named differently – try a few common names.
# ------------------------------------------------------------------
try:
    # Preferred when the GUI is launched directly from src/ (for example
    # ``python src/gui.py``).
    from weather_service import fetch_weather as get_weather, c_to_f, format_temp
except ImportError:
    try:
        # Package-style launch (``python -m src.gui``) or tests that import
        # ``src.gui`` with the repository root on sys.path.
        from src.weather_service import fetch_weather as get_weather, c_to_f, format_temp
    except ImportError:
        # Last-resort compatibility with the old module name.
        try:
            from weather_client import fetch_weather as get_weather
        except ImportError as exc:
            raise ImportError(
                "Could not find a suitable weather service.\n"
                "Make sure weather_service.py (or the deprecated "
                "weather_client.py shim) defines `fetch_weather`, and that it "
                "returns a dict with keys:\n"
                "  city, temperature_c, condition, hourly_forecast\n"
                f"Traceback: {traceback.format_exc()}"
            ) from exc

# ------------------------------------------------------------------
# 3. The Tkinter UI
# ------------------------------------------------------------------
class WeatherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weather App")
        self.geometry("900x850")
        self.resizable(False, False)
        self.configure(bg="#dceefb")  # soft sky-blue window background

        # --- Widgets ----------------------------------------------------
        # Temperature unit selector (°C or °F)
        self.unit_var = tk.StringVar(value="C")
        self.unit_frame = ttk.Frame(self)
        self.unit_frame.grid(row=0, column=2, padx=10, pady=5, sticky="w")
        ttk.Radiobutton(self.unit_frame, text="°C", variable=self.unit_var, value="C").pack(side="left")
        ttk.Radiobutton(self.unit_frame, text="°F", variable=self.unit_var, value="F").pack(side="left")

        # City forecast selector (combobox) — replaces the entry field
        self.city_forecast_var = tk.StringVar()
        # Pre-fill from config if available
        self.load_config()
        ttk.Combobox(self, textvariable=self.city_forecast_var, width=15,
                      values=CITY_CITIES,
                      state="readonly",
                      font=("TkDefaultFont", 9)) \
            .grid(row=0, column=0, columnspan=2, padx=10, pady=5, sticky="we")

        # Header banner
        self.header_label = tk.Label(
            self, text="🌤️ Weather Forecast", font=("Segoe UI", 16, "bold"),
            bg="#2e86c1", fg="white", padx=12, pady=6)
        self.header_label.grid(row=1, column=0, columnspan=2, padx=10, pady=(10, 5), sticky="we")

        self.style = ttk.Style(self)
        self.style.configure("Main.TButton", background="#2e86c1", foreground="white",
                              padding=6, font=("Segoe UI", 10, "bold"))
        self.style.map("Main.TButton",
                        background=[("active", "#1b4f72")],
                        foreground=[("selected", "white")])

        btn = ttk.Button(self, text="Get Forecast", command=self.fetch_weather)
        btn.grid(row=2, column=0, columnspan=2, padx=10, pady=10)

        # Output area — monospace font so the forecast table lines up
        self.output = tk.Text(self, height=26, width=95, wrap="word",
                              bg="#f7fbff", fg="#0b3d62",
                              relief="sunken", bd=2,
                              font=("Consolas", 12))
        self.output.grid(row=3, column=0, columnspan=2, padx=10, pady=(5, 15), sticky="nsew")
        self.output.config(state=tk.DISABLED)

    def load_config(self):
        """Load ``config.json`` from the project root."""
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")
        if os.path.exists(config_path):
            with open(config_path, "r") as f:
                self.config = json.load(f)
        else:
            self.config = {}
        # Apply saved unit preference (C or F)
        if self.config.get("unit") in ("C", "F"):
            self.unit_var.set(self.config["unit"])
        # Pre-fill the city forecast combobox with the last searched city
        if self.config.get("last_city") and self.config["last_city"] in CITY_CITIES:
            self.city_forecast_var.set(self.config["last_city"])

    def save_last_city(self, city: str):
        """Persist the most recently searched city to ``config.json``."""
        config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.json")
        config = {"last_city": city}
        with open(config_path, "w") as f:
            json.dump(config, f, indent=2)

    # ------------------------------------------------------------------
    # 4. User actions
    # ------------------------------------------------------------------
    def fetch_weather(self):
        city = self.city_forecast_var.get().strip()
        if not city:
            messagebox.showwarning("Input required", "Please select a city.")
            return

        self.save_last_city(city)
        self._last_seen_city = city
        threading.Thread(target=self._get_and_show, args=(city,), daemon=True).start()

    def _get_and_show(self, city):
        try:
            data = get_weather(city)  # your existing function
            if not isinstance(data, dict):
                raise ValueError(f"Expected dict, got {type(data).__name__}")
            self.show_result(data)
        except Exception as exc:
            self.show_error(str(exc))

    def show_result(self, data: dict):
        """Display the weather dictionary in a readable format."""
        unit = self.unit_var.get()
        city = data.get('city', 'N/A')
        temp_c = data.get('temperature_c')
        condition = data.get('condition', 'N/A')

        # Emoji prefix for condition
        emoji_cond = "📍"
        if condition:
            low = condition.lower()
            if any(word in low for word in ("sunny", "clear")):
                emoji_cond = "☀️"
            elif "cloud" in low:
                emoji_cond = "☁️"
            elif any(word in low for word in ("rain", "shower", "storm")):
                emoji_cond = "🌧️"
            elif any(word in low for word in ("snow", "sleet", "hail")):
                emoji_cond = "🌨️"

        output_text = (
            f"{emoji_cond} {city}\n"
            f"Temperature: {format_temp(temp_c, unit)}\n"
            f"Condition : {condition}\n"
        )
        if data.get('hourly_forecast'):
            output_text += "\n" + self._build_hourly_table(data, unit) + "\n"

        self.output.config(state=tk.NORMAL)
        self.output.delete("1.0", tk.END)
        # Bold tag for the city/emoji line so weather symbols stand out
        self.output.tag_configure("cityline", font=("Consolas", 13, "bold"), foreground="#0b3d62")
        self.output.insert(tk.END, f"{emoji_cond} {city}\n", "cityline")
        self.output.insert(tk.END, f"Temperature: {format_temp(temp_c, unit)}\n")
        self.output.insert(tk.END, f"Condition : {condition}\n")
        if data.get('hourly_forecast'):
            self.output.insert(tk.END, "\n" + self._build_hourly_table(data, unit) + "\n")
        self.output.config(state=tk.DISABLED)

    def show_error(self, msg: str):
        messagebox.showerror("Error", msg)

    def _build_hourly_table(self, data: dict, unit: str) -> str:
        hourly = data.get("hourly_forecast") or []
        rows = []
        for h in hourly:
            time_val = h.get("time", None)
            temp_val = h.get("temperature_c", None)

            # WTTR.in times arrive as raw strings like "300", "600", "1500"
            # 3-digit → HMM, 4-digit → HHMM.  Convert to HH:MM.
            if isinstance(time_val, str):
                s = time_val.strip()
                if ":" in s:
                    hh, mm = s.split(":")
                    time_str = f"{int(hh):02d}:{int(mm):02d}"
                elif s.isdigit():
                    n = int(s)
                    if n >= 1000:
                        time_str = f"{n // 100:02d}:{n % 100:02d}"
                    else:
                        time_str = f"{n // 100:02d}:{n % 100:02d}"
                else:
                    time_str = s
            elif isinstance(time_val, int):
                if time_val >= 1000:
                    time_str = f"{time_val // 100:02d}:{time_val % 100:02d}"
                else:
                    time_str = f"{time_val // 100:02d}:{time_val % 100:02d}"
            else:
                time_str = str(time_val)

            temp_str = format_temp(temp_val, unit)
            row = f"{time_str:<8} {temp_str}"
            rows.append(row)
        if not rows:
            return ""
        maxlen = max(len(r) for r in rows)
        padded_rows = [" " * (maxlen - len(r)) + r for r in rows]
        table_str = "\n".join(padded_rows)
        return f"Hourly Forecast ({unit}):\n{table_str}"

# ------------------------------------------------------------------
# 5. Entry point
# ------------------------------------------------------------------
if __name__ == "__main__":
    try:
        WeatherApp().mainloop()
    except KeyboardInterrupt:
        # Graceful exit on Ctrl+C in a console session
        sys.exit(0)

