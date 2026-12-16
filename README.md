# Quick-Sheet

Current release: **1.6.0**, validated and installed on Fedora and Windows.
Download the [release packages and Windows installer](https://github.com/greenfinch628/Quick-Sheet/releases/tag/v1.6.0).

Quick-Sheet is a lightweight Python/Tk application that keeps spreadsheet and
plain-text worksheets together in one workbook on Windows and Fedora. Use
spreadsheet tabs for calculations and **Text-Sheets** for notes, instructions,
and other text beside your data. The core uses the standard library; XLSX
import/export uses optional openpyxl.

![Quick-Sheet showing a spreadsheet on the left and a plain-text Notes worksheet on the right](docs/images/quick-sheet-spreadsheet-and-text-sheet.png)

*Spreadsheet and Text-Sheet views of a workbook containing Sheet1, Sheet2,
Sheet3, and Notes tabs.*

Right-click a tab or open **Worksheets → New Text Sheet** to add a Text-Sheet.
Text stays literal, including Unicode, tabs, line breaks, and entries such as
`=1+1`; it is not evaluated as a formula. Text-Sheets support word wrap,
clipboard commands, Find/Replace, and their own undo/redo history. Press
**Ctrl+S** from either sheet type to save the whole workbook as **.qsheet**.
See [Text-Sheets](#text-sheets) for tab management, conversion, and format details.

Mixed text/spreadsheet workbooks require Quick-Sheet 1.6.0 or newer; older
readers reject their version 2 format rather than dropping the text.

## Install or upgrade on Windows 11

Download the installer and the signed SHA-256 manifest from the matching
[GitHub Release](https://github.com/greenfinch628/Quick-Sheet/releases). Compare the
checksum with PowerShell's `Get-FileHash -Algorithm SHA256`, close Quick-Sheet
normally, and run the installer. It installs for the current user without Python
or Git. Open **Quick-Sheet** from Start or select the optional desktop shortcut
during setup. Follow the same steps on each Windows computer.

Run the newer installer over an existing installation. Preferences and recovery
data live in `%APPDATA%\Quick-Sheet`. Setup copies the previous
source session when the Quick-Sheet Start menu shortcut points to the legacy
launcher and a per-user session does not exist. For a source installation without
that shortcut, start and close the updated source app once before launching the
installed copy. Keep workbook files in your chosen documents folder. To uninstall,
choose **Quick-Sheet** in **Settings → Apps → Installed apps**. Preferences,
recovery data, and workbook files remain available.

## Build the Windows installer

On Windows with Python 3.13 x64 and Inno Setup 6 installed, run these commands
from the source checkout using PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r packaging\windows-requirements.txt
.\packaging\build_windows.ps1 -Python .\.venv\Scripts\python.exe
```

The installer and checksum are written to `windows-build/release`. The build
uses `VERSION` for the application version and `-BuildRevision` (currently 2)
for the installer filename suffix and four-part file version.

From scopuli, dispatch a build for a branch with GitHub CLI, or choose
**Windows installer → Run workflow** on GitHub. Pushing an annotated version
tag starts the tagged build automatically.

```sh
gh workflow run windows-installer.yml --repo greenfinch628/Quick-Sheet --ref master
gh run list --repo greenfinch628/Quick-Sheet --workflow windows-installer.yml
gh run watch RUN_ID --repo greenfinch628/Quick-Sheet --exit-status
gh run download RUN_ID --repo greenfinch628/Quick-Sheet --dir windows-release
```

## Run and install Excel support

Python 3.10+ with Tk is required. The launchers prefer a local `.venv` when present and otherwise use the system Python. Windows: double-click `Launch.vbs` or the existing shortcut. Fedora: use the RPM installation workflow below, then launch Quick-Sheet from Show Apps. For source development, run `sh launch.sh`.

Windows PowerShell, from the application directory:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup_windows.ps1
```

The Windows setup script uses the folder containing the script, so it can run from any working directory. It creates or reuses `.venv`, checks Python 3.10+ and Tkinter, installs `requirements.txt`, and creates shortcuts for the current user's desktop and Start menu with the Quick-Sheet icon. It reuses an existing shortcut to this installation, including aliases such as `q-s`. Run it again after updating the code to install any required dependencies. The execution-policy option applies only to that PowerShell process.

For a new computer, install Python with Tcl/Tk support, clone or download this repository, and run the command above from its folder. Start the app using a shortcut or `Launch.vbs`. Shortcuts are generated with that computer's paths. Recreate `.venv` on each computer. Keep the application folder in place after setup.

Use `-PythonExecutable 'C:\path\to\python.exe'` to choose Python when creating a new environment. Use `-NoDesktopShortcut` or `-NoStartMenuShortcut` to omit either shortcut. Setup does not require administrator access. Python installation, repository updates, and application launch are separate steps. Existing workbook files and recovery settings are preserved.

Fedora (install `python3-tkinter` if missing):

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
sh launch.sh
```

`install_linux.sh` and `tools/install_linux.sh` now invoke the Fedora RPM migration/update script. Windows retains its VBS launcher, shortcut, and ICO files; Fedora retains its shell launcher, desktop entry, and PNG/SVG icons. Pillow is needed only to rebuild icons with `tools/build_icons.py`.

Context menus for cells, row/column headings, the formula bar, and filters are drawn inside the main window. Escape dismisses them; clicking another cell dismisses the menu and selects the cell in one click. Shift+F10 opens a context menu from the grid or formula bar. Use Up/Down, Home/End, and Enter to choose commands; long filter lists also support the mouse wheel and scrollbar. Menus hide when the main window loses focus, unmaps, or changes geometry, and when the sheet scrolls. Focus-loss dismissal also handles GNOME minimizing an XWayland window without sending Tk an unmap event.

Both source and installed launchers retain the `WAYLAND_DISPLAY` workaround to use XWayland. Custom context menus no longer create separate popup windows, but the main menubar and Functions dropdown still use native Tk menus. Removing the launcher workaround requires a GNOME desktop check of those menus; the automated Xvfb tests do not establish whether it is still needed.

## Editing and formulas

- Type to replace a cell; double-click, Enter, or F2 to edit. The formula bar shows the original content.
- Arrows/Tab move; dragging or Shift+arrows selects a rectangle. Clicking a column heading selects its working rows. Delete clears contents. Ctrl+Z/Ctrl+Y undo/redo.
- Select a block, row, or column, then drag its blue border in the grid to move it. Dragging inside cells still changes the selection. A green outline previews a block destination; a green insertion line previews row/column placement. Release to move, or press Escape to cancel. Hold near a grid edge to scroll; releasing outside the grid cancels the move. Blocks replace destination cells after confirmation if data or formatting would be overwritten. Overlapping moves are supported. Whole rows/columns are inserted at the marked position, shifting the intervening rows/columns, and carry their heights/widths, styles, column precision, and column filters. Moves include hidden cells. Formulas outside the dragged block keep their reference text unchanged, even when referenced numbers move. Moving only a total also keeps its range. When a formula and its referenced cells are dragged together, references to those cells follow their new locations, including absolute references; references to cells outside the dragged block stay unchanged. If a move splits a range, a reference union keeps the original members without including intervening cells. Ctrl+Z/Ctrl+Y undo/redo each move.
- Ctrl+C/X/V copy/cut/paste ranges with cell formats. External clipboard data uses tabs. A single copied cell can fill a selection. Copied formulas adjust relative references; `$A$1`, `A$1`, and `$A1` lock the indicated axes. Cut/paste keeps the formula text.
- Ctrl+D fills down from the selection's first row. Ctrl+R fills right from its first column. Both copy formats and translate references.
- Edit contains insert/delete rows and columns. Operations affect the selected number of rows/columns, move data and styles, and update formula references, including absolute references. Deleted referenced cells produce `#ERROR`.
- Formulas support arithmetic `+ - * / ^`, parentheses, comparisons `= <> < <= > >=`, strings, TRUE/FALSE, SUM, AVERAGE, MIN, MAX, COUNT, COUNTA, IF, ROUND, ABS, TODAY, and NOW. Aggregates accept ranges and multiple arguments: `=SUM(A1:B10,5)`. IF evaluates only its chosen branch. ROUND uses half-away-from-zero rounding.
- Example: `=IF(A1>0,ROUND(A1*$B$1,2),0)`. Numeric aggregates ignore text and blanks. COUNTA counts nonempty values. Errors/cycles display `#ERROR`.
- Values recalculate when displayed after edits. TODAY/NOW use local machine time and refresh the view every 30 seconds. Date functions return spreadsheet serial values; apply Date or Date/time formatting.
- The Functions dropdown next to the formula bar lists Auto Sum, Sum, Average, Min, Max, Count, CountA, ABS, Today, and Now, in that order. Sum through CountA immediately place their formula in the active cell, automatically using consecutive nonempty cells above it in the same column. The range stops at the first blank, or at row 2 when the first row is frozen (otherwise row 1). With no cells above to use, the destination stays unchanged. ABS, Today, and Now insert an editable template; Enter applies it. IF and ROUND remain available by typing formulas. Right-click the formula bar for Cut, Copy, Paste, and Enter.
- Auto Sum is a custom running-total mode for columns A and B. Choose it to place `=AUTOSUM(A1:A1)` in B1 and select A1, or `=AUTOSUM(A2:A2)` in B2 and select A2 when row 1 is frozen. Type each number and press Enter to continue down column A; the formula's endpoint and total update with every committed entry. Existing column A entries are included immediately. Blanks and text do not add to the total, and entries after gaps still count. Edits, pasted ranges, cuts, and deletion of trailing entries also update the total. Other columns do not extend the range. Overwriting the total stops its automatic tracking; Clear Sheet removes it. Activation and entries support undo/redo. Native `.qsheet` and legacy `.mini` files retain live Auto Sum; XLSX exports use a standard SUM over the current range, and CSV/TSV export the current total.
- Right-click a cell and choose Sum to total every cell above it in the same column, including cells above gaps. Empty cells contribute zero; text is ignored. The formula starts at row 2 when the first row is frozen, otherwise row 1, and ends immediately above the destination. It includes hidden rows and updates when source cells change. With no data rows above the destination, Sum inserts zero. Toggling Freeze First Row affects newly created sums; existing formula ranges remain unchanged and can be edited in the formula bar or replaced by choosing Sum again. The toolbar Sum button applies the same operation to the active cell.

## Formatting and grid

The single-row formatting toolbar places alignment immediately after the color controls. Its A and paint-bucket icons open text/fill shade palettes with current-color checkmarks. Click a shade to preview it with the palette still open; selection highlighting is hidden so the color is visible. Apply keeps the color, closes the palette and clears the selection highlight. Cancel, Escape or an outside click restores the original colors. Use Custom + for the native picker; the chosen color returns to the open palette for preview, and is remembered only after Apply (up to six shared custom colors). Arrow keys navigate and Enter previews. Previewing does not add undo entries or alter saved files; Apply is one undoable action. Click a cell to start a new selection. Toolbar swatches show the active cell’s colors, and hover labels identify each icon.

The font toolbar applies a searchable font family, size (1–200 points), bold, italic, underline, text color, or fill color to the selected cell or range. Choose a family/size from its list or type it and press Enter. These are explicit cell overrides, independent of the Settings defaults for new worksheets. Toolbar values reflect the active cell; selecting a range and applying a control changes that attribute throughout the range. Formatting supports undo/redo and native saves; Excel import/export retains font overrides and underline. Larger fonts automatically expand rows without a manually set height.

The compact toolbar offers Cell Format (General, Text, Decimal, Currency in dollars, Percentage, Date, and Date/time) and decimal precision. New worksheets initially display two decimal places. Changing Decimals applies to every numeric cell in the selected column(s), including future entries and calculated values, without changing the underlying numbers. Type a precision or use the spinner; General format honors precision too. Text and dates retain their own presentation. Text preserves leading zeros. ISO date input such as `2026-10-23` works with Date formatting.

Format > Style opens bold/italic, left/center/right alignment, and text/fill colors for the selection. Format > Size opens a single dialog for column width and row height in pixels: Apply previews both sizes, Undo steps through size changes made since opening, Ok applies and closes, and Cancel (or closing the dialog) restores the starting dimensions. The up/down arrows at the far right move to the preceding/next row in the same column and show its cell address, contents, width, and height. Pending size edits are applied before moving; Undo traverses changes across visited rows, and Cancel restores both the original sizes and selection. Accepted size changes can also be undone with Ctrl+Z. Drag the right edge of a column letter or the bottom edge of a row number to resize it; each drag is one undo step. Right-click row numbers for Insert above/below or Delete, and column letters for Insert left/right or Delete. Shift-click headers to select multiple rows or columns. Styles and sizes are saved in native files. Edit > Settings… controls the global menu font and defaults for new worksheets.

Clear Sheet removes all contents, cell formatting, column precision, sizes, filters, and sheet font overrides. It keeps the document filename and can be undone. Clear filters remains available in the Data menu.

All dialogs use a shared service that centers them on the application window, including style, size, font, search, file, color, and message dialogs. New dialogs should use `self.dialogs.window(...)` or the common-dialog methods on `self.dialogs`, rather than constructing unowned windows. On Windows the application sets a Quick-Sheet app identity and uses `assets/Quick-Sheet.ico` for the taskbar/window icons; the launcher shortcut uses the same ICO.

Select row 1 by clicking its row number, then right-click and choose Freeze First Row, or use Tools > Freeze First Row. This keeps row 1 visible. The context command becomes Unfreeze First Row while frozen; both it and the Tools command toggle the setting. Its dropdowns offer text/numeric sorting and exact displayed-value filtering. Sorting moves whole rows and formats, preserves row 1, keeps blanks last, and includes hidden rows. Mixed numeric/text columns use text ordering. Existing sort behavior keeps formula reference text literal. Clear filters shows all rows.

Ctrl+F opens Find, F3 finds next, and Ctrl+H opens Replace. Search is case-insensitive, wraps through raw contents/formulas, and clears filters to reveal matches. Replacement can be undone.

## Opening and saving files

Ctrl+O opens `.qsheet`, `.mini`, CSV, TSV, or XLSX. Ctrl+S saves; Ctrl+Shift+S opens Save As with all five formats. Launch without a filename to open a blank, untitled workbook with one worksheet. File > Recent Files lists previously opened workbooks, newest first. The menu shows up to 10 entries by default. Change the limit in Settings or choose Clear Recents to clear the history.

- `.qsheet` is the full-workbook Quick-Sheet format, including all worksheets, styles, dimensions, fonts, and filters. Legacy `.mini` retains one worksheet.
- CSV/TSV import handles quoted fields and UTF-8 BOMs. Export writes displayed values, including filtered rows. Saving with formulas/styles asks before using a values-only format.
- XLSX imports the active worksheet, formulas, supported formats/styles, sizes, and a frozen first row. It opens as an unsaved import so the original workbook is protected. Save As creates a single-sheet workbook. Other tabs, charts, macros, merges, and unsupported Excel features are not retained. Excel may recalculate formulas when opening a saved workbook. Import is limited to one million cells.
- File > Save writes to the current workbook. For an untitled workbook, choose a filename and location. Save As lets you write a copy and continue working in that file. Native saves use a temporary file and replacement.
- File > Exit, the window close button, and actions that replace a modified workbook offer Save, Discard, and Cancel. Each window checks its own workbook. Canceling or failing to save leaves the edits open.
- Preferences use `$XDG_DATA_HOME/quick-sheet/preferences.json` (normally `~/.local/share/quick-sheet/preferences.json`) or `%APPDATA%/Quick-Sheet/preferences.json`. The upgrade retains preferences, earlier recovery files, and native workbooks. Workbook edits are saved explicitly.

## Shared code and updates

The same Git repository serves nauvoo (Windows) and scopuli (Fedora). Both installations have two remotes:

- `origin`: https://github.com/greenfinch628/Quick-Sheet.git
- `gitea`: ssh://git@scopuli:2224/scopuli/Quick-Sheet.git

Git commits are shared between both hosts. Push each remote explicitly; a normal `git push` updates only the upstream (`origin`). Direct Gitea access requires that machine's SSH public key to be registered in Gitea.

```sh
git push origin master
git push gitea master
```

 Keep `.mini-session.json` and `.venv` machine-local; they are ignored by Git. Back up existing local changes before updating.

```sh
git status --short
git pull --ff-only origin master
```

If dependencies changed, rerun the environment's `python -m pip install -r requirements.txt`. Close Quick-Sheet before updates, then relaunch using the platform launcher. The application uses sparse storage and draws the visible grid; very large workbooks and Excel's complete formula language are outside its scope.

## Tests

Windows:

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

Fedora:

```sh
xvfb-run -a .venv/bin/python -m unittest -v
```

Tests cover formulas, reference translation, editing, formatting, dimensions, sorting/filter UI, clipboard, search, native/CSV/TSV/XLSX files, failed writes, and startup and close behavior. macOS is untested.

## Releases and Linux packages

`VERSION` is authoritative for Help → About, Linux package metadata, and release tags. For a packaging update that keeps the application version, increase `PACKAGE_REVISION` in `packaging/build.py`. Existing valid packages are reused; previous releases are retained and invalid existing files are reported for inspection rather than overwritten.

Build from any directory:

```sh
~/Applications/quick-sheet/packaging/createQuickSheetPackages.sh
```

The RPM builder requires `rpm-build`; DEB builds use Podman and an Ubuntu 26.04 builder (reusing the nex-editg builder when available). Pure Python application packages are `noarch` / `all`, with distribution-managed Tk and openpyxl dependencies. Build RPMs on Fedora 44 or Fedora 45; the builder selects the matching release automatically. Outputs are under `packages/fedora-44/`, `packages/fedora-45/`, and `packages/ubuntu-26.04/`. Builds never commit or push automatically.

Install the standalone updater on Scopuli or another Fedora computer:

```sh
mkdir -p ~/bin/Applications-scripts
scp scopuli:Applications/quick-sheet/packaging/updateQuickSheetFromScopuli.sh ~/bin/Applications-scripts/
chmod +x ~/bin/Applications-scripts/updateQuickSheetFromScopuli.sh
~/bin/Applications-scripts/updateQuickSheetFromScopuli.sh
```

On Scopuli the updater reads local RPMs; elsewhere it retrieves available RPMs over SSH from `scopuli` (override with `QUICK_SHEET_SOURCE_HOST`). It validates metadata and package digests, selects the newest release using RPM version comparison, and installs only if needed. SSH host authentication remains enabled; local packages are unsigned, as in the other local application workflows. It requires Fedora's `python3-rpm`, RPM, DNF, SSH/SCP, and sudo access. Save changes and close Quick-Sheet before updating.

Migration copies session/settings without replacing existing user data, backs up recognized obsolete launchers under `~/.local/share/quick-sheet/migration-backups/`, updates GNOME favorites, and removes only known launcher files or symlinks. Customized launchers are reported and retained. It never deletes the source repository, original session, icons, spreadsheets, or other user-created files. Backups contain the old favorite-app list and launcher if rollback is needed. Machine-specific source-host overrides belong in the local environment, not Git.

Before publishing, run the tests and inspect package metadata and payloads. Retain the established tracked Fedora 44 and DEB release packages; generated Fedora 45 packages remain outside source control. Push the same release commit to GitHub and Gitea. Pushing a version tag triggers the Windows installer workflow. After native validation, push the same annotated `vMAJOR.MINOR.PATCH` tag to both remotes. The completed 1.6.0 release is recorded in [RELEASE-1.6.0-RESULTS.md](RELEASE-1.6.0-RESULTS.md). Upload Linux artifacts and SHA-256 checksums to the matching [GitHub Release](https://github.com/greenfinch628/Quick-Sheet/releases).

On Scopuli, publish the explicitly verified RPM outputs with the existing `/usr/local/libexec/scopuli-rpm-publish` command. It signs packages with the configured Scopuli key, updates repository metadata atomically, and retains the two newest versions per application/architecture. It does not change client configuration. Fedora clients using `scopuli.repo` can discover the release with `dnf --repo=scopuli --refresh repoquery quick-sheet` and upgrade using `sudo dnf --repo=scopuli upgrade quick-sheet`. Preferences and workbooks are outside the package payload and are retained during upgrades.


## Multiple worksheets

Use the bottom tabs to select a worksheet and **+** to create one. Double-click a
tab to rename it. Right-click a tab to create, rename, duplicate, or delete a
worksheet. Drag a tab to another tab to reorder it. The Worksheets menu also
provides sheet actions and a list of every worksheet when the tabs get crowded. At least one worksheet is
always retained; deleting a worksheet requires confirmation and cannot be undone.
Each worksheet keeps its own cell undo/redo history, selection, scroll position,
formatting, dimensions, filters, and formulas. Formula references remain local to
the worksheet; references between worksheets are not supported.

Save as **Quick-Sheet workbook (.qsheet)** to retain all worksheets, names, order,
and the selected tab. This native format is versioned UTF-8 JSON and needs no
extra dependencies. Existing `.mini` files still open as a single worksheet.
CSV, TSV, legacy `.mini`, and Excel export save the active worksheet only. When
multiple worksheets exist, exporting to those formats leaves the workbook's
save path and unsaved status intact; save as `.qsheet` to save the whole workbook.
CSV/TSV retain their existing values-only behavior. Excel import continues to
import only the active Excel worksheet.

**Edit → Settings…** provides independent searchable Menu Font and Cell Font families and sizes, Default Decimal Places (0–10, initially 2), and Default Number of Worksheets for File > New (1–20, initially 2). Font lists dynamically filter by case-insensitive partial names. OK validates and persists; Cancel or X discards edits. Menu fonts update other open windows within one second. Cell font and decimal defaults affect only newly created worksheets. Existing worksheet defaults and explicit formats remain in `.qsheet` files; older files adopt current defaults for missing fields on opening and are migrated only on explicit saving. Stored numeric values remain unchanged.


### Linux file opening and desktop drops

`./launch.sh "relative path/Book.qsheet"` or `quick-sheet "/absolute path/Book.qsheet"`
opens that workbook directly. With no filename, the launcher opens a blank
workbook. An explicit file that cannot be opened shows an error and leaves a
blank workbook available.

Drop one or more `.qsheet` files from GNOME Files onto an open window to open each
in a separate process. The original workbook and its unsaved edits stay in place.
Other dropped file types are rejected. Source checkouts need the distribution's
`tkdnd` package (`sudo dnf install tkdnd` on Fedora, `sudo apt install tkdnd` on
Debian/Ubuntu). RPM and DEB packages declare this dependency automatically; no
additional Python dependency is needed. Linux launchers use X11/XWayland for Tk.

Packages register the document MIME type and icon and refresh the desktop/MIME
databases without setting a default application. An existing user-selected default
is retained. New Window opens a separate blank workbook with one worksheet. Preferences are stored independently using atomic writes.


### New Window and Windows integration

`quick-sheet --new-window` starts an independent blank workbook directly.
An explicit filename takes precedence even when combined with `--new-window`.
GNOME's launcher context menu provides **New Window**. Windows provides the same
command in the taskbar Jump List, registered by the installer or `setup_windows.ps1`.
Both launch wrappers preserve filename arguments and the caller's working directory.

Windows uses `tkinterdnd2==0.6.4` to supply native TkDND libraries for Tk 8 and 9;
PyInstaller collects the complete dependency. The installer advertises `.qsheet`
through the `QuickSheet.Workbook` ProgID, Open With, and Default Apps. Commands and
icons use quoted paths. Registration is per user and does not modify UserChoice or
force a file-type default. Installer removal cleans its ProgID, Open With entry,
capabilities, and Jump List task. Source installations use the same built-in WPF
Jump List helper (`windows_shell.ps1`), without another Python or COM dependency.

Closing a changed workbook offers Save, Discard, or Cancel for that window only.
File > Exit applies to the current window.


### Text-Sheets

Right-click a worksheet tab and choose **New Text Sheet** (also in Worksheets).
Notes use word wrap and keep literal tabs and line breaks. Edit and Search menus
provide clipboard commands, Select All, Undo/Redo, and Find/Replace. Ctrl+S saves
the whole workbook while typing notes. Text tabs retain their cursor, selection,
scroll position, and independent undo history when switching tabs. Formatting,
cell operations, and spreadsheet exports are disabled while viewing text.

Text tabs support rename, duplicate, dragging to reorder, and confirmed deletion.
The final tab cannot be deleted. The tab context menu converts empty tabs between
text and spreadsheets; an unavailable conversion includes its reason. Whitespace
is text content. Formulas, formatting, dimensions, filters, and named references
prevent conversion when work could be lost.

Save workbooks containing text tabs as **.qsheet**. Mixed workbooks use format
version 2, which older Quick-Sheet versions reject; use Quick-Sheet 1.6.0 or newer to
open them. Spreadsheet-only saves retain version 1. Unknown worksheet types or
versions fail to open rather than being dropped. Non-native Save/Save As is
blocked while any text tab exists. No independent note files or rich text are
provided.
