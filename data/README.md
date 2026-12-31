# Dictionary data

The files in `source/` are other people's work, unchanged, under their own licences.
The AGPL licence of the app's code does not apply to them.

| File | What it is | Whose | Licence |
|---|---|---|---|
| `JMdict_e.gz` | [JMdict](https://www.edrdg.org/wiki/index.php/JMdict-EDICT_Dictionary_Project), Japanese–English dictionary | Electronic Dictionary Research and Development Group ([EDRDG licence](https://www.edrdg.org/edrdg/licence.html)) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `kanjidic2.xml.gz` | [KANJIDIC2](https://www.edrdg.org/wiki/index.php/KANJIDIC_Project), kanji meanings and readings | EDRDG, as above | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `kanjivg-20260714.xml.gz` | [KanjiVG](https://kanjivg.tagaini.net), stroke order | Copyright (C) 2009-2013 Ulrich Apel | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |

On first run, `./start` converts them into `words.db` and `kanji.db`, keeping only the
parts the app uses. Those two files stay under the same licences as their sources.

`learner.db` is your own history and flashcards. It is never part of the shared code.
