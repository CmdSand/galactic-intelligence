# RC2 developer verification — 23 December 2026

Environment: Linux, CPython 3.13.5, Tk/Xvfb. These are developer tests, not native Windows build/acceptance or independent campaign validation.

- `python -m unittest -q`: 62 tests passed (55 previous + 7 new release tests). Synthetic fixtures only. New tests cover profile separation, malformed inputs, file size limits, nested validation, invalid asset classes, error redaction, synthetic x64 PE header/ZIP manifest and checksum, private file rejection and wrong PE architecture.
- `python -m compileall -q .`: passed.
- Linux desktop smoke test: fresh isolated profile, welcome selection, import synthetic valid JSON, reject malformed JSON with previous data/history intact, retry duplicate valid import, restart restores beta checkpoint and leaves separate ordinary history unchanged; export guard rejects previously imported file. Passed.
- An actual previously supplied Culture compressed save was re-parsed and validated; expected cash, counts and SHA-256 unchanged. Private exact regression evidence is kept outside the source release.
- Package creation tested with synthetic PE header and fake runtime files, not an executable. Real Windows build, dependency resolution and actual onedir content/ZIP review are not verified. The packager fails closed on unexpected file types, except identified runtime members. Any resulting failure needs review rather than disabling checks indiscriminately.
- Source archive excludes caches, generated binaries, saves, database, exports and private project notes. No code uploaded, published or installed remotely. No public licence decision.
