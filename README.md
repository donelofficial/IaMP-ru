# IaMP-ru · Touhou 7.5 localization toolkit

**English** · [Русский](README.ru.md)

IaMP-ru adds offline [thcrap](https://github.com/thpatch/thcrap) support to **Immaterial and Missing Power v1.11** for Windows. The Russian patch is a playable example of how to translate dialogue, endings, menu graphics and battle text. To build a translation in another language, start with the [localization guide](https://github.com/donelofficial/IaMP-ru/blob/main/TRANSLATING.md).

## Copyright and DMCA

IaMP-ru is an unofficial Touhou Project fan translation. It is independent of Twilight Frontier and Team Shanghai Alice. Neither developer sponsors or endorses this project. All rights to the original game remain with their respective owners. Supply your own copy of the game. Rights holders can use [GitHub’s DMCA notice procedure](https://docs.github.com/en/site-policy/content-removal-policies/guide-to-submitting-a-dmca-takedown-notice).

## Play in Russian

1. Start with your own working installation of the Japanese **v1.11** game in a writable folder. Keep its original `th075.exe`, `th075.dat` and `th075b.dat`. Allow about 400 MB of extra space.
2. Download **IaMP-ru.zip** from [Releases](https://github.com/donelofficial/IaMP-ru/releases/latest). To check the download, compare the hash from `Get-FileHash .\IaMP-ru.zip` in PowerShell with `SHA256SUMS.txt`. Extract the ZIP into the game folder. You should see `th075r.exe` next to `th075.exe`.
3. Run **th075r.exe**. The first launch checks the game files and reconstructs the localized resources in `IaMP-ru-runtime`. Later launches reuse that cache. The patch works offline without Python or a compiler.

The launcher leaves the original game executable and archives intact. Launch `th075.exe` for Japanese. Both launchers use the same saves and replays within one installation. Copy your game to a separate folder first if you want independent progress.

## Language and settings

Open **Launcher.exe** in the game folder. Choose Russian or Japanese and click **Play**. **English** appears if `th075e.exe`, `th075e.dll` and `th075e.dat` are already installed. Obtain that patch separately. Choose **Launcher language** to switch between English, Russian and Japanese. The launcher remembers this in `Launcher.lang` independently of the game language. The first launch follows Windows. Use `--en`, `--ru` or `--ja` for a one-time override.

- Russian uses `ru075.ini`. Japanese and English share `config.ini`. The current profile appears at the top. Saves and replays are shared.
- Adjust difficulty, display, music and effects. Click a key button and press a new key. Assigning a key already used by that player swaps the two bindings.
- **Open config.exe** runs the original utility on a temporary copy of the active profile. Confirm changes there, then click **Save** or **Play** in the launcher. **Reset** loads patch defaults. Close the game before editing settings.
- When upgrading, replace both programs and `IaMP-docs`. Allow another 400 MB for the new cache if you already have version 1.0 installed.

### Optional debug menu

If [IaMP-debug](https://github.com/donelofficial/IaMP-debug) is installed, close the game, toggle **Debug menu** and click **Save** or **Play**. The setting affects every language in this folder. Disabling renames the mod to `d3d8.dll.IaMP-debug.off`. Enabling restores `d3d8.dll`. Keep only one copy. F11 and F12 may conflict with player two. The mod is distributed separately.

## Controls

The defaults match the shared Japanese and English game profile. Upgrading preserves an existing `ru075.ini`. To switch an old profile to the new defaults, choose Russian for the game, then **Reset** and **Save**. Reset also affects display, audio and difficulty. To keep those values, reassign just the keys manually.

| Action | Player 1 | Player 2 |
| --- | --- | --- |
| Move | W A S D | Arrow keys |
| A / B / C / D | F1 / F2 / F3 / F4 | F9 / F10 / F11 / F12 |
| Pause | Esc | Backspace |

In the main menu, **F1** or **F3** confirms. **F2** selects Exit and a second press exits. In submenus, use **F1** to accept and **F2** to go back. On character select, **F3** picks a random fighter and **F4** toggles the card display. Move lists use in-game button names. A slash means “or”.

## Troubleshooting and removal

- Use Windows with .NET Framework 4.8, the x86 Visual C++ runtime (MSVCP140 and VCRUNTIME140) and Consolas. A version mismatch means the original files differ from the supported build.
- In PowerShell, run `(Start-Process .\th075r.exe -ArgumentList '--check' -Wait -PassThru).ExitCode`. Zero means the game hashes and patch cache passed verification. This can build the cache without starting a game.
- To rebuild the cache, close the game and rename `IaMP-ru-runtime`. To reset Russian controls and volume, rename `ru075.ini`. The next normal launch creates missing settings. The Japanese version retains `config.ini`.
- For launch errors, check `IaMP-ru-runtime\<build>\logs\thcrap_log.txt`. A missing translation for an unmodified resource is expected. To uninstall, remove only `Launcher.exe`, `Launcher.lang`, `th075r.exe`, `IaMP-docs`, `IaMP-ru-runtime` and optionally `ru075.ini`. Keep `score.dat` and `replay`.

## Coverage and sources

The example includes 1,535 story lines across ten campaigns, 26 endings, 152 victory lines, 44 story spell names, 34 music room entries and translated menus. Some battle labels are shortened to fit. Gold text indicates difficulty. Original logos, the name entry alphabet, external configuration utilities and system messages remain unchanged.

Russian translations are based on contributions to the [Touhou Patch Center](https://www.thpatch.net/wiki/Th075) and its `lang_ru` patch. The game is by Twilight Frontier and Team Shanghai Alice. The distribution contains the patch, runtime and [third-party notices](notices/). Players supply the game and its music.

[Build and engine notes](https://github.com/donelofficial/IaMP-ru/blob/main/TECHNICAL.md) · [Script tests](https://github.com/donelofficial/IaMP-ru/blob/main/QA.md) · [Routes and replays](https://github.com/donelofficial/IaMP-ru/blob/main/ROUTES.md)
