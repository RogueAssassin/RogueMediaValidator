# Changelog

## 1.8.0 - 2026-12-19

Neutral theme, matching RogueForge 2.8.0.

- Neutral greys and one blue accent replace navy, warm paper and terracotta. **Default** is now slate, **Dark** near-black and **Light** white. Text colours meet WCAG AA contrast.
- In Light the top bar and phone tab bar are white and follow the theme instead of staying dark.
- Colours only: layout and features are unchanged. Your saved theme choice is kept.

## 1.7.0 - 2026-12-04

Sign-in that stays signed in, and a layout for each kind of device.

- New **sign-in page** (`/login`) replaces the browser's Basic-auth pop-up. It is a normal form, so phone and desktop password managers offer to save and fill it. "Keep me signed in" lasts 30 days; without it the session ends when the browser closes (12 hours at most). Sessions survive restarts and updates, and changing `RMV_ADMIN_PASSWORD` signs everyone out. Cookies are HttpOnly, SameSite=Lax, and Secure over HTTPS (including behind a reverse proxy sending `X-Forwarded-Proto`).
- Five wrong passwords for the same username and client address lock the form for a minute. Sign-out is a button in the header. Expired sessions send you back to sign in and return you to the page you were on.
- HTTP Basic credentials still work for scripts and `curl`; browsers no longer get the pop-up.
- Three layouts: desktop (activity ledger beside the client and scope panels), tablet (single column, side panels in a row) and phone (bottom tab bar, the ledger as a list instead of a sideways-scrolling table, 44px touch targets, safe-area padding).
- Restyled to look like a tool, not a template: the purple gradients, glass blur, icon tiles and hover lifts from 1.5.0 are gone. Flat surfaces, hairline borders, one accent, two corner radii, and plainer wording.

## 1.6.0 - 2026-11-27

- New **Quarantine** page (`/quarantine`) replaces the raw JSON view: held items with reason, client, scope, time and hash, a filter box and an empty state. `/api/quarantine` is unchanged.
- Held items can now be dismissed (administrator sign-in). Dismissing only clears the review record; the torrent is not touched. Before this, the dashboard stayed in the quarantine warning permanently.
- Fixed: the Settings page rendered error messages and scope names from remote services as HTML.
- Writes started from another website are refused (`Sec-Fetch-Site: cross-site`).

## 1.5.0 - 2026-11-26

New interface, matching RogueForge and RogueDashboard.

- A status banner at the top of the dashboard says whether protection is active, in dry run, disconnected, unscoped or holding quarantined items, with a button to the relevant page.
- One inline SVG icon set, restyled stat tiles, panels and buttons, and a brighter accent gradient in all themes.
- On phones the header links are icon-only (labels stay for screen readers).
- No new dependencies or external requests.

## 1.4.2 - 2026-11-24

Hardening release.

- Payloads with unsafe file paths (absolute paths, drive letters or any `..` segment) are now always blocked.
- New opt-in `RMV_BLOCK_EXTENSIONLESS` rejects files with no extension, such as Linux executables. Off by default; the policy fingerprint is unchanged unless it is enabled, so existing installs do not re-validate on update.
- Security response headers on every response (`X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`) and `Cache-Control: no-store` on `/api/*` and `/settings`.

## 1.4.1 - 2026-11-05

Light theme readability update, aligned with RogueDashboard 2.4.1 and RogueForge 2.4.1.

- Softer Light theme: the near-white surfaces are replaced by a cool blue-grey that matches the navy (page #cfd8e4, cards #e6ebf2, tiles #d9e0ea) with navy text, stronger borders and darker secondary text and status colours. All dashboard text now meets WCAG AA contrast in Light.
- Theme menu heading is easier to read on the navy chrome.

## 1.4.0 - 2026-11-05

Clean visual refresh and dependency update, aligned with RogueDashboard 2.4.0 and RogueForge 2.4.0.

- New look: a Rogue navy **Default** theme, a warm paper **Light** theme and a warm charcoal **Dark** theme, all with one clay accent, replacing the purple/cyan glow styling.
- New theme button at the top right with **Default**, **Light**, **Dark** and **System** (follows the device), saved per browser. It is the same menu in RogueDashboard and RogueForge (shared `rogue-theme.js`). The top bar stays navy in Default and Light and near-black in Dark.
- Fixed: Cloudflare and browsers could serve an old stylesheet after an update. Page assets now carry a content-hashed `?v=` key.
- Approved, blocked and quarantined tiles carry a soft tint of their state; quarantined now shows in amber.
- Kept the original RogueMediaValidator icon.
- Fixed: on Podman, `update.sh` refused every update after the first ("Another update is already running") because the container's conmon process inherited the update lock. One-time fix on existing installs: remove `.update.lock` in the install folder, then update.
- Fixed: on phones the app name overlapped the status chips in the header.
- Container image on Python 3.15 (`python:3.15-slim`); CI tests on 3.15. The 1.3.0 notes said 3.14, but the image already used 3.15.
- Replaced `uvicorn[standard]` with `uvicorn`, `uvloop` and `httptools`. RMV does not use auto-reload, YAML logging config or WebSockets, and PyYAML has no Python 3.15 wheel, so the image is smaller and builds without compiling.
- Raised minimum versions to the current releases: FastAPI 0.160, Uvicorn 0.54, HTTPX 0.28, Jinja2 3.1.6, pydantic-settings 2.16, pytest 9, pytest-asyncio 1.4, Ruff 0.17.

## 1.3.0 - 2026-10-23

- Moved the container image to Python 3.14 (`python:3.14-slim`).
- Aligned the release with RogueDashboard 2.3.0 and RogueForge 2.3.0.

## 1.1.1 - 2026-10-11

- Changed the Compose pull policy default to `missing` (`RMV_PULL_POLICY`) so the container can be recreated while the registry is unreachable; `update.sh` always pulls explicitly.
- Added the optional `RMV_HTTP_BIND`, `RMV_MEM_LIMIT`, `RMV_PIDS_LIMIT` and `RMV_RUNTIME` settings and bounded container log rotation; existing `.env` files keep working without them.
- Made `update.sh` pull before changing deployment files, take a lock and roll back the deployment files and image when verification or the health check fails.
- Moved update backups from `/tmp` to `backups/update` (last ten kept) and added `compose.override.yaml` support.
- Published images from the `VERSION` file after lint and tests pass, and smoke tested the image under the read-only, non-root, capability-free runtime.
- Added Dependabot and pinned LF line endings for container files.

## 1.1.0 - 2026-09-07

- Promoted the validated RogueMediaValidator v1.1.0 testing baseline to production.
- Standardised the README, changelog, environment-file presentation and update workflow with RogueDashboard and RogueForge.
- Added the Rogue ecosystem overview and canonical `/opt/media-server/roguemediavalidator` deployment guidance.
- Added the Rogue-style `update.sh` workflow for production, testing and pinned-version updates.
- Hardened Compose with a read-only root filesystem, bounded `/tmp`, explicit health checking, stop grace period, pull policy and Rogue ecosystem labels.
- Kept the existing named SQLite volume contract unchanged so testing does not strand v1.0.0 state.
- Added OCI image metadata and a clean SIGTERM shutdown contract to the container image.
- Added updater syntax validation to the automated test workflow.
- Kept all v1.0.0 provider, policy, automation, notification, audit and safety behavior intact.

## 1.0.0

- First stable provider-neutral RogueMediaValidator release.
- Added qBittorrent, Transmission, Deluge, rTorrent/ruTorrent and aria2 support.
- Added browser setup, dry-run enforcement controls, fail-closed managed scopes and policy fingerprinting.
- Added quarantine/hold workflows and capability-aware payload deletion.
- Added Radarr, Sonarr and generic webhook automation feedback.
- Added operational notifications, audit export/retention and RogueDashboard status integration.
- Added Docker and Podman deployment with amd64/arm64 GHCR publishing, SBOM and provenance.

## 0.9.0

- Added operational monitoring, notifications, audit export/retention and status integration.

## 0.8.0

- Added provider-neutral TV/movie automation feedback with Radarr, Sonarr and generic webhook integrations.

## 0.7.0

- Added provider-neutral quarantine/hold support and quarantine auditing.

## 0.6.0

- Added authenticated administration, UI-managed scopes and explicit configuration ownership.

## 0.5.0

- Completed the supported headless torrent-provider set with Deluge, rTorrent/ruTorrent and aria2.
