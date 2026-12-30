# instagram-chat-to-pdf

Turn **Instagram DMs** or **Facebook Messenger** chats from Meta's data download (JSON) into clean, printable HTML, then save it as PDF from your browser. Offline, no upload, one Python file, no dependencies.

- Reads the whole zip and lists every conversation, so you can pick one.
- Joins `message_1.json`, `message_2.json` and so on. Meta splits long chats over several files.
- Takes several zips at once, for downloads that come in parts.
- Repairs broken accents and emoji (`CafÃ©` becomes `Café`).
- Shows photos, reactions, shared links and unsent messages. Says so when a file is missing from the download.

## Usage

1. Ask Meta for your data: *Accounts Center > Your information and permissions > Download your information*. Choose **Messages** and the format **JSON**. HTML downloads do not work here.
2. List the conversations, then export one:

```bash
python3 instagram_to_html.py instagram-export.zip --list
python3 instagram_to_html.py instagram-export.zip --with anna > chat.html
```

3. Open `chat.html` in a browser and use *Print > Save as PDF*.

`--with` takes part of a title, as shown by `--list`. Without it, you get all conversations. You can also give an unzipped folder or a single `message_1.json`. Times use your computer's time zone. Videos and voice messages are listed by file name.

Tested on made-up files that follow Meta's format, not on every version of the download. If yours fails, open an issue with the error text. Do not post your messages.

## No Python? Use the browser version

**[Instagram DMs to PDF](https://martincrescenzo-dotcom.github.io/chatexhibit/instagram-dm-to-pdf/)** and **[Messenger to PDF](https://martincrescenzo-dotcom.github.io/chatexhibit/messenger-chat-to-pdf/)** open the same zip in your browser. Nothing is uploaded. A readable PDF is free.

If you need the messages for a court, HR or landlord file, the same page can make a numbered exhibit: cover sheet, a number on each message, visible gaps, and the SHA-256 of the download and of each photo. That costs €9 once. It is not a certification of authenticity. Ask your lawyer what format they need.

See also: [slack-export-to-pdf](https://github.com/martincrescenzo-dotcom/slack-export-to-pdf), [whatsapp-chat-to-pdf](https://github.com/martincrescenzo-dotcom/whatsapp-chat-to-pdf), [telegram-chat-to-pdf](https://github.com/martincrescenzo-dotcom/telegram-chat-to-pdf), [discord-chat-to-pdf](https://github.com/martincrescenzo-dotcom/discord-chat-to-pdf), [sms-backup-to-pdf](https://github.com/martincrescenzo-dotcom/sms-backup-to-pdf), [line-chat-to-pdf](https://github.com/martincrescenzo-dotcom/line-chat-to-pdf).

Not affiliated with Meta. I maintain both this script and ChatExhibit.

## License

MIT
