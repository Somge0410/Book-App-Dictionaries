# Dictionaries for reading foreign-language books

Offline dictionaries for French, Spanish, Italian, English and German, with meanings in German and English. They know inflected forms ("extermine" → "exterminer"), nouns with their article ("la vermine") and idioms ("faire la noce").

An iPhone and iPad reading app loads these files after installation. They are here, without copy protection, so that anyone else can use them too.

## Download

Get the files from the [latest release](../../releases/latest). Each ZIP contains one SQLite database.

| File | Words from | Meanings in |
| --- | --- | --- |
| `fr.dictionary.zip` | French | German, English |
| `es.dictionary.zip` | Spanish | German, English |
| `it.dictionary.zip` | Italian | German, English |
| `en.dictionary.zip` | English | German |
| `de.dictionary.zip` | German | English |

The table `entry` holds words and idioms with their meanings. `more` and `more_english` are further possible meanings, found through a third language and less certain. `form` leads from an inflected form to its entry, `phrase` from a word to the idioms it is part of. In the German file, `separable` finds split verbs such as "gibt … auf". `word` lists the words of the other languages with their word classes and gender, to give a meaning its article. For German it also leads from irregular forms to their base form.

## Source and license

The words, meanings and idioms were written by the authors of [Wiktionary](https://www.wiktionary.org). [DBnary](https://kaiko.getalp.org/about-dbnary/) extracted them, and [WikDict](https://www.wikdict.com) by Karl Bartel turned them into bilingual dictionaries.

Changes made here: entries were selected and merged, inflected forms, articles, further meanings and idiom indexes were added, and some meanings were corrected.

The dictionaries are licensed under [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/) (CC BY-SA 4.0). You may use, change and share them, also commercially, as long as you give credit, say what you changed and keep the same license. They come without any warranty.

## Build

`tools/` contains the Python programs that build the files from the [WikDict downloads](https://download.wikdict.com/dictionaries/sqlite/). The comments are in German.

```sh
cd tools
python build.py <folder with the WikDict files>
python english.py <folder with the WikDict files>
python german.py <folder with the WikDict files>
python context.py <folder with the finished .dictionary files>
python pack.py <folder with the finished .dictionary files>
```

Pushing a tag such as `v3` publishes the ZIP files as a release.
