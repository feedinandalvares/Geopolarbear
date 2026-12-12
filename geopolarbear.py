#!/usr/bin/env python3
"""
Geopolar Bear by Ferdinand Alvares
Photo & video geolocation extractor + AI OSINT Mode (No-Save API Key).
"""

import os
import re
import json
import textwrap
import shutil
import subprocess
import sys
import base64
import requests
from pathlib import Path
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS

# Dukungan HEIC/HEIF (foto iPhone). Opsional: tanpa pillow-heif, script tetap jalan.
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIC_OK = True
except ImportError:
    HEIC_OK = False

# --- KONFIGURASI ---
BEAR_SCRIPT = Path.home() / "polar_bear.sh"
STORAGE = Path.home() / "storage"
FRAME_DIR = Path.home() / ".cache" / "geopolarbear"
FRAME_COUNT = 3
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
VIDEO_EXTS = {".mp4", ".mov", ".3gp", ".mkv", ".webm"}
MIME_BY_EXT = {
    ".png": "image/png",
    ".webp": "image/webp",
    ".heic": "image/heic",
    ".heif": "image/heif",
}
CONTACT = "feedinandalvares@gmail.com"

# Urutan model Gemini: dicoba dari atas. Model yang sudah pensiun (404) dilewati otomatis.
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-2.5-flash"]

BEAR_SX = 1
BEAR_SY = 2

BEAR_CELL = re.compile(
    r"\\e\[38;2;(\d+);(\d+);(\d+)m\\e\[48;2;(\d+);(\d+);(\d+)m"
)

# ---------- Palette ----------
RST = "\033[0m"
BOLD = "\033[1m"
FG = {
    "ice": "\033[38;2;150;200;255m",
    "cyan": "\033[38;2;80;220;230m",
    "mint": "\033[38;2;110;230;170m",
    "amber": "\033[38;2;255;200;90m",
    "rose": "\033[38;2;255;110;130m",
    "text": "\033[38;2;225;230;240m",
    "muted": "\033[38;2;120;130;150m",
    "line": "\033[38;2;55;65;85m",
}

# ---------- Language ----------
LANG = "id"

STRINGS = {
    "id": {
        "menu_title": "INPUT",
        "menu_enter": "Masukkan path foto, video, atau folder",
        "menu_example": "contoh: download/geopolarbear/polarbear.jpg",
        "menu_exit_pre": "ketik ",
        "menu_exit_mid": " atau ",
        "menu_exit_post": " untuk keluar",
        "err_open": "Tidak bisa membuka file: {err}",
        "err_heic": "Format HEIC butuh pillow-heif. Jalankan: pip install pillow-heif",
        "err_ffmpeg": "ffmpeg/ffprobe belum terpasang. Jalankan: pkg install ffmpeg -y",
        "no_gps": "Tidak ada data GPS di EXIF",
        "no_gps_video": "Tidak ada data GPS di metadata video",
        "lbl_alt": "Tinggi",
        "lbl_time": "Waktu",
        "lbl_cam": "Kamera",
        "ai_getkey": "Dapetin gratis di: ",
        "ai_key_prompt": "Masukkan API Key: ",
        "ai_cancel": "✗ Dibatalkan. API Key kosong.",
        "ai_sending": "Mengirim ke Gemini AI untuk dianalisis...",
        "ai_fail": "✗ Gagal: {err}",
        "frames_fail": "✗ Gagal mengambil frame dari video.",
        "no_photos": "\n  ◇ Tidak ada foto atau video di folder ini.",
        "done": "\n  ◆ Selesai · {n} file dianalisis",
        "not_found": "\n  ✗ Path tidak ditemukan: {path}",
        "goodbye": "\n  Sampai jumpa.",
        "press_enter": "\n  [ Tekan Enter untuk lanjut ]",
        "exited": "\n  Keluar.",
    },
    "en": {
        "menu_title": "INPUT",
        "menu_enter": "Enter a photo, video, or folder path",
        "menu_example": "example: download/geopolarbear/polarbear.jpg",
        "menu_exit_pre": "type ",
        "menu_exit_mid": " or ",
        "menu_exit_post": " to exit",
        "err_open": "Cannot open file: {err}",
        "err_heic": "HEIC needs pillow-heif. Run: pip install pillow-heif",
        "err_ffmpeg": "ffmpeg/ffprobe not installed. Run: pkg install ffmpeg -y",
        "no_gps": "No GPS data in EXIF",
        "no_gps_video": "No GPS data in video metadata",
        "lbl_alt": "Altitude",
        "lbl_time": "Time",
        "lbl_cam": "Camera",
        "ai_getkey": "Get one for free at: ",
        "ai_key_prompt": "Enter API Key: ",
        "ai_cancel": "✗ Cancelled. API key is empty.",
        "ai_sending": "Sending to Gemini AI for analysis...",
        "ai_fail": "✗ Failed: {err}",
        "frames_fail": "✗ Failed to extract frames from video.",
        "no_photos": "\n  ◇ No photos or videos found in this folder.",
        "done": "\n  ◆ Done · {n} file(s) analyzed",
        "not_found": "\n  ✗ Path not found: {path}",
        "goodbye": "\n  Goodbye.",
        "press_enter": "\n  [ Press Enter to continue ]",
        "exited": "\n  Exited.",
    },
}

def t(key, **kw):
    text = STRINGS[LANG][key]
    return text.format(**kw) if kw else text

def c(color, s):
    return f"{FG[color]}{s}{RST}"

def width():
    return max(40, min(shutil.get_terminal_size((60, 20)).columns, 72))

def strip_ansi(s):
    return re.sub(r"\033\[[0-9;]*m", "", s)

def clean(s):
    return re.sub(r"[^\x20-\x7e]", "", str(s)).strip()

def tr(id_text, en_text):
    return id_text if LANG == "id" else en_text

# ---------- Polar bear ----------
def load_bear(path, sx=BEAR_SX, sy=BEAR_SY):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return []

    pixels = []
    for line in text.splitlines():
        cells = BEAR_CELL.findall(line)
        if not cells:
            continue
        pixels.append([(int(a), int(b), int(c_)) for a, b, c_, _, _, _ in cells])
        pixels.append([(int(d), int(e), int(f)) for _, _, _, d, e, f in cells])

    if not pixels:
        return []

    w = min(len(row) for row in pixels)

    def avg(block):
        n = len(block)
        return tuple(sum(p[i] for p in block) // n for i in range(3))

    small = []
    for y in range(0, len(pixels), sy):
        rows = pixels[y:y + sy]
        out = []
        for x in range(0, w, sx):
            block = [r[xx] for r in rows for xx in range(x, min(x + sx, w))]
            out.append(avg(block))
        small.append(out)

    lines = []
    for y in range(0, len(small), 2):
        top = small[y]
        bot = small[y + 1] if y + 1 < len(small) else top
        s = ""
        for tc, bc in zip(top, bot):
            s += (f"\033[38;2;{tc[0]};{tc[1]};{tc[2]}m"
                  f"\033[48;2;{bc[0]};{bc[1]};{bc[2]}m▀")
        lines.append(s + RST)
    return lines

# ---------- Layout helpers ----------
def center(text, w):
    visible = len(strip_ansi(text))
    pad = max(0, (w - visible) // 2)
    return " " * pad + text

def box_top(w, title=""):
    if title:
        t_ = f" {title} "
        dashes = max(0, w - 3 - len(t_))
        return c("line", "╭─") + c("ice", BOLD + t_) + c("line", "─" * dashes + "╮")
    return c("line", "╭" + "─" * (w - 2) + "╮")

def box_bottom(w):
    return c("line", "╰" + "─" * (w - 2) + "╯")

ANSI_RE = re.compile(r"(\033\[[0-9;]*m)")

def truncate(s, maxw):
    out, vis = [], 0
    for part in ANSI_RE.split(s):
        if ANSI_RE.fullmatch(part):
            out.append(part)
            continue
        if vis >= maxw:
            continue
        take = part[:maxw - vis]
        out.append(take)
        vis += len(take)
    return "".join(out) + RST

def box_row(w, content=""):
    limit = w - 4
    content = truncate(content, limit)
    visible = len(strip_ansi(content))
    pad = max(0, limit - visible)
    return c("line", "│ ") + content + " " * pad + c("line", " │")

def box_rows_wrapped(w, text, color="muted"):
    # Pecah teks panjang jadi beberapa baris supaya kotak tidak rusak
    limit = w - 4
    text = " ".join(str(text).split())
    for line in textwrap.wrap(text, limit, break_long_words=True) or [""]:
        print(box_row(w, c(color, line)))

def label_row(icon, icon_color, label, value, value_color="text"):
    return f"{c(icon_color, icon)}  {c('muted', label.ljust(9))}{c(value_color, value)}"

# ---------- Banner ----------
def banner():
    w = width()
    bear = load_bear(BEAR_SCRIPT)
    lines = []
    if bear:
        for l in bear:
            lines.append(center(l, w))
    else:
        lines.append(center(c("muted", "[ polar_bear.sh not found ]"), w))

    lines.append("")
    lines.append(center(c("ice", BOLD + "G E O P O L A R   B E A R" + RST), w))
    lines.append(center(c("muted", "v1.6  ·  Polar Bear Photo & Video Tracker"), w))
    lines.append(center(c("line", "────────────────────────"), w))
    lines.append(center(c("muted", "by ") + c("text", "Ferdinand Alvares"), w))
    lines.append(center(c("muted", "contact: ") + c("cyan", CONTACT), w))
    return "\n".join(lines)

def menu_panel():
    w = width()
    out = [
        box_top(w, t("menu_title")),
        box_row(w, c("text", t("menu_enter"))),
        box_row(w, c("muted", t("menu_example"))),
        box_row(w, c("muted", t("menu_exit_pre")) + c("amber", "0")
                + c("muted", t("menu_exit_mid")) + c("amber", "q")
                + c("muted", t("menu_exit_post"))),
        box_bottom(w),
    ]
    return "\n".join(out)

# ---------- EXIF (foto) ----------
def to_float(val):
    try:
        if isinstance(val, tuple) and len(val) == 2:
            return val[0] / val[1]
        return float(val)
    except (TypeError, ZeroDivisionError):
        return None

def dms_to_decimal(dms, ref):
    if not dms or len(dms) != 3:
        return None
    d, m, s = (to_float(x) for x in dms)
    if None in (d, m, s):
        return None
    dec = d + m / 60.0 + s / 3600.0
    if isinstance(ref, bytes):
        ref = ref.decode(errors="ignore")
    if ref in ("S", "W"):
        dec = -dec
    return round(dec, 7)

def extract(path):
    res = {"file": str(path), "gps": None, "maps_url": None,
           "camera": {}, "datetime": None}
    try:
        with Image.open(path) as im:
            img_exif = im.getexif()
            combined = dict(img_exif)
            try:
                combined.update(img_exif.get_ifd(0x8769))
            except Exception:
                pass
            try:
                gps_ifd = img_exif.get_ifd(0x8825)
            except Exception:
                gps_ifd = {}
    except Exception as e:
        res["error"] = t("err_open", err=e)
        return res

    if not img_exif:
        return res

    for tag_id, value in combined.items():
        tag = TAGS.get(tag_id, tag_id)
        if tag in ("Make", "Model", "Software"):
            v = clean(value)
            if v:
                res["camera"][tag] = v
        elif tag in ("DateTimeOriginal", "DateTime"):
            if tag == "DateTimeOriginal" or res["datetime"] is None:
                res["datetime"] = clean(value)

    if gps_ifd:
        gps = {GPSTAGS.get(k, k): v for k, v in gps_ifd.items()}
        lat = dms_to_decimal(gps.get("GPSLatitude"), gps.get("GPSLatitudeRef"))
        lon = dms_to_decimal(gps.get("GPSLongitude"), gps.get("GPSLongitudeRef"))
        if lat is not None and lon is not None:
            res["gps"] = {"lat": lat, "lon": lon}
            res["maps_url"] = f"https://www.google.com/maps?q={lat},{lon}"
            if "GPSAltitude" in gps:
                alt = to_float(gps["GPSAltitude"])
                if alt is not None:
                    if gps.get("GPSAltitudeRef") == 1:
                        alt = -alt
                    res["gps"]["altitude_m"] = round(alt, 1)
    return res

# ---------- Metadata & frame video (ffmpeg) ----------
def ffmpeg_ready():
    return bool(shutil.which("ffprobe") and shutil.which("ffmpeg"))

def probe(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", str(path)],
            capture_output=True, text=True, timeout=60)
        return json.loads(out.stdout or "{}")
    except Exception:
        return None

def video_info(path):
    """Baca GPS, waktu, dan kamera dari metadata video. Return (info, ok)."""
    info = {"gps": None, "datetime": None, "camera": {}, "duration": 0.0}
    data = probe(path)
    if data is None:
        return info, False

    fmt = data.get("format", {})
    merged = {}
    for src in [fmt] + data.get("streams", []):
        for k, v in src.get("tags", {}).items():
            merged.setdefault(k.lower(), v)

    loc = (merged.get("com.apple.quicktime.location.iso6709")
           or merged.get("location") or merged.get("location-eng") or "")
    m = re.match(r"^([+-]\d+(?:\.\d+)?)([+-]\d+(?:\.\d+)?)", loc)
    if m:
        info["gps"] = {"lat": float(m.group(1)), "lon": float(m.group(2))}

    for label, keys in (("Make", ("com.apple.quicktime.make", "make")),
                        ("Model", ("com.apple.quicktime.model", "model"))):
        for k in keys:
            if merged.get(k):
                info["camera"][label] = clean(merged[k])
                break

    if merged.get("creation_time"):
        info["datetime"] = clean(merged["creation_time"])
    try:
        info["duration"] = float(fmt.get("duration", 0) or 0)
    except ValueError:
        pass
    return info, True

def extract_frames(path, duration, count=FRAME_COUNT):
    """Ambil beberapa frame merata sepanjang video, simpan sebagai JPG sementara."""
    FRAME_DIR.mkdir(parents=True, exist_ok=True)
    if duration <= 0:
        duration = 1.0
    outs = []
    for i in range(count):
        ts = duration * (i + 0.5) / count
        out = FRAME_DIR / f"{Path(path).stem}_{i + 1}.jpg"
        try:
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-ss", f"{ts:.2f}", "-i", str(path),
                 "-frames:v", "1", "-q:v", "3", str(out)],
                capture_output=True, timeout=120)
        except Exception:
            continue
        if out.exists() and out.stat().st_size > 0:
            outs.append(out)
    return outs

# ---------- Geocoding (Google Maps / OpenStreetMap) ----------
GOOGLE_GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
NOMINATIM_URL = "https://nominatim.openstreetmap.org"
UA = {"User-Agent": f"GeopolarBear/1.6 ({CONTACT})"}

# Tipe hasil OSM yang berarti wilayah (bukan landmark/alamat)
AREA_TYPES = {"administrative", "city", "town", "village", "municipality",
              "county", "state", "province", "region", "district",
              "regency", "country", "suburb", "neighbourhood"}
GOOGLE_PRECISE_TYPES = {"establishment", "point_of_interest", "premise",
                        "street_address", "route", "street_number"}

def get_google_key(ask=False):
    """Ambil Google Maps API key dari env. Kalau ask=True dan belum ada, tanya user."""
    key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()
    if key or not ask:
        return key
    return input(
        "\n  ❯ "
        + tr("Google Maps API Key (Enter = lewati, pakai OpenStreetMap): ",
             "Google Maps API Key (Enter = skip, use OpenStreetMap): ")
    ).strip()

def _from_google(res):
    comp = {}
    for ac in res.get("address_components", []):
        for ty in ac.get("types", []):
            comp.setdefault(ty, ac.get("long_name", ""))
    loc = res["geometry"]["location"]
    types = set(res.get("types", []))
    return {
        "lat": loc["lat"], "lon": loc["lng"],
        "address": res.get("formatted_address", ""),
        "kabupaten": comp.get("administrative_area_level_2") or comp.get("locality", ""),
        "provinsi": comp.get("administrative_area_level_1", ""),
        "country": comp.get("country", ""),
        "precise": bool(types & GOOGLE_PRECISE_TYPES),
        "source": "Google Maps",
    }

def _from_nominatim(item):
    a = item.get("address", {})
    kab = next((a[k] for k in ("regency", "county", "city", "municipality",
                               "state_district", "town") if a.get(k)), "")
    prov = next((a[k] for k in ("state", "province", "region") if a.get(k)), "")
    is_area = item.get("class") == "boundary" or item.get("type") in AREA_TYPES
    return {
        "lat": float(item["lat"]), "lon": float(item["lon"]),
        "address": item.get("display_name", ""),
        "kabupaten": kab,
        "provinsi": prov,
        "country": a.get("country", ""),
        "precise": not is_area,
        "source": "OpenStreetMap",
    }

def _search(query, gkey="", country=""):
    """Satu query -> daftar hasil (Google dulu jika ada key, lalu OSM)."""
    out = []
    if gkey:
        try:
            r = requests.get(GOOGLE_GEOCODE_URL, timeout=20,
                             params={"address": query, "key": gkey, "language": "id"})
            data = r.json()
            if data.get("status") == "OK":
                out += [_from_google(x) for x in data.get("results", [])[:3]]
        except Exception:
            pass
    try:
        params = {"q": query, "format": "jsonv2", "addressdetails": 1,
                  "limit": 3, "accept-language": "id"}
        if "indonesia" in country.lower():
            params["countrycodes"] = "id"
        r = requests.get(f"{NOMINATIM_URL}/search", headers=UA, timeout=20, params=params)
        out += [_from_nominatim(x) for x in r.json()]
    except Exception:
        pass
    return out

def locate(place, kab, prov, country, gkey=""):
    """Cari titik landmark dulu. Kalau tidak ada yang cocok, pakai area (kota/provinsi)
    dan tandai precise=False supaya tidak disangka titik pasti."""
    queries = []
    if place:
        if kab:
            queries.append(f"{place}, {kab}")
        if prov:
            queries.append(f"{place}, {prov}")
        queries.append(place)
    area_q = ", ".join(x for x in (kab, prov, country) if x)
    if area_q:
        queries.append(area_q)

    area_fallback = None
    for q in queries:
        results = _search(q, gkey, country)
        for geo in results:
            prov_ok = (not prov) or (not geo["provinsi"]) or same_area(prov, geo["provinsi"])
            if geo["precise"] and prov_ok:
                return geo
        if q == area_q and results and area_fallback is None:
            area_fallback = results[0]
            area_fallback["precise"] = False
    return area_fallback

def reverse_geocode(lat, lon, gkey=""):
    """Koordinat -> kabupaten/provinsi. Google dulu jika ada key, lalu OSM."""
    if gkey:
        try:
            r = requests.get(GOOGLE_GEOCODE_URL, timeout=20,
                             params={"latlng": f"{lat},{lon}", "key": gkey, "language": "id"})
            data = r.json()
            if data.get("status") == "OK" and data.get("results"):
                return _from_google(data["results"][0])
        except Exception:
            pass
    try:
        r = requests.get(f"{NOMINATIM_URL}/reverse", headers=UA, timeout=20,
                         params={"lat": lat, "lon": lon, "format": "jsonv2",
                                 "addressdetails": 1, "zoom": 10,
                                 "accept-language": "id"})
        item = r.json()
        if item and "address" in item:
            return _from_nominatim(item)
    except Exception:
        pass
    return None

def norm(s):
    s = (s or "").lower()
    s = s.replace("daerah khusus ibukota", "dki").replace("daerah istimewa", "di")
    s = re.sub(r"\b(provinsi|province|kabupaten|kab\.?|kota|city|regency)\b", "", s)
    return " ".join(s.split())

def same_area(a, b):
    a, b = norm(a), norm(b)
    return bool(a) and bool(b) and (a in b or b in a)

# ---------- AI OSINT Mode ----------
def gemini_call(api_key, parts):
    """Coba beberapa model; tiap model dicoba dengan Google Search lalu tanpa search.
    Model yang sudah pensiun (404) otomatis dilewati."""
    headers = {"Content-Type": "application/json", "x-goog-api-key": api_key}
    base = "https://generativelanguage.googleapis.com/v1beta/models/"
    last = "tidak ada respons"
    for model in GEMINI_MODELS:
        for use_search in (True, False):
            payload = {"contents": [{"parts": parts}]}
            if use_search:
                payload["tools"] = [{"google_search": {}}]
            try:
                r = requests.post(f"{base}{model}:generateContent",
                                  headers=headers, json=payload, timeout=90)
            except requests.RequestException as e:
                last = str(e)
                continue
            if r.status_code == 200:
                try:
                    cand = r.json()["candidates"][0]["content"]["parts"]
                except (KeyError, IndexError):
                    last = "respons kosong (mungkin diblokir filter keamanan)"
                    continue
                tag = model + (" + search" if use_search else "")
                print(box_row(width(), c("muted", "model: " + tag)))
                return "".join(p.get("text", "") for p in cand)
            try:
                msg = r.json()["error"]["message"]
            except Exception:
                msg = r.text
            last = f"{r.status_code}: {msg}"
            if r.status_code in (401, 403):
                raise RuntimeError(last)
    raise RuntimeError(last)

def parse_json(text):
    # Hapus pagar kode ```json ... ``` kalau ada, lalu coba parse langsung
    text = re.sub(r"```(?:json)?", "", text).strip()
    try:
        return json.loads(text)
    except ValueError:
        pass
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except ValueError:
        return None

def osint_prompt(n_images=1):
    lang = "Bahasa Indonesia santai" if LANG == "id" else "casual English"
    multi = ""
    if n_images > 1:
        multi = (f"The {n_images} images are frames taken from the same video, so "
                 "combine clues from all of them. ")
    return (
        "You are an expert photo geolocation analyst (GeoGuessr / OSINT). "
        + multi +
        "Analyze the image(s) carefully: text on signs (language, script, phone number "
        "and licence-plate formats), road markings and driving side, utility poles, "
        "architecture, vegetation, terrain, soil colour, vehicles, landmarks, shop "
        "names, sun and shadow direction. Use Google Search to verify any landmark, "
        "business or place name you can read.\n"
        "Return ONLY a JSON object, no markdown, in this exact shape:\n"
        '{"clues": ["short clue", "..."], "candidates": [{"place": "most specific '
        'place name", "kabupaten_kota": "", "provinsi": "", "country": "", '
        '"confidence": 0, "reason": "short"}]}\n'
        "Give 1 to 3 candidates, best first. confidence is 0-100 and must be honest: "
        "if you are unsure, lower it and go broader (province or country level) "
        "instead of inventing a specific place. For Indonesia use official "
        "kabupaten/kota and provinsi names. "
        f"Write clues and reason in {lang}."
    )

def mask_key(k):
    return k if len(k) <= 8 else f"{k[:4]}...{k[-4:]}"

def ai_osint(w, files, intro):
    print(box_top(w, "◆ AI OSINT MODE"))
    print(box_row(w, c("muted", intro)))
    print(box_row(w, c("muted", t("ai_getkey")) + c("cyan", "https://aistudio.google.com/app/apikey")))
    print(box_bottom(w))

    # Konfirmasi privasi: file dikirim utuh ke Google
    ok = input(f"\n  {c('amber', '!')} " + tr(
        "File akan dikirim ke Google Gemini. Lanjut? (y/N): ",
        "The file will be sent to Google Gemini. Continue? (y/N): ")).strip().lower()
    if ok not in ("y", "ya", "yes"):
        print(c("muted", tr("\n  Dibatalkan.", "\n  Cancelled.")))
        return

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        api_key = input(f"\n  {c('cyan', '❯')} {t('ai_key_prompt')}").strip()
    if not api_key:
        print(box_top(w, "◆ AI OSINT MODE"))
        print(box_row(w, c("rose", t("ai_cancel"))))
        print(box_bottom(w))
        return
    gkey = get_google_key(ask=True)

    print(c("muted", f"\n  Gemini key : {mask_key(api_key)} ({len(api_key)} karakter)"))
    print(c("muted", "  Google key : " + (f"{mask_key(gkey)} ({len(gkey)} karakter)" if gkey else "tidak dipakai (OpenStreetMap)")))
    print()

    print(box_top(w, "◆ AI OSINT MODE"))
    print(box_row(w, c("muted", t("ai_sending"))))

    try:
        parts = []
        total = 0
        for f in files:
            with open(f, "rb") as fh:
                data_bytes = fh.read()
            total += len(data_bytes)
            ext = Path(f).suffix.lower()
            parts.append({"inline_data": {
                "mime_type": MIME_BY_EXT.get(ext, "image/jpeg"),
                "data": base64.b64encode(data_bytes).decode()}})
        if total > 15 * 1024 * 1024:
            raise RuntimeError(tr("File terlalu besar (>15MB), kecilkan dulu.",
                                  "File too large (>15MB), shrink it first."))
        parts.insert(0, {"text": osint_prompt(len(files))})

        raw = gemini_call(api_key, parts)
        data = parse_json(raw)

        if not data or not data.get("candidates"):
            # Model tidak balas JSON: tampilkan apa adanya
            for line in raw.split("\n"):
                if line.strip():
                    box_rows_wrapped(w, line.strip(), "text")
            print(box_bottom(w))
            return

        if data.get("clues"):
            print(box_row(w, c("ice", BOLD + tr("PETUNJUK", "CLUES") + RST)))
            for cl in data["clues"][:6]:
                box_rows_wrapped(w, "• " + str(cl), "muted")

        print(box_row(w, c("muted", tr("Memverifikasi lewat ", "Verifying via ")
                           + ("Google Maps..." if gkey else "OpenStreetMap..."))))

        for i, cand in enumerate(data["candidates"][:3], 1):
            place = str(cand.get("place", "")).strip()
            kab = str(cand.get("kabupaten_kota", "")).strip()
            prov = str(cand.get("provinsi", "")).strip()
            country = str(cand.get("country", "")).strip()
            try:
                conf = int(cand.get("confidence", 0))
            except (TypeError, ValueError):
                conf = 0

            geo = locate(place, kab, prov, country, gkey)

            print(box_row(w))
            col = "mint" if conf >= 70 else "amber" if conf >= 40 else "rose"
            print(box_row(w, c(col, f"#{i}  ") + c("text", BOLD + (place or "?") + RST)
                          + c("muted", f"  ({conf}%)")))
            if prov or kab:
                print(box_row(w, label_row("•", "ice", tr("Klaim AI", "AI says"),
                                           " / ".join(x for x in (kab, prov, country) if x), "muted")))

            if geo:
                p_ok = same_area(prov, geo["provinsi"]) if prov else None
                k_ok = same_area(kab, geo["kabupaten"]) if kab else None
                if p_ok and (k_ok or k_ok is None):
                    ver, vcol = tr("✓ cocok dengan ", "✓ matches ") + geo["source"], "mint"
                elif p_ok or k_ok:
                    ver, vcol = tr("~ sebagian cocok (", "~ partial match (") + geo["source"] + ")", "amber"
                else:
                    ver, vcol = tr("✗ tidak cocok, curigai tebakan AI",
                                   "✗ mismatch, doubt the AI guess"), "rose"

                if geo["precise"]:
                    print(box_row(w, label_row("•", "ice", tr("Lokasi", "Location"),
                                               tr("landmark / alamat ditemukan",
                                                  "landmark / address found"), "mint")))
                else:
                    print(box_row(w, label_row("~", "amber", tr("Area", "Area"),
                                               tr("hanya pusat wilayah, bukan landmark",
                                                  "only the area centre, not the landmark"), "amber")))
                print(box_row(w, label_row("•", "ice", tr("Provinsi", "Province"),
                                           geo["provinsi"] or "-", "text")))
                print(box_row(w, label_row("•", "ice", tr("Kab/Kota", "City/Regency"),
                                           geo["kabupaten"] or "-", "text")))
                print(box_row(w, label_row("•", "ice", tr("Titik", "Point"),
                                           f"{geo['lat']:.5f}, {geo['lon']:.5f}", "text")))
                print(box_row(w, c("cyan", f"https://www.google.com/maps?q={geo['lat']},{geo['lon']}")))
                print(box_row(w, label_row("•", "ice", tr("Cek", "Check"), ver, vcol)))
            else:
                print(box_row(w, label_row("?", "amber", tr("Cek", "Check"),
                                           tr("lokasi tidak ditemukan di peta", "place not found on map"),
                                           "amber")))
            if cand.get("reason"):
                box_rows_wrapped(w, cand["reason"], "muted")

        print(box_row(w))
        box_rows_wrapped(w, tr(
            "Catatan: titik adalah perkiraan, bukan lokasi pasti. Kalau labelnya 'Area', "
            "titik hanya pusat wilayah. AI bisa salah, selalu cek ulang.",
            "Note: the point is an estimate, not an exact spot. If the label says 'Area', "
            "the point is only the area centre. AI can be wrong, always double-check."), "muted")

    except Exception as e:
        box_rows_wrapped(w, t("ai_fail", err=e), "rose")

    print(box_bottom(w))

# ---------- Result view ----------
def print_gps_block(w, lat, lon, alt=None):
    print(box_row(w, label_row("✓", "mint", "GPS", f"{lat}, {lon}")))
    if alt is not None:
        print(box_row(w, label_row("✓", "mint", t("lbl_alt"), f"{alt} m")))
    print(box_row(w, label_row("✓", "mint", "Maps",
                               f"https://www.google.com/maps?q={lat},{lon}", "cyan")))
    place = reverse_geocode(lat, lon, get_google_key())
    if place:
        print(box_row(w, label_row("✓", "mint", tr("Provinsi", "Province"), place["provinsi"] or "-")))
        print(box_row(w, label_row("✓", "mint", tr("Kab/Kota", "City/Regency"), place["kabupaten"] or "-")))

def show(p):
    w = width()
    print()
    print(box_top(w, f"◆ {p.name}"))
    r = extract(p)

    if "error" in r:
        print(box_row(w, c("rose", "✗ ") + c("text", r["error"])))
        if p.suffix.lower() in (".heic", ".heif") and not HEIC_OK:
            print(box_row(w, c("amber", t("err_heic"))))
        print(box_bottom(w))
        return

    if r["gps"]:
        print_gps_block(w, r["gps"]["lat"], r["gps"]["lon"], r["gps"].get("altitude_m"))
    else:
        print(box_row(w, label_row("✗", "rose", "GPS", t("no_gps"), "muted")))

    if r["datetime"]:
        print(box_row(w, label_row("✓", "mint", t("lbl_time"), r["datetime"])))
    if r["camera"]:
        cam = " · ".join(r["camera"].values())
        if cam:
            print(box_row(w, label_row("✓", "mint", t("lbl_cam"), cam)))

    print(box_bottom(w))
    if not r["gps"]:
        ai_osint(w, [p], tr("Foto tidak punya GPS. Mode AI + Google Maps aktif.",
                            "Photo has no GPS. AI + Google Maps mode active."))

def show_video(p):
    w = width()
    print()
    print(box_top(w, f"◆ {p.name}  (video)"))

    if not ffmpeg_ready():
        print(box_row(w, c("rose", "✗ ") + c("text", t("err_ffmpeg"))))
        print(box_bottom(w))
        return

    info, ok = video_info(p)
    if not ok:
        print(box_row(w, c("rose", "✗ ") + c("text", t("err_ffmpeg"))))
        print(box_bottom(w))
        return

    if info["gps"]:
        print_gps_block(w, info["gps"]["lat"], info["gps"]["lon"])
    else:
        print(box_row(w, label_row("✗", "rose", "GPS", t("no_gps_video"), "muted")))

    if info["datetime"]:
        print(box_row(w, label_row("✓", "mint", t("lbl_time"), info["datetime"])))
    if info["camera"]:
        print(box_row(w, label_row("✓", "mint", t("lbl_cam"),
                                   " · ".join(info["camera"].values()))))
    print(box_bottom(w))

    if info["gps"]:
        return

    frames = extract_frames(p, info["duration"])
    if not frames:
        print(c("rose", t("frames_fail")))
        return
    try:
        ai_osint(w, frames, tr(
            f"Video tidak punya GPS. {len(frames)} frame diambil untuk dianalisis AI.",
            f"Video has no GPS. {len(frames)} frame(s) taken for AI analysis."))
    finally:
        for f in frames:
            try:
                f.unlink()
            except OSError:
                pass

def resolve(text):
    text = text.strip().strip("'\"")
    p = Path(text).expanduser()
    if p.is_absolute():
        return p
    parts = list(Path(text).parts)
    if parts and parts[0].lower() == "download":
        parts[0] = "downloads"
    return STORAGE.joinpath(*parts)

def handle(p):
    if p.suffix.lower() in VIDEO_EXTS:
        show_video(p)
    else:
        show(p)

def scan(target):
    if target.is_file():
        handle(target)
    elif target.is_dir():
        exts = IMAGE_EXTS | VIDEO_EXTS
        files = sorted(p for p in target.iterdir()
                       if p.is_file() and p.suffix.lower() in exts)
        if not files:
            print(c("amber", t("no_photos")))
            return
        for p in files:
            handle(p)
        print(c("mint", t("done", n=len(files))))
    else:
        print(c("rose", t("not_found", path=target)))

def clear():
    print("\033[2J\033[H", end="")

def choose_language():
    global LANG
    w = width()
    while True:
        clear()
        print(banner())
        print()
        print(box_top(w, "LANGUAGE / BAHASA"))
        print(box_row(w, c("amber", "1") + c("text", "  Bahasa Indonesia")))
        print(box_row(w, c("amber", "2") + c("text", "  English")))
        print(box_bottom(w))
        raw = input(f"\n  {c('cyan', '❯')} ").strip().lower()
        if raw in ("1", "id"):
            LANG = "id"
            return
        if raw in ("2", "en"):
            LANG = "en"
            return
        if raw in ("0", "q", "exit"):
            print(c("muted", "\n  Bye."))
            sys.exit(0)

def main():
    global LANG
    args = sys.argv[1:]

    if args:
        # Mode argumen: python geopolarbear.py [--lang id|en] <path>...
        if args[0] in ("-l", "--lang") and len(args) >= 2:
            LANG = args[1] if args[1] in STRINGS else LANG
            args = args[2:]
        print(banner())
        for arg in args:
            scan(resolve(arg))
        return

    choose_language()

    while True:
        clear()
        print(banner())
        print()
        print(menu_panel())
        raw = input(f"\n  {c('cyan', '❯')} ").strip()
        if raw in ("0", "exit", "q"):
            print(c("muted", t("goodbye")))
            break
        if not raw:
            continue
        scan(resolve(raw))
        input(c("muted", t("press_enter")))

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print(c("muted", t("exited")))
