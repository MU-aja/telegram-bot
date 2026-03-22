"""
print_token.py
Jalankan di laptop setelah setup_auth.py berhasil.
Script ini akan menampilkan isi token.json dalam satu baris
yang siap di-copy ke Railway environment variable.

Cara pakai:
  python print_token.py
"""

import os
import json

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE = os.path.join(BASE_DIR, "token.json")
SECRET_FILE = os.path.join(BASE_DIR, "client_secret.json")

print("=" * 60)

# ── GOOGLE_TOKEN_JSON ─────────────────────────────────────────
if os.path.exists(TOKEN_FILE):
    with open(TOKEN_FILE, "r") as f:
        token_data = json.load(f)
    token_str = json.dumps(token_data, separators=(",", ":"))
    print("\n✅ Salin nilai ini ke Railway → GOOGLE_TOKEN_JSON:\n")
    print(token_str)
else:
    print("\n❌ token.json tidak ditemukan!")
    print("   Jalankan dahulu: python setup_auth.py")

# ── GOOGLE_CLIENT_JSON ────────────────────────────────────────
print("\n" + "=" * 60)

if os.path.exists(SECRET_FILE):
    with open(SECRET_FILE, "r") as f:
        secret_data = json.load(f)
    secret_str = json.dumps(secret_data, separators=(",", ":"))
    print("\n✅ Salin nilai ini ke Railway → GOOGLE_CLIENT_JSON:\n")
    print(secret_str)
else:
    print("\n❌ client_secret.json tidak ditemukan!")

print("\n" + "=" * 60)
print("\n📋 Ringkasan environment variables yang perlu diset di Railway:")
print("   TELEGRAM_BOT_TOKEN  → token dari @BotFather")
print("   GOOGLE_TOKEN_JSON   → output di atas (baris pertama)")
print("   GOOGLE_CLIENT_JSON  → output di atas (baris kedua)")
print()
