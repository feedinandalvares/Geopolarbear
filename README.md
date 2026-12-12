# Geopolar Bear

Polar Bear Photo & Video Tracker: reads location data from photo and video metadata, and uses AI to estimate the location when no GPS data is available.

## Features

- Reads GPS, time, and camera info from photo EXIF (JPG, PNG, WebP, HEIC/HEIF)
- Reads video metadata (MP4, MOV, 3GP, MKV, WebM) and extracts 3 frames when GPS is missing
- AI OSINT Mode: Gemini estimates the location from visual clues
- Verifies results with Google Maps (optional) or OpenStreetMap (free, no key)
- Results are labeled Location (landmark found) or Area (only the area centre)
- Interface in Bahasa Indonesia and English

## Installation (Termux on Android)

    pkg update -y && pkg upgrade -y
    pkg install python git ffmpeg libheif -y
    pip install -r requirements.txt --break-system-packages

Check HEIC support:

    python -c "import pillow_heif; print('HEIC OK', pillow_heif.__version__)"

## API Keys

- Gemini (required for AI mode): create a key at https://aistudio.google.com/app/apikey
- Google Maps (optional): create a key with the Geocoding API enabled, restricted to that API

Save them in Termux (never commit them):

    echo 'export GEMINI_API_KEY="your_key_here"' >> ~/.bashrc
    echo 'export GOOGLE_MAPS_API_KEY="optional_key_here"' >> ~/.bashrc
    source ~/.bashrc

If they are not set, the script asks for them when needed.

## Usage

    python geopolarbear.py                       # interactive mode
    python geopolarbear.py --lang en photo.jpg   # English, single file
    python geopolarbear.py ~/storage/downloads   # whole folder

Type 0 or q in interactive mode to exit.

Warning: photos and video frames sent to Gemini are processed by Google. Only analyze images you have permission to use.

## Troubleshooting

| Problem | Solution |
|---|---|
| Format HEIC butuh pillow-heif | pkg install libheif -y, then pip install pillow-heif --break-system-packages |
| ffmpeg/ffprobe not installed | pkg install ffmpeg -y |
| 404 ... no longer available | Gemini model retired. Update GEMINI_MODELS in the script |
| 401 or 403 from Gemini | Wrong or inactive key. Create a new one |
| Area label instead of Location | Landmark missing from map data. Try a Google Maps key |

## Security

Never commit .env files or real API keys. If a key leaks, delete it and create a new one.

## License

MIT. See LICENSE.

---

Made by Ferdinand Alvares · feedinandalvares@gmail.com
