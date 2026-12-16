# Quick-Sheet 1.6.0 — final release consolidation

Bob accepted Fedora and Windows functionality. Final source adds the accepted
blue worksheet insertion marker and the Windows UTF-8 test fixture correction.
Application version remains 1.6.0. RPM revision 2 was installed locally before
consolidation, so the next RPM revision is 3; DEB revision is 2. Windows installer
build revision 2 uses a unique filename and file version 1.6.0.2 for upgrades.

All final builds must use the source commit introducing this document. The final
artifact commit records that exact source hash in RELEASE-1.6.0-RESULTS.md.
Earlier packages, installers and historical tags are retained. README.md is
unchanged; screenshots remain a separate work order.

## Final artifact names

- packages/fedora-44/quick-sheet-1.6.0-3.fc44.noarch.rpm
- packages/fedora-45/quick-sheet-1.6.0-3.fc45.noarch.rpm (locally retained, ignored)
- packages/ubuntu-26.04/quick-sheet_1.6.0-2ubuntu26.04.1_all.deb
- packages/windows/Quick-Sheet-Setup-1.6.0-r2.exe
- packages/SHA256SUMS-1.6.0-final and its detached signature

RPMs use the existing Scopuli signing identity; the DEB and checksum manifest use
that identity for detached signatures. Final checksums refer to signed RPM files.
See the results document for observed verification and installation outcomes.

## Publication and validation

Preserve existing live RPM versions when publishing: the standard publisher
retains only two, so archive/restore older Quick-Sheet RPMs and regenerate metadata.
No unrelated packages are changed. Reuse previous acceptance testing, checking
packaging, startup, About and the tab marker after the final builds.

The v1.6.0 tag triggers the Windows build workflow. That workflow only uploads a
CI artifact; it does not create a GitHub Release. Publish the verified native
Nauvoo installer with the Linux packages and final checksums.

Scopuli final package installation is complete: Bob ran the privileged host
transaction, and revision 3 plus installed startup/About/tab marker checks were
verified. Native Windows installation/startup is complete. Bob also confirmed
the installed About version, icon and blue tab marker on 2026-12-16. All final
release checks have passed; see the results document for the evidence.
