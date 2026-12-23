# RC1 owner acceptance (historical checklist)

## Upgrade on the existing developer PC
1. Close all copies; keep the old complete portable folder and back up the local data folder. Copy source update into the existing Git repo. Build using BUILD_WINDOWS.bat and launch the new EXE.
2. Check title v1.0.0-rc1, icon in Explorer, window/header, existing history/preferences/reference/action records. Verify your latest checkpoint and totals against v0.9.
3. Setup & help > Find X4 on this PC: confirm expected installation and quicksave paths; if multiple, select intentionally. Confirm no automatic import or watcher starts. Test manual browsing.
4. Setup > Settings & data: export folder preference, backup to a separate private folder, copy support summary (no personal paths or identifiers). Confirm correct latest campaign selection; monitoring stays off on campaign switch. Restore backups only on a separate test profile, not the main archive.
5. Galaxy command: Territory hides Market ware. Market buy excess shows it, select a ware and verify map/legend/sector detail. Switch overlay back and forth; selection should remain if present. Check historical and spoiler scopes.
6. Adviser: numbered suggestions with actions, evidence drilldown and action plan. Verify actual recommendations against in-game logistics and don't treat suggested changes as automatic.
7. History: resume monitoring, make a real quicksave, confirm new checkpoint and normal import. Close/reopen and verify latest checkpoint restored with monitoring off. No save edits by GI.

## Fresh and independent Windows profiles
Use a fresh Windows account or clean VM (do not delete your normal local archive). Copy the full dist folder, test without Python and with network disabled. Verify first-run setup, custom/non-Steam paths via Browse, fresh save, imported reference, duplicate import, invalid file error, no write to game files (compare hashes when game is not saving), monitoring opt-in and restart. Test minimum window size and Windows scaling; check icon and controls. Include DLC/version/mod info; support only verified configurations.

## Developer checks actually run
55/55 unit tests, Python compile check, Linux Tk/Xvfb first-run and settings smoke with synthetic discovery/reference fixture and earlier supplied actual save snapshots; history backup reopened with both checkpoints; manual import, legend/visibility, support summary, restart passed. Existing v0.9 Adviser GUI regression passed against two supplied earlier snapshots. Actual compressed save re-read in Linux: expected cash and asset totals, identical SHA-256 before/after. No RC1 Windows executable has yet been built or tested by the developer. Private fixtures and user campaign exports are excluded from the source update.

Owner subsequently reported all 10 Windows acceptance items passed on the existing development PC; independent clean-machine test remains outstanding.
