# Accepted CSV/TSV import and AutoFit

Status: the feature acceptance described below is complete on Fedora and Windows.
Final release evidence and outstanding installation checks are recorded in
RELEASE-1.6.0-RESULTS.md. The original checklist below is retained as history.

Implementation-stage record. All functionality is Fedora accepted and included
in 1.6.0. See RELEASE-1.6.0.md and WINDOWS-HANDOFF.md for the release baseline.


Bob confirmed the Fedora implementation works properly on 2026-12-15.
The accepted implementation was developed in
`/home/rczys/Documents/ChatGPT/Quick-sheet/source` at baseline `a540f94`.

The subsequent text-sheet work order names `~/Applications/quick-sheet`, which
has the newer release baseline `6caba03`. The scoped import/AutoFit changes and
three acceptance tests were carried into that checkout, retaining its single
blank-sheet startup, current recent-file handling and explicit Save/Discard/Cancel
close behavior. Those three tests pass against the newer checkout. No existing
startup/session implementation was copied from the older source checkout.

Imports append validated, uniquely named CSV/TSV tabs. They preserve existing
work and workbook paths, summarize failures, support uppercase extensions, BOM,
quoted delimiters, Unicode, escaped quotes and multiline fields. Limits are
32 MiB/file, 1,000,000 fields/rows and Python's CSV field size limit. Failure
creates no partial tabs. Widths use displayed values and actual Tk fonts with
a 35 pixel minimum; manual group AutoFit is one undo entry. Import AutoFit is
persistent and enabled by default. Consecutive selections are supported;
Ctrl-click non-consecutive selection remains deferred because selections are
represented by one rectangle.

Native Windows follow-up remains pending: multi-file chooser, uppercase/mixed
extensions, Shift-click/drag/header context selection, double-click boundaries,
manual resizing/undo, preference restart and font measurement at higher scaling.
No release numbering, packaging, publication, or push was performed.
