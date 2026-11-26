# 📚 Your files are bot (`bot-yfb`)

**Build a Telegram bot with folders and a few lines of code.**

Every folder is a page, every subfolder is a button, and a small `init.yfb` file says what each page shows and sends. Pictures, videos, voice notes, PDFs and any other file can be sent from a link on the internet, or from your own files, with no download on your server.

- 📁 **Folders are the menu.** Create a folder, add an `init.yfb`, and it becomes a button.
- ✍️ **Simple functions.** `main`, `text` and `getfile` cover messages, pages and files.
- 🌐 **Remote files.** `getfile` can send a file straight from a URL.
- 🛡️ **Checked before it runs.** A mistake in a file stops the bot at startup, with a clear English message that names the file and the line.
- 👑 **Admin tools.** `/stats`, `/usrs` and a broadcast with preview and confirmation.
- 🗄️ **SQLite**, with no server to install.

## 📖 Documentation

| Read this | To learn |
| --- | --- |
| [docs/index.md](docs/index.md) | An overview and a complete example |
| [docs/file-system.md](docs/file-system.md) | How `start/`, `files/`, `init.yfb`, `btn_name.yfb` and `src:` paths work |
| [docs/functions.md](docs/functions.md) | `main`, `text`, `getfile`, kinds, escapes and message order |
| [docs/commands.md](docs/commands.md) | User and admin commands |
| [docs/errors.md](docs/errors.md) | Every compile and runtime message, and how to fix it |

## 🚀 Quick start

### 1. Requirements

- Python **3.10** or newer
- A bot token from [@BotFather](https://t.me/BotFather)
- Your numeric Telegram ID (ask [@userinfobot](https://t.me/userinfobot))

### 2. Get the project

```bash
git clone https://github.com/re-fa/bot-yfb.git
cd bot-yfb
```

### 3. Install the requirements

Linux and Ubuntu:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Termux:

```bash
pkg install python
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Create `.env`

Create a file named `.env` next to `bot.py`:

```text
BOT_TOKEN=123456:your-token-here
ADMIN_ID=123456789
```

> Keep `.env` private. Never commit it. If your token leaks, revoke it in BotFather with `/revoke`.

### 5. Create your menu

Create a `start/` folder next to `bot.py`, and add an `init.yfb`:

```bash
mkdir -p start/Math
echo 'main("Welcome!");' > start/init.yfb
echo 'main("The Math page");' > start/Math/init.yfb
```

Then read [docs/functions.md](docs/functions.md) to add files and more.

### 6. Run

```bash
python bot.py
```

When you see `Your files are bot is running...`, open your bot in Telegram and send `/start`.

Keep it running after you close the terminal with `tmux`, or with a `systemd` service.

## 🧭 Project layout

```text
bot-yfb/
├── bot.py           ← entry point
├── src/
│   ├── compiler.py  ← reads and checks init.yfb files
│   └── database.py  ← SQLite storage
├── docs/            ← full documentation
├── start/           ← your menu (created by you, not in the repository)
├── files/           ← your files (created by you, not in the repository)
├── .env             ← your token and ID (not in the repository)
└── requirements.txt
```

## 🤝 Contributing

Issues and pull requests are welcome.

## 📄 License

Released under the [MIT License](LICENSE).
