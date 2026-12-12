<div align="center">

<img src="docs/hero.svg" alt="Geopolarbear banner" width="100%">

![version](https://img.shields.io/badge/version-1.0-7cc4ec?style=for-the-badge)
![python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![platform](https://img.shields.io/badge/platform-Termux-000000?style=for-the-badge&logo=android&logoColor=white)
![license](https://img.shields.io/badge/license-MIT-green?style=for-the-badge)

**Read location data from photo and video metadata, and let AI estimate the location when GPS data is missing.**

</div>

---

## ❄️ Features

| | Feature | Description |
|---|---|---|
| 📍 | **GPS extraction** | Coordinates, altitude, time, and camera info from photo EXIF |
| 🎞️ | **Video support** | Metadata from MP4, MOV, 3GP, MKV, WebM, plus 3 frames when GPS is missing |
| 🤖 | **AI OSINT mode** | Gemini estimates the location from signs, plates, architecture, and vegetation |
| 🗺️ | **Map verification** | Google Maps (optional) or OpenStreetMap (free, no key needed) |
| 🏷️ | **Clear labels** | *Location* for a landmark, *Area* for only the area centre |
| 🌐 | **Two languages** | Bahasa Indonesia and English |

---

## 🚀 Installation on Termux

**1. Install system packages**

```bash
pkg update -y && pkg upgrade -y
pkg install python git ffmpeg libheif -y
```

**2. Clone the repo**

```bash
cd ~
git clone https://github.com/feedinandalvares/Geopolarbear.git geopolarbear
cd geopolarbear
```

**3. Install Python dependencies**

```bash
pip install -r requirements.txt --break-system-packages
```

**4. Create the `geo` command**

```bash
echo 'alias geo="python ~/geopolarbear/geopolarbear.py"' >> ~/.bashrc
source ~/.bashrc
```

**5. Save your Gemini API key** (optional, the script asks if it is missing)

```bash
echo 'export GEMINI_API_KEY="your_key_here"' >> ~/.bashrc
source ~/.bashrc
```

---

## 🧭 Usage

| Command | Description |
|---|---|
| `geo` | Interactive mode (choose language, then enter a path) |
| `geo --lang en photo.jpg` | Scan a single photo in English |
| `geo ~/storage/downloads` | Scan an entire folder |

In interactive mode, type `0` or `q` to exit.

### How it works

```
Photo or video ──► has GPS? ──► yes ──► show coordinates + region name
                      │
                      └──► no ──► send to Gemini ──► verify on map
```

> ⚠️ Photos and video frames sent to Gemini are processed by Google. Only analyze images you have permission to use.

---

## 🛠️ Troubleshooting

| Problem | Solution |
|---|---|
| `geo: command not found` | Run `source ~/.bashrc` or restart Termux |
| HEIC support missing | `pkg install libheif -y`, then `pip install pillow-heif --break-system-packages` |
| `ffmpeg/ffprobe not installed` | `pkg install ffmpeg -y` |
| `404 ... no longer available` | The Gemini model was retired. Update `GEMINI_MODELS` in the script |
| `401` or `403` from Gemini | Wrong or inactive key. Create a new one in AI Studio |
| **Area** label instead of **Location** | The landmark is missing from map data. Try a Google Maps key |

---

## 🔐 Security

- Never commit `.env` files or real API keys.
- If a key leaks, delete it and create a new one.
- `.gitignore` already excludes personal photos, videos, and cache files.

---

## 📄 License

<div align="center">

<img src="docs/license-patrick2.svg" alt="MIT License with signature" width="70%">

</div>

<div align="center">


Made by **Ferdinand Alvares** · feedinandalvares@gmail.com

</div>
