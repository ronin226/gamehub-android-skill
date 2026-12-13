#!/usr/bin/env python3
"""Generate install.bat that copies a staged folder tree into a GameHub game folder.

Usage: python3 -I make_copy_bat.py <staging_dir> "<windows game dir>"
  staging_dir: local folder whose contents mirror the game folder (e.g. resources/packed/x.a)
  windows game dir: e.g. Z:\\data\\data\\com.xiaoji.egggame\\files\\Steam\\steamapps\\common\\<installdir>

Writes <staging_dir>/install.bat (CRLF). The .bat copies only files that do NOT exist yet
in the game folder (never overwrites) and logs every action to log.txt next to itself.
"""
import os, sys

src, game = sys.argv[1], sys.argv[2]
files = []
for root, _, fs in os.walk(src):
    for f in fs:
        rel = os.path.relpath(os.path.join(root, f), src)
        if rel not in ("install.bat", "log.txt"):
            files.append(rel)
w = lambda p: p.replace("/", "\\")
L = ['@echo off', 'set "LOG=%~dp0log.txt"', 'echo start %DATE% %TIME% > "%LOG%"',
     'echo bat=%~dp0 >> "%LOG%"',
     'for %%d in (C D E F G H Z) do if exist %%d:\\ echo drive %%d: >> "%LOG%"',
     f'set "G={game}"',
     'if not exist "%G%" (echo GAME DIR NOT FOUND %G% >> "%LOG%" & goto :eof)']
for d in sorted({os.path.dirname(f) for f in files if os.path.dirname(f)}):
    L.append(f'if not exist "%G%\\{w(d)}" mkdir "%G%\\{w(d)}"')
for f in sorted(files):
    L.append(f'if exist "%G%\\{w(f)}" (echo skip {w(f)} >> "%LOG%") else '
             f'(copy /Y "%~dp0{w(f)}" "%G%\\{w(f)}" >nul && echo copied {w(f)} >> "%LOG%" '
             f'|| echo FAILED {w(f)} >> "%LOG%")')
L.append('echo done >> "%LOG%"')
with open(os.path.join(src, "install.bat"), "w", newline="\r\n") as fh:
    fh.write("\n".join(L) + "\n")
print(f"{len(files)} files -> {os.path.join(src, 'install.bat')}")
