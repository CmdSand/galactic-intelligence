# RC2 private acceptance and independent beta

## Owner regression (existing development PC)
- [ ] Back up prior complete portable build and private local data while closed.
- [ ] Install standard CPython 3.14 x64 (3.14.10 or newer patch); build with BUILD_WINDOWS.bat. Confirm tests, pip check, PyInstaller, packaging and SHA-256 generation all succeed. Check the reported Python/PyInstaller versions and actual manifest. No old ZIP substituted after failed build.
- [ ] Normal executable launches and retains existing checkpoint history, reference data, actions and preferences; map, industry, Adviser, quicksave import and restart work as in RC1.
- [ ] Close normal app. Run TEST_FRESH_PROFILE.bat. Title says ISOLATED BETA PROFILE; first-run setup appears with no campaign on first use. Select a save manually, optionally detect X4/reference, import, then close/reopen in beta mode. Verify beta history persists and normal history is unchanged. Beta mode persists its own data, not reset each run.
- [ ] In beta profile import a harmless empty `.xml` and invalid JSON file from a temporary folder outside X4. A readable error appears; previous valid checkpoint retained; subsequent valid import succeeds. Never corrupt a real game save for this test.
- [ ] Extract the candidate ZIP to a new folder, run the exe there, verify contents and checksum, and scan with normal security tools. Do not disable security or run elevated.
- [ ] Copy privacy-safe support summary and check paths/campaign data are absent. Review staged source files for private data, build artifacts and unrelated changes.

## Independent testers (before public release)
- [ ] At least one clean Windows x64 machine or fresh VM with no Python installed; standard account; test startup, import, reference, restart and offline operation. No clean-PC claim from the isolated profile alone.
- [ ] At least two non-Culture campaigns where practical, including different DLC configurations and an early/small empire. Record game version, DLC/mod state, Windows version, scale and save size. Compare cash, station/ship counts, selected stock and names to in-game values. Mods/older versions experimental; report gaps rather than claiming support.
- [ ] First-time user can follow guide without developer assistance. Test 100% and 150% scaling, relevant small window sizes, keyboard navigation and clarity of Adviser. Check no unsolicited monitoring or network uploads.
- [ ] Verify save bytes before/after read-only test (game not actively saving); history recovery/backup and errors. Review false positives and limitations.
- [ ] Review package inventory and binary dependency licences/security, choose application licence, decide unsigned warning/signing policy, and obtain owner approval before public visibility or release. Moderator approval is a separate gate for posting in that subreddit.

## Report
OS / scale / Python installed? / game version / DLC / mods / approximate save size / build ZIP SHA-256 / steps / expected / actual / redacted screenshot if helpful. Never post raw saves, caches, exports or history. All unchecked until demonstrated or reported, not implied by developer synthetic tests.
