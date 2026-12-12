<div align="center">

# 🐻‍❄️ Geopolarbear

**Polar Bear Photo & Video Tracker**

Baca lokasi dari metadata foto dan video, dan biarkan AI menebak lokasi saat GPS tidak ada.

![python](https://img.shields.io/badge/python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white)
![platform](https://img.shields.io/badge/platform-Termux-black?style=for-the-badge&logo=android&logoColor=white)
![license](https://img.shields.io/badge/license-MIT-green?style=for-the-badge)

</div>

---

## ✨ Fitur

| | Fitur | Keterangan |
|---|---|---|
| 📍 | **Baca GPS** | Koordinat, tinggi, waktu, dan kamera dari EXIF foto |
| 🎞️ | **Video** | Metadata MP4, MOV, 3GP, MKV, WebM, plus 3 frame jika GPS hilang |
| 🤖 | **AI OSINT** | Gemini menebak lokasi dari papan nama, plat, arsitektur, dan vegetasi |
| 🗺️ | **Verifikasi peta** | Google Maps (opsional) atau OpenStreetMap (gratis, tanpa key) |
| 🏷️ | **Label jelas** | *Lokasi* untuk landmark, *Area* untuk pusat wilayah |
| 🌐 | **Dua bahasa** | Bahasa Indonesia dan English |

---

## 🚀 Instalasi di Termux

**1. Install paket sistem**

```bash
pkg update -y && pkg upgrade -y
pkg install python git ffmpeg libheif -y
```

**2. Clone repo**

```bash
cd ~
git clone https://github.com/feedinandalvares/Geopolarbear.git geopolarbear
cd geopolarbear
```

**3. Install dependensi Python**

```bash
pip install -r requirements.txt --break-system-packages
```

**4. Buat perintah `geo`**

```bash
echo 'alias geo="python ~/geopolarbear/geopolarbear.py"' >> ~/.bashrc
source ~/.bashrc
```

**5. Simpan API key Gemini** (opsional, bisa juga dimasukkan saat dijalankan)

```bash
echo 'export GEMINI_API_KEY="key_kamu"' >> ~/.bashrc
source ~/.bashrc
```

---

## 🧭 Cara Pakai

Cukup ketik `geo`:

| Perintah | Fungsi |
|---|---|
| `geo` | Mode interaktif (pilih bahasa, lalu masukkan path) |
| `geo --lang en foto.jpg` | Scan satu foto dalam English |
| `geo ~/storage/downloads` | Scan seluruh folder |

Di mode interaktif, ketik `0` atau `q` untuk keluar.

### Alur kerja

```
Foto/video ──► ada GPS? ──► ya ──► tampilkan koordinat + nama wilayah
                  │
                  └──► tidak ──► kirim ke Gemini ──► cocokkan dengan peta
```

> ⚠️ Foto dan frame video yang dikirim ke Gemini diproses oleh Google. Gunakan hanya untuk gambar yang kamu punya izin untuk analisis.

---

## 🛠️ Troubleshooting

| Masalah | Solusi |
|---|---|
| `geo: command not found` | Jalankan `source ~/.bashrc` atau restart Termux |
| `Format HEIC butuh pillow-heif` | `pkg install libheif -y` lalu `pip install pillow-heif --break-system-packages` |
| `ffmpeg/ffprobe belum terpasang` | `pkg install ffmpeg -y` |
| `404 ... no longer available` | Model Gemini sudah pensiun. Ubah `GEMINI_MODELS` di script |
| `401` atau `403` dari Gemini | Key salah atau tidak aktif. Buat key baru di AI Studio |
| Label **Area**, bukan **Lokasi** | Landmark tidak ada di data peta. Coba pakai Google Maps key |

---

## 🔐 Keamanan

- Jangan pernah commit file `.env` atau API key asli.
- Kalau key bocor, hapus dan buat yang baru.
- `.gitignore` sudah mengabaikan foto, video, dan cache pribadi.

---

## 📄 Lisensi

MIT. Lihat [LICENSE](LICENSE).

<div align="center">

Dibuat oleh **Ferdinand Alvares** · feedinandalvares@gmail.com

</div>
