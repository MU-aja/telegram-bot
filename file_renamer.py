"""
file_renamer.py
Mengekstrak GPS dari EXIF foto, reverse geocode ke nama kota,
lalu mengembalikan nama file dengan format:
  Nama_Pleton_DDMMYY_P/M_Kota.ext

Kode waktu:
  P = Pagi   06:00 – 10:00
  M = Malam  18:00 – 22:00
  (di luar rentang tersebut, kode akan berisi jam seperti "1130")
"""

import os
import re
import math
import struct
import urllib.request
import urllib.parse
import json
from datetime import datetime


# ──────────────────────────────────────────────────────────────────────────────
# 1. Baca EXIF tanpa library eksternal
# ──────────────────────────────────────────────────────────────────────────────

def _baca_exif(path: str) -> dict:
    """
    Membaca tag EXIF dari JPEG secara manual (tanpa Pillow/exifread).
    Mengembalikan dict dengan kunci: 'gps_lat', 'gps_lon', 'datetime'.
    """
    hasil = {}
    try:
        with open(path, "rb") as f:
            data = f.read()

        # Cari marker APP1 (0xFFE1)
        i = 0
        while i < len(data) - 1:
            if data[i] == 0xFF and data[i + 1] == 0xE1:
                panjang = struct.unpack(">H", data[i + 2:i + 4])[0]
                app1 = data[i + 4:i + 2 + panjang]
                if app1[:4] == b"Exif":
                    _parse_tiff(app1[6:], hasil)
                break
            i += 1
    except Exception:
        pass
    return hasil


def _parse_tiff(data: bytes, hasil: dict):
    """Parse TIFF/EXIF header sederhana untuk mengambil GPS IFD dan DateTime."""
    if len(data) < 8:
        return

    # Endianness
    bo = ">" if data[:2] == b"MM" else "<"
    fmt_w = bo + "H"
    fmt_l = bo + "I"

    def ru16(off): return struct.unpack_from(fmt_w, data, off)[0]
    def ru32(off): return struct.unpack_from(fmt_l, data, off)[0]

    ifd0_off = ru32(4)
    _baca_ifd(data, ifd0_off, bo, hasil)


def _rational(data, off, bo):
    num = struct.unpack_from(bo + "I", data, off)[0]
    den = struct.unpack_from(bo + "I", data, off + 4)[0]
    return num / den if den else 0


def _baca_ifd(data: bytes, offset: int, bo: str, hasil: dict):
    fmt_w = bo + "H"
    fmt_l = bo + "I"

    def ru16(off): return struct.unpack_from(fmt_w, data, off)[0]
    def ru32(off): return struct.unpack_from(fmt_l, data, off)[0]

    try:
        n = ru16(offset)
    except Exception:
        return

    for i in range(n):
        base = offset + 2 + i * 12
        tag   = ru16(base)
        typ   = ru16(base + 2)
        count = ru32(base + 4)
        val_off = base + 8

        # Tag 0x8825 = GPSInfo IFD
        if tag == 0x8825:
            gps_ifd = ru32(val_off)
            _baca_gps_ifd(data, gps_ifd, bo, hasil)

        # Tag 0x0132 = DateTime
        if tag == 0x0132:
            str_off = ru32(val_off) if count > 4 else val_off
            try:
                dt_str = data[str_off:str_off + 19].decode("ascii", errors="ignore")
                hasil["datetime"] = dt_str
            except Exception:
                pass


def _baca_gps_ifd(data: bytes, offset: int, bo: str, hasil: dict):
    fmt_w = bo + "H"
    fmt_l = bo + "I"

    def ru16(off): return struct.unpack_from(fmt_w, data, off)[0]
    def ru32(off): return struct.unpack_from(fmt_l, data, off)[0]

    try:
        n = ru16(offset)
    except Exception:
        return

    gps = {}
    for i in range(n):
        base = offset + 2 + i * 12
        tag   = ru16(base)
        typ   = ru16(base + 2)
        count = ru32(base + 4)
        val_off = base + 8

        # GPS tag: 1=LatRef, 2=Lat, 3=LonRef, 4=Lon
        if tag == 1:  # LatRef
            gps["lat_ref"] = chr(data[val_off])
        elif tag == 3:  # LonRef
            gps["lon_ref"] = chr(data[val_off])
        elif tag in (2, 4):  # Lat / Lon
            rat_off = ru32(val_off)
            derajat = _rational(data, rat_off, bo)
            menit   = _rational(data, rat_off + 8, bo)
            detik   = _rational(data, rat_off + 16, bo)
            nilai   = derajat + menit / 60 + detik / 3600
            if tag == 2:
                gps["lat"] = nilai
            else:
                gps["lon"] = nilai

    if "lat" in gps and "lon" in gps:
        lat = gps["lat"] * (-1 if gps.get("lat_ref", "N") == "S" else 1)
        lon = gps["lon"] * (-1 if gps.get("lon_ref", "E") == "W" else 1)
        hasil["gps_lat"] = lat
        hasil["gps_lon"] = lon


# ──────────────────────────────────────────────────────────────────────────────
# 2. Reverse geocode (Nominatim – tanpa API key)
# ──────────────────────────────────────────────────────────────────────────────

def reverse_geocode(lat: float, lon: float) -> str:
    """Mengembalikan nama kota dari koordinat GPS."""
    url = (
        f"https://nominatim.openstreetmap.org/reverse"
        f"?lat={lat}&lon={lon}&format=json&zoom=10"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "TelegramDriveBot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
        addr = data.get("address", {})
        # Prioritas: city → town → county → state
        kota = (
            addr.get("city")
            or addr.get("town")
            or addr.get("county")
            or addr.get("state")
            or "Unknown"
        )
        return kota.replace(" ", "")
    except Exception:
        return "Unknown"


# ──────────────────────────────────────────────────────────────────────────────
# 3. Kode waktu
# ──────────────────────────────────────────────────────────────────────────────

def kode_waktu(jam: int, menit: int) -> str:
    """
    P = 06:00 – 10:00
    M = 18:00 – 22:00
    Lainnya = jam dalam format 4 digit (misal 1130)
    """
    total_menit = jam * 60 + menit
    if 6 * 60 <= total_menit < 10 * 60:
        return "P"
    if 18 * 60 <= total_menit < 22 * 60:
        return "M"
    return f"{jam:02d}{menit:02d}"


# ──────────────────────────────────────────────────────────────────────────────
# 4. Fungsi utama
# ──────────────────────────────────────────────────────────────────────────────

def rename_file(path: str, nama: str, pleton: str, ext: str) -> tuple[str, dict]:
    """
    Membaca EXIF dari file di `path`, lalu mengembalikan:
      (nama_file_baru, info_dict)

    info_dict berisi: kota, waktu_kode, tanggal, jam
    """
    exif = _baca_exif(path)

    # ── Waktu ─────────────────────────────────────────────────────────────────
    dt_str = exif.get("datetime", "")
    try:
        # Format EXIF: "YYYY:MM:DD HH:MM:SS"
        dt = datetime.strptime(dt_str, "%Y:%m:%d %H:%M:%S")
    except Exception:
        dt = datetime.now()

    tanggal_str = dt.strftime("%d%m%y")          # DDMMYY
    jam_str     = dt.strftime("%H:%M")
    kode_w      = kode_waktu(dt.hour, dt.minute)

    # ── Lokasi ────────────────────────────────────────────────────────────────
    lat = exif.get("gps_lat")
    lon = exif.get("gps_lon")

    if lat is not None and lon is not None:
        kota = reverse_geocode(lat, lon)
    else:
        kota = "TanpaGPS"

    # ── Bersihkan karakter nama ───────────────────────────────────────────────
    nama_bersih   = re.sub(r"[^A-Za-z0-9]", "", nama)
    pleton_bersih = re.sub(r"[^A-Za-z0-9]", "", pleton)
    kota_bersih   = re.sub(r"[^A-Za-z0-9]", "", kota)
    ext_bersih    = ext.lower().lstrip(".")

    nama_file = f"{nama_bersih}_{pleton_bersih}_{tanggal_str}_{kode_w}_{kota_bersih}.{ext_bersih}"

    info = {
        "kota": kota,
        "waktu_kode": kode_w,
        "tanggal": dt.strftime("%d-%m-%Y"),
        "jam": jam_str,
        "lat": lat,
        "lon": lon,
    }

    return nama_file, info
