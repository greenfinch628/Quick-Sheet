# Text sheets — Fedora accepted 2026-12-15

Status: the feature acceptance described below is complete on Fedora and Windows.
Final release evidence and outstanding installation checks are recorded in
RELEASE-1.6.0-RESULTS.md. The original checklist below is retained as history.

Implementation-stage record. All functionality is Fedora accepted and included
in 1.6.0. See RELEASE-1.6.0.md and WINDOWS-HANDOFF.md for the release baseline.


Development target: `/home/rczys/Applications/quick-sheet`.
Starting branch: `codex/settings-session-persistence`.
Starting commit: `6caba03` (clean working tree). The chat's older source checkout
has the accepted import/AutoFit work; see IMPORT-AUTOFIT-HANDOFF.md for the scoped
carry-over. No user workbooks or installed packages were changed.

## Implementation and compatibility

Each text tab owns a Tk Text widget, keeping its insertion point, selection,
scroll position and native undo history while hidden. Wrapping is visual only.
TextSheet shares the existing worksheet lifecycle but has a typed plain-text
payload; spreadsheet controls and entry points cannot edit its hidden cell model.
Search and replacement operate only on the active text tab. Replacement is one
undo operation. Workbook shortcuts run before Tk text class defaults; clipboard
text and pasted formulas remain literal. Existing rename, duplicate, reorder,
delete and last-tab safeguards apply. New Text Sheet appears in both the tab
context menu and Worksheets menu.

Conversion settles pending cell/formula/text edits first. Any raw value/formula
(including an empty displayed result), explicit formatting, dimensions, column
precision, frozen header or filter prevents spreadsheet conversion. Any text,
including whitespace, prevents text conversion. Existing formulas are local to
a spreadsheet, so text sheets do not affect their indexing/evaluation. Explicit
named reference syntax in other sheets is conservatively guarded too, although
cross-sheet formulas are not currently supported. Disabled conversions show the
reason in the tab menu. Safe conversion retains tab name and position.

Mixed .qsheet workbooks use envelope version 2 with explicit worksheet types.
Exact text excludes Tk's artificial final newline. Spreadsheet-only workbooks
keep the existing version 1 envelope and payload. The baseline reader explicitly
requires version 1, so older applications reject mixed files before loading;
they cannot silently resave the workbook after dropping text. This implementation
rejects unknown versions/types and mismatched payload types. Other Save formats
are blocked while any text tab exists. Save failure/cancellation keeps edits and
modified state. The current startup and explicit Save/Discard/Cancel close flow
are retained; no session recovery redesign was made. Nex-Editg's editing behavior
was consulted; its Qt/QScintilla dependency was not imported into Quick-Sheet.

## Changed files

- `text_sheets.py`: text model, editor surface, conversion guards and text search.
- `main.py`: workbook/tab integration, controls and keyboard/menu routing; accepted
  CSV/TSV/AutoFit changes carried into this newer checkout.
- `fileio.py`: version/type validation and accepted bounded CSV/TSV parser.
- `test_text_sheets.py`: six focused tests with disposable files/settings.
- `test_workbooks.py`: unknown-version test now uses version 3, since 2 is supported.
- `test_delimited_import.py`: three accepted import/AutoFit tests adapted to the
  newer checkout's one-sheet startup.
- `CHANGELOG.md`, `README.md` and both handoffs: acceptance, usage and limitations.

## Validation

47 distinct targeted automated checks passed under Fedora/Xvfb across:
`test_text_sheets` (6), `test_delimited_import` (3), `test_workbooks` (5),
`test_settings_sessions` (5), `test_context_menu` (12), `test_menu_features` (10),
and `test_cell_typography` (6). Affected failures were corrected and rerun:
Tk replacement initially split undo into deletion/insertion, and the existing
unknown-version fixture needed to move from 2 to 3. Text checks cover exact
Unicode/emoji/tabs/trailing blank lines, mixed save/reopen and legacy files,
Ctrl+S from the editor, literal clipboard paste, clean tab navigation, surface
visibility, independent duplicates, rename/reorder/delete, cursor/selection,
search/replace/undo, conversion guards including pending edits, context-menu
targeting, last-tab protection, cancelled/failed saves, non-native save rejection,
and Close Cancel/Save. `git --no-pager diff --check` passed.

Bob confirmed Fedora acceptance on 2026-12-15. Native Windows validation
remains pending. No known unresolved failure in the implemented scope. Populated
conversion, rich text, independent text files and recovery changes remain out
of scope. Disjoint column selection remains deferred. The separate Data menu focus
defect was fixed subsequently and accepted for 1.6.0.

## Fedora acceptance

Launch the edited source with isolated settings (no installation):

```sh
QS_TEXT_STATE="$(mktemp -d)/session.json"
sh /home/rczys/Applications/quick-sheet/launch.sh --state-path "$QS_TEXT_STATE" --new-window
```

1. Open a disposable existing .qsheet, add Notes from its tab menu, and type
   multiline Unicode, literal tabs, `=1+1`, spaces and trailing blank lines.
2. Save As a new .qsheet from Notes (Ctrl+Shift+S); type more and Ctrl+S. Reopen
   and check text, active tab, spreadsheet formulas and widths.
3. Duplicate, rename and drag Notes; replace text and Undo in the copy. Check
   the original, then delete the copy. Switch tabs and check cursor/selection,
   scroll, controls and clean saved status.
4. Convert empty tabs both ways. Try whitespace text, a formula returning blank,
   formatted cells and custom dimensions; the disabled menu explains the guard.
5. Modify only notes, Close then Cancel. Try Save As cancellation and an invalid
   output directory; edits must remain. Finish with Close → Save to a new file.

Bob's Fedora acceptance is recorded; release work requires a separate release instruction.
No version selection, packaging, installer build, publication or remote push
was performed. The accepted work is included in release 1.6.0; see RELEASE-1.6.0.md for final release status.

## Nauvoo Windows handoff

Run this source and open a mixed workbook created on Fedora. Check native
clipboard Unicode/tabs/line endings, Ctrl+S/Ctrl+Shift+S, Cut/Copy/Paste,
Select All, Undo/Redo, Find/Replace and menu access while editing. Verify focus,
selection and scroll after repeated tab switches, context-menu target conversion,
text wrapping/scrollbars at increased display scaling, duplicate/reorder/delete,
exact save/reopen, and Close Save/Discard/Cancel. Native Windows GUI, installer
and installation verification remain pending on Nauvoo.
