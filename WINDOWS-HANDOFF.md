# Quick-Sheet 1.5.1 Windows handoff

Validated on **Nauvoo** on 2026-12-01. The commit containing this entry is the
Windows-verified source for **Scopuli**. The Windows installer is
`windows-build/release/Quick-Sheet-Setup-1.5.1.exe` in the Nauvoo checkout.
SHA-256 is `61f0c52278eaf53289d18a37eed742aa3f8a1b19c9c361bb3d09a8b6e71de92a`.

- Built with the existing PyInstaller and Inno Setup workflow, then installed
  in place. The installer metadata, installed version, and Help > About report
  1.5.1.
- Launched from the Start menu shortcut, saw the retained history, opened a
  recent workbook, and created a New Sheet. First save wrote a disposable
  workbook that reopened from Recent Files. Canceling the first-save filename
  dialog left the untitled edit open.
- Checked File > Exit and the title-bar Close button on edited workbooks.
  Cancel kept the edit open. Save wrote the edit in test2.qsheet and closed the
  window. Discard closed test1.qsheet and its saved contents were unchanged.
  A saved workbook and an untouched blank workbook closed without prompting.
- Explorer double-click opened test1.qsheet directly after closing test2.qsheet.
  The installed New Window command (the Jump List's `--new-window` argument)
  opened a blank workbook directly.
- Focused Windows regressions cover unavailable recent files, save errors,
  replacing a workbook, native file drops, and independent windows.

On Scopuli, validate the same commit and provide the runnable Fedora candidate
for acceptance before building or publishing an RPM.

---

# Quick-Sheet 1.5 — Windows completion on Nauvoo

## Starting point and authorization

The user has accepted the final Linux behavior: “Perfect. No more changes on the
Linux side.” Continue on **Nauvoo (Windows)**. Scopuli is the Fedora host; the user's
last message mentioning moving to Scopuli is understood as referring to the Windows
handoff, not a change of platform roles.

Repository: `greenfinch628/Quick-Sheet`.
Development branch: `codex/settings-session-persistence`.
Final functional Linux commit: `5c13c7d9e5b5d27000588630e4f715eea85b7680`.
The handoff itself is a subsequent commit on the same branch. Fetch the branch tip.
All implementation commits and this handoff are pushed from Scopuli to GitHub and
Gitea. Do not restart from master (master is still the released 1.4.0 baseline).

No further Linux feature changes are requested. Finish native Windows validation,
fix platform defects as needed, and prepare the Windows installer using the existing
build mechanism. Linux acceptance has occurred; final release packaging/publication
and the coordinated 1.5.0 version change still need explicit release authorization.
No 1.5.0 RPM, installer, release tag, or publication has been produced in this work.

## Prepare the Windows checkout

Locate the existing Nauvoo checkout; do not assume its path. Close Quick-Sheet
normally to protect unsaved work. Inspect status, branch, remotes and local commits.
Preserve any Nauvoo changes; commit identifiable existing changes separately before
merging. Do not reset, clean or overwrite them.

With a clean checkout, in PowerShell:

```powershell
git fetch origin
git switch codex/settings-session-persistence
# If this branch does not exist locally:
# git switch --track origin/codex/settings-session-persistence
git pull --ff-only origin codex/settings-session-persistence
git log -1 --oneline
git status --short
```

Use the existing Python environment where possible. Requirements remain unchanged
(`openpyxl`, plus `tkinterdnd2==0.6.4` on Windows). For an existing source setup:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

`setup_windows.ps1` remains the established source-environment/shortcut setup tool.
Do not replace working installed shortcuts merely to test source changes; distinguish
source and packaged launches during verification. About intentionally still says
**1.4.0** until the coordinated release version update.

Back up `%APPDATA%\Quick-Sheet` before first testing/migration. Use temporary
spreadsheets and isolated state for automated tests, never existing user documents.

## Final accepted behavior — preserve it

- Edit → Settings… is one dialog: independent searchable menu/cell fonts and sizes,
  decimal default, recent-file display count and initial worksheet count. OK
  validates/persists; Cancel/X discard edits. Menu fonts update running windows.
- Settings cell font/size and decimal defaults affect **new worksheets only**.
  Existing worksheet defaults and explicit cell styles remain unchanged.
- The formatting toolbar is **one line**: font family, size, B/I/U, text color,
  fill color, alignment, number format, decimals, sum and Clear Sheet. Alignment is
  immediately after fill color. Color buttons use A/bucket icons and color swatches.
- Toolbar font family/size and B/I/U affect only selected cells. The active cell's
  formatting appears in the controls. Explicit styles render in grid/editors and
  survive undo, native save, recovery and supported Excel import/export.
- Font dropdowns keep their lists open when clicking/typing in the editable name
  field; case-insensitive partial-name filtering updates the visible list.
- Text and fill palettes show shade columns, grayscale, current-color checkmarks,
  Custom + and six reusable custom colors. **Clicking colors previews them while
  the palette stays open. Apply commits one undoable change, closes the palette,
  and clears the selection highlight/range.** Cancel/Escape/outside dismissal
  restore original mixed styles. Selection shading is hidden during preview so
  fills are visible. Custom picker returns to the still-open palette; custom
  history is persisted on Apply. Next cell click/navigation selects normally.
- Unapplied previews are cancelled before save/recovery/teardown; do not let them
  enter saved files, undo history or recovery snapshots.
- File lists recent filenames directly, with configurable display count 0–30,
  bounded unique history of 30, missing-path pruning and Clear Recent Files.
  Clearing recent history must not affect recovery.
- New blank workbooks use the configured initial worksheet count, initially two
  (range 1–20). This does not restrict subsequently added worksheets.
- Close/X preserves each window without prompting or overwriting its original
  file. Normal launch restores all retained windows, including unsaved work;
  New Window starts blank, and explicit filenames always load disk contents.
  Drop each `.qsheet` in a separate window. Explicit opens preserve other recovery.
- Failed recovery writes leave the window open. Missing original files must never
  cause unsaved recovery to be discarded. Recovery is on normal closure, not a
  continuous autosave of every edit.

## Windows-specific validation

Start with the affected automated tests in a Windows desktop session:

```powershell
.\.venv\Scripts\python.exe -m unittest test_settings_sessions test_font_selector test_cell_typography test_session_storage test_decimal_preferences test_file_opening test_workbooks test_app test_windows_launcher test_migration test_release -v
```

Inspect failures; fix actual defects and update genuinely outdated expectations to
match the accepted behavior. The existing GitHub installer workflow runs full
`python -m unittest`, so that suite must pass before using the workflow to package.
The broader suite was not run during targeted Fedora work. Do not claim it passed
or weaken valid tests just to obtain a green build.

Manual checks on **native Windows**, including the packaged executable later:

1. Font popup stays open through name-box clicks, typing and filtering. Verify
   mouse selection, arrows/Enter, Escape and outside dismissal. Custom Toplevel
   activation/focus differs between Windows and X11 and needs particular attention.
2. Check the single-row toolbar at normal Windows display scaling. Verify icons,
   tooltips, selected-cell fonts/size and B/I/U; check grid/editor consistency,
   row height behavior and preservation of manually set heights.
3. Preview several text and fill colors without closing the palette; exercise
   Custom +, Apply, Cancel, Escape/outside click, neutral selection after Apply,
   undo/redo and subsequent cell selection. Mixed original colors must restore on
   cancellation. Confirm custom-color history survives restart.
4. Close two windows containing different unsaved formulas, styles, worksheet
   names/order, active tabs and view positions. Restore both on normal launch.
   Verify size/position/maximization and persistence after restarting Windows.
5. Start overlapping instances and normal launches; no duplicate recovery claims
   or overwritten window records. Exercise Windows locking and PID creation tokens.
6. Close edits to a saved temporary file and confirm its disk contents remain
   unchanged. Explicitly opening that file loads disk contents; normal recovery
   still retains its unsaved snapshot. Missing originals must retain recovery.
7. Verify Start menu/desktop launch, taskbar New Window/Jump List, filename arguments
   with spaces/Unicode, double-click/Open With, and native file drag/drop. Preserve
   existing associations and do not force UserChoice.
8. Upgrade an existing installation and verify preferences, recovery and native
   documents survive. Verify the frozen executable restores all session windows:
   it must spawn itself with recovery arguments, not try to run embedded main.py.

## Implementation and storage map

- `main.py`: Settings, toolbar, selected-cell rendering, reversible previews,
  per-window lifecycle, launch/spawn/drag callbacks and preference polling.
- `dialogs.py`: editable font popup, color palette with Apply/Cancel, tooltips,
  owned dialogs and native custom-color picker.
- `session_storage.py`: atomic JSON replacement, lock serialization, snapshot
  claims and process identities. Windows uses msvcrt locks and kernel32 process
  liveness/creation-time APIs with explicit 64-bit handle signatures.
- `sheet.py`: worksheet defaults and explicit styles in native serialization.
- `fileio.py`: per-cell family/size/underline in Excel import/export.
- `app_info.py`: VERSION and per-user legacy-session path migration.

Windows state: `%APPDATA%\Quick-Sheet\preferences.json` and sibling
`recovery\*.json`, with preference/index lock sidecars. Original `session.json`
is imported once and retained. Each retained window reuses one snapshot ID;
superseded snapshots are replaced atomically rather than archived. Do not delete
snapshots merely because original spreadsheet files no longer exist. Preferences
are global; formatting is not indexed by document filename in a separate database.

Fedora targeted checks passed for the accepted features, including real concurrent
writers/claims, selected-cell styles, preview/cancel, undo, session/file protection,
font typing and palette keyboard behavior. Native Windows APIs/GUI, installer,
Windows file associations and actual Windows drops remain **unverified**.
See `HANDOFF-1.5.md` for the earlier test/checkpoint history and Linux storage details.

## Release and installer work after authorization

Keep Fedora and Windows source versions aligned. Update the single authoritative
`VERSION` to **1.5.0 once**, finalize the changelog, and verify About and package
metadata derive from it. Do not independently introduce another version increment.
Coordinate that release commit with the Fedora RPM work; Windows validation does
not itself build or publish the Fedora package.

Existing Windows build requires Python 3.13 x64 and Inno Setup 6:

```powershell
# Reuse an appropriate existing environment; create it only if needed:
# py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r packaging\windows-requirements.txt
.\packaging\build_windows.ps1 -Python .\.venv\Scripts\python.exe
```

The script uses PyInstaller + Inno Setup, reads VERSION, collects TkDND and assets,
and writes installer/checksum to `windows-build/release`. Preserve existing release
artifacts before building; do not overwrite older packages with a same-version
experimental build. Verify SHA-256, install/upgrade, About, launch paths, associations,
recovery, and uninstall behavior with preserved user data. Do not commit generated
build directories, local preferences/recovery, shortcuts, credentials or test files.

## Git ownership and completion report

Scopuli commits/pushes the completed Linux work and this handoff now. Nauvoo should
commit/push its Windows fixes **after native validation**, continuing this same
branch. Inspect remote configuration before pushing: Scopuli origin has both GitHub
and Gitea push URLs, but Nauvoo may have only one. Ensure both remotes receive the
same commits; use explicit pushes if needed. Do not claim mirror success without
checking it. Merge/tag/publish only as authorized for the coordinated release.

Report Windows tests run, GUI/install results, remaining defects, storage/migration
outcomes, branch/commit IDs, both remote states, and installer/checksum paths. Clearly
distinguish source validation from installed/frozen validation and defer anything
that still requires user acceptance or release authorization.
