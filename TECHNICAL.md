# Build and engine notes · TH075 v1.11

[Русский](TECHNICAL.ru.md) · [Player instructions](README.md) · [Translation guide](TRANSLATING.md)

## Build from a clean checkout

Use Windows, Python 3.14 and the fonts Calibri, Arial Narrow, Georgia, Segoe UI, Times New Roman and Consolas. The release step uses the .NET Framework C# compiler at `%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe`. Use these sibling directories in a writable location.

```text
workspace/
  IaMP-ru/                                  Git checkout
  TH07.5 ~ Immaterial and Missing Power/    your game
    config.exe
    th075.exe
    th075.dat
    th075b.dat
```

Close the game. Run each command in PowerShell from `IaMP-ru` and check the exit code before continuing. Install dependencies once. An existing Zig 0.13.0 on PATH also works for `build.cmd`. After installation, builds run offline.

```powershell
python -m pip install Pillow==12.3.0
python -m pip install --target ..\.tools\cc ziglang==0.13.0
python -B src/assets.py restore
.\src\build.cmd
python -B src/prepare.py
python -B src/check.py
.\src\Touhou-7.5-RU.cmd --check
python -B src/qa/verify_routes.py
python -B src/release.py
```

`assets.py restore` reconstructs 401 PNG inputs from `assets/ru.delta` and the game. `build.cmd` compiles [the Win32 plugin](src/th075.c) against the thcrap ABI. `prepare.py` generates the overlay. Use `--text-only` for script edits or `--menu-only` for scripts and the title menu. Card edits require a full build. The development launcher `.\src\Touhou-7.5-RU.cmd` reads the working tree. Its `--check` verifies the executable and required paths. Run `check.py` for all 54 locations, script structure, geometry, 105 graphics archives and 11 PAT files. [Replay verification](ROUTES.md) compares stored logs without starting the game.

## Release format

`dist/IaMP-ru.zip` contains `th075r.exe`, `Launcher.exe`, both player guides and notices. [release.py](src/release.py) embeds 16 runtime and configuration files plus differences for 138 resources. Graphics store only changed frames. Other replacements use differences against the corresponding archive entry. The builder XORs new bytes with the original span, repeating the span if needed, and compresses the stream with DEFLATE. Audio, saves and QA binaries are outside the input list.

[Settings.cs](src/Settings.cs) selects the game executable and edits the 90-byte config.exe profile. The builder reads the first shell icon from th075.exe and config.exe for the respective programs. [IconBuilder.cs](src/IconBuilder.cs) adds a shaded R to the Russian icon. Building requires no English mod. The UI preference is stored in `Launcher.lang` independently of the game. Run the following from the repository with an empty dist/ui-test folder to check the UI and profile round trip. The test uses temporary files and saves preview.png.

```powershell
New-Item -ItemType Directory -Force dist/ui-test
& "$env:WINDIR\Microsoft.NET\Framework\v4.0.30319\csc.exe" /nologo /target:exe /platform:x86 /codepage:65001 /out:dist\ui-test\test.exe /main:SettingsTest /resource:config\ru075.ini,defaults src\Settings.cs src\qa\SettingsTest.cs
.\dist\ui-test\test.exe
```

[Launcher.cs](src/Launcher.cs) checks SHA-256 for the EXE and both data archives before reconstructing files in a temporary directory. Each output is verified before the directory becomes the cache. A launcher hash selects the cache version. `th075r.exe --check` performs a full verification without launching the game. Keep `IaMP-ru-runtime` local because it contains reconstructed game assets.

The optional [integration diff](src/thcrap.patch) targets [thcrap 0ff57b38](https://github.com/thpatch/thcrap/tree/0ff57b380d0afa7d787c5c798ca25787fbb6fc40). Apply it at that checkout’s root and copy `src/th075.c` to `thcrap_tasofro/src/th075.c`. The standalone build is the tested distribution. Only load one implementation at a time. The complete Visual Studio solution has not been built here.

## How resources are loaded

[config/ru.js](config/ru.js) selects `base_tasofro` followed by `lang_ru`. The first layer identifies v1.11 and sets up resource hooks. The second provides the Russian resources, font and layout. [prepare.py](src/prepare.py) indexes `th075.dat` and then `th075b.dat`, giving later entries priority.

After a successful lookup, both game readers ask `stack_game_file_stream` for the corresponding `th075/data/...` or `th075/musicroom.dat` file. Replacements return a handle at offset zero and, for scripts and tables, the replacement length. Missing files use the original archive position and handle. A local layer after `lang_ru` can override a compiled resource during development. The packaged configuration has no test layers.

The original executable is 2,576,384 bytes. SHA-256 is `bd441e99075436e8dcad26f86ffcf5e6aac4f58b0ed3ee7442e4cb39d8e22c98`. These notes cover localization-related behavior only.

| v1.11 location | Purpose |
| --- | --- |
| 0x41D750, 0x41D800 | Archive lookup and seek. The second version also returns a length |
| 0x41D7E9, 0x41D8A9 | Successful exits used by the resource plugin |
| 0x4205F0, 0x420880 | Decode SCE files and parse commands |
| 0x426E31, 0x431BF9 | Decode the music room and card tables |
| 0x41C060, 0x41C1B0, 0x41C9D0 | Create fonts, look up glyphs and read characters |
| 0x4134E0 | Fit long dialogue |
| 0x4289B4, 0x428A31, 0x428B40 | Opening caption transitions and display |
| 0x603654, 0x406E80, 0x43AC29 | Buffer short DirectInput taps and allow C to confirm on the title screen |
| 0x657A64, 0x657A70 | Read and write settings in ru075.ini |
| 0x43071B, 0x42A897 | Render empty score names in two views |
| 0x4318D4, 0x42B154, 0x42C2FE, 0x42DA1A | Number table entries |
| 0x42950D, 0x429603, 0x429560–0x4295B5 | Contrast and highlight bounds for the four difficulties |
| 0x448828–0x449124 | Move training rows and values down by 48 pixels to clear the active card timer |

## File formats

The archive starts with a 16-bit count. Each 108-byte record contains a 100-byte CP932 name, then 32-bit length and offset. See the [thtk implementation](https://github.com/thpatch/thtk/blob/917a3d3/thtk/thdat105.c). XOR each byte with the key. After each byte add the step to the key and the increment to the step, both modulo 256.

| Data | Key | Step | Increment |
| --- | ---: | ---: | ---: |
| Directory | 100 | 100 | 77 |
| Scripts | 99 | 98 | 66 |
| Cards | 96 | 97 | 65 |
| Music room | 92 | 90 | 61 |

Graphics DAT files begin with a palette count and 512 bytes per palette. Each frame has width, height, stride, bit depth and block size. The replaced 24/32-bit frames use run lengths paired with BGRA pixels. Untouched frames and palettes are copied exactly.

Cyrillic letters use `0xA0–0xDF`, Ё and ё use `0x80` and `0xFF`. The glyph handler converts them to Unicode. `0x7F` escapes commas in the music room because the parser splits even quoted fields. `0x60` holds №. Commands, emotion codes and opponents are preserved. Ending mask R determines pauses between 68-byte rows. Color changes identify speakers. The Marisa and Patchouli wiki tables split stages differently from the scripts, so the importer checks speaker order across the full route.

## Battle text

`cardlist.dat` supplies the results list. Battles use separate frames in `data/character/00.dat` through `10.dat`. Marisa’s first Easy spell is frame 634 in `01.dat`. [battle.py](src/battle.py) maps [card names](src/cards.json) to frames, including shared frames and Suika’s special ordering. Of 337 labels, 98 unused question-mark placeholders read “Unknown card” in Russian.

The builder adjusts the horizontal origins in `data/character/<id>/<id>.pat` using the outlined text width. Verification restores the original two-byte offsets in memory and requires every remaining byte to match the original.

## Native script test

Use a fresh `../.tools/verify` location. The test makes an isolated game copy with a separate save, an empty music archive and a test-only DLL.

```powershell
python -B src/qa/setup.py
..\.tools\cc\ziglang\zig.exe cc -target x86-windows-gnu -O2 -s -shared src/qa/native.c src/qa/native.def -o ../.tools/verify/IaMP-ru/bin/qa075.dll
..\.tools\verify\Touhou-7.5-RU.cmd
```

Let the scripted menu checks run until Reimu’s first dialogue. The engine renders 1,918 blocks during setup. Close the test window and run `python -B src/qa/report.py` to check both logs and regenerate the [script reports](QA.md).
