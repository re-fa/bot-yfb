# 📚 Your files are bot: Documentation

Welcome. This documentation explains how to build a Telegram bot with **Your files are bot**, using only folders and small `.yfb` files.

> **Principle:** every folder is a page, every subfolder is a button, and every line of code in an `init.yfb` file tells the bot what to show or send.

## Contents

| Document | What you will learn |
| --- | --- |
| [File system](file-system.md) | How `start/`, `files/`, `init.yfb`, `btn_name.yfb` and `src:` paths work |
| [Functions](functions.md) | Every function: `main`, `text` and `getfile`, with examples |
| [Commands](commands.md) | What users and the admin can do with `/start`, `/stats`, `/usrs`, `/all` |
| [Errors](errors.md) | Every compile error and runtime message, and how to fix it |

## Quick example

```text
start/
├── init.yfb              ← the welcome message and the menu
├── Math/
│   ├── btn_name.yfb      ← "مادة الرياضيات" as the button label
│   └── init.yfb          ← the Math page
└── Rules/
    └── init.yfb          ← a button that sends one PDF
```

`start/init.yfb`:

```text
main("Welcome! Choose a subject:");
```

`start/Math/init.yfb`:

```text
main(hello.md);
getfile(pdf, https://example.com/math-notes.pdf, notes.pdf);
```

`start/Rules/init.yfb`:

```text
getfile(pdf, src:files/rules.pdf, rules.pdf);
```

## Next steps

1. Read [File system](file-system.md) to know where files go.
2. Read [Functions](functions.md) and copy an example.
3. Run `python bot.py`. If something is wrong, [Errors](errors.md) explains the message.
