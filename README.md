# 🤖 Bot Upload Drive Telegram

Bot Telegram untuk mengunggah foto ke Google Drive dengan penamaan file otomatis berdasarkan GPS EXIF foto. Berjalan 24 jam di Railway (gratis).

---

## 📋 Format Nama File

```
Nama_Pleton_DDMMYY_KodeWaktu_Kota.jpg
```

| Contoh | Keterangan |
|--------|------------|
| `Dera_1B_120226_P_Bandung.jpg` | Diambil pagi hari (06:00–10:00) |
| `Dera_1B_120226_M_Bandung.jpg` | Diambil malam hari (18:00–22:00) |
| `Dera_1B_120226_1330_Bandung.jpg` | Di luar rentang P/M, pakai jam |

| Kode | Rentang Waktu |
|------|---------------|
| `P`  | Pagi: 06:00 – 10:00 |
| `M`  | Malam: 18:00 – 22:00 |
| `HHMM` | Di luar rentang di atas |

---

## 📁 Struktur File

```
telegram_bot/
├── bot.py                ← File utama bot
├── file_renamer.py       ← Baca GPS EXIF + rename file otomatis
├── drive_uploader.py     ← Upload ke Google Drive via OAuth2
├── setup_auth.py         ← Login Google sekali saja (di laptop)
├── print_token.py        ← Ambil nilai token untuk Railway
├── Procfile              ← Perintah start untuk Railway
├── runtime.txt           ← Versi Python untuk Railway
├── requirements.txt      ← Daftar library Python
├── .gitignore            ← File yang tidak ikut ke Git
└── README.md             ← Panduan ini
```

> ⚠️ File `token.json`, `client_secret.json`, dan `.env` TIDAK ikut ke Git (sudah ada di .gitignore)

---

## 🚀 Panduan Setup Lengkap

---

### BAGIAN 1 — Persiapan di Laptop (Wajib Dilakukan Dulu)

#### Langkah 1 — Install Library

Buka Command Prompt di folder `telegram_bot`:
```cmd
pip install -r requirements.txt
```

#### Langkah 2 — Buat Bot Telegram

1. Buka Telegram → cari **@BotFather**
2. Ketik `/newbot` → ikuti instruksi
3. Salin **token** yang diberikan

#### Langkah 3 — Setup Google Drive OAuth2

##### 3a. Buat Project Google Cloud
1. Buka [console.cloud.google.com](https://console.cloud.google.com)
2. Klik dropdown project → **New Project** → beri nama → **Create**

##### 3b. Aktifkan Google Drive API
1. Menu ☰ → **APIs & Services → Library**
2. Cari `Google Drive API` → klik → **Enable**

##### 3c. Buat OAuth Consent Screen
1. Menu ☰ → **APIs & Services → OAuth consent screen**
2. Pilih **External** → **Create**
3. Isi **App name** dan **email** → **Save and Continue** hingga selesai
4. Di tab **Test users** → **+ ADD USERS** → masukkan email Google kamu → **Save**

##### 3d. Buat OAuth Client ID
1. Menu ☰ → **APIs & Services → Credentials**
2. **+ CREATE CREDENTIALS** → **OAuth client ID**
3. Application type: **Desktop app** → **Create**
4. Klik **Download JSON** → rename menjadi `client_secret.json`
5. Pindahkan ke folder `telegram_bot`

#### Langkah 4 — Login Google (Sekali Saja)

```cmd
python setup_auth.py
```

Browser terbuka → login akun Google → **Allow** → file `token.json` otomatis dibuat.

> Jika muncul "Access blocked" → tambahkan email kamu di OAuth consent screen → Test users

#### Langkah 5 — Ambil Nilai Token untuk Railway

```cmd
python print_token.py
```

Script ini akan menampilkan dua nilai panjang yang akan digunakan di Railway. **Simpan/copy keduanya.**

---

### BAGIAN 2 — Deploy ke Railway

#### Langkah 6 — Upload Kode ke GitHub

1. Buat akun [github.com](https://github.com) jika belum punya
2. Buat repository baru (klik **+** → **New repository**)
   - Nama bebas, contoh: `telegram-drive-bot`
   - Pilih **Private** (agar kode tidak publik)
   - Klik **Create repository**
3. Upload semua file dari folder `telegram_bot` ke repository tersebut
   - Klik **uploading an existing file**
   - Drag & drop semua file **kecuali**: `token.json`, `client_secret.json`, `.env`
   - Klik **Commit changes**

#### Langkah 7 — Buat Akun Railway

1. Buka [railway.app](https://railway.app)
2. Klik **Login** → pilih **Login with GitHub**
3. Izinkan Railway mengakses GitHub kamu

#### Langkah 8 — Buat Project Baru di Railway

1. Klik **New Project**
2. Pilih **Deploy from GitHub repo**
3. Pilih repository `telegram-drive-bot` yang baru dibuat
4. Railway akan otomatis mendeteksi project Python

#### Langkah 9 — Set Environment Variables di Railway

Ini langkah paling penting! Klik tab **Variables** di project Railway, lalu tambahkan satu per satu:

| Variable | Nilai |
|----------|-------|
| `TELEGRAM_BOT_TOKEN` | Token dari @BotFather |
| `GOOGLE_TOKEN_JSON` | Output baris pertama dari `python print_token.py` |
| `GOOGLE_CLIENT_JSON` | Output baris kedua dari `python print_token.py` |

Cara menambahkan:
1. Klik **+ New Variable**
2. Isi nama variable dan nilainya
3. Klik **Add**
4. Ulangi untuk ketiga variable di atas

#### Langkah 10 — Deploy

1. Klik tab **Deploy**
2. Railway otomatis build dan jalankan bot
3. Lihat log di tab **Logs** — jika berhasil akan muncul:
   ```
   INFO - Bot berjalan...
   ```

Bot sekarang berjalan 24 jam di Railway! 🎉

---

## 📱 Cara Menggunakan Bot

1. Ketik `/start` di Telegram
2. **Masukkan link folder Google Drive** tujuan upload
   - Contoh: `https://drive.google.com/drive/folders/xxxxx`
3. **Masukkan nama dan kode pleton** dalam satu pesan
   - Contoh: `Dera 1B`
4. **Masukkan email** akun Google Drive
5. **Kirim foto sebagai File/Dokumen** (bukan foto biasa!)
   - Tekan ikon 📎 → pilih **File** → pilih foto
   - ⚠️ Foto biasa akan kehilangan data GPS!
6. Bot otomatis rename dan upload ke Drive ✅

---

## 🔄 Jika Token Expired (Perlu Update)

Token Google biasanya bertahan lama, tapi jika suatu saat bot gagal upload dengan error token:

1. Jalankan ulang di laptop:
   ```cmd
   python setup_auth.py
   python print_token.py
   ```
2. Salin nilai `GOOGLE_TOKEN_JSON` yang baru
3. Di Railway → **Variables** → edit `GOOGLE_TOKEN_JSON` → paste nilai baru
4. Railway otomatis redeploy

---

## 🐛 Troubleshooting

| Error | Penyebab | Solusi |
|-------|----------|--------|
| `ValueError: Set TELEGRAM_BOT_TOKEN` | Variable belum diset | Set `TELEGRAM_BOT_TOKEN` di Railway Variables |
| `GOOGLE_TOKEN_JSON` tidak valid | Format JSON salah | Jalankan ulang `print_token.py`, copy ulang |
| Upload gagal 403 | Token expired | Jalankan `setup_auth.py` + update env var |
| GPS `TanpaGPS` | Foto tanpa data GPS | Aktifkan lokasi di kamera saat foto |
| Bot tidak merespons | Bot crash | Cek tab Logs di Railway |

---

## 🛡️ Keamanan

File-file ini **JANGAN** di-upload ke GitHub:
```
token.json           ← Sudah di .gitignore
client_secret.json   ← Sudah di .gitignore
.env                 ← Sudah di .gitignore
```

Nilai sensitif disimpan sebagai **environment variable** di Railway, bukan di kode.
