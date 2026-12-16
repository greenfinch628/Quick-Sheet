# Quick-Sheet 1.6.0 release results — 2026-12-16

## Identity and provenance

Application version: **1.6.0**. RPM revision **3**, DEB revision **2**, Windows
installer build revision **2** (installer file version 1.6.0.2, product 1.6.0).
Final source commit: `de73580c9ba465395236f91949e57408fcad453e`.
Annotated tag `v1.6.0` identifies that source commit on GitHub and Gitea.
The subsequent artifact/report commit changes no application source. Its exact
hash is obtained with `git rev-parse master` after final synchronization.

Every build used this same clean, identified source checkout. Nauvoo's accepted
uncommitted tab marker and test corrections were preserved and integrated. The
installed Scopuli marker source was byte-identical to Nauvoo's source. There were
no additional Windows application corrections beyond this accepted marker;
the import test fixture explicitly uses UTF-8 and unchanged newlines.

## Artifacts

All paths below are relative to `/home/rczys/Applications/quick-sheet/packages/`.

| Artifact | SHA-256 |
| --- | --- |
| fedora-44/quick-sheet-1.6.0-3.fc44.noarch.rpm | a48cd977ef81bde8dc7cdc884372fa2e8535677afadb4f263ee88e75aca7e41d |
| fedora-45/quick-sheet-1.6.0-3.fc45.noarch.rpm | 5cf99d9d59017d070f3a67ca75c228fafa9660d3a7cd5580be59bf83dab35aed |
| ubuntu-26.04/quick-sheet_1.6.0-2ubuntu26.04.1_all.deb | 7833e984646a849bb2ed262895f039f8554fff47ccb17b73716ded7b102ea88f |
| windows/Quick-Sheet-Setup-1.6.0-r2.exe | 934f89b529b9eadcaee575b736a6cf510dedaed32aa178643997133d35ff9ace |

Fedora 45 RPM remains locally retained under the established ignore convention;
it is also a GitHub release asset. Other binary artifacts follow existing tracked
package conventions. Earlier releases and installers are preserved.

Both RPMs were signed with the existing Scopuli identity
`21ED597E44EB8E4679E6EF8995875B30E920CC4E` using `rpmsign --resign`.
`rpmkeys --checksig` reports **digests signatures OK** for both local artifacts
and both published repository copies. DEB signing is a detached armored GPG
signature (`.deb.asc`), not an embedded Debian signature. GPG verification reports
**Good signature** from Scopuli RPM Repository for the DEB and the detached signed
`SHA256SUMS-1.6.0-final` manifest. All four manifest checksums pass.
The Windows installer is not Authenticode-signed.

RPM identities/architectures were checked. All runtime modules in the extracted
Fedora 44, Fedora 45 and Ubuntu payloads match the final source byte for byte.
The DEB was built with the established Ubuntu 26.04 container, Fedora 45 with the
existing Fedora 45 container image, and Fedora 44 natively on Scopuli.

## Publication and installation

Signed RPMs are live at:

- `/srv/rpm-repo/fedora-44/x86_64/quick-sheet-1.6.0-3.fc44.noarch.rpm`
- `/srv/rpm-repo/fedora-45/x86_64/quick-sheet-1.6.0-3.fc45.noarch.rpm`

Repository metadata was regenerated. Earlier Quick-Sheet RPMs were preserved
before the publisher's two-version retention and restored afterward. No unrelated
package was modified. Existing repository metadata has no detached signing
procedure; RPM signature verification remains enabled. DNF sees revision 3 for
both Fedora release directories and selects 1.6.0-3.fc44 as Scopuli's upgrade.

**Scopuli final upgrade is outstanding.** Installed version is still
`quick-sheet-1.6.0-2.fc44.noarch`, containing the accepted marker. This execution
process has no-new-privileges and `sudo` cannot elevate; existing SSH credentials
also do not permit connecting back to Scopuli. In a normal Scopuli terminal,
close Quick-Sheet normally and run:

```sh
sudo dnf --repo=scopuli --refresh upgrade quick-sheet
rpm -q quick-sheet
```

Expected result: `quick-sheet-1.6.0-3.fc44.noarch`. Check installed startup,
Help > About 1.6.0 and the blue tab marker; retain preferences and workbooks.

Nauvoo native installer:
`C:/Users/rczys/Documents/ChatGPT/Mini-Spreadsheet/Quick-Sheet/windows-build/release/Quick-Sheet-Setup-1.6.0-r2.exe`.
The final installer was built with the existing Python 3.13 environment,
PyInstaller and existing Inno Setup compiler in the user's release-tools folder.
It was installed natively over 1.6.0; the installer log reports success, no restart,
and successful shell registration. The uninstall registry records **1.6.0** at
`C:/Users/rczys/AppData/Local/Programs/Quick-Sheet/`.
The installed executable started, remained responsive and closed normally using
a disposable state path. Existing application state hashes remained unchanged
through installation, and a separate state backup was retained. Start menu and
desktop shortcuts target the installed executable; icon and workbook registry
entries were checked. Installed visual About/icon/tab-marker inspection remains
outstanding; source-level About and marker checks passed natively as described
below. Do not equate those source tests with installed visual inspection.

## Validation and preservation

All 15 focused release/import/text-sheet tests passed on Fedora and in Nauvoo's
logged-in native desktop session. Initial SSH noninteractive desktop failures
(clipboard and tab geometry) disappeared in the interactive session, without
application changes. Extracted Fedora 44 package passed About and tab marker tests.
Previously accepted workbook compatibility tests remain applicable: no final
change modifies workbook serialization or its format versions.

README.md is byte-identical to the starting release checkout, SHA-256:
`7411ecb8ccc985f1968a8f1a77a12fb0b2cf639cf00f28166204e153a0021592`.
Changelog, release documentation and current feature handoffs are updated.

All development branch tips were verified as ancestors of master before deletion.
Master is the only local/remote branch in the release repository and Nauvoo's
shared worktrees. Both hosting services already used master as their default.
No history was rewritten; master advanced by fast-forward. Historical tags remain.

Unrelated/older edits remain safely preserved in named stashes:

- Nauvoo: `pre-final-160-accepted-source` and
  `preserved-legacy-worktree-version-changelog`.
- Scopuli's older Documents/ChatGPT/Quick-sheet/source checkout:
  `preserved-pre-final160-legacy-import-work`.

Those stashes were not applied or discarded. Both Nauvoo worktrees use master;
the older Scopuli source checkout also uses master. Evidence/build logs and the
original untracked work order are retained outside Git at
`/home/rczys/quick-sheet-release-160-evidence/`. Native Windows logs and scripts
are retained at `C:/Users/rczys/quick-sheet-*160*`; the state backup is
`C:/Users/rczys/quick-sheet-state-before-final160`.

## Remaining release completion checks

- Finish Scopuli's privileged upgrade and installed visual checks above.
- Inspect installed Windows About, application icon and tab marker visually.
- GitHub tag workflow and release-download verification results are recorded in
  RELEASE-1.6.0-PUBLICATION.md with the final synchronization evidence.

The README screenshot work is intentionally deferred and is not a blocker.
The overall release is not declared fully complete while installation checks
remain outstanding.
