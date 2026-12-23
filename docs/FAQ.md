# Frequently asked questions

**Is this a mod?** No. It is a separate read-only desktop application. It does not install into X4, inject into the game, or edit game saves.

**Do I need Python, ChatGPT or a subscription?** The packaged Windows x64 candidate bundles its runtime. No Python installation, AI account or API key is needed for core use; developers building from source need Python. AI assisted development, not runtime interpretation.

**Which save should I use?** Any supported XML save or compatible GI snapshot. Quicksave is recommended for watching one regularly updated file. Setup orders detected saves by filesystem modification date, not game time; verify the selected path and campaign. Autosaves rotate, so they are less convenient to monitor individually. No monitoring starts automatically.

**Why do some names or recipes look incomplete?** Import your own game reference in Setup. Unsupported patches and versions may leave raw IDs or incomplete catalogues. The save and installed reference need not be the same version; verify in-game before relying on estimates.

**Why is a ship flagged as failed?** A recorded failed flag can represent a ship waiting for demand or an offer. Inspect its orders, stock, targets and restrictions. This is not evidence of continuous failure. An absent ship is not proof of destruction.

**Is the cash-per-hour figure profit?** No. It is combined recorded cash movement divided by elapsed game time; purchases, transfers and other changes affect it. Short intervals are volatile and reloads can branch history.

**Where is my data stored?** Normal profile: `%LOCALAPPDATA%\GalacticIntelligence`. The optional `--test-profile` has a separate `GalacticIntelligence-BetaTest` directory and does not reset each launch. Backups are private; do not upload them to issue trackers. Close the app before copying the full directory.

**Windows displays a security warning.** The candidate is unsigned. Verify the source and supplied checksum and scan with your normal security tools. Do not disable protection or bypass warnings blindly. If blocked, contact the owner and report the warning.

**How do I update or uninstall?** Close the app, back up local data and the old complete app folder, extract the new ZIP into its own folder, and launch it. Keep the executable and `_internal` together. Delete the extracted application folder to uninstall; history is deliberately retained. No automatic updater.
