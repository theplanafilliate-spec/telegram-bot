# bot.py
import os
import asyncio
import logging
from yt_dlp import YoutubeDL
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DOWNLOADS_DIR = "downloads"
os.makedirs(DOWNLOADS_DIR, exist_ok=True)

YDL_OPTS = {
    'format': 'bestvideo+bestaudio/best',
    'outtmpl': os.path.join(DOWNLOADS_DIR, '%(title)s.%(ext)s'),
    'noplaylist': True,
    'merge_output_format': 'mp4',
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Olá! Envie um link de vídeo (YouTube, etc.) ou use /download <url>.\n"
        "Obs: bots conseguem enviar arquivos até ~50 MB."
    )

async def download_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args:
        url = context.args[0]
    else:
        url = (update.message.text or "").strip()
    msg = await update.message.reply_text("Recebi o link — iniciando download...")
    loop = asyncio.get_running_loop()
    filename = None
    try:
        def run_ydl():
            with YoutubeDL(YDL_OPTS) as ydl:
                info = ydl.extract_info(url, download=True)
                fname = ydl.prepare_filename(info)
                base, _ = os.path.splitext(fname)
                for ext in ('.mp4', '.mkv', '.webm', '.mp3', '.m4a', '.ogg'):
                    candidate = base + ext
                    if os.path.exists(candidate):
                        return candidate
                return fname
        filename = await loop.run_in_executor(None, run_ydl)
        if not filename or not os.path.exists(filename):
            await msg.edit_text("Erro: não consegui localizar o arquivo baixado.")
            return
        size = os.path.getsize(filename)
        MAX = 50 * 1024 * 1024
        if size > MAX:
            await msg.edit_text(
                f"Download concluído, mas o arquivo tem {size/1024/1024:.1f} MB. "
                "Bots só conseguem enviar até ~50 MB."
            )
            return
        await update.message.reply_document(document=open(filename, "rb"))
        await msg.edit_text("Pronto — vídeo enviado!")
    except Exception as e:
        logger.exception("Erro ao baixar/enviar")
        await msg.edit_text(f"Erro: {e}")
    finally:
        if filename and os.path.exists(filename):
            try:
                os.remove(filename)
            except Exception:
                pass

def main():
   import os

TOKEN = os.getenv("BOT_TOKEN")

    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("download", download_url))
    app.add_handler(MessageHandler(filters.Regex(r'https?://'), download_url))
    print("Bot iniciado — CTRL+C para parar")
    app.run_polling()

if __name__ == "__main__":
    main()
