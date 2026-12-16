# Quick-Sheet 1.6.0 — final Nauvoo build

Status: complete. Native build, upgrade, startup and shell integration passed;
Bob visually verified installed About 1.6.0, icon and blue tab marker on
2026-12-16. The procedure below is retained for reference.

Fedora and Windows feature acceptance is complete. Preserve the accepted tab
marker and UTF-8 fixture fix from Nauvoo. The authoritative checkout is
C:/Users/rczys/Documents/ChatGPT/Mini-Spreadsheet/Quick-Sheet; the other Quick-Sheet
path is an older linked worktree with unrelated local VERSION/CHANGELOG edits.
Preserve those edits before switching it to master.

Use master and the exact source hash recorded in RELEASE-1.6.0-RESULTS.md.
Preserve the existing 1.6.0 installer. With a clean source tree, run:

```powershell
git fetch --all --prune
git switch master
git pull --ff-only origin master
git --no-pager status --short
.\.venv\Scripts\python.exe -m unittest test_release test_delimited_import test_text_sheets
.\packaging\build_windows.ps1 -Python .\.venv\Scripts\python.exe -BuildRevision 2
Get-FileHash windows-build/release/Quick-Sheet-Setup-1.6.0-r2.exe -Algorithm SHA256
Start-Process windows-build/release/Quick-Sheet-Setup-1.6.0-r2.exe -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait
```

Keep application version 1.6.0; installer file version is 1.6.0.2. Verify installed
startup, Help > About, text sheets, the blue tab insertion marker, shortcuts,
icon and .qsheet associations. Preserve preferences/workbooks. Previous accepted
workbook compatibility checks remain applicable: the final change does not alter
workbook serialization. Record native results in RELEASE-1.6.0-RESULTS.md.
