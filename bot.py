import os
import re
import logging
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove

# Baca file .env otomatis
load_dotenv()
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes, ConversationHandler
)
from drive_uploader import upload_to_drive
from file_renamer import rename_file

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ─── States ───────────────────────────────────────────────────────────────────
(
    STATE_DRIVE_LINK,
    STATE_NAMA_PLETON,
    STATE_EMAIL,
    STATE_TERIMA_FILE,
) = range(4)


# ─── /start ───────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "👋 *Halo! Selamat datang di Bot Upload Drive.*\n\n"
        "Bot ini akan membantu kamu mengunggah foto ke Google Drive dengan penamaan otomatis.\n\n"
        "📁 *Langkah 1/3:*\n"
        "Kirimkan *link Google Drive folder* tujuan upload.\n\n"
        "_Contoh: https://drive.google.com/drive/folders/xxxxx_",
        parse_mode="Markdown"
    )
    return STATE_DRIVE_LINK


# ─── Terima Drive Link ─────────────────────────────────────────────────────────
async def terima_drive_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    link = update.message.text.strip()
    if "drive.google.com" not in link:
        await update.message.reply_text(
            "❌ Link tidak valid. Harap masukkan link Google Drive yang benar.\n"
            "_Contoh: https://drive.google.com/drive/folders/xxxxx_",
            parse_mode="Markdown"
        )
        return STATE_DRIVE_LINK

    context.user_data["drive_link"] = link
    await update.message.reply_text(
        "✅ Link Drive tersimpan!\n\n"
        "👤 *Langkah 2/3:*\n"
        "Kirimkan *nama dan kode pleton* kamu dalam satu pesan.\n\n"
        "_Format: `Nama KodePleton`_\n"
        "_Contoh: `Dera 1B`_",
        parse_mode="Markdown"
    )
    return STATE_NAMA_PLETON


# ─── Terima Nama + Pleton ──────────────────────────────────────────────────────
async def terima_nama_pleton(update: Update, context: ContextTypes.DEFAULT_TYPE):
    teks = update.message.text.strip()
    bagian = teks.split()
    if len(bagian) < 2:
        await update.message.reply_text(
            "❌ Format salah. Harap kirim nama dan kode pleton dalam satu pesan.\n"
            "_Contoh: `Dera 1B`_",
            parse_mode="Markdown"
        )
        return STATE_NAMA_PLETON

    nama = bagian[0]
    pleton = bagian[1]
    context.user_data["nama"] = nama
    context.user_data["pleton"] = pleton

    await update.message.reply_text(
        f"✅ Tersimpan: *{nama}* - Pleton *{pleton}*\n\n"
        "📧 *Langkah 3/3:*\n"
        "Kirimkan *email akun Google Drive* yang memiliki akses ke folder tersebut.",
        parse_mode="Markdown"
    )
    return STATE_EMAIL


# ─── Terima Email ──────────────────────────────────────────────────────────────
async def terima_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    email = update.message.text.strip()
    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        await update.message.reply_text(
            "❌ Format email tidak valid. Coba lagi."
        )
        return STATE_EMAIL

    context.user_data["email"] = email

    nama = context.user_data["nama"]
    pleton = context.user_data["pleton"]

    await update.message.reply_text(
        f"🎉 *Setup selesai!*\n\n"
        f"📋 *Ringkasan:*\n"
        f"• Nama: `{nama}`\n"
        f"• Pleton: `{pleton}`\n"
        f"• Email: `{email}`\n\n"
        f"📸 Sekarang kirimkan *foto/file* yang ingin diunggah.\n"
        f"Bot akan otomatis:\n"
        f"  ✔ Membaca GPS dari foto\n"
        f"  ✔ Menentukan waktu (Pagi/Malam)\n"
        f"  ✔ Menamai file sesuai format\n"
        f"  ✔ Mengunggah ke Google Drive\n\n"
        f"_Format nama: `{nama}_{pleton}_DDMMYY_P/M_Kota.jpg`_\n\n"
        f"Ketik /reset untuk memulai ulang.",
        parse_mode="Markdown"
    )
    return STATE_TERIMA_FILE


# ─── Terima File/Foto ──────────────────────────────────────────────────────────
async def terima_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    nama = context.user_data.get("nama", "Unknown")
    pleton = context.user_data.get("pleton", "XX")
    drive_link = context.user_data.get("drive_link", "")

    # Ambil file dari pesan
    file_obj = None
    ext = "jpg"

    if msg.photo:
        # Telegram kompres foto — minta user kirim sebagai dokumen untuk EXIF
        await msg.reply_text(
            "⚠️ Foto terdeteksi sebagai *foto biasa* (Telegram akan kompres & hapus EXIF).\n\n"
            "Untuk membaca GPS, mohon kirim sebagai *📎 File/Dokumen* bukan foto.\n"
            "Caranya: Tekan ikon lampiran → pilih *File* → pilih foto.",
            parse_mode="Markdown"
        )
        return STATE_TERIMA_FILE

    elif msg.document:
        doc = msg.document
        mime = doc.mime_type or ""
        if not mime.startswith("image/"):
            await msg.reply_text("❌ Hanya file gambar yang didukung (jpg, png, dll).")
            return STATE_TERIMA_FILE
        ext = mime.split("/")[-1]
        if ext == "jpeg":
            ext = "jpg"
        file_obj = await doc.get_file()
    else:
        await msg.reply_text("❌ Kirim file gambar sebagai *dokumen*, bukan foto biasa.", parse_mode="Markdown")
        return STATE_TERIMA_FILE

    await msg.reply_text("⏳ Memproses file... mohon tunggu.")

    # Unduh file sementara
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
        tmp_path = tmp.name

    await file_obj.download_to_drive(tmp_path)

    try:
        # Rename file
        nama_baru, info = rename_file(tmp_path, nama, pleton, ext)
        new_path = os.path.join(os.path.dirname(tmp_path), nama_baru)
        os.rename(tmp_path, new_path)

        # Upload ke Drive
        result = upload_to_drive(new_path, drive_link, nama_baru)

        kota = info.get("kota", "Unknown")
        waktu_kode = info.get("waktu_kode", "?")
        tanggal = info.get("tanggal", "?")
        jam = info.get("jam", "?")

        waktu_label = "🌅 Pagi (06.00-10.00)" if waktu_kode == "P" else "🌙 Malam (18.00-22.00)" if waktu_kode == "M" else f"🕐 {jam}"

        await msg.reply_text(
            f"✅ *File berhasil diupload!*\n\n"
            f"📄 Nama file: `{nama_baru}`\n"
            f"📍 Lokasi GPS: *{kota}*\n"
            f"🕐 Waktu: *{waktu_label}*\n"
            f"📅 Tanggal: *{tanggal}*\n\n"
            f"🔗 [Lihat di Google Drive]({result})\n\n"
            f"Kirim foto lain atau /reset untuk mulai ulang.",
            parse_mode="Markdown",
            disable_web_page_preview=True
        )

    except Exception as e:
        logger.error(f"Error: {e}")
        await msg.reply_text(
            f"❌ Terjadi kesalahan: `{str(e)}`\n\n"
            f"Pastikan:\n"
            f"• Foto mengandung data GPS (EXIF)\n"
            f"• Link Drive valid dan dapat diakses\n"
            f"• Service account memiliki akses ke folder",
            parse_mode="Markdown"
        )
    finally:
        for path in [tmp_path, new_path if 'new_path' in dir() else None]:
            if path and os.path.exists(path):
                try:
                    os.remove(path)
                except:
                    pass

    return STATE_TERIMA_FILE


# ─── /reset ───────────────────────────────────────────────────────────────────
async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("🔄 Data direset. Memulai ulang...")
    return await start(update, context)


# ─── /cancel ──────────────────────────────────────────────────────────────────
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "❌ Sesi dibatalkan. Ketik /start untuk memulai lagi.",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not TOKEN:
        raise ValueError("Set TELEGRAM_BOT_TOKEN di environment variable!")

    app = Application.builder().token(TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            STATE_DRIVE_LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, terima_drive_link)],
            STATE_NAMA_PLETON: [MessageHandler(filters.TEXT & ~filters.COMMAND, terima_nama_pleton)],
            STATE_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, terima_email)],
            STATE_TERIMA_FILE: [
                MessageHandler(filters.Document.ALL | filters.PHOTO, terima_file),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("reset", reset),
        ],
        allow_reentry=True,
    )

    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("start", start))

    logger.info("Bot berjalan...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
