# Public release review — owner decisions outstanding

Keep the repository private until these gates are checked. A successful build and checksum are not a security audit or a licence grant.

## Source and licensing
- Review all tracked files **and prior commits**, including commit author email, screenshots, templates, docs, game-derived seed labels and any accidental history/export/reference uploads. `.gitignore` does not remove previously tracked data. Remove sensitive material from all relevant history before publication; if credentials were exposed rotate them. Do not publish private PROJECT.md or supplied saves.
- Decide an application licence explicitly. MIT is a simple permissive candidate if the owner wants others to reuse, modify and redistribute code; GPL-3.0 is a copyleft alternative. No licence file has been added pending owner approval. Review provenance and rights before choosing terms; a project licence cannot grant rights to third-party assets.
- Review REFERENCE_SOURCES.md and actual fallback data; local extraction is preferred, no installed-game data or third-party map assets to be distributed. Retain unofficial/non-affiliation wording.

## Candidate Windows bundle
- Build in the intended environment, run the automated verification step and retain the separate ZIP SHA-256. Inspect `BUILD_MANIFEST.json` from the extracted ZIP (not history or reference cache). Review every bundled runtime/dependency and its actual licence and notice coverage (Python, Tcl/Tk, PyInstaller bootloader, other DLLs and embedded libraries). Verify versions/security advisories against authoritative sources. `pip check` is compatibility checking, not vulnerability scanning. The manifest is not a full SBOM.
- Scan the exact final ZIP and test with normal Windows security enabled. Decide signed or explicitly unsigned release policy. No instruction to disable security or bypass warnings. No code signing performed.
- Clean-PC test and independent campaigns; review reported failures and supported configurations. A second folder on the developer PC is not a clean-machine test.
- Select approved screenshots (synthetic captures are labelled, other real campaign screenshots need owner review). No private paths or data.

## Publication
After explicit owner approval: set public visibility, add the selected licence and final release notes, tag the exact tested source, upload the matching portable ZIP and separate checksum under GitHub Releases (not a raw save, dist folder or source-update ZIP), verify download and installation, then post the moderator-approved announcement. Do not relabel RC3 as final without rebuilding and verifying the final version. No publication has been performed.
