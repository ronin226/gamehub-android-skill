---
name: gamehub-android
description: Diagnose and fix PC (Steam) games in GameHub (com.xiaoji.egggame) on an Android phone over adb — crashes on start or while loading, black screens, games that close right after launch, missing DLC, gamepad support through mods, performance tuning — and post results to the GameHub and Steam communities. Use when the user mentions GameHub, a Steam game that won't start on their phone, or Wine/Proton/FEX settings in GameHub.
---

# GameHub on Android: diagnose and fix

Everything is driven over `adb` (no root). Works with GameHub 6.3.x. Verified on Galaxy A53 (Exynos 1280 / Mali-G68).

The general rules come first. Game-specific details are at the end, under "Worked examples".

## Ground rules
- Use a shell function, not an alias: `A(){ adb -s <serial> "$@"; }`. Get the serial from `adb devices -l`.
- **Screenshots:** `A exec-out screencap -p > s.png && sips -Z 1200 s.png` (macOS). With the screenshot resized to half width, tap coordinates = displayed × 2. Take a screenshot before every tap, because GameHub's layout shifts (dialogs gain rows, the keyboard covers things).
- If the screen locks, ask the user to unlock it. Turn on `settings put global stay_on_while_plugged_in 7` only if the user agrees, and say how to undo it (set it to 0).
- Taps on the in-game virtual gamepad sometimes don't register. Use a short hold instead: `input swipe x y x y 150`.
- **Needs the user's explicit yes:** public posts, deleting games, changing system settings, and downloading files (give file name, source and size when asking).
- Note every setting and file you change so it can be undone. Back up a file before editing it (`x.orig`).
- If the user is playing, don't close the game without asking: unsaved progress is lost.

## Waiting between gestures
- After a scroll or swipe, wait at least 1 second (`sleep 1`) before the next tap. Otherwise the tap can land while the list is still animating and hit a different item, for example the wrong resolution or compatibility layer.
- Wait the same second after opening a dialog, list or keyboard, before tapping inside it.
- Scroll a text editor only inside the text area above the on-screen keyboard. Swipes that reach the keyboard type letters.

## Typing into GameHub (Compose) fields
`input text "long string"` drops characters. Type one character at a time on the device:
- **Single line:** `A shell 's=...; i=0; n=${#s}; while [ $i -lt $n ]; do input text "${s:$i:1}"; i=$((i+1)); done'`
- **Multi-line:** push `scripts/typer.sh` and a text file to /data/local/tmp, then run `sh typer.sh file`. It types spaces as keyevent 62 and newlines as keyevent 66.
- **Characters to avoid or work around:**
  - Avoid `%` (`input text` treats `%s` as a space). Don't add backslash escapes.
  - From the host, `input text ";"` fails: use `input keyevent 74`. Inside typer.sh a quoted `;` works.
- **Clearing a field:** `input keycombination 113 29` (Ctrl+A), then `keyevent 67`.
- `cmd clipboard` doesn't exist, so you can't paste from adb.
- **Checking what was typed:** Compose text isn't exposed to `uiautomator dump`. Use screenshots.

## Where the information is
- **GameHub log:** `/sdcard/Android/data/com.xiaoji.egggame/files/logs/log_main_YYYY_MM_DD_N.txt` (pull the newest one). Useful markers:
  - `DevicePerformanceReporter ... fps=` (performance)
  - `onWindowStartPresent` (the game window appeared)
  - `SteamStatus event=`, `RuntimeExited`, `ExitCallback`, `normalExit`
  - `op=preflight ... depots=N manifests=[...]` (which depots GameHub downloads)
  - `config.exePath`, `resolvedCpuTranslator`, `steamGameDir=`
  - `开始启动程序` (Run program started) and `startGame validation failed` (Run program rejected)
- **The game's foreground activity:** `A shell dumpsys activity activities | grep -m1 topResumedActivity`. `.WineActivity` means the game is running; `.MainActivity` means it has exited. Poll it every 10–12 s together with a screenshot to see when and how a game dies.
- **Error dialogs from Wine** (for example `Unhandled exception: c0000005 At address: ...`) appear in the game view. Screenshot them; the user's own screenshots are in `/sdcard/DCIM/Screenshots/` (newest: `ls -t | head -1`).
- **DXVK log:** `<exe name>_d3d9.log` (or `_d3d11`, `_dxgi`) in the game folder. Copy it out with a .bat (see below). It shows device creation and failures such as `EnterFullscreenMode: Failed to change display mode`.
- **logcat** (`A logcat -d`) shows Android-side refusals, for example `MediaProvider: Permission to access file ... is denied`.
- **The game's own log and save files:** game page > More (88) > PC Engine > Backup/Restore > "Back up to local".
  - This writes a zip to a folder chosen through the Android picker, for example /sdcard/GameHubBackup. Android asks "Allow access"; that's the user's decision.
  - The zip contains drive_c: `users/steamuser/Documents/My Games/...`, `Saved Games/...`, `Program Files (x86)/Steam/logs/*.txt` (content_log shows Steam's own downloads) and `steamapps/appmanifest_*.acf`.

## Folders GameHub can access (default permissions)
Checked with `dumpsys package com.xiaoji.egggame` and `appops get com.xiaoji.egggame MANAGE_EXTERNAL_STORAGE`. By default GameHub has no All-files access (`MANAGE_EXTERNAL_STORAGE: default`), only READ_MEDIA_IMAGES. That means:
- **Always readable and writable:**
  - `/data/data/com.xiaoji.egggame/` (private). adb can't reach it, but a .bat in a container can, as `Z:\data\data\...`.
  - `/sdcard/Android/data/com.xiaoji.egggame/files/`. Both adb and GameHub can use it, so **put files here to hand them to GameHub**. Logs live in `files/logs/`.
- **Only through the Android folder picker:** a folder the user grants once, such as /sdcard/GameHubBackup for Backup/Restore. The grant is per folder and needs the user's "Allow".
- **Not accessible:** other files in shared storage, such as Download or Documents, especially files pushed by adb.
  - The Run program picker still lists the folders but hides the files.
  - Running such a file fails silently; logcat shows `MediaProvider: Permission to access file ... is denied`.
  - Photos are readable through READ_MEDIA_IMAGES.
- Granting "All files access" to GameHub in Android Settings would open shared storage. That's a system setting, so only change it with the user's yes; the app-folder route above avoids it.
- Re-check on a new device or version: permissions can differ.

## Running code inside a game's container
PC Engine > Container > **Run program** runs .exe/.msi/.bat/.reg inside that game's Wine container.
- **The container must exist first.** It's created on the game's first launch; before that, Run program does nothing. Launch the game once.
- **Where to put files:** the file picker hides files that adb pushed into shared folders, and GameHub isn't allowed to read them anyway. Push files to **GameHub's own folder**, `/sdcard/Android/data/com.xiaoji.egggame/files/<dir>/`, and **type** the full Android path into Path: `/storage/emulated/0/Android/data/com.xiaoji.egggame/files/<dir>/x.bat`. Work dir fills itself in. Clear the Path field first (Ctrl+A, DEL) when reusing the dialog.
- **Paths inside Wine:**
  - `Z:\` is the Android root.
  - The game folder is `Z:\data\data\com.xiaoji.egggame\files\Steam\steamapps\common\<installdir>`.
  - `%~dp0` is the .bat's own folder.
  - You can read and write GameHub's private /data/data from a .bat, even though adb can't reach it.
- **Logging and copying files out:** always have the .bat write a log next to itself (`echo ... >> "%~dp0log.txt"`), then poll the log with adb until it shows a final `done` line. To get files out (logs, the exe, saves), `copy` them to `%~dp0`; to look at a text file, `type` it into the log.
- **Wine cmd quirks:**
  - Write the .bat with CRLF line endings.
  - Use one explicit `copy`/`move` line per file. `for %%F in (...)` and `for /d` with `if exist` silently did nothing.
  - To switch a DLL or plugin off without deleting it, rename it: `move x.asi x.asi.off`.
- **Paths that don't work:** Windows paths such as `C:\Program Files (x86)\Steam\steam.exe` fail validation as Path or Work dir. GameHub's Steam client is not at that location.
- **Dead ends:**
  - "Enter virtual desktop" opens explorer.exe without Steam (`steamD=null`), so it's useless for Steam downloads.
  - Library > Import ("local file import") is disabled in 6.3.2, so you can't create a standalone container.

## Diagnosis workflow (any game)
1. **Find out where it fails:** before the window, at the first frame, at the logo or intro, while loading, or in gameplay. Use activity polling plus screenshots, and ask the user when it happens.
2. **Read the evidence:** the Wine dialog text and address, the DXVK log, the GameHub log.
3. **Change one thing per launch.** Record each result in a short table: setting, what happened.
4. **Isolate mods and plugins:** rename them all to `.off`, then re-enable them one at a time. If the crash is the same with everything off, the cause is the runtime, not a mod.
5. **At the end:** restore the best working configuration, turn back on everything that was only off for testing, and give the user the list of changes.

## Fixes by symptom
### Startup and crashes
- **Game closes right after the window appears, exit code 0, on Mali:** a native Vulkan engine hits Mali limits such as `maxBoundDescriptorSets = 4`. GameHub only offers alternative drivers (Turnip) for Adreno, so this can't be fixed.
- **`Unhandled exception c0000005` at an address that is the start of an exe section, before anything is drawn (DEP-style crash):**
  - Copy the exe out and list its PE sections with a short Python script. If the address is the start of a section without the execute flag (Characteristics lacks 0x20000000), the game runs code from a section marked as data. On Windows the same crash needs a "DEP exception"; FEX/Wine on ARM enforces it.
  - Fix: on a copy of the exe, OR that section's Characteristics with 0x20000020 (a 2-byte change). Keep `<exe>.orig` next to it.
  - A Steam "verify files" or game update restores the original, and the crash returns.
  - Changing the header is fine. Steam-protected code is encrypted on disk, so don't try to disassemble or unpack it: that would mean removing the protection.
- **c0000005 inside the game's own code during loading, the same with all mods off:**
  - Suspect the x86 translation. Switch FEX from Game Presets to **Compatible**, which turns off X87ReducedPrecision and Multiblock; old games rely on full x87 precision.
  - Also try other compatibility layers. They differ: one proton build can crash where another works.
- **Game exits silently after the logo, or DXVK logs `EnterFullscreenMode: Failed to change display mode`:** GameHub's Wine can't switch the display mode for exclusive fullscreen. Run the game windowed, with a windowed-mode plugin for that engine or a wrapper option.
- **"Cannot find 640x480 video mode" (or another fixed mode):**
  - Set Graphics > Game resolution to that size as a custom value: type both fields, then tap the custom row.
  - The virtual desktop reports only its own size.

### Graphics APIs
- **DXVK range:** GameHub's DXVK list goes up to 1.10.3 (plus `wined3d`). That covers d3d9/10/11 but not DirectX 8.
- **DirectX 8 games:** put d3d8to9 (`d3d8.dll`, github crosire/d3d8to9) in the game folder and add the override `d3d8=n,b`. The game then runs on DXVK's d3d9.

### Mods, plugins and DLL overrides
- **DLL overrides:** use General > Environment variables: `WINEDLLOVERRIDES=d3d8=n,b;dinput8=n,b` (entries separated by `;`). The "Dinput library: Prefer Native" option exists too. Check the saved value in the General row.
- **ASI plugins** (most classic PC mods): use Ultimate ASI Loader (github ThirteenAG/Ultimate-ASI-Loader, as `dinput8.dll`) with a `scripts` folder. Loaders that hook later, such as GTA III/VC's `mss` folder, load plugins too late for display or startup fixes.
- **Plugin `.cfg`/`.ini` as proof of loading:** many plugins write a `.cfg`/`.ini` on first start. If it doesn't appear, the plugin didn't load.

### Controllers
- GameHub's on-screen pad and Bluetooth pads reach the game as an XInput (Xbox) controller.
- Old games have weak or no XInput support. Add an input mod for the engine (for example Silent's GInput for GTA III/VC/SA).
- **Test:** hold the on-screen left stick with `input swipe <stick x> <y> <x> <y-190> 2500` and compare screenshots. Look for the mod's button prompts (for example "RB") in hints.

### Freezes with Workshop mods
- **Typical signs:** the GPU drops to 0% and the fps counter freezes while the CPU stays busy.
- **First test with mods disabled:**
  - Edit the game's ini from a .bat; back it up first.
  - Or unsubscribe the mods (Workshop is under More in GameHub).
- **Reading the fps samples:** `fps=` in `DevicePerformanceReporter` keeps its last value after a freeze. Trust `gpuPercent=0` and a screenshot that doesn't change after moving the stick.

### Missing DLC (the game says a DLC isn't installed although the user owns it)
GameHub's downloader skipped DLC depots. Check by comparing `op=preflight ... manifests=[...]` (or InstalledDepots in the backed-up acf) with the depot list on SteamDB. Reinstalling doesn't help. Fix:
1. On the user's PC/Mac Steam console (`steam://open/console`): `download_depot <appid> <depot> <manifest>`. Get manifest ids from the container's `content_log.txt`/depotcache or from SteamDB. On a Mac the files land in `~/Library/Application Support/Steam/Steam.AppBundle/Steam/Contents/MacOS/steamapps/content/app_<appid>/depot_<id>/`.
2. Stage only the files the install lacks. Never copy old exe/DLL files from DLC depots over newer ones. Generate a no-overwrite copier with `python3 -I scripts/make_copy_bat.py <staging> "Z:\...\common\<installdir>"`, push the folder to GameHub's own folder, and run install.bat via Run program.
3. Files alone aren't enough: the game asks Steam whether the DLC is installed. Add the depots (`manifest`, `size`, `dlcappid`) to `"InstalledDepots"` in **both** `Z:\data\data\com.xiaoji.egggame\files\Steam\steamapps\appmanifest_<appid>.acf` and `C:\Program Files (x86)\Steam\steamapps\appmanifest_<appid>.acf`. Do it with a .bat that first backs up the originals.

### Saves from another PC
- If the game page shows "Cloud Save --", the game has no Steam Cloud. Old games keep saves only on the PC they were played on.
- Copy the save files by hand into the container's `Documents\...` folder, using a .bat. Don't copy settings files tied to the old PC.

## Compatibility layers and settings
- **The layer list (PC Engine > Compatibility):**
  - Greyed entries download when tapped; a spinner shows progress. Wait for the entry to turn white before selecting it.
  - A mis-tap starts a download too, so wait 1 s after scrolling.
- **x64 layers** (for example proton10.0-x64-1) may fail with "Missing translator settings". Prefer the arm64x builds.
- **Translation parameters (FEX):** Extreme, Performance, Stable, Compatible, Game Presets and Custom tabs. Compatible is the safe choice for crashes.
- **Settings that change per game:** Game resolution, the DXVK version, Environment variables and Launch arguments. These are where most fixes go.

## Performance tuning (one setting per test, measure fps from the log)
- **What to try:**
  - Compatibility layer: proton*-arm64x and FEX usually beat Box64.
  - CPU translator presets: keep TSO on for Unity.
  - DXVK version, resolution, Steam client Light mode, CPU core limit.
- CPU-bound games won't improve by lowering resolution.
- Put everything back to the best configuration at the end, and report fps per configuration.

## Posting results
- Show the user the text and get a yes before publishing, unless they already asked you to post it.
- Keep a copy of the text in the session folder.
- Never include the user's email or other personal details.

### GameHub community
Community icon (top bar) > "+ Post":
- **Text limits:** the title has a 30-character limit, and the body is cut at **2000 characters**.
- **Body:** type it with typer.sh, then check it with screenshots: scroll the editor only above the keyboard. Then tap Confirm.
- **Partition and game:**
  - Set **Partition first** (for example Steam), then link the game with "Game". The game search depends on the partition: the Steam partition lists older titles the default list lacks.
  - Some games aren't in the catalog at all. Then post without a linked game and name the game in the title; don't link a different edition.
- Tick "AI-generated" if the user wants it, then Publish.

### Steam community (built-in browser)
- **New post:** open `https://steamcommunity.com/app/<appid>/discussions/0/`, then "Start a New Discussion". Fill the title and body with form_input, then Post Discussion. The user signs in themselves.
- New topics show "awaiting analysis by our automated content check" for a short time, then go live. Check the text with get_page_text.
- **Editing a post:** the Edit link only appears at desktop width (resize the window to 1280x900), in the post's hover menu. Reset the viewport afterwards.

## Worked examples
- **The Binding of Isaac: Repentance+ (250900):**
  - The DLC fix used depots 250905 (dlcappid 401920, manifest 1709017229885880564) and 250908 (dlcappid 570660, manifest 7333987924869605149).
  - Freezes at the start of a floor came from Workshop mods. The log filled with `ArchivedFile::refill_buffer MiniZ compressed buffer overflow`, and `EnableMods=0` in `Documents\My Games\<game>\options.ini` fixed it. Turning music off or switching FEX to Compatible did not help.
- **DOOM + DOOM II (Kex re-release):** a native Vulkan engine that hits Mali limits. Unfixable on Mali.
- **GTA III, classic Steam version (12100), with a modern gamepad:**
  - Settings: proton9.0-arm64x-3, FEX Compatible, Game resolution custom 640x480, `WINEDLLOVERRIDES=d3d8=n,b;dinput8=n,b`.
  - Game folder:
    - `gta3.exe` patched: section `_rwcseg` C0000040 → E0000060. This fixes the crash at 0x00630000.
    - d3d8to9 `d3d8.dll`
    - Ultimate ASI Loader `dinput8.dll`
  - `scripts`: GInputIII, SilentPatchIII, III.VC.SA.WindowedMode.asi.
  - Each error in order and its fix:
    - Crash at 00630000: the exe patch.
    - "Cannot find 640x480 video mode": the custom resolution.
    - Silent exit after the logo: windowed mode, which needs the ASI loader.
    - Crash at 0042a703 while loading: FEX Compatible.
  - Result: about 25 fps, Xbox-style controls.
  - Not in GameHub's game catalog; no Steam Cloud.
