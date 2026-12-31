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

## For developers

```bash
.venv/bin/python -m unittest discover -s tests -t .
```

`.venv/bin/python -m tests.fake_server` runs the page with a made-up answer, for free.
Design: `docs/design.md`.

## Licence

The code is under the [GNU Affero General Public License, version 3](LICENSE). You can
use, change and share it. If you share a changed version, or let others use one over a
network, you must offer them its code under the same licence. It comes with no warranty.

The dictionary, kanji and stroke data are other people's work under their own licences:
see [data/README.md](data/README.md).
