# Quick-Sheet 1.6.0 — Stage 1 Linux release

Release date: 2026-12-15. Bob accepted all completed Fedora functionality and
fixes. The minor version moves from 1.5.2 to 1.6.0 for text worksheets and the
new import/AutoFit features. Linux package revision restarts at 1.

Starting branch: `codex/settings-session-persistence`; starting commit:
`6caba0391c47f2cb7e5153a8e20667340696b678`. The accepted edits were already
uncommitted on this branch. They are included with the release metadata,
packaging manifest, artifacts and Windows handoff in the Stage 1 release commit.
Use `git log -1` on the synchronized branch for its exact hash.

## Artifacts and verification

- `packages/fedora-44/quick-sheet-1.6.0-1.fc44.noarch.rpm`
- `packages/fedora-45/quick-sheet-1.6.0-1.fc45.noarch.rpm`
- `packages/ubuntu-26.04/quick-sheet_1.6.0-1ubuntu26.04.1_all.deb`
- `packages/SHA256SUMS-1.6.0` records checksums of the local unsigned build outputs.

Fedora 44 RPM and DEB used the existing packaging scripts; the DEB used the
existing Ubuntu 26.04 builder. Fedora 45 used the existing Fedora 45 container
image and the same packaging/build.py RPM procedure. Runtime source lists now
include text_sheets.py and native_menu_focus.py. Previous local release packages
and checksums are retained. As before, Fedora 44/DEB packages are tracked in Git;
Fedora 45 packages remain locally retained under the existing ignore rule.

Verification reused the successful accepted feature/focus checks instead of
rerunning unrelated tests. Stage 1 ran all five test_release checks (passed),
verified RPM identities/digests and DEB control metadata, and compared every
packaged runtime source with the accepted source. Both extracted Fedora 44 RPM
and DEB payloads launched with About/runtime version 1.6.0 and passed a disposable
mixed-workbook save/reopen check, retaining literal notes, formulas and widths.
Fedora 45 runtime sources match those validated payloads. The diff whitespace
check and new artifact checksum checks passed. No native Windows test is implied.

## Private YUM publication

Both RPMs were published with the existing scopuli-rpm-publish helper, run as
the repository-owning user without root. Live RPM copies have valid signatures;
DNF refreshed metadata and found 1.6.0-1 for Fedora 44 and Fedora 45. The publisher
keeps the two newest live versions per application/architecture (now 1.5.2 and
1.6.0); historical local/Git artifacts were preserved. Signed repository copies
have different file checksums from the local unsigned outputs, by design.

Published locations:

- `/srv/rpm-repo/fedora-44/x86_64/quick-sheet-1.6.0-1.fc44.noarch.rpm`
- `/srv/rpm-repo/fedora-45/x86_64/quick-sheet-1.6.0-1.fc45.noarch.rpm`

## Scopuli installation

Installation is pending a privileged host command. This tool session has the
no-new-privileges flag set, so sudo cannot elevate, and the tool policy rejected
an escalation request. The installed package remains 1.5.2-2.fc44 at this stage;
this is an execution-environment blocker, not an RPM or repository failure.
Bob was asked to close Quick-Sheet and run in a normal Scopuli terminal:

```sh
sudo dnf --repo=scopuli --refresh upgrade quick-sheet
rpm -q quick-sheet
```

The expected installed result is `quick-sheet-1.6.0-1.fc44.noarch`. Verify the
installed About version is 1.6.0. Publication and source synchronization do not
imply that this privileged installation has completed.

## Git and Windows stage

The release commit is pushed to the existing branch on GitHub and Gitea, with
remote branch hashes checked for equality. The final tree must be clean. No
version tag is pushed in Stage 1 because the existing tag workflow would build a
Windows installer; creation/testing is explicitly deferred to Nauvoo. No GitHub
release or Windows 1.6.0 artifact was created in this stage.

See WINDOWS-HANDOFF.md for native Windows tests, Fedora/Windows mixed-workbook
exchange, Python 3.13/PyInstaller/Inno Setup build and upgrade installation checks.
