# Script tests · TH075 v1.11

[Русский](QA.ru.md)

[Routes, endings and replays](ROUTES.md) were tested separately.

The test module loaded all scripts through the game’s functions. For every block it checked commands, expressions, arguments and text. The game rendered the lines in memory. This test does not simulate combat or select endings based on battle results.

| Character | Story | Ending numbers | Ending blocks | Victory | Diagnostic |
| --- | ---: | --- | ---: | ---: | ---: |
| Reimu | 219 | 3, 11, 19 | 17 | 21 | 2 |
| Marisa | 150 | 4, 12, 20 | 17 | 16 | 2 |
| Sakuya | 160 | 5, 13, 21 | 17 | 12 | 3 |
| Alice | 155 | 7, 15, 23 | 21 | 9 | 5 |
| Patchouli | 153 | 8, 16, 24 | 21 | 14 | 1 |
| Youmu | 156 | 6, 14, 22 | 20 | 15 | 5 |
| Remilia | 124 | 9, 17, 25 | 27 | 10 | 5 |
| Yuyuko | 133 | 10, 18, 26 | 25 | 14 | 1 |
| Yukari | 142 | 2 | 17 | 15 | 0 |
| Suika | 143 | 1 | 18 | 15 | 1 |
| Meiling | 0 | — | 0 | 11 | 6 |
| Total | 1535 | 26 | 200 | 152 | 31 |

The script structure covered 70 stages, 121 fighter pairs and 11 groups of general victory lines. Meiling has no story campaign. The test verified 702 commands.

Maximum dialogue dimensions were 553 × 65 pixels. Endings reached 544 × 83 pixels. Both text areas are 560 pixels wide.

A copy of player one’s controller received synthetic DirectInput states for pressing, holding and releasing the arrow keys, Z, X, C, V and Esc.

The frame-by-frame test passed key codes to the plugin. Z opened options, results and character select. X returned to the previous menu. C reopened character select. This test did not use a physical keyboard.
