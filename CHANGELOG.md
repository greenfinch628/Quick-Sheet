# Release history

## 1.6.0 — 2026-12-15

- Update README.md on 2026-12-16 with the supplied spreadsheet/Text-Sheet screenshot, a prominent Text-Sheet overview, and completed release information. No application or package version changes.

- Import CSV and TSV files together into uniquely named tabs in the active workbook, preserving existing sheets, edits and save paths. Validate files individually and summarize failures without partial tabs; support BOM, Unicode, quoting, empty fields and multiline values.
- AutoFit individual or consecutive columns from header boundaries or the header context menu, using displayed results and actual fonts. Group width changes into one undo action and preserve saved widths. Add a persistent import AutoFit preference, enabled by default. Non-consecutive Ctrl-click column selection remains deferred.
- Keep plain-text Notes beside spreadsheet tabs, with literal Unicode/tabs/line breaks, wrapping, clipboard commands, scoped Find/Replace and independent undo. Support existing tab management and guarded conversion of empty tabs. Ctrl+S saves the whole workbook from either type.
- Use workbook format version 2 for mixed text/spreadsheet workbooks so older readers reject them safely. Keep spreadsheet-only saves at version 1; reject unsupported worksheet types and non-native mixed-workbook saves.
- Give Save/Discard/Cancel more vertical padding and make Tk file choosers taller.
- Close native X11 menus when another application gains focus, including when it covers the dropdown. Release menu grabs and clear highlights without activating Quick-Sheet; preserve submenu navigation and Windows native handling.
- Bob accepted the completed Fedora and Windows functionality. Include both new runtime modules in the release packages.
- Show a blue insertion marker while dragging worksheet tabs, including moves beside text sheets and the new-sheet tab. Hide it on release or leaving the tabs.
- Make the delimited-import test fixture explicitly UTF-8 with unchanged line endings for Windows.
- Final replacement packages use RPM revision 3 (revision 2 was installed locally) and DEB revision 2; retain earlier artifacts.

## 1.5.2 - 2026-12-01

- Launch without a file to open a blank, untitled workbook with one worksheet.
- Open previously opened workbooks from File > Recent Files, newest first. Clear Recents clears the history, and Settings controls the menu limit, which defaults to 10.
- Ship the corrected Windows installer, Fedora 44 and 45 RPMs at package revision 2, and the Ubuntu 26.04 DEB at revision 2 with SHA-256 checksums. The binary builds use source commit `7585fd6`. Scopuli serves the signed Fedora RPMs.

## 1.5.1 — 2026-12-01

- Ship the accepted Windows 1.5.1 installer, Fedora 44 RPM, and Ubuntu 26.04 DEB with SHA-256 checksums. Application and packaging source is unchanged from the Windows- and Fedora-accepted commit `4da7474`.

- Show recent files and New Sheet on standard launch. File associations open the selected workbook directly, and the New Window action starts a blank workbook.
- Save workbook edits explicitly. Closing or replacing a modified workbook offers Save, Discard, and Cancel.
- Preserve existing workbooks, preferences, recent-file history, and drag-and-drop opening.

## 1.5.0 — 2026-11-30

- Preview text/fill colors with the palette open; Apply commits one undoable change, closes the palette and clears the selection highlight. Cancel restores original colors, and unapplied previews are excluded from saves/recovery.

- Open text/fill shade palettes from toolbar icons, with current-color checkmarks, keyboard navigation, a Custom picker and six reusable custom colors.

- Consolidate formatting into one toolbar row, with alignment after fill color. Replace color labels with color-indicating text/bucket icons and hover labels.

- Add selected-cell toolbar font family/size, bold, italic, underline, text color and fill color. Preserve these overrides through undo, native files, recovery and Excel import/export; keep global worksheet defaults independent.

- Keep the searchable font list open when clicking and typing in its name box; retain keyboard and mouse selection without a modal dropdown grab.

- Consolidate Settings with independent searchable fonts, decimal defaults, recent-file limits, and initial worksheet counts. Preserve preferences on migration.
- Store worksheet font and decimal defaults inside native workbooks; application default changes leave existing sheets and explicit formatting intact.
- List numbered recent files directly in File, retain bounded history, and clear history independently of recovery.
- Preserve each window on Close/X without saving its original file or prompting. Restore all retained windows on normal launch using independent atomic, locked recovery records. Explicit file launches and New Window retain their distinct behavior.
- Windows restores maximized recovery windows and preserves filename capitalization in Recent Files.
- The Windows 1.5.0 installer supports an in-place upgrade from 1.4.0 while preserving existing app data and the user's .qsheet default-app choice.
- Ship the Windows installer, Fedora 44 RPM, and Ubuntu 26.04 DEB with SHA-256 checksums in Git. Scopuli's Yum repository serves signed Fedora 44 and 45 RPMs.

## 1.4.0 — 2026-11-30

- Normal launch restores the last-used spreadsheet. Opening a specific file takes
  precedence over session recovery, and missing last-used files start blank.
- Open an empty spreadsheet with New Window from the GNOME dock or Windows taskbar.
  Blank windows preserve the last-used spreadsheet setting.
- Double-click a .qsheet file to open it, or drop it into a Quick-Sheet window to
  open it in a separate window. Fedora and Windows packages register the file type.
- Use independent Save, Discard, and Cancel prompts per window. Concurrent session
  writes preserve recovery data, recent files, and updated decimal preferences.
- Recognize older Quick-Sheet launchers during Fedora upgrades and preserve
  unrelated customized launchers.
- Ship Fedora 44 RPM, Ubuntu 26.04 DEB, and Windows installer packages.

## 1.3.0 — 2026-11-23

- Make Default Decimal Places (0–10, initially 2) available in the standalone Windows app. Display precision leaves stored numbers and formula results intact.
- Store Windows preferences and recovery data under the current user's AppData, with migration from the source installation.
- Add a per-user Windows 11 installer with upgrade and uninstall support, and a GitHub Actions build that produces the versioned installer and SHA-256 checksum.
- Keep the POSIX launcher cleanup check on POSIX and exercise keyboard editing with a Windows-compatible synthetic event.

## 1.2.0 — 2026-11-23

- Add Edit → Settings → Preferences with Default Decimal Places (0–10), initially 2, persisted in the existing session settings with invalid values falling back to 2.
- Refresh numeric display across worksheets without rounding stored values or changing native workbook data; preserve explicit cell/column precision, dates, text, and existing displayed-value CSV export.
- Preserve explicit zero-decimal Excel formats on import.
- Validate 125 tests on each of Fedora 44 and Fedora 45 (two Windows-only skips per target), plus focused release/migration checks. Verify installed Fedora 45 RPM and Ubuntu 26.04 DEB upgrades, About version, defaults, precision, restart persistence, worksheet/CSV compatibility, and retention of user data after uninstall.
- Support native Fedora 44 and Fedora 45 RPM build targets and select the matching target in the standalone updater. Verify unsigned local build digests with Fedora 45 RPM policy; distributed RPMs retain mandatory signature checks.
- Publish signed Fedora 44/45 RPMs through the existing Scopuli repository and provide the Ubuntu 26.04 DEB, release artifacts, and SHA-256 checksums on GitHub. Retain previous packages according to repository policy and preserve user session/settings.
- Defer the standalone Windows installer to a separate work order on nauvoo.

## 1.1.1 — 2026-11-20

- Add `setup_windows.ps1` to create or reuse the local Python environment, verify Python 3.10+ and Tkinter, and install the application requirements.
- Generate current-user desktop and Start menu shortcuts using the installation folder and Quick-Sheet icon, with reuse of existing shortcut aliases and protection for unrelated shortcuts.
- Document installation on another Windows computer and optional interpreter and shortcut choices.
- Make the Linux session migration test independent of the host platform so it also runs on Windows.
- Verify fresh and repeated setup in a temporary path containing spaces, dependency installation, shortcut properties, alias reuse, and unrelated shortcut protection.

## 1.1.0 — 2026-11-20

- Add bottom worksheet tabs with creation, selection, renaming, duplication, deletion, and drag-and-drop reordering.
- Add a Worksheets menu for sheet actions and access to every worksheet.
- Preserve each worksheet's selection, scroll position, formatting, filters, and undo/redo history.
- Add the versioned `.qsheet` workbook format to retain all worksheets, names, order, and the active worksheet without additional dependencies.
- Restore complete workbooks and worksheet histories on normal session recovery; continue opening legacy single-sheet sessions and `.mini` files.
- Retain CSV/TSV and Excel active-worksheet import/export; warn before exporting a multi-worksheet workbook to a single-sheet format and retain the workbook's unsaved state.
- Update documentation, desktop description, and workbook regression coverage.
- Publish Fedora 44 RPM and Ubuntu 26.04 DEB packages at package revision 1; retain prior releases.
- Validate the full suite: 120 tests, with two Windows-only checks skipped. Verify package metadata/digests and confirm both package source payloads match the release sources.

## 1.0.0, package revision 2 — 2026-11-08

- Move whole-row selections with Up and Down and whole-column selections with Left and Right.
- Move left with Shift+Tab and commit an edit and move up with Shift+Enter.
- Extend selections to column A, column Z, row 1, or the last working row with Ctrl+Shift+Arrow. Keep the active cell fixed while adjusting the selection.
- Publish Fedora 44 RPM and Ubuntu 26.04 DEB packages with the application version held at 1.0.0.
- Verify both package payloads and run focused Tk navigation checks against the installed Fedora RPM.

## 1.0.0 — 2026-11-06

- Use a consistent desktop identity and existing application icons for GNOME.
- Add Help → About Quick-Sheet, reading the shared VERSION file.
- Include alignment toolbar buttons, Σ, Cell Style/Cell Size menu labels, and font selector sizing improvements.
- Add Fedora 44 RPM and Ubuntu 26.04 DEB builds with validated reuse and retained releases.
- Add a standalone Fedora RPM installer/updater, preserving manual sessions and source files and backing up obsolete launcher references.
- Store Linux sessions and settings in the user data directory rather than the installed application directory.

### Release validation

- Fedora 44: RPM installed successfully; source files match the installed payload; package verification and desktop-entry validation pass.
- Fedora 44 and Ubuntu 26.04: all 115 tests pass (two Windows-only checks skipped on each). Ubuntu tests ran against the installed DEB in a disposable container.
- Installed desktop launch, custom window icon, matching startup window class, and Help → About verified. GNOME denies direct dock introspection in this environment; a full visual dock check remains manual.
- Manual session/settings copied without changing the original; launcher backup and GNOME favorite migration verified. Updater and build reruns avoid reinstalling/rebuilding current releases.
- Cross-machine SSH retrieval requires working SSH authentication to Scopuli. The local loopback SSH authentication test was denied, so live remote retrieval could not be verified here.
