# ⚙️ Functions

Each `init.yfb` file is a list of function calls. Every call ends with `;`.

```text
main("Hello");
text("Second message");
getfile(pdf, https://example.com/a.pdf, a.pdf);
```

> **Rules for every line**
> - End every call with `;`.
> - Separate arguments with `, ` (comma **and** one space).
> - A single argument sits right inside the brackets: `getfile(url);`.

---

## `main`

The message that carries the buttons. It is the page's own text, shown above the subfolder buttons.

```text
main("Welcome to the Math page");
main(hello.md);
main(src:texts/welcome.txt);
```

| Rule | Detail |
| --- | --- |
| Count | At most **one** `main` per file |
| Argument | A quoted text `"..."` or a path to a `.md` / `.txt` file |
| Paths | Relative to the folder of `init.yfb`. `../` and `./` work. `src:` starts at the project root |
| Length | 4096 characters at most |

If a folder has subfolders but no `main`, the message is `choose:`.

---

## `text`

A message sent **after** the buttons message. It does not open a page: the folder stays a button on its parent page.

```text
text("Office hours: Sunday to Thursday");
text(../notes/summary.txt);
```

Use `text` for extra information next to a menu. Several `text` calls are allowed and are sent in the order written.

---

## `getfile`

Sends a file to the user.

```text
getfile(https://example.com/file.txt);
getfile(https://example.com/file.txt, new_name.txt);
getfile(pdf, https://example.com/lesson.pdf, lesson.pdf);
getfile(picture, src:files/pics/photo.png, photo.png);
```

### Arguments

| Position | Required | Meaning |
| --- | --- | --- |
| `kind` | No | `picture`, `video`, `voice` or `pdf`. Without it the file is sent as a document |
| source | Yes | A `https://` URL, or `src:` followed by a path from the project root |
| new name | No | The name the user sees. Without it the original name is kept |

### Kinds

| Kind | Sent as | Notes |
| --- | --- | --- |
| *(none)* | Document | Any file type, original name |
| `pdf` | Document | Same as none, for readability |
| `picture` | Photo | Telegram compresses photos. Best for `.png` / `.jpg` |
| `video` | Video | `.mp4` works best |
| `voice` | Voice message | Telegram expects OGG (Opus). Other formats may fail |

An unknown kind, such as `getfile(gif, ...)`, is a **compile error** and the bot does not start.

### Remote files and names

- **Without a new name**, Telegram fetches the file from the URL itself. The bot does not download it.
- **With a new name**, the bot downloads the file (up to 20 MB) and uploads it with the new name, because Telegram cannot rename files sent by URL.
- Files larger than 20 MB by URL, or files Telegram cannot fetch, show `Error fetching file! ⚠️` to the user.

---

## Escapes inside quotes

Only inside quoted text, a backslash `\` starts an escape:

| You write | The user sees |
| --- | --- |
| `\n` | a new line |
| `\"` | `"` |
| `\'` | `'` |
| `\\` | `\` |

```text
main("He said \"hi\"\nsecond line");
main('It\'s also fine, and "quotes" need no escape here');
```

Any other escape, such as `\q`, is a compile error. Escapes do not work in file names or URLs.

---

## Order of messages on a page

The order is always the same:

1. The **menu message**: the `main` text with the buttons. If there is no `main`, it is `choose:` (or nothing for a leaf).
2. Every **`text`** message, in the order written.
3. Every **`getfile`** file, in the order written.

## Leaf buttons

A button whose folder has no `main` and no subfolders does not open a page. Pressing it sends its `text` messages and files straight away. This is how a button can send a single file.
