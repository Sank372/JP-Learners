# Japanese, explained

A translator for learners, running on your own computer. It shows each word's
meaning and job, the natural English, the tone, who you can say it to, the same
thing in other tones, and every kanji's meaning and stroke order.

## Download and start

You need Linux and Python 3. It is tested on Linux with Python 3.14 only; it may work
on a Mac or in WSL on Windows, but nobody has tried yet. On Debian or Ubuntu, also
install `python3-venv`.

1. On the project's GitHub page, choose **Code → Download ZIP** and unpack it.
2. Open a terminal in the unpacked folder and run:

```bash
./start
```

The first run downloads a Japanese word splitter (Sudachi, about 130 MB on disk) into
this folder and prepares the dictionaries. It then opens http://127.0.0.1:8420/.
Press Ctrl+C in the terminal to stop it, and run `./start` again whenever you want it.

The words and kanji work straight away. For translations and tone, connect your own
free Gemini key, below.

## What happens when you type

1. **Straight away:** each word with its reading and dictionary meaning, looked up on
   this computer. No AI, no internet, no limit.
2. **After you press Explain, in a few seconds:** a quick answer from Flash-Lite, with
   the English, tone, other tones and grammar.
3. **When Helium is free, from half a minute to a couple of minutes:** its more careful
   answer replaces the quick one. If Helium is too busy, the quick answer stays.

## Connect Gemini (once)

1. Open https://aistudio.google.com/apikey, sign in with a Google account and
   create a key. **Don't set up billing**: without it, Google can't charge you.
2. Run this and paste the key when it asks. The key stays hidden as you paste.

```bash
./connect
```

The key is saved outside this folder, in `~/.config/japanese-explained/gemini-key`,
readable only by you. If Google asks you to verify the project, open the link in
the message and scan the code with your phone.

Google requires you to be 18 or older and in a country where the API is available.

## Limits

The free tier allows a certain number of requests a day for each model. Google sets
the number and can change it; yours is at https://aistudio.google.com/rate-limit.
A new sentence uses one request on Flash-Lite and one on the model in the menu
(Helium unless you change it). Pick Flash-Lite there to use only the quick one. If a
model runs out, pick another, or wait until midnight Pacific time. Words, repeats,
history, kanji cards and review use none of it.

## Good to know

- **Leave out anything private.** On the free tier Google uses what you type to
  improve its products, and people may read it.
- Your history and flashcards are in `data/learner.db`. Copy that file to back them up.
- Translations, tone and grammar notes are written by AI and can be wrong. Dictionary
  meanings and kanji facts are not: they come from JMdict and KANJIDIC2 (EDRDG,
  CC BY-SA 4.0) and KanjiVG (Ulrich Apel, CC BY-SA 3.0). The splitter can still cut
  a sentence in the wrong place now and then.

## The version for a public website

The same page can run as a website that anyone can use, with no key or account:

- **Gemma 4**, an open AI model that Cloudflare runs, writes the answers instead of Gemini.
- History and flashcards stay in each visitor's browser. The server keeps no sentences.
- Each visitor gets 30 AI answers a day, of up to 150 characters each. Cloudflare's free
  plan covers roughly 400 a day for everyone together. After that, words, kanji and
  flashcards keep working until midnight UTC.
- It suggests rough, casual and polite versions but no formal ones, because Gemma 4 often
  got those wrong.

To try it on your own computer, make a free Cloudflare account, open **Workers AI → Use
REST API**, and create a token there. Then run this, and enter the Account ID and the token
when it asks. The token stays hidden and isn't saved.

```bash
./start public
```

It opens at http://127.0.0.1:8430/, for your computer only.

### Put it online for free

[Render](https://render.com) can run it from your copy of this project on GitHub.
`render.yaml` holds the settings.

1. Sign up at Render with your GitHub account. **Don't add a payment card**: without one,
   Render pauses the site when a free limit is reached instead of charging you.
2. Choose **New → Blueprint** and connect this project.
3. Enter the Cloudflare Account ID and token when Render asks for them. They are kept in
   Render's settings, not in the code.
4. Choose **Deploy Blueprint**. The first start takes a few minutes. Render then shows the
   site's address, which ends in `onrender.com`.

On the free plan the site sleeps after 15 minutes without visitors, and takes about a
minute to wake. Each push to GitHub updates the site. The daily count for each visitor is
kept in memory only, so it starts again whenever the site sleeps or updates. Cloudflare's
own daily limit always holds.

## For developers

```bash
.venv/bin/python -m unittest discover -s tests -t .
```

`.venv/bin/python -m tests.fake_server` runs the page with a made-up answer, for free. Add
`public` for the public version.
Design: `docs/design.md`.

## Licence

The code is under the [GNU Affero General Public License, version 3](LICENSE). You can
use, change and share it. If you share a changed version, or let others use one over a
network, you must offer them its code under the same licence. It comes with no warranty.

The dictionary, kanji and stroke data are other people's work under their own licences:
see [data/README.md](data/README.md).
