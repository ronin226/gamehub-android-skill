# gamehub-android (Claude Code skill)

A Claude Code skill for diagnosing and fixing PC (Steam) games running in **GameHub** (`com.xiaoji.egggame`) on an Android phone, driven entirely over `adb` (no root).

It teaches Claude how to:
- control the phone over adb and type reliably into GameHub's text fields;
- find GameHub's logs and a game's own logs (via Backup/Restore);
- understand which folders GameHub can access, and run `.bat` files inside a game's Wine container;
- fix games that say a DLC isn't installed because GameHub skipped DLC depots (worked example: The Binding of Isaac Repentance+ / Afterbirth);
- recognise common causes (e.g. native-Vulkan games on Mali GPUs) and tune performance;
- post results to the GameHub community.

## Install

As a plugin:
```
/plugin marketplace add ronin226/gamehub-android-skill
/plugin install gamehub-android
```

Or copy `skills/gamehub-android` into `~/.claude/skills/`.

You need `adb` on your computer and USB debugging enabled on the phone.

## Status

Written from a real troubleshooting session on GameHub 6.3.2, Samsung Galaxy A53 (Exynos 1280 / Mali-G68), Android 16. Other versions and devices may differ. Some conclusions (for example the exact Mali limit that stops DOOM + DOOM II) are well-supported inferences from logs, not proven. Contributions and corrections welcome.

## License

MIT
