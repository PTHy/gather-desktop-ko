# Gather Korean patch

Follow the selected installation path in README.md (web, macOS, or both). For web only, leave installed desktop apps alone. For both, verify and report each installation separately. Run commands from this checkout. Report results in Korean unless the user requests another language.

## Browser installation

- Follow docs/web.md. Build from source with `node web/build.mjs`, or use the web archive from a compatible published release. The extension folder must contain manifest.json at its root.
- Ask the user to select the directory in Chrome when necessary. Verify the active Gather tab after a reload. Do not claim that installing the files enabled the extension.
- For both modes, a browser install can proceed independently of an active Gather desktop call.

## Desktop installation

- Follow docs/desktop.md. Run `python3 tools/gather-ko.py status` first. It verifies the app and, when present, the sibling backup and receipt. Both GatherV2.app and Gather.app in one folder are a collision.
- For an official installation, run check, npm ci, npm test, then use the install or reapply command printed by status. Use archive-backup followed by install only when status verifies a new supported official build alongside an earlier signed backup. For an existing patch, use upgrade only when status recommends it. Use GATHER_KO_OFFICIAL_APP for tests against a nondefault official copy or backup.
- Let the user finish any active call and quit Gather before installation or restore. A successful install uses Gather.app. Restore returns the signed app to its original path (GatherV2.app for legacy receipts). Supply the same --app directory for every operation at a nondefault location.
- Report unsupported versions, inconsistent backups, signature errors and permission failures. Preserve the backup, receipt and system security settings. Never substitute a new hash to force compatibility.
- Report the exit status and the restore command. Distinguish bundle verification from observing the running UI or testing an upstream update.

## Repository layout

- Keep shared office translations and locale behavior in src/. The browser extension lives in web/. The macOS installer and bundle verification live in tools/.
- Keep upstream fingerprints in release/ and scheduled checks in .github/workflows/. An upstream change requires compatibility testing before publishing a patch release.
- For browser work, test selection, persistence, fallback and removal. For desktop work, exercise install and restore on an isolated copy before reporting compatibility.
