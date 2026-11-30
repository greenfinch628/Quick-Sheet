# Release history

## Unreleased

- Use GNOME's recognized `new-window` desktop action ID so the dock's built-in
  New Window command passes `--new-window` instead of performing normal startup.

- Extend shared startup with `--new-window`; blank windows no longer erase last-file
  tracking, and explicit filenames retain precedence. Keep caller-relative paths
  and quoted arguments through Linux and Windows source launchers.
- Retain Scopuli's manually added GNOME New Window action in packaged launchers.
- Add Windows native drops using pinned tkinterdnd2 (including Tk 9 support),
  PyInstaller dependency collection, per-user document/Open With/Default Apps
  registration, document icons, and installer cleanup without overriding defaults.
- Add a Windows New Window Jump List task through the built-in WPF shell wrapper;
  installer shortcuts use the application's existing AppUserModelID.
- Give each window independent Save/Discard/Cancel close prompts, preserve recovery
  for interrupted sessions, and lock concurrent session writes on Windows too.
- Recognize source/testing launcher overrides during the Fedora updater migration,
  including desktop actions, while retaining unrelated customized launchers.

- Explicit startup filenames now take precedence over recovery; quoted relative and
  absolute paths work through both Linux launchers. Missing last files start blank.
- Fedora/Linux native .qsheet drops open independent processes, one per file, without
  changing the original workbook. Uses the distribution's lightweight tkdnd package.
- Package the shared MIME definition and document icon, advertise .qsheet handling,
  and refresh MIME/desktop databases in RPM and DEB installation/removal scripts.
  No default application is forced.
- Serialize Linux session writes, use unique atomic temporary files, merge recent
  files, and retain newer decimal preferences when an older window closes.
- Add startup, file-drop, worksheet, and multi-window preference regressions.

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
