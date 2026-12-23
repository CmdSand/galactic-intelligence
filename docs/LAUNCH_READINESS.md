# Launch readiness — 23 December 2026

RC5 is the verified private Windows baseline. The owner reports that the corrected RC5 package opens successfully. Archive SHA-256: `cec8571bbf07bbae8a16a512530a7d98f1ad7a80bd0963be745b837e96b49cc4`. All 43 manifest members independently matched. The build reports Python 3.14.10 AMD64 and Git commit `5fb454b0c57754c911f8650d930a5c04762bf1e2`, tree `088f0ef4760dac811881598b93731ff9d1211a4e`. This is integrity evidence, not a malware assessment or reproducible-build proof.

## Public distribution decisions

- Owner wants a free, independently maintained GPL-3.0-only original application. No promises of updates, support or community contribution review. Third-party rights are separate.
- Egosoft's [fan content policy](https://www.egosoft.com/community/fanpolicy_en.php) distinguishes non-commercial fan sites, mods/patch tools and standalone projects. Its standalone conditions restrict game-file extraction/use and game names in app titles. Our app reads save data and optionally reads selected local game reference archives in memory, retains derived names/geometry/recipes locally, and distributes no game archives. Obtain clarification that this use and GPL distribution of original code are permitted. Use the prescribed visible disclaimer from the official policy and official game link. The English page was blocked by bot interception; indexed policy text on another official language-path page was reviewed. Reddit moderator approval is not Egosoft permission.
- The actual RC5 Python licence contains Windows Microsoft Distributable Code conditions. [Microsoft guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) limits redistribution under applicable licence terms. Do not claim rights based on a notice alone or assume removing DLLs resolves code embedded in compiled modules.
- Tcl 9.0.4 vendors LibTomMath 1.3.0 per [changes.txt](https://github.com/tcltk/tcl/blob/core-9-0-4/libtommath/changes.txt); its [licence](https://github.com/tcltk/tcl/blob/core-9-0-4/libtommath/LICENSE) is included in RC6. The DLL's exact binary provenance is not independently established.
- For a source-only preview, users install official Python independently and run the application from the matching tagged source. No bundled Windows runtime is distributed by us. This does not waive the Egosoft/game-rights gate.
- For a portable preview or stable release, resolve binary redistribution and verify the newly built archive and source tag before uploading assets.
- Independent clean-PC and non-Culture campaign testing are not complete. A public preview, if approved after rights review, must state that limitation. Stable v1.0 should not be represented as independently validated until evidence exists.

## Publication order

Complete rights checks; verify final repository history, asset attribution and owner-approved gallery; select exact tested source; tag it; publish as preview if independent testing remains open; verify public links; only then post the announcement. Keep the development archive private. Do not publish saves, extracted references, history databases, personal paths or private project records.

## Source-only preview start (when authorised)

Install standard Windows x64 Python 3.14 from https://www.python.org/downloads/windows/ with Tkinter. Download the tagged source archive, extract it into a normal writable folder and run `py -3.14 app.py` from that folder (or the source launcher). No pip packages or AI account required for the core application. No portable executable is included with a source-only preview. Build tooling is optional and creates private candidates; it is not required to run from source.

## RC6/RC7 update
RC6 archive and 44 payload hashes verified; Windows startup owner-confirmed. RC7 proposes a first-launch Microsoft runtime acceptance mechanism, with terms limited to Microsoft components and no change to GPL rights. See MICROSOFT_DISTRIBUTION.md for the actual remaining distribution decision. The owner subsequently requested public launch as a Community Preview after review of the disclosed uncertainty. See COMMUNITY_PREVIEW.md for the release decision and outstanding questions; this is not formal legal clearance.
