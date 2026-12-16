# Quick-Sheet 1.6.0 — Windows handoff to Nauvoo

## Release baseline

Bob accepted all completed changes and fixes on Fedora on 2026-12-15.
Use branch **codex/settings-session-persistence**, at the Stage 1 release commit
containing this handoff. VERSION is **1.6.0**; Linux package revision is **1**.
GitHub and Gitea are to contain the same release commit. Check RELEASE-1.6.0.md
for Linux artifacts and publication/install status. Do not start from the older
master branch or discard existing Nauvoo changes.

Native Windows tests, installer creation and installation verification are
explicitly deferred to Nauvoo. No Windows 1.6.0 installer has been built. Older
installers and release artifacts remain preserved. No v1.6.0 tag is pushed in
Stage 1: the existing tag workflow would automatically build a Windows installer.
Create/push the annotated version tag to both remotes after the Windows stage is
ready; keep that tag aligned with the actual Windows-validated source.

## Prepare the existing checkout

Close Quick-Sheet normally, preserving edits. Locate the existing checkout and
inspect local status/branch before updating. Preserve any local work separately;
do not reset or clean the checkout. With a clean tree, in PowerShell:

```powershell
git fetch origin
git switch codex/settings-session-persistence
git pull --ff-only origin codex/settings-session-persistence
git --no-pager log -1 --oneline
git --no-pager status --short
Get-Content VERSION
```

The version must be 1.6.0. Record the commit hash before testing. Back up
`%APPDATA%\Quick-Sheet` and use disposable workbooks. Reuse a working Python 3.13
x64 environment, or create one if needed:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$testState = Join-Path $env:TEMP ("quick-sheet-160-" + [guid]::NewGuid() + "\session.json")
.\.venv\Scripts\python.exe main.py --state-path $testState --new-window
```

Do not repoint installed shortcuts just to test source. The established
`setup_windows.ps1` remains available for a source installation if desired.

## Included functionality and Windows checks

- **Import CSV/TSV:** choose both types/multiple files, including uppercase
  extensions. New tabs append in chooser order, with unique names, and the last
  success activates. Existing tabs/edits and the workbook path survive without a
  discard prompt. Check quoted commas/tabs, escaped quotes, BOM, Unicode,
  multiline values and empty fields. Mix valid, missing, malformed and oversized
  files; only valid files add tabs and failures summarize once. Cancellation or
  total failure leaves the workbook unchanged.
- **AutoFit:** double-click header boundaries and use the header context menu.
  Fit a single column and A–C by Shift-click/drag. Right-click must preserve a
  selected group; an outside boundary targets only its own column. Check actual
  bold/italic fonts, formatted numbers and formula results at normal and increased
  display scaling. Widths shrink/grow, manual drag still works, Undo restores all
  fitted widths together, and save/reopen retains them. Ctrl-click disjoint
  column selection remains unsupported. Toggle the persistent import AutoFit
  checkbox, restart and confirm it only affects subsequent imports.
- **Text sheets:** New Text Sheet is available from either tab type. Check
  Unicode/emoji, literal tabs and pasted `=1+1`/delimited data, word wrap without
  stored line changes, blank/trailing lines and scrolling. Check Cut/Copy/Paste,
  Select All, Undo/Redo and scoped Find/Replace from menus and shortcuts. Duplicate
  notes must edit/undo independently. Rename, reorder, delete and last-tab
  protection apply. Repeated tab switches retain insertion point, selection,
  scroll, grid selection and clean status. Spreadsheet controls are hidden or
  disabled while viewing notes. Ctrl+S/Ctrl+Shift+S must save all tabs directly
  from the editor, without adding/removing text.
- **Conversion:** right-click the intended tab and convert empty tabs both ways.
  Name and order stay intact. Whitespace notes, raw formulas with blank results,
  pending cell/formula edits, explicit formats, dimensions, precision, filters,
  frozen headers and named references must guard against data loss; the disabled
  menu explains why. Populated conversion, rich text and independent note files
  remain out of scope.
- **Save dialogs:** check taller Save/Discard/Cancel layout. The file chooser
  size change affects Tk's X11 chooser; Windows keeps its native chooser. Check
  native Open/Save As sizing and centering, clipping and scaling on Windows.
- **Menu focus:** the X11-specific native-menu listener is disabled on Windows
  and must not try to load libX11 there. Check Data with a browser covering the
  dropdown, then covering only the grid body. Clicking the browser or Alt+Tab
  should dismiss Data without stealing focus. Return/reopen on the first click;
  check mouse/keyboard navigation, Escape, a command once, and File/submenus.
- Preserve the current one-blank-sheet startup, recent files, independent
  windows, file associations/drops, and Save/Discard/Cancel exit behavior. Do not
  reintroduce the older automatic session-restoration startup.

## Cross-platform workbook exchange

Use copies of workbooks produced on Fedora by 1.6.0. Open and save a mixed
workbook on Windows, then reopen it on Fedora. Verify exact note Unicode/tabs/
trailing blank lines, sheet types/names/order/active tab, spreadsheet formulas,
formats, widths and calculation results. Repeat Windows → Fedora → Windows.
Verify a legacy spreadsheet-only workbook still opens and stays format version 1
when saved without text sheets. Mixed workbooks use format version 2; 1.5.2 and
older readers reject them rather than dropping text. Unknown types/versions must
fail to load. Non-native Save formats cannot store a mixed workbook and are
blocked. Cancelled/failed saves and Close → Cancel must retain notes and edits;
Close → Save must write the latest editor content without switching tabs.

## Automated checks and installer build

Run the directly affected tests first, then investigate any Windows-specific
failures before broadening validation:

```powershell
.\.venv\Scripts\python.exe -m unittest test_delimited_import test_text_sheets test_workbooks test_context_menu test_menu_features test_cell_typography test_release test_native_menu_focus
```

The native-menu focus tests intentionally skip on non-X11 platforms; their
skip does not replace native Windows manual focus testing. Linux previously
passed the accepted feature tests and graphical focus checks. Stage 1 added
release metadata/About checks and validated extracted Linux package payloads;
this is not Windows validation.

Build only on Nauvoo after native source acceptance, using Python 3.13 x64,
PyInstaller and Inno Setup 6. The existing build script supports system or
per-user Inno Setup installs:

```powershell
.\.venv\Scripts\python.exe -m pip install -r packaging\windows-requirements.txt
.\packaging\build_windows.ps1 -Python .\.venv\Scripts\python.exe
Get-FileHash windows-build\release\Quick-Sheet-Setup-1.6.0.exe -Algorithm SHA256
Get-Content windows-build\release\Quick-Sheet-Setup-1.6.0.exe.sha256
```

Install `windows-build\release\Quick-Sheet-Setup-1.6.0.exe` over the existing
per-user installation after closing it normally. Verify installer version,
installed About 1.6.0, Start/desktop shortcuts, existing preferences/workbooks,
Explorer double-click/Open With/drop behavior, New Window, and the features above
from the installed executable. Use disposable files and retain prior installers.
Record installer checksum, exact source commit, Python/Tk versions, Windows build,
display scale and outcomes here. Do not mark Windows complete without these checks.

If Windows fixes are needed, commit scoped changes and synchronize GitHub/Gitea;
recheck affected Fedora behavior before rebuilding Linux packages. Do not replace
an already published RPM with a different payload under the same version/release:
increment the package revision when required. After Windows acceptance, coordinate
final installer/tag/GitHub release publication and update this handoff with the
validated source and artifact identity.
