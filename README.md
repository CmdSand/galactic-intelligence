<p align="center"><img src="assets/galactic_intelligence.png" width="104" alt="Galactic Intelligence emblem"></p>

# Galactic Intelligence
**Your empire. Understood.**

An unofficial, local-first Windows companion for X4 Foundations. Explore your empire, investigate station bottlenecks, track changes across saves and plan your next expansion — without modifying the game.

**v1.0.0-rc7 · Community Preview.** Initial target: X4 9.00 on Windows x64. Tested on the developer's PC and campaign; wider compatibility testing is welcome. [Releases and downloads](https://github.com/CmdSand/galactic-intelligence/releases). No integrated AI, subscription or internet connection required for core analysis. Built with AI-assisted development; extraction, calculations and recommendations at runtime are deterministic code.

## What can it do?

| Workspace | Purpose |
| --- | --- |
| Overview & History | Compare personal and station cash, assets and recorded production across saved checkpoints. |
| Stations & Fleet | Inspect stock, trade settings, reservations, orders and exact asset identifiers. |
| Diagnostics & Adviser | Find possible resource shortages, logistics issues and next steps, with supporting evidence. |
| Galaxy command & intelligence | Explore sector ownership, recorded connections, military counts and market offer overlays. |
| Industry | Explore nominal production chains, material cost scenarios, blueprint candidates and regional opportunities. |

## See Galactic Intelligence in action

Actual Windows screenshots from the developer's Age of Culture campaign in RC4 (X4 9.00). The figures are historical save snapshots, not live telemetry or evidence of compatibility with every installation.

### Empire overview

![Empire overview — cash reserves, fleet and industrial status](docs/screenshots/culture-overview.png)

| Galactic Command | Production network |
| --- | --- |
| [![Territory map and sector intelligence](docs/screenshots/culture-galactic-command.png)](docs/screenshots/culture-galactic-command.png) | [![Nominal industrial supply chains](docs/screenshots/culture-production-network.png)](docs/screenshots/culture-production-network.png) |

| Strategic Adviser | Guided questions |
| --- | --- |
| [![Strategic briefing and next steps](docs/screenshots/culture-strategic-adviser.png)](docs/screenshots/culture-strategic-adviser.png) | [![Evidence-based economic opportunities](docs/screenshots/culture-guided-questions.png)](docs/screenshots/culture-guided-questions.png) |

[View the full screenshot gallery, including all guided question choices](docs/SCREENSHOTS.md). The original synthetic demonstration images are retained separately.

## Quick start (Windows x64 portable preview)

1. If a portable ZIP is available, obtain it and its separate SHA-256 checksum from [Releases](https://github.com/CmdSand/galactic-intelligence/releases). If not, use the source instructions below. Scan with your normal security software. [Verify the checksum](docs/QUICK_START.md).
2. Extract the **entire** ZIP outside your X4 installation and save folders. Launch `GalacticIntelligence.exe` with `_internal` beside it. The packaged app does not require Python installed separately. On first use it presents the separate Microsoft runtime terms; acceptance is stored locally against the exact notice. This does not apply to source launches or modify GPL rights.
3. In **Setup & help**, select **Find X4 on this PC**. Saves are sorted by local file modification time; quicksave is recommended for monitoring. Check the selected path and click **Import selected**. Manual browsing works too.
4. Optionally import your local X4 game reference for readable names, map positions and production recipes. Open **Overview** or **Adviser**.
5. To track your campaign over time, enable quicksave monitoring in **History**. It is off by default after restart.

See [Quick start](docs/QUICK_START.md), [known limitations](docs/KNOWN_LIMITATIONS.md) and [FAQ](docs/FAQ.md).

## Repository layout

Application code lives in `src/galactic_intelligence/`, regression tests in `tests/`, and build/release utilities in `scripts/`. The root `app.py` is a compatibility launcher; the Windows batch launchers remain unchanged for users. Installable source requires Python 3.11+ with Tkinter and SQLite. No third-party runtime Python packages are required.

## Run from source

Install standard [Python for Windows](https://www.python.org/downloads/windows/) (3.14 x64 with Tkinter recommended). From the extracted source folder, run `py -3.14 app.py` or double-click `START_GALACTIC_INTELLIGENCE.bat`. No additional pip packages are required for core analysis. Source launch is an alternative to the portable package; use the corresponding source tag when reproducing a specific release.

## Privacy and evidence

Core analysis runs offline. Nothing is automatically uploaded or written to X4. Local history is stored in `%LOCALAPPDATA%\GalacticIntelligence` and is retained when you delete the portable application. Exports, backups and full-save intelligence can contain spoilers and private campaign data; sharing is your choice. The support summary omits paths and campaign identifiers.

Initial target: X4 9.00. Reference import may omit unsupported patches. Snapshot changes are not transactions, cash movement is not profit, and a missing ship is not a confirmed loss. Nominal recipes and market offers are not guaranteed output or accessible demand. Map sublayouts are schematic. Other game versions, DLC/mod combinations and Windows configurations are not fully validated.

## Project philosophy and licence

Galactic Intelligence is a free, independently maintained, open-source hobby project by CmdSand. The original project software is licensed under [GNU GPL v3 only](LICENSE) (see [copyright and source](COPYRIGHT.md)); third-party terms remain separate. Feedback is welcome, but contributions are not actively solicited, and there is no guaranteed support, update schedule or commitment to feature requests. Public binaries must be accompanied by access to their matching corresponding source and build scripts.

## Development & support

Source launch: Python 3.11+ with Tkinter and SQLite; `START_GALACTIC_INTELLIGENCE.bat` or `python app.py`. Tests: install the project locally with `python -m pip install -e .`, then run `python -m unittest discover -s tests -t . -q`. Windows candidate build: standard CPython 3.14.10+ (3.14 x64) and pinned PyInstaller in a fresh build environment via `BUILD_WINDOWS.bat`. Build dependency installation requires internet. Build from a clean Git checkout (GitHub Desktop bundled Git is supported). The script creates an unsigned portable folder, ZIP, SHA-256 and per-file manifest with the source commit/tree and runtime probes, then verifies the ZIP. Source identity is build provenance, not reproducibility or signature proof. See [developer setup](docs/SETUP.md), [changelog](docs/CHANGELOG.md), [release gates](docs/RELEASE_GATES.md), [RC3 acceptance](docs/RC3_ACCEPTANCE.md) and [third-party notices](docs/THIRD_PARTY_NOTICES.md).

Please report reproducible issues using the bug-report template and a privacy-safe support summary. Do not post saves, exports, references, credentials or private history. Independent clean-PC and other-campaign testing remain outstanding. The portable build is unsigned; package hashes verify integrity, not security or reproducibility. See the [preview release record](docs/COMMUNITY_PREVIEW.md) for evidence and residual third-party rights questions.

Galactic Intelligence is an unofficial fan project, not affiliated with, endorsed or supported by Egosoft. Egosoft assumes no technical support or liability (including for damaged saves). Use at your own risk. Names, trademarks and content relating to X4: Foundations belong to Egosoft or their respective owners. [Official game page on Steam](https://store.steampowered.com/app/392160/X4_Foundations/). See [reference provenance](REFERENCE_SOURCES.md) and [release readiness](docs/LAUNCH_READINESS.md).
