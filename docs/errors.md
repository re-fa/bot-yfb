# 🚨 Errors

There are two kinds of errors.

| Kind | When | Who sees it | What happens |
| --- | --- | --- | --- |
| **Compile errors** | When the bot starts | You, in the terminal | The bot does **not** start |
| **Runtime errors** | When a user presses a button | The user, in the chat | The bot keeps running |

## Compile errors

Every compile error has this form:

```text
Error in file start/Math/init.yfb at line 3: Missing ';' at the end of the line
```

The compiler stops at the **first** error. Fix it, run again, and find the next one.

| Message | Cause | Fix |
| --- | --- | --- |
| `Missing ';' at the end of the line` | A call has no `;` at its end | Add `;` |
| `Empty statement` | Two `;` in a row, or a blank call | Remove the extra `;` |
| `Invalid statement: ...` | The line is not a function call | Write `name(...)` |
| `Unknown function 'x'` | A function other than `main`, `text`, `getfile` | Check the spelling |
| `main takes exactly 1 argument` | `main` or `text` got no or several arguments | Give one argument |
| `main can be used only once per file` | Two `main` calls in one file | Keep one, use `text` for the rest |
| `main accepts only .md or .txt files, got 'x'` | A path with another extension | Use a `.md` or `.txt` file |
| `text accepts only .md or .txt files, got 'x'` | Same, for `text` | Same |
| `File not found: x` | A path points to nothing | Check the path. Use `src:` for project files |
| `File is not UTF-8 text: x` | The file is not saved as UTF-8 | Save it as UTF-8 |
| `main text is empty` | An empty text | Write some text |
| `main text is longer than 4096 characters` | Telegram's message limit | Shorten it or split it with `text` |
| `Unclosed string, missing the closing quote` | A quote is not closed | Add the closing quote |
| `Unexpected quote inside the text, use \ before it` | A quote inside a quoted text | Write `\"`, or use the other quote type |
| `Unknown escape sequence '\x'` | An escape other than `\n`, `\\`, `\"`, `\'` | Use only the supported escapes |
| `Arguments must be separated by ', ' (comma and one space)` | Wrong comma spacing | Write `, ` |
| `Unexpected space in '...'` | A space inside an unquoted argument | Remove the space, or quote the text |
| `Unknown file kind 'x', use one of: picture, video, voice, pdf` | A wrong kind in `getfile` | Use one of the listed kinds |
| `Too many arguments in getfile` | More than 3 arguments | Use `kind, source, name` |
| `The source of getfile must not be quoted` | A quoted URL | Remove the quotes |
| `Invalid URL or source 'x'` | Not `https://` and not `src:` | Use `https://...` or `src:...` |
| `Invalid file name 'x'` | The new name contains `/` or `\` | Use a plain file name |
| `getfile takes 1 to 3 arguments` | No arguments at all | Give a source |
| `Invalid quoted text` | A quoted argument does not close properly | Check the quotes |
| `Empty argument` | Something like `main()` | Give an argument |
| `btn_name.yfb` errors | The file is not UTF-8 text | Save it as UTF-8 |

## Runtime errors

| Message the user sees | Cause | Fix |
| --- | --- | --- |
| `Error fetching file! ⚠️` | The URL is wrong or down, the file is too large (over 20 MB by URL), Telegram cannot send that type, or a local file is missing | Check the URL in a browser. Make sure it is a file, not a web page |
| `This page no longer exists. Send /start.` | An old button was pressed after a change and a restart | Send `/start` |

> **Telegram limits to know:** files sent by URL are at most **20 MB**, uploads are at most **50 MB**, photos are at most **10 MB**, and text messages are at most **4096** characters.

## Checking your setup

Run `python bot.py`. If you see `Your files are bot is running...`, the menu compiled without errors.
