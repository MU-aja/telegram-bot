"""
setup_auth.py
Jalankan SEKALI untuk login ke akun Google Drive kamu.
Setelah login, token.json akan dibuat otomatis dan bot bisa
upload tanpa perlu login lagi.

Cara pakai:
  python setup_auth.py
"""

import os
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials

SCOPES      = ["https://www.googleapis.com/auth/drive.file"]
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
SECRET_FILE = os.path.join(BASE_DIR, "client_secret.json")
TOKEN_FILE  = os.path.join(BASE_DIR, "token.json")


def main():
    if not os.path.exists(SECRET_FILE):
        print("=" * 60)
        print("❌  File client_secret.json tidak ditemukan!")
        print()
        print("Cara mendapatkannya (GRATIS):")
        print("  1. Buka https://console.cloud.google.com/")
        print("  2. Buat project baru (gratis)")
        print("  3. APIs & Services → Library")
        print("     → cari 'Google Drive API' → Enable")
        print("  4. APIs & Services → Credentials")
        print("     → Create Credentials → OAuth client ID")
        print("  5. Application type: Desktop app → Create")
        print("  6. Download JSON → rename jadi client_secret.json")
        print("  7. Letakkan di folder ini, lalu jalankan ulang")
        print("=" * 60)
        return

    print("🔐 Membuka browser untuk login Google...")
    print("   Pilih akun Google Drive yang ingin digunakan.\n")

    flow = InstalledAppFlow.from_client_secrets_file(SECRET_FILE, SCOPES)

    # Coba buka browser otomatis, fallback ke manual URL
    try:
        creds = flow.run_local_server(port=0, open_browser=True)
    except Exception:
        # Jika tidak ada browser (server/VPS), tampilkan URL manual
        flow.redirect_uri = "urn:ietf:wg:oauth:2.0:oob"
        auth_url, _ = flow.authorization_url(prompt="consent")
        print("🌐 Tidak bisa buka browser otomatis.")
        print(f"\nBuka URL ini di browser kamu:\n\n  {auth_url}\n")
        code = input("Setelah login, tempel kode di sini: ").strip()
        flow.fetch_token(code=code)
        creds = flow.credentials

    with open(TOKEN_FILE, "w") as f:
        f.write(creds.to_json())

    print()
    print("✅ Login berhasil! File token.json telah dibuat.")
    print("   Bot sekarang bisa upload ke Google Drive kamu.")
    print()
    print("▶  Jalankan bot dengan: python bot.py")


if __name__ == "__main__":
    main()
