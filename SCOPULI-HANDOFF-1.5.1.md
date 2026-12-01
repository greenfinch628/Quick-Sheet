# Quick-Sheet 1.5.1 handoff for Scopuli

## Start from the Windows-verified commit

Nauvoo built and installed Quick-Sheet 1.5.1 from commit
`4da7474f8e6a2bd3f504fdb015de85f772b65a10` on
`codex/settings-session-persistence`. The installer is at
`C:/Users/rczys/Documents/ChatGPT/Mini-Spreadsheet/Quick-Sheet/windows-build/release/Quick-Sheet-Setup-1.5.1.exe`.
Its SHA-256 is `61f0c52278eaf53289d18a37eed742aa3f8a1b19c9c361bb3d09a8b6e71de92a`.
The installer metadata and Help > About both report 1.5.1.

Nauvoo verified Start menu launch, opening a recent file, New Sheet, Explorer
double-click after closing an edited workbook, the installed `--new-window`
command, File > Exit and title-bar Close, and the Save, Discard, and Cancel
outcomes. The first-save dialog wrote a disposable workbook on Save and kept
the edit open on cancellation. Saved contents were verified on disk.
[Windows test notes](WINDOWS-HANDOFF.md)

SSH reached Scopuli and found its existing checkout clean on the same branch.
The Windows commit is local on Nauvoo. Automatic approval review blocked the
initial pushes to GitHub and Scopuli Gitea, and the GitHub retry was interrupted
with no confirmed outcome. Check the actual remote branch tips first. If
neither remote has the commit, resolve push authorization on Nauvoo before
continuing. Once available, fetch from an established remote in
`~/Applications/quick-sheet`, fast-forward a clean checkout, and verify the
full commit ID with `git rev-parse HEAD`. Preserve any local changes.

## Validate and offer the Fedora candidate

Use the source build as the runnable candidate. Start it with
`~/Applications/quick-sheet/launch.sh`. Confirm the GNOME launcher and
.qsheet file association under test point to this candidate. If the packaged
launcher still wins, use a reversible per-user launcher override that forwards
`%f` for files and `--new-window` for the New Window action. Preserve the
existing default-app choice and settings.

Use disposable workbooks and one short desktop walkthrough.

1. Launch normally and confirm Recent Files and New Sheet. Open a recent
   workbook and confirm the title and contents. Verify Help > About says 1.5.1.
2. Edit and close `test2.qsheet`, then double-click `test1.qsheet` in GNOME
   Files. Confirm test1 opens directly. Launch New Window from GNOME and confirm
   a blank workbook opens directly.
3. Use File > Exit and the window close button on disposable edits. Confirm
   Cancel keeps the edit, Save persists it, Discard leaves the previous file
   contents, and a clean workbook closes immediately. Cancel the first-save
   filename dialog and confirm the untitled edit remains open.

Use targeted automated checks for save-write errors, unavailable recent files,
workbook replacement, and window independence. Rerun affected checks if a fix
changes behavior. If a Fedora fix changes shared code, retest the affected path
on Nauvoo and rebuild the installer if needed.

Give Bob the exact launch path and candidate commit, along with any Fedora
launcher changes and the results. Wait for Bob's explicit Fedora acceptance
before building or publishing the RPM.

## Build and publish after acceptance

Run `bash packaging/createQuickSheetRpm.sh` on Scopuli. Verify the produced
RPMs report 1.5.1, inspect the packaged desktop entry and MIME registration,
and verify the installed standard launch, file-manager open, and New Window
paths. Publish the verified Fedora RPMs using
`/usr/local/libexec/scopuli-rpm-publish`. Confirm 1.5.1 is served with
`dnf --repo=scopuli --refresh repoquery quick-sheet`.

Commit and push any remaining Fedora or release changes to the established
remotes. Record the release commit, the Windows installer path, the Fedora RPM
file and repository locations, the native checks completed on both hosts, and
any remaining limitations. [Release workflow](README.md)
