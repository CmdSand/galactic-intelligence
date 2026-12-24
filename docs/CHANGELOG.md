# Changelog

## Unreleased — source layout

- Move application modules into `src/galactic_intelligence`, tests into `tests`, and release utilities into `scripts`; add project metadata and retain the root source launcher. No intended changes to diagnostics, save extraction or history. Existing RC7 assets remain unchanged; validation required before a new binary release.

## 1.0.0-rc7 — Runtime terms candidate
- Include the Microsoft V14 runtime terms in the Windows package and add a local first-launch acceptance dialog for bundled Microsoft components only.
- Verify that the embedded and external copies of the terms match; store acceptance as a notice hash; source launches unaffected.
- No changes to extraction, calculations or history format. Native Windows and final redistribution review pending.

## 1.0.0-rc6 — Launch preparation
- Use the independent Galactic Intelligence name in the window title and clarify unofficial status in Help and README.
- Include the Tcl 9.0.4 vendored LibTomMath licence notice. No analysis, import, save or history changes.
- Record RC5 native startup and archive evidence; add separate source-only and binary release gates and beta guide. No public release yet.

## 1.0.0-rc5 — Distribution review candidate
- Clarify GPL v3 coverage of historical RC3 source.
- Add six versioned upstream licence files, runtime version probes and fail-closed notice checks for reviewed versions.
- Correct initial Windows packaging failure: distinguish CPython's zlib-ng native version from its compatibility API and the separate zlib DLL; report actual and expected versions.
- Record clean Git source commit/tree before build and recheck before packaging; verify notice inventory and source metadata.
- No changes to parser, diagnostics or database. Native Windows acceptance and residual dependency review pending.

## 1.0.0-rc4 — Licensing and distribution candidate
- GPL-3.0-only licence, copyright and source notice, low-maintenance project policy.
- Include and validate project licence documents in the Windows ZIP; add package regression coverage.
- No parser, game-save, database schema or runtime dependency changes. Native Windows and independent beta acceptance pending.

## 1.0.0-rc3 — Final release polish (23 December 2026)
- Friendly detected save names, local file modification dates, newest first, explicit import confirmation and full selected path for disambiguation. Quicksave recommendation without automatically enabling monitoring.
- Read-only ZIP/sidecar and per-file manifest verification after packaging, with duplicate/unsafe/private member checks. Not a malware, authenticity or licence audit.
- Revised README with actual synthetic-demo screenshots, FAQ, private acceptance and release review checklist. No new runtime dependency, parser or database schema. Project licence decision and actual Windows binary review still pending.

## 1.0.0-rc2 — Release preparation (23 December 2026)
- Separate opt-in beta profile for new-user testing without copying normal campaign history; visible title marker and independent export defaults.
- Import type/size guards, decompressed XML bound, non-finite JSON and malformed nested-field validation, actionable errors, startup/GUI failure handling. No save writes or database schema change.
- Updated Windows build to standard CPython 3.14 x64 (minimum 3.14.10) and PyInstaller 6.22.3; clean build environment, pip check, package manifest, ZIP integrity and SHA-256 checks. Native Windows RC2 build still pending.
- Quick start, known limitations, independent beta checklist and preliminary third-party notices. Public release and licence not approved.

## 1.0.0-rc1 — Community Preview (23 December 2026)
- First-run Setup & help workspace: user-triggered discovery of common Steam installations and secondary libraries, Windows Documents/OneDrive save paths, explicit save/reference selection and manual fallback.
- Existing profiles restore their latest checkpoint, with the existing database and preference formats unchanged.
- Settings and data: choose campaign, local data folder, export path, private SQLite history backup, monitoring shortcut, and redacted clipboard support summary.
- Built-in guide covering workflows, evidence limits and privacy.
- Original geometric application emblem, PNG window/header asset, multi-size Windows ICO and packaging options.
- Map market ware selection hidden outside Market buy excess; numeric overlay legend and clear interpretation, retained selected ware when available.
- Adviser briefing now numbers suggestions and includes practical next steps directly on summary cards. Recommendation engine unchanged.
- Protect known redirected game-save roots and app database/preferences/cache from exports.
- 55 synthetic automated tests passed in Linux; GUI smoke and actual supplied older save regression passed. See acceptance checklist. Windows RC1 owner subsequently reported 10/10 acceptance on existing PC; independent clean-profile acceptance pending.

## 0.9.0
Offline Strategic Adviser, objective ranking, evidence navigation, guided questions and action tracking. Private GitHub baseline; owner successfully built unsigned x64 executable on Windows and reported functional acceptance through checkpoint #11. No independent clean-machine result yet.
