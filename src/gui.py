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
        self.geometry("900x720")
        self.resizable(False, False)

        # --- Widgets ----------------------------------------------------
        ttk.Label(self, text="City:").grid(row=0, column=0, padx=10, pady=(15, 5), sticky="w")

        self.city_var = tk.StringVar()
        ttk.Entry(self, textvariable=self.city_var, width=25).grid(row=0, column=1, padx=10, pady=(15, 5))

        # Temperature unit selector (°C or °F)
        self.unit_var = tk.StringVar(value="C")
        self.unit_frame = ttk.Frame(self)
        self.unit_frame.grid(row=0, column=2, padx=10, pady=5, sticky="w")
        ttk.Radiobutton(self.unit_frame, text="°C", variable=self.unit_var, value="C").pack(side="left")
        ttk.Radiobutton(self.unit_frame, text="°F", variable=self.unit_var, value="F").pack(side="left")

        # City forecast selector (combobox)
        self.city_forecast_var = tk.StringVar(value=self.city_var.get())
        ttk.Combobox(self, textvariable=self.city_forecast_var, width=15,
                      values=["London", "New York", "Tokyo", "Paris", "Sydney",
                              "Berlin", "Moscow", "Mumbai", "Toronto", "Dubai",
                              "Singapore", "Seoul", "Bangkok", "Madrid", "Rome"],
                      state="readonly",
                      font=("TkDefaultFont", 9)) \
            .grid(row=1, column=0, padx=10, pady=5, sticky="e")

        ttk.Button(self, text="Get Forecast", command=self.fetch_weather).grid(
            row=2, column=0, columnspan=2, padx=10, pady=10)

        self.output = tk.Text(self, height=20, width=80, wrap="word")
        self.output.grid(row=3, column=0, columnspan=2, padx=10, pady=(5, 15), sticky="nsew")
        self.output.config(state=tk.DISABLED)

        # Load local configuration (unit and last searched city)
        self.load_config()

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
        # Pre-fill the city field with the last searched city
        if self.config.get("last_city"):
            self.city_var.set(self.config["last_city"])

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
        city = self.city_var.get().strip()
        if not city:
            messagebox.showwarning("Input required", "Please enter a city name.")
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
        output_text = (
            f"Weather for {data.get('city', 'N/A')}\n"
            f"Temperature: {format_temp(data.get('temperature_c'), unit)}\n"
            f"Condition : {data.get('condition', 'N/A')}\n"
            )
        if data.get('hourly_forecast'):
            output_text += "\nHourly Forecast:\n"
            for hour in data['hourly_forecast']:
                time = hour.get('time', 'N/A')
                temp = hour.get('temperature_c', 'N/A')
                output_text += f"  {time}: {format_temp(temp, unit)}\n"
        self.output.config(state=tk.NORMAL)
        self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, output_text)
        self.output.config(state=tk.DISABLED)

    def show_error(self, msg: str):
        messagebox.showerror("Error", msg)


# ------------------------------------------------------------------
# 5. Entry point
# ------------------------------------------------------------------
if __name__ == "__main__":
    try:
        WeatherApp().mainloop()
    except KeyboardInterrupt:
        # Graceful exit on Ctrl+C in a console session
        sys.exit(0)

