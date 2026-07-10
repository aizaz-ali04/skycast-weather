# 🌍 SkyCast

A desktop weather application built with **Python** and **Tkinter**, powered by the [OpenWeatherMap API](https://openweathermap.org/api). SkyCast gives you real-time conditions, a 5-day forecast, UV index, sunrise/sunset times, and smart daily tips — all in a clean, dark, card-based UI.

![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-orange)
![License](https://img.shields.io/badge/license-MIT-green)

## ✨ Features

- 🔍 **City search with autocomplete** — powered by Open-Meteo's free geocoding API
- 📍 **Quick-access buttons** for popular cities (Islamabad, Karachi, London, New York, Tokyo, Dubai, Paris, Sydney)
- 🌡️ **Current conditions** — temperature, "feels like", humidity, wind, pressure, visibility, cloud cover
- 📅 **5-day forecast** with daily highs/lows, rain probability, and total rainfall
- ☀️ **UV index** with severity labels (Low → Extreme)
- 🌅 **Accurate local sunrise/sunset times**, correctly adjusted using the city's UTC offset
- 💡 **Smart daily tips** (e.g. "carry an umbrella", "apply sunscreen") generated from current + forecast data
- ⚡ **Concurrent API calls** (current weather, forecast, and UV fetched in parallel threads) for faster loading
- 🗂️ **In-memory caching** so revisiting a city doesn't re-fetch data
- 🎨 Dark theme with emoji-based weather icons (rendered correctly on Windows via Segoe UI Emoji)

## 📸 Screenshot

<img width="959" height="502" alt="Screenshot 2026-07-10 161002" src="https://github.com/user-attachments/assets/5057d977-3399-46c0-94df-77b5280b64fa" />
<img width="959" height="506" alt="Screenshot 2026-07-10 161035" src="https://github.com/user-attachments/assets/66b1f8e7-58bb-4ed1-b440-bc4cd4de8d6d" />


## 🛠️ Tech Stack

- **Python 3** — core language
- **Tkinter** — GUI framework
- **Requests** — HTTP calls to weather APIs
- **OpenWeatherMap API** — current weather, forecast, and UV index
- **Open-Meteo Geocoding API** — free city search/autocomplete (no key required)
- **Threading** — non-blocking API calls to keep the UI responsive

## 🚀 Getting Started

### Prerequisites

- Python 3.9+
- A free API key from [OpenWeatherMap](https://openweathermap.org/api)

### Installation

```bash
git clone https://github.com/<your-username>/skycast-weather.git
cd skycast-weather
pip install -r requirements.txt
```

### Set your API key

**Windows (cmd):**
```cmd
set OWM_API_KEY=your_key_here
```

**Windows (PowerShell):**
```powershell
$env:OWM_API_KEY="your_key_here"
```

**Linux/Mac:**
```bash
export OWM_API_KEY=your_key_here
```

### Run

```bash
python skycast.py
```

## 📁 Project Structure

```
skycast-weather/
├── skycast.py        # Main application
├── requirements.txt   # Python dependencies
├── README.md
└── .gitignore
```

## 🗺️ Roadmap / Ideas

- [ ] Add hourly forecast view
- [ ] Add temperature unit toggle (°C/°F)
- [ ] Add persistent city history
- [ ] Package as a standalone .exe with PyInstaller

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Weather data from [OpenWeatherMap](https://openweathermap.org/)
- Geocoding from [Open-Meteo](https://open-meteo.com/)
