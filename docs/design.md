# Japanese learner's translator: design

Date: 2026-12-31. Status: approved 2026-12-31.

> **Changed the same day:** the owner chose Google Gemini's free tier instead of the
> paid Claude API, to avoid any cost. Where this document mentions Claude, prices or
> the `anthropic` package, this note replaces it:
>
> - Models: Gemini Helium (default), Gemini 3.5 Flash-Lite and Gemini Hydrogen, each
>   with its own free daily limit. No paid use.
> - Answers come in layers, because Helium's free queue is slow: words from an offline
>   dictionary while typing (Sudachi and JMdict, `app/words.py`), then a quick streamed
>   answer from Flash-Lite, then the chosen model's answer, which the reader can switch to
>   and back. If that one fails, the quick answer stays.
> - Readings come from the dictionary, with rules for numbers and counters
>   (`app/counting.py`) and for words the sentence decides, such as 開く and 辛い (`CHOICES`
>   in `app/reading.py`). Everyday meanings are in `app/meanings.py`. In the owner's copy the
>   chosen model's reading wins if it fits the word's own kana. Flash-Lite's, and Gemma's on
>   the public website, must also be one the dictionary lists. Readings stand over the kanji only.
> - On a phone the card is a sheet at the bottom of the screen. Colours don't use
>   `light-dark()`: older phones ignore it and show the card see-through.
> - The page shows the words, the English and the tone. Who you can say it to
>   is a row below. The word-for-word sentence, the "why this form" notes with the "unsure"
>   ones, and flashcards with their review were removed at the owner's request.
> - Two third-party packages, `sudachipy` and `sudachidict-small`, in `.venv`. Requests go to Google's Interactions API with
>   `store: false`, low thinking and a fixed output shape, which the app also checks.
> - The History page counts requests today instead of showing costs.
> - The key is saved by `./connect` in `~/.config/japanese-explained/`, outside the project.
> - On the free tier Google uses submitted text to improve its products, and people may
>   read it. The page says so.

> **Added later the same day:** a second way to run it, `app/public.py`, for a free public
> website. Gemini can't be behind that: its terms rule out apps that under-18s are likely
> to use, and its free tier can't serve the EEA, the UK or Switzerland.
>
> - Gemma 4 on Cloudflare Workers AI writes the answers (`app/gemma.py`). The app checks for
>   the two mistakes it can see, Japanese in the English and a tone that doesn't fit the
>   sentence's ending, and asks once more if it finds one.
> - No formal suggestions. The others are based on the corrected sentence.
> - The server stores nothing. `web/local.js` does the work of `app/store.py` in the
>   visitor's browser.
> - Limits per visitor are counted in memory, by the address in `CF-Connecting-IP`.
> - The owner's own copy is unchanged and still uses Gemini.

## Why

Ordinary translators give an answer and stop. This one is for someone studying
Japanese: it shows what each word does, what the sentence really means, how it
comes across socially, and how each kanji is read and written.

For one person, on their own computer. Sharing it is a later decision.

## Approaches considered

| Way | Trade-off |
|---|---|
| Local web app using the owner's Claude API account (first choice, dropped over cost) | Private and fully under their control. Costs a little per new sentence. |
| Private page inside Claude | No extra charge, but uses the Claude plan's limits. |
| **Google Gemini's free tier (chosen by the owner)** | Free, but typed text is used to improve Google's products. |
| AI model on this computer | Free, but 7 GB of memory is too little for good results. |

## What it does (first version)

**Translate.** One box takes Japanese or English. English is first turned into
natural Japanese, then explained the same way. Each result shows:

1. The Japanese sentence, split into words. Under each: reading, romaji, meaning
   here, and its job in the sentence (particle, verb form and so on).
2. A literal English version and a natural one.
3. Tone: rough, casual, polite or formal, with a sentence on how it comes across.
4. Who it suits (friend, teacher, boss, stranger), with a warning if it could
   sound rude.
5. "Why this form?": a short note on each particle and verb ending that matters.
6. The same thing in other tones, each with a note on when to use it. Only tones
   a Japanese speaker would really use are shown.
7. An "unsure" mark wherever the sentence is ambiguous.

**Kanji.** Hovering over any kanji anywhere in the app (tap on a touchscreen,
focus with the keyboard) opens a card: meanings, on and kun readings, stroke
count, and an animated stroke order with replay. This is instant and free.

**Save and review.** Every result is kept in a history and reopens free. Words
and kanji can be saved as flashcards that remember their sentence. Review shows
due cards with three answers: Again (today), Good and Easy (longer gaps each time).

**Cost.** Each result shows what it cost, and the page shows this month's total.
A menu switches between Opus 5.6 (default, strongest), Sonnet 5.6 and Haiku 5.5.

## Not in the first version

Checking your own Japanese, audio and pitch accent, furigana by known kanji,
similar-word comparisons, photo input, accounts, phone app, sharing.

## What would make it a failure

- Stating a guess as fact.
- Kanji facts made up by the AI instead of taken from the dictionary.
- Charging twice for the same sentence.
- A crowded screen that makes the sentence itself hard to read.

## How it is built (builder's calls)

- **Server:** Python 3.14 standard-library web server plus the official
  `anthropic` package, in a private `.venv`. No Node, no web framework.
- **Page:** plain HTML, CSS and JavaScript, no build step.
- **Storage:** one SQLite file for history, flashcards and costs.
- **Kanji data:** KANJIDIC2 (meanings, readings) and KanjiVG (strokes), converted
  once by a script into the local database. Both are Creative Commons
  Attribution-ShareAlike; the app credits them.
- **AI call:** one structured request per new sentence, medium effort, with a
  fixed output shape. Every refusal, cut-off or malformed answer becomes a clear
  message, never a half-filled result. Server-side fallbacks are on.
- **Checks on the AI's answer:** the split words must join back into the exact
  sentence. If they don't, the result is marked as unreliable.
- **Repeat sentences:** same text and same model returns the stored result.
- **Safety:** listens on 127.0.0.1 only and rejects requests from other sites, so
  no web page can spend the owner's credits. AI text is always shown as text,
  never run as page code.
- **Credentials:** read by the `anthropic` package from the owner's sign-in or
  environment. Never typed into the app, stored in the project or logged.
- **Data handling:** sentences go to Anthropic to be translated. Opus 5.6 requires
  30-day data retention. Nothing else leaves the computer.
- **Tests:** automated, using a fake AI answer, so they cost nothing. A few real
  sentences are checked at the end.

## Done means

Starting it with one command opens a page where
「明日、一緒に映画を見に行かない？」 comes back as a casual invitation, the word
split matches the sentence, hovering 映 shows its meanings and draws 9 strokes,
reopening the sentence costs nothing, and a saved word turns up in review.
