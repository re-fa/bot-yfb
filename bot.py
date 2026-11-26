"""Your files are bot: a folder-driven Telegram bot.

Compiles the start/ tree at startup, then runs the bot.
See docs/ for the full documentation.
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import io
import logging
import sys
import zlib
from collections import defaultdict
from pathlib import Path

import httpx
from dotenv import dotenv_values
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest, Forbidden, RetryAfter, TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from src.compiler import CompileError, Item, Page, compile_project
from src.database import Store

PROJECT_DIR = Path(__file__).resolve().parent
START_DIR = PROJECT_DIR / "start"

_env = dotenv_values(PROJECT_DIR / ".env")
BOT_TOKEN = _env.get("BOT_TOKEN")
ADMIN_ID = int(_env.get("ADMIN_ID") or 0)

MAX_DOWNLOAD = 20 * 1024 * 1024  # Telegram bot limit for files sent by URL
MAX_UPLOAD = 50 * 1024 * 1024    # Telegram bot upload limit
MENU_TEXT = "choose:"
ERROR_TEXT = "Error fetching file! ⚠️"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # keeps the token out of the log
log = logging.getLogger("bot")

user_locks: defaultdict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
ROOT: Page
PAGES: dict[str, Page] = {}
store: Store


# ═══ Navigation ═══

def token_of(page: Page) -> str:
    rel = page.folder.relative_to(START_DIR).as_posix() or "."
    return hashlib.sha1(rel.encode("utf-8")).hexdigest()[:10]


def index_pages(page: Page, out: dict[str, Page]) -> dict[str, Page]:
    out[token_of(page)] = page
    for child in page.children:
        index_pages(child, out)
    return out


def keyboard_for(page: Page) -> InlineKeyboardMarkup | None:
    rows = [
        [InlineKeyboardButton(child.label, callback_data=f"p:{token_of(child)}")]
        for child in page.children
    ]
    if page is not ROOT:
        back = "home" if page.parent is ROOT else f"p:{token_of(page.parent)}"
        rows.append([InlineKeyboardButton("🔙 Back", callback_data=back)])
    return InlineKeyboardMarkup(rows) if rows else None


async def send_content(context, chat_id: int, page: Page) -> None:
    """Texts first, then files, in the order they were written."""
    for text in page.texts:
        await context.bot.send_message(chat_id, text)
    for item in page.items:
        await send_item(context, chat_id, item)


async def show(context, chat_id: int, page: Page, query=None) -> None:
    if page is ROOT or page.has_menu:
        text = page.main if page.main is not None else MENU_TEXT
        markup = keyboard_for(page)
        done = False
        if query is not None:
            try:
                await query.edit_message_text(text, reply_markup=markup)
                done = True
            except BadRequest as e:
                done = "not modified" in str(e).lower()
            except TelegramError:
                done = False
        if not done:
            await context.bot.send_message(chat_id, text, reply_markup=markup)
    await send_content(context, chat_id, page)


# ═══ Sending files ═══

SENDERS = {
    None: ("document", "send_document"),
    "pdf": ("document", "send_document"),
    "picture": ("photo", "send_photo"),
    "video": ("video", "send_video"),
    "voice": ("voice", "send_voice"),
}


def media_id(msg) -> str | None:
    if msg is None:
        return None
    if msg.photo:
        return msg.photo[-1].file_id
    for media in (msg.video, msg.voice, msg.document):
        if media:
            return media.file_id
    return None


async def deliver(context, chat_id: int, kind, media):
    arg, method = SENDERS[kind]
    return await getattr(context.bot, method)(chat_id=chat_id, **{arg: media})


async def remote_signature(url: str) -> tuple[int, int] | None:
    """HEAD request only (no download): size and a tag that changes when the file changes."""
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            r = await client.head(url)
        if r.status_code >= 400:
            return None
        size = int(r.headers.get("content-length") or 0)
        tag = r.headers.get("etag") or r.headers.get("last-modified") or ""
        return size, zlib.crc32(tag.encode("utf-8"))
    except (httpx.HTTPError, ValueError):
        return None


async def download(url: str) -> io.BytesIO:
    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        async with client.stream("GET", url) as r:
            r.raise_for_status()
            buf = io.BytesIO()
            total = 0
            async for chunk in r.aiter_bytes():
                total += len(chunk)
                if total > MAX_DOWNLOAD:
                    raise ValueError("remote file is larger than 20 MB")
                buf.write(chunk)
    buf.seek(0)
    return buf


async def send_local(context, chat_id: int, item: Item) -> None:
    path = item.source.local
    st = path.stat()
    if st.st_size > MAX_UPLOAD:
        raise ValueError("local file is larger than 50 MB")
    name = item.name or path.name
    key = f"{item.kind}|{path}|{name}"
    sig = (st.st_size, st.st_mtime_ns)
    file_id = store.cache_get(key, sig)
    if file_id:
        try:
            await deliver(context, chat_id, item.kind, file_id)
            return
        except TelegramError:
            store.cache_del(key)
    with path.open("rb") as f:
        msg = await deliver(context, chat_id, item.kind, InputFile(f, filename=name))
    store.cache_put(key, sig, media_id(msg))


async def send_remote(context, chat_id: int, item: Item) -> None:
    url = item.source.url
    key = f"{item.kind}|{url}|{item.name or ''}"
    sig = await remote_signature(url)
    if sig:
        file_id = store.cache_get(key, sig)
        if file_id:
            try:
                await deliver(context, chat_id, item.kind, file_id)
                return
            except TelegramError:
                store.cache_del(key)
    if item.name is None:
        msg = await deliver(context, chat_id, item.kind, url)  # Telegram fetches it
    else:
        data = await download(url)  # a new name needs the bytes, Telegram cannot rename URLs
        msg = await deliver(context, chat_id, item.kind, InputFile(data, filename=item.name))
    if sig:
        store.cache_put(key, sig, media_id(msg))


async def send_item(context, chat_id: int, item: Item) -> None:
    try:
        if item.source.local:
            await send_local(context, chat_id, item)
        else:
            await send_remote(context, chat_id, item)
    except (TelegramError, httpx.HTTPError, OSError, ValueError) as e:
        log.error("getfile failed for %s: %s", item.source.label, e)
        await context.bot.send_message(chat_id, ERROR_TEXT)


# ═══ Commands ═══

def is_admin(update: Update) -> bool:
    return bool(ADMIN_ID) and update.effective_user is not None and update.effective_user.id == ADMIN_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    async with user_locks[user.id]:
        store.register(user, "start")
        await show(context, update.effective_chat.id, ROOT)


async def on_nav(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    user = query.from_user
    async with user_locks[user.id]:
        store.register(user, "nav")
        page = ROOT if query.data == "home" else PAGES.get(query.data[2:])
        if page is None:
            await context.bot.send_message(query.message.chat_id, "This page no longer exists. Send /start.")
            return
        await show(context, query.message.chat_id, page, query)


async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Any private message acts like /start, except a broadcast waiting for its content."""
    if is_admin(update) and context.user_data.get("bc_state") == "waiting":
        await broadcast_capture(update, context)
        return
    await start(update, context)


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update):
        await start(update, context)
        return
    total, active, today_i, week_i, last = store.stats()
    if last:
        last_name = f"@{last['username']}" if last["username"] else (last["first_name"] or "—")
    else:
        last_name = "none"
    await update.message.reply_text(
        "📊 Bot statistics\n\n"
        f"👥 Users: {total}\n"
        f"🟢 Active today: {active}\n"
        f"📅 Interactions today: {today_i}\n"
        f"🗓 Interactions, last 7 days: {week_i}\n"
        f"🕐 Latest user: {last_name}"
    )


async def usrs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update):
        await start(update, context)
        return
    rows = store.users()
    if not rows:
        await update.message.reply_text("No users yet.")
        return
    lines = []
    for i, u in enumerate(rows, 1):
        label = f"@{u['username']}" if u["username"] else (u["first_name"] or str(u["id"]))
        mention = f'<a href="tg://user?id={u["id"]}">{html.escape(label)}</a>'
        joined = u["joined"][:16].replace("T", " ")
        lines.append(f"{i}. {mention} · {joined}")
    # Telegram messages hold 4096 characters at most
    chunk, size = [], 0
    for line in lines:
        if size + len(line) > 3500 and chunk:
            await update.message.reply_text("\n".join(chunk), parse_mode=ParseMode.HTML)
            chunk, size = [], 0
        chunk.append(line)
        size += len(line) + 1
    if chunk:
        await update.message.reply_text("\n".join(chunk), parse_mode=ParseMode.HTML)


# ═══ Broadcast (/all) with preview and confirmation ═══

async def broadcast_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update):
        await start(update, context)
        return
    context.user_data["bc_state"] = "waiting"
    await update.message.reply_text("📢 Send the message to broadcast (or /cancel).")


async def broadcast_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update):
        await start(update, context)
        return
    context.user_data.pop("bc_state", None)
    context.user_data.pop("bc_msg", None)
    await update.message.reply_text("❎ Cancelled.")


async def broadcast_capture(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    context.user_data["bc_state"] = "confirm"
    context.user_data["bc_msg"] = (msg.chat_id, msg.message_id)
    await context.bot.copy_message(msg.chat_id, msg.chat_id, msg.message_id)  # preview
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Send", callback_data="bc:yes"),
        InlineKeyboardButton("❌ Cancel", callback_data="bc:no"),
    ]])
    await context.bot.send_message(
        msg.chat_id,
        f"👆 Preview. It will be sent to {len(store.user_ids())} users. Confirm?",
        reply_markup=kb,
    )


async def do_broadcast(context, from_chat: int, message_id: int) -> tuple[int, int, int]:
    ok = blocked = failed = 0
    for uid in store.user_ids():
        for attempt in range(2):
            try:
                await context.bot.copy_message(uid, from_chat, message_id)
                ok += 1
            except Forbidden:
                store.mark_blocked(uid)
                blocked += 1
            except RetryAfter as e:
                wait = e.retry_after
                wait = wait.total_seconds() if hasattr(wait, "total_seconds") else wait
                await asyncio.sleep(wait + 1)
                continue
            except TelegramError as e:
                log.warning("broadcast to %s failed: %s", uid, e)
                failed += 1
            break
        await asyncio.sleep(0.05)
    return ok, blocked, failed


async def broadcast_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update):
        return
    action = query.data.split(":", 1)[1]
    payload = context.user_data.get("bc_msg")
    if context.user_data.get("bc_state") != "confirm" or not payload:
        await query.edit_message_text("This action has expired. Send /all again.")
        return
    context.user_data.pop("bc_state", None)
    context.user_data.pop("bc_msg", None)
    if action == "no":
        await query.edit_message_text("❎ Cancelled.")
        return
    await query.edit_message_text("⏳ Sending...")
    ok, blocked, failed = await do_broadcast(context, *payload)
    await query.edit_message_text(f"✅ Delivered: {ok}\n🚫 Blocked the bot: {blocked}\n⚠️ Failed: {failed}")


async def on_error(update, context: ContextTypes.DEFAULT_TYPE) -> None:
    log.error("Unexpected error", exc_info=context.error)


# ═══ Startup ═══

def main() -> None:
    global ROOT, PAGES, store
    if not BOT_TOKEN:
        print("Error: BOT_TOKEN is missing in .env", file=sys.stderr)
        sys.exit(1)
    try:
        ROOT = compile_project(PROJECT_DIR)
    except CompileError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
    PAGES = index_pages(ROOT, {})
    store = Store(PROJECT_DIR / "database.sqlite3")

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .concurrent_updates(True)
        .connect_timeout(30)
        .read_timeout(60)
        .write_timeout(120)
        .pool_timeout(30)
        .build()
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("usrs", usrs))
    app.add_handler(CommandHandler("all", broadcast_start))
    app.add_handler(CommandHandler("cancel", broadcast_cancel))
    app.add_handler(CallbackQueryHandler(on_nav, pattern=r"^(p:[0-9a-f]+|home)$"))
    app.add_handler(CallbackQueryHandler(broadcast_confirm, pattern=r"^bc:(yes|no)$"))
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE, on_message))
    app.add_error_handler(on_error)

    print("Your files are bot is running...")
    app.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
