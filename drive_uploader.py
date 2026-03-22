"""
drive_uploader.py
Upload file ke Google Drive menggunakan OAuth2 akun pribadi Google.
Kompatibel dengan Railway (token disimpan di environment variable).

Environment variables yang dibutuhkan:
  - GOOGLE_TOKEN_JSON   : Isi token.json dalam bentuk string JSON
  - GOOGLE_CLIENT_JSON  : Isi client_secret.json dalam bentuk string JSON
"""

import os
import re
import json
import tempfile
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/drive.file"]


def _get_service():
    creds = None

    # ── Baca token dari environment variable (Railway) ────────────────────────
    token_json_str = os.environ.get("GOOGLE_TOKEN_JSON")
    if token_json_str:
        try:
            token_data = json.loads(token_json_str)
            creds = Credentials.from_authorized_user_info(token_data, SCOPES)
        except Exception as e:
            raise RuntimeError(f"❌ Gagal membaca GOOGLE_TOKEN_JSON: {e}")
    else:
        # ── Fallback: baca dari file lokal (untuk development di laptop) ──────
        token_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "token.json")
        if os.path.exists(token_file):
            creds = Credentials.from_authorized_user_file(token_file, SCOPES)
        else:
            raise RuntimeError(
                "❌ Token tidak ditemukan!\n"
                "Di Railway: set environment variable GOOGLE_TOKEN_JSON\n"
                "Di laptop: jalankan python setup_auth.py"
            )

    # ── Refresh jika expired ──────────────────────────────────────────────────
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        # Simpan token baru ke env var tidak bisa di runtime,
        # tapi refresh_token biasanya tidak berubah jadi tetap valid

    if not creds or not creds.valid:
        raise RuntimeError(
            "❌ Token tidak valid. Jalankan ulang setup_auth.py di laptop "
            "lalu update GOOGLE_TOKEN_JSON di Railway."
        )

    return build("drive", "v3", credentials=creds)


def _extract_folder_id(drive_link: str) -> str:
    """Ekstrak folder ID dari berbagai format link Google Drive."""
    m = re.search(r"/folders/([a-zA-Z0-9_-]+)", drive_link)
    if m:
        return m.group(1)
    m = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", drive_link)
    if m:
        return m.group(1)
    raise ValueError(f"Tidak dapat mengekstrak folder ID dari: {drive_link}")


def upload_to_drive(file_path: str, drive_link: str, file_name: str) -> str:
    """
    Upload file ke Google Drive folder.

    Parameters:
        file_path  : path file lokal
        drive_link : link folder Google Drive tujuan
        file_name  : nama file di Drive

    Returns:
        URL file di Google Drive
    """
    folder_id = _extract_folder_id(drive_link)
    service   = _get_service()

    ext = file_name.rsplit(".", 1)[-1].lower()
    mime_map = {
        "jpg":  "image/jpeg",
        "jpeg": "image/jpeg",
        "png":  "image/png",
        "gif":  "image/gif",
        "webp": "image/webp",
        "heic": "image/heic",
    }
    mime_type = mime_map.get(ext, "application/octet-stream")

    file_metadata = {
        "name":    file_name,
        "parents": [folder_id],
    }
    media = MediaFileUpload(file_path, mimetype=mime_type, resumable=True)

    uploaded = service.files().create(
        body=file_metadata,
        media_body=media,
        fields="id, webViewLink"
    ).execute()

    file_id = uploaded.get("id")

    # Beri akses anyone with link
    service.permissions().create(
        fileId=file_id,
        body={"role": "reader", "type": "anyone"},
    ).execute()

    return uploaded.get("webViewLink", f"https://drive.google.com/file/d/{file_id}/view")
