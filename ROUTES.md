# Story routes and replays · TH075 v1.11

[Русский](ROUTES.ru.md)

Tested on 14–15 December 2026 using an isolated copy with the Russian patch and an empty music archive.

## Story mode

**The engine completed 26 runs with ten characters, reached 158 battle result screens and displayed all 26 ending numbers.** Each ending returned to the title. All ten full routes had seven stages.

The table lists ending numbers. Continuing means choosing Continue after losing the last life. The early test continued on stage one, the late test on stage six. A dash means the script has no corresponding branch.

| Character | 5 stages, early continue | 6 stages, late continue | 7 stages, no continue |
| --- | ---: | ---: | ---: |
| Reimu | 19 | 11 | 3 |
| Marisa | 20 | 12 | 4 |
| Sakuya | 21 | 13 | 5 |
| Alice | 23 | 15 | 7 |
| Patchouli | 24 | 16 | 8 |
| Youmu | 22 | 14 | 6 |
| Remilia | 25 | 17 | 9 |
| Yuyuko | 26 | 18 | 10 |
| Yukari | — | — | 2 |
| Suika | — | — | 1 |

Meiling has no story route. Her victory lines are part of the [script tests](QA.md).

The [test module](src/qa/routes.c) set the character before selection and supplied synthetic controls. It limited one fighter’s health and replenished the player’s health in winning battles to reach each branch. The test skipped intermediate battle rendering and shortened fades. The game handled stage progression, continues, battle results and ending display. The player release excludes this module.

The [run log](tests/all.log) records stages, opponents, continues, round states and text fingerprints at the game’s text handler. Repeated calls due to pauses were grouped. Comparison with the scripts confirmed 1,535 lines on full routes, corresponding opening sequences on short routes and 200 ending blocks. The [summary](routes.json) lists opponents, dialogue counts and ending numbers.

These tests do not establish balance, unassisted completion, unlocking from an empty save or every difficulty and continue combination.

## Recording and playback

Two Reimu recordings used regular health and damage and the game’s replay save command. Each recording opened in a new process through the replay browser. During playback the test supplied no battle controls. It compared each stage every 30 frames from the start of combat.

| Recording | Segment | Matches | Last sampled score |
| --- | --- | ---: | ---: |
| [One stage](tests/single.rep) | First 3,000 frames against Marisa | 101 of 101 | 24,100 |
| [Two stages](tests/multi.rep) | Marisa, results, transition to Alice and 900 frames of stage two | 364 of 364 | 221,256 |

Score and both fighters’ health matched at all 465 samples. Extra live samples from the save menu or dialogue after playback were excluded. Both recordings are campaign fragments ending at the save command.

Logs cover the [first recording](tests/record.log), [playback](tests/playback.log), [second recording](tests/multi.log) and [second playback](tests/reloaded.log). The user’s replay folder was untouched.

## Graphics and battle text

Visual checks covered options, switching difficulties, names on both sides, stage results, replay list and stage selection. The build measures visible pixels for all 11 names. Settings and difficulty use Calibri Bold at 17 pixels with gold highlighting. Battles use outlined first names. Character select retains full names.

After the battle resource rebuild, the [second assisted run](tests/battle-routes.log) matched the previous routes, opponents, continues, dialogue and endings across 158 battles. Both earlier replays still matched without assistance at [101 single-stage samples](tests/battle-playback.log) and [364 two-stage samples](tests/battle-reloaded.log).

Marisa’s first spell was checked in game with Reimu on Easy and Normal and with Alice on Hard. Remilia’s spell was checked with Yukari on Lunatic. Training checks covered Reimu, Sakuya, Meiling and the active card timer above the repositioned training menu. All 337 banner frames were checked in the compiled resources. Visual inspection was selective because batch runs skip intermediate rendering.

## Ending punctuation and duel border · 15 December

Both route logs were refreshed after adding the missing colons. Each run checked 200 ending blocks across 26 endings. The source check covers 175 named quotations, including the one that already had a colon. The battle frame check covers the scrolling tile in `battle.dat` at index 3. The title test checks for transparency below the logo.

## Repeat the tests

From the repository run `python -B src/check.py` and `python -B src/qa/verify_routes.py`. The latter compares the stored logs to the current text and regenerates `routes.json` without starting the game.

Finish the [build](TECHNICAL.md). Use a fresh `../.tools/verify` location for each test module.

```powershell
python -B src/qa/setup.py
..\.tools\cc\ziglang\zig.exe cc -target x86-windows-gnu -O2 -s -shared src/qa/routes.c src/qa/routes.def -o ../.tools/verify/IaMP-ru/bin/routes.dll
python -B src/qa/routes.py 0 1 assist batch
..\.tools\verify\Touhou-7.5-RU.cmd
```

`routes.py` only changes the test copy. Select a character from 0 to 9 and branch 0 for full, 1 for early or 2 for late. The batch exits after the last return to the title. An interrupted or stuck run fails verification. Save `route.log` from the test game directory after each run because the next run replaces it.

For inspection replace `0 1 assist batch` with `0 0 banner assist level 0` for Easy, `0 0 banner assist level 1` for Normal, `3 0 banner assist level 2` for Hard or `8 0 banner assist level 3` for Lunatic. Use `10 0 training` for Meiling. Relaunch the test copy for each inspection. These modes pause the game.

For replay testing use `0 0 record`, `0 0 playback`, `0 0 multi` and `0 0 playback` in sequence. Keep one recording at a time in the test replay folder and name saved logs as in [tests](tests). The first battle in `multi` must be won without continuing. Pass a separate fixture directory to `verify_routes.py` to check new logs and recordings.
