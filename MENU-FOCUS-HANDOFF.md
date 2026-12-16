# Native menu focus dismissal — Fedora accepted

Status: the feature acceptance described below is complete on Fedora and Windows.
Final release evidence and outstanding installation checks are recorded in
RELEASE-1.6.0-RESULTS.md. The original checklist below is retained as history.

Target: `/home/rczys/Applications/quick-sheet` on Scopuli.
Starting branch: `codex/settings-session-persistence`; commit `6caba03`.
The tree already contained accepted import/AutoFit, text-sheet and dialog sizing
changes. Those were preserved. This document records the pre-release implementation. Release 1.6.0 includes
the accepted fix; see RELEASE-1.6.0.md for final packaging and synchronization status.

## Cause and fix

Data uses a native Tk menubar dropdown, as do File and the other top-level menus.
The existing app focus handler only dismisses custom in-window context menus.
Native menubar clones are separate Tk windows; while a native menu owns a global
input grab, Tk filters the normal focus-loss event. A reproduction in Xvfb left
Data mapped and its menu grab held after a different Tk interpreter gained focus.
A main-window FocusOut binding alone therefore cannot reliably close this menu.

`native_menu_focus.py` adds X11-only, event-driven focus handling. A separate
libX11 connection subscribes to FocusChangeMask on the actual X input-focus
window when native menus open. Tk's file handler reads events; there is no timer,
desktop polling or coordinate-based dismissal. A check deferred until idle
retains menus while focus remains in this Tk interpreter, including submenus.
When focus leaves, Tk's MenuUnpost cleanup closes cascades, restores/releases
menu grabs, and resets menu state; the menubar highlight is also cleared.
Production code never force-focuses Quick-Sheet. Listener resources close when
the app is destroyed. Windows keeps its existing native menu handling.

`main.py` only imports/initializes the helper and reads focus as a Tcl path in
the existing custom-menu focus check, avoiding Python widget lookup failures
for native cloned menu windows.

## Scoped files and review

- `native_menu_focus.py`: X11 focus listener and shared native-menu cleanup.
- `main.py`: two integration lines plus the Tcl-path focus check.
- `test_native_menu_focus.py`: regression checks.
- `CHANGELOG.md`: pending menu-fix entry.
- This handoff.

The focus fix is isolated in its helper and regression tests, with minimal
main.py integration. The accepted earlier features are included in release 1.6.0.

## Validation and limits

Host: GNOME Wayland session; Tk runs through XWayland (`DISPLAY=:0` and the source
launcher unsets WAYLAND_DISPLAY). Tcl/Tk 9.0.2. Installed RPM is
`quick-sheet-1.5.2-2.fc44.noarch`; its main.py differs from the edited source.
The installed build was inspected for identity only, not changed or used for the
reproduction.

- Fedora Xvfb: all 15 checks in `test_native_menu_focus` and `test_context_menu`
  passed. Tests reproduce actual native cloned menubar posting/focus/grab state.
- Real Scopuli graphical desktop: all three native-menu checks passed, using two
  Tk interpreter windows with programmatic activation. The overlap case places
  an 800x450 window over the dropdown; the other case overlaps only the grid body.
  In both cases Data closes, its grab releases, the other window keeps focus,
  the highlight clears and Data can reopen. File/submenu navigation, keyboard
  Down/Escape and a safe Data command invoked once are covered too. A mocked
  Windows backend confirms that no X11 bindings are installed there.
- `git --no-pager diff --check` passed.

These are automated checks, including real desktop window stacking, not observed
browser mouse clicks or Alt+Tab. Bob confirmed the bug is fixed and accepted all completed Fedora changes.
Native Windows GUI, installer and installation checks are deferred to Nauvoo.
No temporary diagnostic logging remains. A separate X11 connection is necessary
because Tk suppresses the grabbed-menu focus event; no new Python dependency is
required. No known failure remains in the automated checks.

## Fedora acceptance

Close/restart the development app so it loads the fix. Use a disposable workbook:

```sh
sh /home/rczys/Applications/quick-sheet/launch.sh --state-path "$(mktemp -d)/session.json" --new-window
```

1. Arrange Quick-Sheet and a browser so the browser will cover the open Data
   dropdown, but leave browser content exposed. Open Data, then click the exposed
   browser. Data should vanish immediately and the browser should accept input.
2. Repeat with the browser overlapping only the Quick-Sheet grid body, leaving
   the dropdown area clear. Dismissal should still work.
3. Open Data and Alt+Tab to the browser; confirm dismissal and retained browser
   focus. Return and reopen Data with one click.
4. Check mouse/keyboard navigation, Escape, a safe command once, and File with
   its Recent Files submenu. Menus should stay open while navigating internally.

Fedora acceptance is complete; Linux release operations were authorized for Stage 1.
Release numbering, packaging, publication and remote pushes remain separate.

## Nauvoo

The workaround is X11-only. Verify the same two browser overlaps and Alt+Tab on
Windows, returning/reopening, pointer and keyboard navigation, Escape and one
command invocation, plus File/submenus. No Windows release artifact was created.

Final release state is documented in RELEASE-1.6.0.md.
