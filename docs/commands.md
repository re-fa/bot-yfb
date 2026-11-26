# 🤖 Commands

## For everyone

| Input | Result |
| --- | --- |
| `/start` | Shows the main menu |
| Any text, photo, file, audio or video | Acts exactly like `/start` |
| A button | Opens its page, or sends its content |
| 🔙 Back | Returns to the parent page |

## For the admin only

The admin is the Telegram account whose numeric ID is set as `ADMIN_ID` in `.env`. Anyone else who sends an admin command simply sees the main menu.

| Command | What it does |
| --- | --- |
| `/stats` | Total users, active today, interactions today, interactions in the last 7 days, latest user |
| `/usrs` | A numbered list of every user, oldest first, with the join date. Each name is a blue link that opens the account |
| `/all` | Broadcast. Send `/all`, then send one message (any type). A preview appears with **Send** and **Cancel** |
| `/cancel` | Cancels a broadcast that is waiting for its message |

### Broadcast in detail

1. Send `/all`.
2. Send **one** message: text, a photo, a video, an audio, a file or a voice note. Its caption is kept.
3. Check the preview and press **✅ Send**.

A broadcast sends one message. To send several things, run `/all` once for each.

Users who blocked the bot are counted and skipped.

## Without an admin

If `ADMIN_ID` is not set in `.env`, nobody is admin, and every admin command behaves like `/start`.
