# Third-party notices and release review (RC3)

Galactic Intelligence is an unofficial independent companion; X4 Foundations and related marks belong to their respective rights holders. No affiliation or endorsement is claimed. AI-assisted development; deterministic runtime extraction and calculation, with no integrated AI service.

The owner has selected GPL-3.0-only for the original project software; see LICENSE and COPYRIGHT.md. The repository remains private pending distribution review. Public redistribution is not yet approved. The portable ZIP is generated locally from a Windows build, not from the game installation or a campaign. The manifest lists packaged members and SHA-256 hashes plus build-environment dependency versions (not a complete software bill of materials).

- CPython: Python Software Foundation licence and bundled third-party notices, https://docs.python.org/3/license.html. The build copies the installed Python LICENSE.txt; review it against the actual runtime.
- Tcl/Tk: Tcl/Tk permissive terms, https://www.tcl.tk/software/tcltk/license.html. Local license.terms copied when available; missing files must be resolved before public distribution.
- PyInstaller: GPL with special bootloader exception and certain Apache-licensed files, https://www.pyinstaller.org/en/stable/license.html. The exception allows application bundles under a chosen licence subject to bundled dependency terms. Build tool pin 6.22.3. This does not establish that all bundled binary terms are satisfied.
- Other bundled libraries (including SQLite, Expat, compression libraries and possible Microsoft runtime DLLs): verify versions, notices and redistribution terms from the actual Windows manifest and runtime installation. No full audit completed here.
- Game reference: read locally from a user's installation. No game archives, extracted full catalogues, map assets or save data should be shipped. Small manually curated fallback labels and recipe/classification heuristics remain in code; review their provenance and accuracy before publication. See source REFERENCE_SOURCES.md.
- Veanturverse map: external browser link only, no copied map assets or datasets. No API or redistribution permission assumed.

Do not interpret this as legal clearance, a vulnerability-free claim or a public licence grant. Final release requires a documented owner decision and review of the actual binary contents.
