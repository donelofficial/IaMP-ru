# Translate IaMP into another language

[Русский](TRANSLATING.ru.md) · [Build guide](TECHNICAL.md)

Start by building the Russian example once. Keep a working copy of that build so you can compare line breaks, timing and character names. All paths below are relative to the repository. The resource root is `repos/local/lang_ru/th075`.

## First edit

1. In `wiki.json`, find the first spoken row in `[0]["tables"][1]`. It begins with `["Рейму", "С каждым годом…"]`. Replace only the second cell, for example with `This forest looks worse every year.` Leave the first cell as the speaker identifier.
2. Run `python -B src/prepare.py --text-only`. With the game closed, launch `.\src\Touhou-7.5-RU.cmd` and start Reimu’s story. The development launcher reads the local files directly. The packaged `th075r.exe` keeps its own embedded snapshot until rebuilt.
3. Check the first dialogue box and the next speaker. The Russian validator deliberately flags Latin words. Change the language-specific assertions below for your fork before treating its output as a release check.

## Translation map

| What appears in game | Where to edit |
| --- | --- |
| Story and victory dialogue | `wiki.json` pages 0–9 and 10–20. Keep table order, headings, row counts, speaker identifiers and empty stage directions. Opponent headings are lookup keys. |
| Endings | `character/<id>/scenario.txt.jdiff` under the resource root. Keep numbered objects and their `lines` arrays. Preserve ending numbers and speaker changes. Review Russian corrections in `ending_text`. |
| Music room | Last page of `wiki.json`, `musiccmt.js` and the title overrides in `music()`. Keep IDs, author fields and comment order. |
| Spell cards | Keep the Japanese keys in `src/cards.json`. Translate values and the difficulty suffixes in `cards()`. Check `PLAYER`, `SHORT`, `LEVELS` and extra labels in `src/battle.py`. Use the same keys for any shortened names. |
| Interface | `src/labels.py`, `menu()` and `hints()` in `src/prepare.py`, plus empty score names in `src/th075.c`. Keep internal speaker names synchronized with the wiki tables. |
| Graphic text | Restored PNGs under the resource root. Preserve paths, frame indices, transparency, dimensions and the source rectangles used by the game. Labels drawn by `compile_frame` override those pixels at build time. |

## Fonts and scripts

The game consumes bytes using Shift-JIS rules. Plain ASCII works for the first edit. For a different alphabet, update `RU`, `PUNCT` and `encode` in `src/prepare.py` together with `th075_glyph` and `th075_font` in `src/th075.c`. Reserve bytes used for delimiters, line breaks, colors and double-byte leads. Pick a Windows font covering your glyphs. Wider scripts, right-to-left shaping or a larger character set can require additional parser and layout work.

Dialogue starts with 46 columns and two lines. Longer lines can use 54 columns and three lines. Endings use up to four 68-byte rows. Check punctuation, long words and pauses in game. The sprite fonts are configured separately in `src/labels.py`.

## Build a language variant

- For a first fork keep the internal `lang_ru` path. To rename it, update `patch.js`, `config/ru.js`, the resource paths in `prepare.py`, `check.py`, `release.py` and the CMD launcher together. Update the launcher name, cache and settings if both variants will coexist. Keep the executable version checks.
- Review language checks in `src/check.py` and `src/qa/report.py`, including the allowed byte ranges, Latin filter, ending markers, sample spell names and diagnostic line. Keep the original command, timing, layout and inventory checks. The saved logs contain Russian text hashes. Record fresh ones following [Routes and replays](ROUTES.md) when you change dialogue.
- After editing images run `python -B src/assets.py pack`. Review the changed delta. Restore it in a fresh checkout to confirm it includes all your changes. The restore command refuses to overwrite different local images.
- Rebuild the DLL after C changes. Run a full preparation and verification before packaging. Test menus, a long dialogue, an ending, a victory line and both sides of the battle HUD. Check that card titles fit on all four difficulties.
- Distribute the patch ZIP and credits. Keep the game files, reconstructed PNGs, generated overlays, cache, user data and test modules out of the player package.
