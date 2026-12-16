# Quick-Sheet 1.6.0 publication evidence

Published release: https://github.com/greenfinch628/Quick-Sheet/releases/tag/v1.6.0

All seven intended assets were uploaded. The four binaries were downloaded from
the published release and their SHA-256 values matched the final signed manifest.
The downloaded manifest and DEB detached signatures both verified successfully.
The native Nauvoo installer is the published Windows asset; the separate CI
installer is retained only as a workflow artifact to prevent duplicate releases.

Annotated tag object: `5f0e58c09cfee07133321e112fe94f6b5c4d9ccd`.
Tag source target: `de73580c9ba465395236f91949e57408fcad453e`.
Both live remote tag references resolve to those exact objects.

The first artifact commit is `cf9fdc4`; follow-up commits change only release
documentation and CI configuration. Final master is the commit containing this completed report.
The application source and packaging code still match the tagged source; the
workflow-only follow-up narrows validation and permits an explicit source ref.

GitHub workflow: https://github.com/greenfinch628/Quick-Sheet/actions/runs/49845613804
The broad test step did not complete promptly and the run was cancelled.
The workflow was then limited to the 15 focused release/import/text-sheet checks
requested for release integrity, with verbose output and a five-minute bound.
A manual dispatch explicitly checks out v1.6.0, preserving the exact build source.
The workflow-only correction does not alter application or packaging code.
Final dispatch **succeeded**:
https://github.com/greenfinch628/Quick-Sheet/actions/runs/49846760661
All 15 focused checks passed in 3.942 seconds; the installer built successfully
and the Quick-Sheet-Setup-1.6.0 CI artifact uploaded. Logs confirm checkout of the
tagged source. The CI artifact is separate from the verified native Nauvoo asset.

GitHub and Gitea default branches are master. All former development branch tips
are ancestors of master, and the obsolete branches were deleted from both hosts
and both remotes. Historical tags and named preservation stashes were retained.
Final live commit equality and clean worktrees are checked after the report push;
the final commit hash is included in the user-facing release report.

Scopuli has installed `quick-sheet-1.6.0-3.fc44.noarch`; package verification and
installed About/tab marker checks pass. Nauvoo has installed application 1.6.0
from installer build 2, with native startup and shell registration verified.
Bob visually verified Nauvoo’s installed About version, application icon and blue
tab marker on 2026-12-16; all passed. Release verification is complete with no
outstanding release work.
