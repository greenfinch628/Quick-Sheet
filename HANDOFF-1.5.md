# Quick-Sheet 1.5 development acceptance and Nauvoo handoff

**Latest status:** The user accepted the final Linux behavior after the color
preview/Apply follow-up. Continue Windows completion using `WINDOWS-HANDOFF.md`;
earlier acceptance-pending notes below are historical. Release artifacts have not
been built or published.

Status: Fedora acceptance checkpoint; VERSION remains 1.4.0. No release RPM,
release tag, installer, or package publication is authorized until user approval.
Base: master 05d87ab. Development branch: codex/settings-session-persistence.
The original Scopuli checkout was clean and matched GitHub and Gitea master.

## Implementation

- One Settings dialog, with independent editable font selectors that dynamically
  filter by case-insensitive substring. Font sizes sit beside their families.
  OK validates and writes preferences; Cancel/X leave preferences untouched.
- Global menu fonts propagate to running windows through a one-second preference
  poll. Cell font/precision defaults apply only to newly created worksheets.
- Native workbook version 1 remains readable. Worksheet default precision is now
  serialized with fonts and explicit formats. Missing defaults use current
  preferences without rewriting the source until explicit Save.
- Recent rows appear directly in File, newest first, with parent paths for duplicate
  basenames. Display count is 0–30 (initially 10); retained history is bounded at 30.
  Missing paths are pruned; clearing persists independently of recovery.
- Blank launches, New Window and File/New create 1–20 worksheets (initially two).
- Close/X snapshots the current window and does not prompt or write its document.
  Write failure leaves the window open. Normal launch claims and restores every
  available retained window; explicit files always load disk contents. Existing
  drop callbacks still launch each file in its own process.
- Recovery uses atomic replacement, native process locks, independent window IDs,
  and PID plus creation identity. Active owners cannot be claimed twice. Reopening
  a retained window reuses its record; superseded snapshots/temporary writes are
  removed rather than archived. There is one retained record per retained window,
  not an edit history. Missing original files never cause recovery deletion.
- Nex-Editg's local editor.py explicitly says recovery is not implemented; its
  prototype offered no recovery mechanism to reuse. No new dependencies added.

## Storage and precautions

Linux: `$XDG_DATA_HOME/quick-sheet` (normally `~/.local/share/quick-sheet`).
Windows: `%APPDATA%/Quick-Sheet`.
`preferences.json` stores global preferences and recent history; `recovery/*.json`
stores retained windows. `preferences.lock` and `recovery/index.lock` serialize
updates. Old `session.json` is imported once and retained unchanged as a backup;
original source `.mini-session.json` migration remains supported.

Recovery snapshots are taken on normal close (or explicit internal snapshot), not
continuously during editing. A crash can recover an existing snapshot but not edits
made since it. Corrupt storage is not silently replaced with empty state: repair or
restore a backup before retrying. Do not run 1.4 and this development version
concurrently: close old windows normally before first acceptance launch so their
latest legacy snapshot can be migrated.

## Validation on Scopuli

34 directly affected tests passed across targeted runs: consolidated settings,
filtering/validation/Cancel, global font propagation, worksheet default isolation,
precision and explicit formats, native/legacy file migration without auto-rewrite,
CSV/XLSX adapters, recent limits/clear/stale paths, independent multi-window close
and restore, missing originals, failed recovery writes, native geometry, file-open
precedence, drop callbacks, literal spawn arguments, and concurrent writer/claim
processes. Two existing launcher/preference migration tests also passed.
Python compilation and `git diff --check` passed. Native Windows Script Host test
was skipped on Fedora. No full unrelated regression suite was run.

## Font selector acceptance follow-up

The user approved the overall development result and requested that font dropdowns
remain open while clicking/typing in the name field. The font selectors now use
a nonmodal Tk list popup while retaining their ttk editable fields and existing
filtering/validation. Three targeted tests passed: actual arrow/entry clicks and
typing with the list open, mouse/keyboard selection and dismissal, and Settings
validation/Cancel. Native Windows popup activation remains part of Nauvoo testing.
The updated development launcher is unchanged; restart Quick-Sheet to load the fix.
Release packaging remains pending explicit authorization.

## Selected-cell typography follow-up

Added a dedicated toolbar row with searchable font family, editable font size
(1–200 points), bold/italic/underline toggles and native text/fill color pickers.
Controls apply to the selected cells and reflect the active cell. Explicit styles
are rendered in the grid and editor, retained in undo/native files/recovery, and
imported/exported through Excel. Global defaults and unrelated cells stay intact.
Rows without explicit heights fit larger styled fonts; manual heights are retained.
Eight focused tests passed for selection ranges/rows/columns, mixed sizes, colors,
validation/cancel, rendering/editor fonts, undo/redo, native/Excel/recovery round
trips, prior font popup interaction, Settings and existing alignment. The final
full-list-on-selection adjustment passed its affected typography test. The toolbar
was visually inspected on an isolated Fedora display. Native Windows GUI testing
remains deferred. Acceptance: select cells, change each control, verify neighboring
cells and new-worksheet defaults are unchanged, then undo/save/reopen.

## Single-row toolbar follow-up

All formatting controls now share one row: font family/size, B/I/U, text color,
fill color, alignment, number format, decimals, sum and Clear Sheet. Text/fill
color controls use code-drawn A/bucket icons with active-cell color swatches,
dropdown indicators and hover/focus labels. No icon dependency was added.
Two existing color/alignment tests passed; a visual check confirmed one row
and a required width of 1040 pixels within the normal 1100-pixel window.
Restart the development app through its existing launcher to load the layout.

## Shade palette follow-up

Both toolbar color icons now open a shared 9-column, 6-shade palette styled after
the supplied reference, including grayscale, current-color checkmarks and a Custom
row. Custom + opens the native picker; six recent custom colors are stored in
global preferences (custom_colors), independently of workbook/session data.
Mouse selection and arrow keys/Enter apply only to the selected cells; Escape,
outside clicks and cancelling the custom picker leave formatting untouched.
Two focused palette/color validation tests passed, including custom persistence,
selection scope and undo. The palette was visually inspected on Fedora. The
keyboard test exposed missing popup focus, which was corrected and reverified.
Native Windows popup/picker testing remains deferred to Nauvoo.

## Color preview and Apply follow-up

Color choices now preview on selected cells while the palette remains open.
The selection overlay is hidden during preview so fills are visible. Apply restores
the original styles before making one undoable commit, closes the palette, clears
the range/highlight and leaves a neutral click-to-select status. The next cell
click or keyboard navigation starts a visible selection again. Cancel, Escape and
outside dismissal restore mixed original styles and prior selection visibility.
Custom colors return from the native picker to the open palette; custom history
is persisted only on Apply. Save, recovery snapshot and window teardown cancel
any unapplied preview first. Six targeted typography tests passed, including
preview/cancel, undo isolation, recovery safety, Apply and selection clearing;
the custom swatch/checkmark follow-up also passed its affected test. Native
Windows testing remains deferred.

## Fedora acceptance

The Scopuli source checkout is updated on the development branch. A per-user
`com.greenfinch628.QuickSheet.desktop` overrides the packaged launcher to call
`~/Applications/quick-sheet/launch.sh`, including its existing New Window action.
The packaged RPM and file association registration remain installed unchanged.
Launch Quick-Sheet normally from the application launcher, or run
`~/Applications/quick-sheet/launch.sh`. About intentionally still reads 1.4.0.

1. Close any old 1.4 windows normally, then launch the development app.
2. Open Edit/Settings. Search each font (try mono/MONO); change family and size
   independently. Test Cancel/X and OK, then relaunch to verify preferences.
3. Change cell defaults and worksheet count. Existing sheets should retain their
   formatting; File/New and New Window should use the selected defaults/count.
4. Open several temporary `.qsheet` files. Check direct numbered File entries,
   limits 0 and 10, and Clear Recent Files. Clearing must not affect work/recovery.
5. In two windows, enter unsaved text/formulas, rename/reorder sheets, select a
   sheet and move/resize windows. Close via File/Close and X. Relaunch normally;
   both windows and unsaved contents should return without save prompts.
6. Modify a saved temporary workbook, close it, and explicitly launch its filename:
   disk contents should be unchanged. Normal launch must still recover unsaved work.
7. Check file-manager double-click and actual GNOME file drop, and New Window from
   the launcher. Native desktop interactions remain part of user acceptance.

Stop here for acceptance. After approval only: update VERSION to 1.5.0, finalize
changelog, build/install/publish Fedora RPM using the established mechanism, retain
older packages, verify package/repository versions, and synchronize release commits.

## Nauvoo

Fetch and check out `codex/settings-session-persistence` from GitHub (also mirrored
to Gitea). Shared implementation includes Windows locking, process creation tokens,
AppData storage, pythonw/source launch and frozen-executable launch handling.
Existing launcher/association/Jump List and PyInstaller mechanisms are retained.
Frozen launch command composition was checked from Fedora; Windows native APIs were
reviewed but not executed. Do not claim native Windows verification.

Run focused tests on Windows and verify Settings keyboard/mouse behavior, Windows
session ownership and recovery after restart, window placement/maximization,
normal/explicit/New Window launches, file associations, and native drag/drop.
Resolve platform defects, then build/install/verify the native installer on Nauvoo
only after the appropriate acceptance/release authorization. Keep source versions
aligned with the approved Fedora release; no Wine, VM, or cross-build was used.
