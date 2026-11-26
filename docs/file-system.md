# 🗂 File system

The project has a clear split: the **menu** lives in `start/`, and the **bot's own files** live beside it in `files/`.

```text
bot-yfb/
├── bot.py              ← entry point
├── src/                ← the compiler and storage (do not edit)
├── start/              ← the menu tree: pages and buttons
├── files/              ← your files: pictures, PDFs, notes
├── docs/               ← this documentation
├── .env                ← BOT_TOKEN and ADMIN_ID
└── requirements.txt
```

## `start/`: the menu

The bot starts reading the menu at `start/`.

| Rule | Effect |
| --- | --- |
| `start/init.yfb` | The welcome message and the first buttons |
| A subfolder with `init.yfb` | A button, and a page when pressed |
| A subfolder **without** `init.yfb` | **Not shown.** Its contents are hidden |
| An empty `init.yfb` | The folder still shows as a button |
| Hidden names (starting with `.`) | Ignored |
| Symbolic links | Ignored |

> **Why hidden by default?** A folder can hold files your bot needs without showing them to users. Add `init.yfb` (even empty) when you want the folder to appear.

### Button order

Buttons are sorted by name, with numbers in natural order: `2 Chapter` comes before `10 Chapter`.

### `btn_name.yfb`

Put a text file named `btn_name.yfb` in a folder that has `init.yfb`, and its content becomes the button label:

```text
start/
└── 1-math/
    ├── init.yfb
    └── btn_name.yfb      ← contains: مادة الرياضيات
```

The button shows `مادة الرياضيات`, while the folder keeps an English name for your terminal. Without this file, the folder name is the label.

## `files/`: your bot's files

Put the files your functions use here: pictures, PDFs, text notes. They are **not** shown in the menu, because the menu lives in `start/`.

Reference them with `src:` from anywhere:

```text
getfile(picture, src:files/pics/photo.png, photo.png);
main(src:files/texts/welcome.md);
```

## `src:` paths

`src:` means "from the project root", which is the folder that holds `bot.py`.

| Written in `start/Math/init.yfb` | Points to |
| --- | --- |
| `src:files/pics/a.png` | `bot-yfb/files/pics/a.png` |
| `src:start/Rules/init.yfb` | `bot-yfb/start/Rules/init.yfb` |

Paths without `src:` are relative to the folder of the `init.yfb` file: `hello.md`, `./hello.md` and `../notes/x.txt` all work.

## Changes need a restart

The compiler reads the whole `start/` tree **once**, when the bot starts. After you change any `init.yfb`, `.md`, `.txt` or `btn_name.yfb` file, restart the bot. Files sent with `getfile` are read when sent, so their content is always fresh, but a new or renamed file in the code needs a restart too.

## Nothing is sent automatically

Unlike the first version, a folder does not send its files by itself. **Only `getfile` sends files.** A file sitting in a folder is ignored until a function uses it. This keeps every page exactly as you wrote it.
