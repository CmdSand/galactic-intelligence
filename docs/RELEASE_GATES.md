# Proposed 1.0 release gates
- Complete v0.9 Windows acceptance; review feedback from normal gameplay.
- Verify standalone Windows build and clean-machine startup; improve onboarding and import progress.
- Review diagnostics/reference correctness across non-Culture campaigns, DLC and version combinations.
- Review dependencies, licence, third-party references, game-derived seed mappings and branding rights.
- Audit distribution contents, publish checksums and document unsigned status or code signing.
- Verify local data migration, recovery and privacy; no automatic upload.
- Recruit private beta testers; refine Adviser and accessibility; publish only with owner approval.

Integrated AI is a provisional 2.0 feature, not a requirement.

## RC1 status (23 December 2026)
- [x] Private GitHub baseline created; owner confirmed v0.9 x64 executable works and latest history is restored.
- [x] RC1 onboarding, local setup, icon, map controls and support summary implemented and Linux-tested.
- [x] RC1 Windows build and existing-profile owner acceptance reported (10/10); fresh profile independently pending.
- [ ] Clean PC without Python, independent campaigns and DLC/mod coverage.
- [ ] Audit bundled dependencies and game-derived mappings, resolve licensing, trademark/branding and distribution terms, publish verified checksums; unsigned warning handling.
- [ ] Independent beta feedback and owner approval before public release.

Decisions: portable onedir build remains the candidate; no installer, auto-updater, game writing, AI service, automatic data upload or destructive archive deletion. First-run detection is explicit rather than background scanning. No public release or Reddit announcement until the owner chooses to release.

## RC2 status (23 December 2026)
- [x] RC1 owner-reported 10/10 acceptance on existing Windows development PC; owner reports commit/push complete.
- [x] RC2 import hardening, isolated test profile, candidate ZIP tooling and beta instructions implemented.
- [ ] RC2 native Windows x64 build and owner regression.
- [ ] Actual ZIP manifest review, runtime licences/security, clean Windows without Python, independent campaigns and scaling.
- [ ] Owner selects licence and decides public release; no publication authorised. Reddit held until release, moderator permission recommended.


## RC3 status (23 December 2026)
- [x] RC2 packaged Windows x64 runtime 3.14.10 and privacy-safe support summary observed in owner screenshots; commit pushed. Full RC2 checklist not yet formally reported.
- [x] Owner obtained subreddit moderator permission for the described announcement; not approval of every future post.
- [x] RC3 friendly save selection, ZIP verification and documentation/synthetic screenshots implemented.
- [ ] RC3 native Windows build, package verification and regression.
- [ ] Independent clean Windows x64 without Python and non-demo campaigns; no broad compatibility claims.
- [ ] Actual binary/notice, source history and licence review, unsigned policy and explicit owner public release approval.

## RC4 licensing candidate
- [x] Owner selected GPL-3.0-only and an independently maintained hobby-project model.
- [x] RC3 owner-reported Windows acceptance (10/10); clean community baseline matched all 62 tracked file hashes and both commits used GitHub noreply addresses.
- [ ] Review RC4 licence and package contents, corresponding source delivery, and commit privacy; run Windows regression and independent clean-PC/campaign testing.
- [ ] Complete actual third-party binary and rights review; obtain explicit public release approval.

## RC5 distribution review
- [x] RC4 owner confirmed portable launch and existing campaign history restored; actual ZIP and all 37 manifest entries verified.
- [x] Historical RC3 licence clarification approved; RC5 adds upstream notice texts and clean source commit/tree recording.
- [ ] RC5 native build, new archive and source identity verification, matching upstream notice and bundled binary review.
- [ ] Resolve Microsoft redistribution and LibTomMath/remaining component provenance; independent clean Windows and non-Culture testing; explicit public release approval.

### RC5 packaging correction
- [x] Owner Windows build compiled; source identity passed, initial ZIP creation stopped on zlib compatibility string.
- [x] Corrected native zlib-ng version probe and included upstream 2.2.4 licence; retained separate zlib DLL notice. Linux 68/68 automated tests with licence-presence fixtures.
- [ ] Rebuild on Windows; confirm actual native version, ZIP integrity and actual bundled DLL versions. No public release approval.

## Launch preparation (RC6)
- [x] Corrected RC5 Windows portable startup owner-confirmed. Actual ZIP checksum and 43 file hashes independently verified; runtime manifest identifies zlib-ng 2.2.4 and matching source commit/tree.
- [x] Owner requested public launch on 23 December 2026; this is not a substitute for rights and independent validation gates.
- [x] Review Tcl 9.0.4 vendored LibTomMath source licence; add notice. Exact binary provenance remains limited.
- [ ] Egosoft fan policy clarification for local CAT/DAT/XML reference reads and GPL original software; final prescribed disclaimer and branding review. Moderator approval is not publisher permission.
- [ ] Microsoft redistribution review for portable binaries; source-only distribution is a separate option subject to the game-rights gate.
- [ ] Native RC6 build and launch if distributing a binary; independent PC/campaign tests or explicitly identified preview scope; no claims of unperformed validation.
- [ ] Confirm public-facing gallery and final tag, privacy and actual release assets.

## RC7 runtime terms candidate
- [x] RC6 archive checksum, 44 payload hashes and source identity verified; owner reports Windows startup.
- [x] Reviewed supplied Microsoft Community and runtime terms; created draft downstream decision and first-launch acceptance mechanism.
- [ ] Native RC7 build and acceptance/decline/restart test, actual ZIP review.
- [ ] Confirm downstream grant, protection terms and owner decision on applicable distributor obligations; other launch gates remain.

## RC7 Community Preview decision
- [x] 71 local Linux unit tests previously reported passed; owner reports all six native Windows runtime-dialog and restore checks passed.
- [x] RC7 ZIP SHA-256, all 46 payload hashes and source identity independently verified; embedded and external Microsoft notice copies match.
- [x] Owner requested public publication after review of disclosed limitations on 23 December 2026; no claim of formal legal clearance or acceptance of obligations on the owner's behalf.
- [ ] Exact source tag and public release assets to be created by owner; verify published links and visibility.
- [ ] Independent clean-PC/non-Culture testing and residual third-party rights/provenance review remain open. See COMMUNITY_PREVIEW.md.
