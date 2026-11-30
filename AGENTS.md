# Applying the Gather Korean patch

Follow the installation sequence in README.md on the Mac that has Gather installed. Run commands from this checkout. Report results in Korean unless the user requests another language.

- Check macOS, the app location, tool versions, and whether Gather is running. Allow the user to finish an active call and quit Gather before installation.
- Inspect the sibling .gather-desktop-ko directory before choosing an operation. If installed.json exists, use the identity(app) helper in tools/gather-ko.py (load it via Python runpy.run_path) to verify the current signature and compare the identity with that receipt. A match means the patch is installed. If its app.asar SHA-256 is 183257a10c45bc096cc8faa73e51d1c4b13ce5c611b8b8b95acdbacb1c47640e and the user wants the selectable Korean locale, run npm ci and use upgrade after Gather closes. This rebuilds from the signed backup. Otherwise report the existing installation without reinstalling.
- For a clean official installation use check, npm ci, npm test, then install. If the user restored the original and a backup exists, run check and use reapply instead of install. Pass --app explicitly for a nondefault GatherV2.app location. Set GATHER_KO_OFFICIAL_APP to that official app when running tests.
- On unsupported builds, inconsistent backups, signature failures, or permission errors, report the actual error. Preserve the backup, receipt, and system security settings. Never substitute a new hash to force compatibility.
- Verify the installer exit status. Distinguish successful bundle verification from observing the running UI. Give the restore command with the same app path.
