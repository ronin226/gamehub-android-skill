---
name: gamehub-android
description: Diagnose and fix PC (Steam) games in GameHub (com.xiaoji.egggame) on an Android phone over adb — black screens, games that close right after launch, missing DLC, performance tuning — and post results to the GameHub community. Use when the user mentions GameHub, a Steam game that won't start on their phone, or Wine/Proton/FEX settings in GameHub.
---

# GameHub on Android: diagnose and fix

Everything is driven over `adb` (no root). Works with GameHub 6.3.x. Verified on Galaxy A53 (Exynos 1280 / Mali-G68).

## Ground rules
- Use a shell function, not an alias: `A(){ adb -s <serial> "$@"; }`. Get the serial from `adb devices -l`.
- Screen control: `A exec-out screencap -p > s.png && sips -Z 1200 s.png` (macOS). With the screenshot resized to half width, tap coordinates = displayed × 2. Take a screenshot before every tap; GameHub's layout shifts (dialogs gain rows, the keyboard covers things).
- If the screen locks, ask the user to unlock it. Turn on `settings put global stay_on_while_plugged_in 7` only if the user agrees, and say how to undo it (set it to 0).
- Taps on the in-game virtual gamepad sometimes don't register. Use a short hold instead: `input swipe x y x y 150`.
- Public posts, deleting games, and changing system settings need the user's explicit yes.

## Typing into GameHub (Compose) fields
`input text "long string"` drops characters. Type one character at a time on the device:
- Single line: `A shell 's=...; i=0; n=${#s}; while [ $i -lt $n ]; do input text "${s:$i:1}"; i=$((i+1)); done'`
- Multi-line: push `scripts/typer.sh` and a text file to /data/local/tmp, then run `sh typer.sh file`. It types spaces as keyevent 62 and newlines as keyevent 66.
- Avoid `%` in typed text (`input text` treats `%s` as a space). Don't add backslash escapes.
- To clear a field: `input keycombination 113 29` (Ctrl+A), then `keyevent 67`.
- `cmd clipboard` doesn't exist, so you can't paste from adb.
- Compose text isn't exposed to `uiautomator dump`. Check typed text with screenshots.

## Where the information is
- **GameHub log:** `/sdcard/Android/data/com.xiaoji.egggame/files/logs/log_main_YYYY_MM_DD_N.txt` (pull the newest one). Useful markers:
  - `DevicePerformanceReporter ... fps=` (performance)
  - `onWindowStartPresent` (the game window appeared)
  - `SteamStatus event=`, `RuntimeExited`, `ExitCallback`, `normalExit`
  - `op=preflight ... depots=N manifests=[...]` (which depots GameHub downloads)
  - `config.exePath`, `resolvedCpuTranslator`, `steamGameDir=`
  - `开始启动程序` (Run program started) and `startGame validation failed` (Run program rejected)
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
- The file picker hides files that adb pushed into shared folders, and GameHub isn't allowed to read them anyway. Push files to **GameHub's own folder**, `/sdcard/Android/data/com.xiaoji.egggame/files/<dir>/`, and **type** the full Android path into Path: `/storage/emulated/0/Android/data/com.xiaoji.egggame/files/<dir>/x.bat`. Work dir fills itself in.
- Inside Wine, `Z:\` is the Android root. The game folder is `Z:\data\data\com.xiaoji.egggame\files\Steam\steamapps\common\<installdir>` and `%~dp0` is the .bat's own folder. You can read and write GameHub's private /data/data from a .bat, even though adb can't reach it.
- Always have the .bat write a log next to itself (`echo ... >> "%~dp0log.txt"`), then read the log with adb. To get files out, copy them to `%~dp0out\`.
- Windows paths such as `C:\Program Files (x86)\Steam\steam.exe` fail validation as Path or Work dir. GameHub's Steam client is not at that location.
- "Enter virtual desktop" opens explorer.exe without Steam (`steamD=null`), so it's useless for Steam downloads.
- Library > Import ("local file import") is disabled in 6.3.2, so you can't create a standalone container.

## Common causes
- **Game closes right after the window appears, exit code 0, on Mali:** a native Vulkan engine (for example Kex/DOOM re-release) hits Mali limits such as `maxBoundDescriptorSets = 4`. GameHub only offers alternative drivers (Turnip) for Adreno, so this can't be fixed.
- **Black screen or 0 fps with Workshop mods:** unsubscribe mods (in GameHub the Workshop item is under More) and test again.
- **Game says a DLC isn't installed although the user owns it:** GameHub's downloader skipped DLC depots. Check by comparing `op=preflight ... manifests=[...]` (or InstalledDepots in the backed-up acf) with the depot list on SteamDB. Reinstalling doesn't help. Fix:
  1. On the user's PC/Mac Steam console (`steam://open/console`): `download_depot <appid> <depot> <manifest>`. Get manifest ids from the container's `content_log.txt`/depotcache or from SteamDB. On a Mac the files land in `~/Library/Application Support/Steam/Steam.AppBundle/Steam/Contents/MacOS/steamapps/content/app_<appid>/depot_<id>/`.
  2. Stage only the files the install lacks. Never copy old exe/DLL files from DLC depots over newer ones. Generate a no-overwrite copier with `python3 -I scripts/make_copy_bat.py <staging> "Z:\...\common\<installdir>"`, push the folder to GameHub's own folder, and run install.bat via Run program.
  3. Files alone aren't enough: the game asks Steam whether the DLC is installed. Add the depots (`manifest`, `size`, `dlcappid`) to `"InstalledDepots"` in **both** `Z:\data\data\com.xiaoji.egggame\files\Steam\steamapps\appmanifest_<appid>.acf` and `C:\Program Files (x86)\Steam\steamapps\appmanifest_<appid>.acf`. Do it with a .bat that first backs up the originals.
  4. Worked example (Isaac 250900): depots 250905 (dlcappid 401920, manifest 1709017229885880564) and 250908 (dlcappid 570660, manifest 7333987924869605149).

## Performance tuning (one setting per test, measure fps from the log)
PC Engine: compatibility layer (proton*-arm64x and FEX usually beat Box64), CPU translator presets (keep TSO on for Unity), DXVK version, resolution, Steam client Light mode, CPU core limit. CPU-bound games won't improve by lowering resolution. Put everything back to the best configuration at the end and report fps per configuration.

## Posting to the GameHub community
Community icon (top bar) > "+ Post":
- The title has a 30-character limit.
- Type the body with typer.sh and check it with screenshots, scrolling the editor, then tap Confirm.
- Link the game with "Game" (search by name), set Partition to GameHub, tick "AI-generated" if the user wants it, then Publish.
- Show the user the text and get a yes before publishing.
