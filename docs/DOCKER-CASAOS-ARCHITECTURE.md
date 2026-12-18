# MammaMia — Docker / CasaOS fork technical documentation

> Status: documentation for the `lightwalker01/MammaMia` fork, updated December 19, 2026. This is an **unofficial packaging fork**, not a functional fork. The application code and the add-on concept belong to [UrloMythus/MammaMia](https://github.com/UrloMythus/MammaMia). This document explains how to understand and reconstruct the container distribution; it does not replace runtime testing on the server.

## 1. Goals and scope

- Preserve the upstream source code in the fork (even if the original repository becomes temporarily unavailable).
- Synchronize upstream updates once per day **without force-pushing** or removing custom files.
- Build using GitHub Actions, publish to `ghcr.io/lightwalker01/mammamia`, and run on CasaOS without a local source checkout.
- Support **linux/amd64 only**, preferring a small, compatible base image over Alpine.
- Avoid modifying original application files in Git: visual customizations are applied **only at build time**.
- Keep `config.json` editable and persistent in AppData, with automatic first-run initialization.
- The add-on is not offline: calls to providers, TMDB, Kitsu, EPG services, etc. still require Internet access. Only the application's general interface graphics are hosted locally.

## 2. Repository layout and components

| Path | Responsibility |
| --- | --- |
| `Dockerfile.ghcr` | AMD64 image build, Python dependencies, Tesseract, configuration setup, and packaging-only patching |
| `Dockerfile.ghcr.dockerignore` | Dockerfile-specific build-context exclusions |
| `docker-entrypoint.sh` | At first startup, copies the default configuration into the bind mount without overwriting later changes |
| `docker-assets/patch_branding.py` | Rewrites image references and the manifest logo **inside the image** |
| `docker-assets/pizza.png` | Historical pizza icon recovered by the user via Wayback Machine and resized for packaging |
| `docker-assets/background.png` | Original 800×800 background recovered by the user; an optimized 256×256, three-color-palette PNG derivative to reduce image size. The original artwork is retained, but not its original image fidelity |
| `compose.casaos.yml` | CasaOS Compose file with `x-casaos` metadata, bind mounts, and settings |
| `.github/workflows/sync-upstream.yml` | Scheduled or manual fetch/merge from upstream |
| `.github/workflows/publish-ghcr.yml` | PR builds; image build and GHCR push after changes to main, manual dispatch, or successful synchronization |
| `README.md` | Notice about the fork's limited purpose and links to the Compose file and this document |
| `run.py`, `static/*`, `Src/*` | Upstream application sources, kept unchanged in the fork unless upstream itself changes them |

History: PR #1 added Docker and CasaOS packaging; PR #2 introduced locally hosted graphics (pizza icon and background) and the build-time branding patch; PR #4 introduced `X.Y.Z-lw.N` image versioning. The December 2026 review and its fixes are tracked in [CORRECTIVE-PLAN.md](CORRECTIVE-PLAN.md).

## 3. Docker design decisions

- Base image: `python:3.11-slim-bookworm`. Debian Slim uses glibc, which is compatible with precompiled Python wheels, particularly for `curl_cffi` and `lxml`. Alpine might be smaller in isolation, but could require compilation and musl-specific workarounds; distroless would make Tesseract integration more complex.
- `apt-get install --no-install-recommends tesseract-ocr ca-certificates`: the project needs the Tesseract executable; `libtesseract-dev` development headers are not needed at runtime when using `pytesseract`.
- Install with `pip install -r requirements.txt pytesseract` without a persistent pip cache.
- Copy `requirements.txt` before the rest of the sources to improve dependency-layer cache reuse.
- Application port: 8080. The application reads its listening port from `General.PORT` in `config.json`; the `PORT` environment variable overrides it (internally stored as `PORT_ENV`). If you change the port, change the container port in the Compose file accordingly.
- `config.json` is read once at startup: restart the container after editing it.
- The Docker Buildx workflow targets `linux/amd64` only. No ARM64 build is configured.
- Publishing a new `latest` image to GHCR does **not** update an already-running container. A pull and recreation through CasaOS or a dedicated updater are required.

## 4. Persistent configuration and first startup

The upstream application reads `/app/config.json`. To preserve this interface without overwriting application code or requiring the host file to be created manually:

1. The Dockerfile copies the original default configuration to `/app/defaults/config.json`.
2. It removes `/app/config.json` and creates the **symbolic link** `/app/config.json -> /app/data/config.json`.
3. Compose bind-mounts `/DATA/AppData/mammamia` onto `/app/data` without mounting over `/app`, which contains the application sources.
4. The entrypoint creates `/app/data/config.json` from the default **only if it does not already exist**, then runs `python run.py`.
5. Image updates preserve the host's configuration. New upstream settings are **not** automatically merged into an existing configuration; if upstream changes the JSON schema, compare the default file and migrate settings manually.

The entrypoint aborts startup if `/app/data/config.json` is a directory, making an otherwise confusing error explicit.

**Why a directory bind mount?** Mounting the entire host directory as `/DATA/AppData/mammamia:/app` would hide the source code bundled in the image, preventing startup. Bind-mounting an individual *nonexistent file* can instead cause Docker to create a directory at that path, which also fails. Therefore the deployment mounts a dedicated data directory.

## 5. CasaOS integration

`compose.casaos.yml` specifies:

- Compose project `name: mammamia`, service `services.mammamia`, explicit `container_name: mammamia`, and image `ghcr.io/lightwalker01/mammamia:latest`.
- Explicit app identifier: `x-casaos.store_app_id: lightwalker01-mammamia`. Visible app name: `MammaMia`; architecture: `amd64`; port: 8080; launch path: `/configure`.
- CasaOS icon and thumbnail use the PNG stored in the **GitHub fork** (CasaOS cannot rely on the URL of a local instance that is not known at import time). Internal web images, by contrast, are served by the **container**.
- `TMDB_KEY`: set a valid value in CasaOS rather than committing it to the repository. The `TZ` environment variable is set to `Europe/Rome`.
- `restart: unless-stopped`, `init: true`, `no-new-privileges:true`, and `json-file` log rotation (10 MiB × 3 files).
- Persistent data: `/DATA/AppData/mammamia/config.json`. The actual location of the imported Compose file depends on the CasaOS release and import procedure. `/var/lib/casaos/apps/...` is common, but the exact directory name is not guaranteed by `store_app_id` alone.

The CasaOS host does not need a Git checkout. For anonymous pulls, make the GHCR package public in GitHub Packages; a private package requires Docker authentication.

## 6. Self-hosted graphics and build-time patching

External upstream image URLs:

- Pizza icon: `https://creazilla-store.fra1.digitaloceanspaces.com/emojis/49647/pizza-emoji-clipart-md.png` (now returns `AccessDenied`).
- Background: `https://i.postimg.cc/ry3p76HY/italian-seamless-free-vector-pattern3.png`.

PR #2 preserves these images under `docker-assets`. The user-supplied original 800×800 background was downsampled to 256×256 and quantized to a three-color palette to keep the repository and container compact. The artwork is the original pattern, although resolution and some tonal detail are reduced.

After `COPY . ./`, `Dockerfile.ghcr` runs `python3 /app/docker-assets/patch_branding.py`. This modifies **only the files copied into the Docker image**, and never commits modifications to the upstream application sources:

- `static/static.py` and `static/configure.py`: replace the pizza URL with `/icon.png`, the background URL with `/background.png`, and the favicon content type with `image/png`.
- `static/uprot.html`: apply the same URL replacements to the CAPTCHA page.
- `run.py`: add the FastAPI endpoints `/icon.png` and `/background.png` using `FileResponse`.
- Stremio manifest: set the `logo` field to an absolute URL pointing at the **requesting instance**, built from its protocol/hostname and applicable reverse-proxy forwarding headers. Example values: `http://192.168.1.20:8080/icon.png` or `https://mammamia.example.com/icon.png`.
- CasaOS still uses the GitHub Raw URL for `docker-assets/pizza.png`.
- The patch requires every expected anchor: the external icon, background and favicon references in each template, plus the FastAPI response import, `/configure` route, manifest function and default logo in `run.py`. A final check fails the build if any `creazilla` or `postimg` reference survives. Incompatible upstream changes therefore make the build fail rather than silently producing a partially patched image.

**Reverse-proxy trust:** ensure forwarded host and protocol headers are set or sanitized by a trusted reverse proxy, rather than blindly accepting arbitrary values from Internet clients. Stremio can load `/icon.png` only when it can reach the instance; an IP address on a private LAN will not work outside that LAN.

The patch deliberately affects presentation and the manifest only; it does not change streaming providers or stream extraction behavior.

## 7. Upstream synchronization

The sole automated upstream source is [`UrloMythus/MammaMia`](https://github.com/UrloMythus/MammaMia). Other forks are not configured as synchronization sources; potentially useful changes from elsewhere may be evaluated and imported individually, but they do not replace the official upstream.

The `sync-upstream.yml` workflow checks upstream every day using cron `23 3 * * *` (nominally 03:23 UTC; GitHub may delay scheduled runs by several hours), and can also be started manually with `workflow_dispatch`. A daily check does **not** imply a daily merge: the workflow integrates changes only when upstream has commits not yet present in the local `main`. If there are no new commits, the branch is left unchanged. The publishing workflow is also triggered by every successful `workflow_run`, including a no-change synchronization check; in that case it finds that `sha-<revision>` already exists in GHCR and publishes nothing.

In essence it performs:

```sh
git fetch upstream main
git merge --no-edit upstream/main
git push origin HEAD:main  # only when the merge adds commits
```

It does not run `git reset --hard` or `git push --force`. If upstream disappears or merging creates a conflict, the workflow fails and leaves the fork's remote `main` untouched. Fork-specific files are not intentionally deleted, although conflicts remain possible if upstream later introduces files at the same paths.

**Expected conflict:** upstream still contains `.github/workflows/sync-build.yml` and `.github/workflows/update_domains.yml`, which this fork deleted. If upstream edits either file, the merge stops with a modify/delete conflict. Resolve it in a branch/PR by keeping the files deleted (`git rm` them), then merge. In addition, `GITHUB_TOKEN` cannot push commits that add or change workflow files, so any upstream change under `.github/workflows/` must be integrated manually.

**Backup limitation:** a GitHub fork is not an independent off-site backup. To guard against the fork itself being deleted or removed, periodically run `git clone --mirror` to a separate provider or private backup. If upstream disappears but the fork survives, images can still be built using the copy of the code retained in the fork.

The previous inherited `sync-build.yml` workflow, which force-reset the branch and published to a third party's Docker Hub, and `update_domains.yml` were removed in PR #1. Domain updates can be managed via the container's persistent `config.json`; upstream's `/update` endpoint calls an external service and may modify this file.

## 8. GHCR build and publishing pipeline

`publish-ghcr.yml` runs on:

- Push to `main`: build and publish the image.
- Pull request targeting `main`: **build without publishing**, to check dependency installation (no smoke tests are configured).
- `workflow_dispatch`: manual build; publishes only when run on `main`. Optional input `force` rebuilds and republishes a commit that is already published (for example, to pick up base-image security updates).
- Successful `workflow_run` event after an upstream sync: build and publish `main` if it changed.

Before building on `main`, the workflow checks whether `sha-<revision>` already exists in GHCR; if so it skips the build (unless `force` is set). This keeps published tags stable: the same commit is not rebuilt and republished every day.

The last trigger matters because a push performed using `GITHUB_TOKEN` does not necessarily start another workflow via `push`. Permissions are least-privilege: `contents: read` by default, `packages: write` for the build job, `contents: write` only for the separate `tag` job. The build job logs into GHCR with `GITHUB_TOKEN`, uses `docker/build-push-action`, and caches build layers with `type=gha`.

Image tags published on successful builds from `main`:

- `ghcr.io/lightwalker01/mammamia:latest`: mutable pointer to the most recently published image.
- `ghcr.io/lightwalker01/mammamia:sha-<12-character-revision>`: commit-specific reference, not re-published once it exists (unless a forced rebuild is requested), useful for identifying or rolling back to a build while the registry retains it.
- `ghcr.io/lightwalker01/mammamia:X.Y.Z-lw.N`: versioned release tag, where `X.Y.Z` is read from `MANIFEST.version` in upstream `run.py`, and `N` is the fork revision counter for that upstream version.

The current upstream manifest declares `2.0.0`, so the first versioned image is `2.0.0-lw.0`. The `v2.2.0` text shown in the configuration interface is not used as the Docker version source; the Stremio manifest field is the agreed reference.

Git tags in this repository (for example, `2.0.0-lw.0`) are the source of truth for the counter:

1. The first publication for an upstream version starts at `N=0`.
2. A new commit on `main` with the same upstream manifest version receives the next available counter.
3. When the upstream manifest version changes, counting starts at `0` for that new version.
4. If the same commit is built again, the workflow reuses the version tag already pointing to that commit; it does not consume another counter.
5. Pull-request builds and manual builds from a non-`main` ref build the image without publishing it and without creating Git tags.

The workflow reads only the `version` value from the `MANIFEST` assignment in `run.py`; it does not evaluate the other manifest fields. It validates the value as `X.Y.Z` and computes the tag; the image is published first, and only after a successful push does the separate `tag` job create and push the lightweight Git tag. A failed build therefore leaves no orphan Git tag.

The versioned tag is a Semantic Versioning prerelease identifier (`-lw.N`). WUD-specific detection and comparison behavior is not part of this implementation's acceptance criteria. The mutable `latest` tag does not automatically update already-running containers; CasaOS or an updater must pull and recreate the container.

The workflow publishes to an Internet-accessible registry but never bakes the TMDB API key into the image.

## 9. Rebuilding the entire setup from scratch

Prerequisites: a GitHub account with the fork/source history, enabled GitHub Actions, `contents: write` permissions for synchronization and version tags and `packages: write` for GHCR, a `linux/amd64` CasaOS host running Docker, and a TMDB API key.

1. Fork `UrloMythus/MammaMia`, or restore the source and Git history from a backup.
2. Add all packaging files listed in section 2, copying them from this fork or its commits. Do not permanently rewrite the upstream `run.py` or `static/` files.
3. Enable GitHub Actions. Trigger the publish workflow on `main`; check that the Actions build succeeds and creates a GHCR package.
4. Make the package public if CasaOS will perform anonymous pulls.
5. Import `compose.casaos.yml` into CasaOS, set a real `TMDB_KEY` value, and confirm host port 8080 is available. Change the **published** host port if required.
6. Start the container and check `/configure`, `/icon.png`, `/background.png`, and the manifest URL generated by `/configure` (`/<base64-config>/manifest.json`). Do not use the bare `/manifest.json`: upstream currently answers it with HTTP 500 (see section 11).
7. Verify that `/DATA/AppData/mammamia/config.json` was created automatically; back it up.
8. After future image updates, pull the new image and recreate the container while preserving the bind mount. Use the CasaOS UI or run `docker compose pull && docker compose up -d` from the directory holding the applicable Compose file.

## 10. Diagnostics and troubleshooting

```sh
docker ps --filter name=mammamia
docker logs --tail=100 mammamia
docker inspect mammamia --format '{{ .Config.Image }}'
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://YOUR_SERVER_IP:8080/icon.png
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://YOUR_SERVER_IP:8080/background.png
```

Use GET requests as above: these FastAPI routes do not accept HEAD, so `curl -I` always returns 405.

- **CasaOS icon is missing:** verify the GitHub Raw URL and CasaOS UI cache. Refreshing or reimporting Compose metadata, or clearing the relevant cache, may be required.
- **Web icon is missing:** request `/icon.png` in a client browser and inspect the browser's network errors; also check that the running container uses the updated image.
- **Configuration is missing:** inspect bind-mount permissions and the entrypoint logs.
- **Configuration edits have no effect:** restart the container; `config.json` is read only at startup.
- **Live TV or Realtime catalog disappeared:** restart the container (upstream issue, see section 11).
- **Synchronization fails:** review the GitHub Actions log and resolve any fork-side merge conflict manually, without rewriting history.
- **Build fails:** examine changed upstream file layout, updated Python dependencies, and changes to the branding script's anchor text.
- **Manifest contains the wrong URL:** inspect Host, `X-Forwarded-Proto`, `X-Forwarded-Host`, and the reverse-proxy setup.
- **CasaOS cannot pull the package:** inspect GHCR visibility and Docker authentication.

## 11. Security decisions and limitations

- The packaging does not make the service offline. Metadata providers, EPG services, TV-channel images, streaming providers, and video streams can still contact external websites.
- There are no additional databases or data volumes. The configuration file is the only persisted resource under the current application design.
- If the service must be accessible from the Internet, use a correctly configured HTTPS reverse proxy. Assess the security implications of the upstream `/update` endpoint before exposing it publicly.
- Automatically building upstream commits requires trust in maintainers and dependencies. Updates can change behavior or break functionality. Monitor GitHub Actions results and keep SHA-tagged images for rollback.
- Verify the original asset licenses before redistributing images retrieved from archives. Their presence in upstream or on Wayback Machine does not prove that redistribution is permitted.
- Known upstream issues, documented but not patched by this fork: (1) the bare `/manifest.json` redirects to a non-base64 configuration and returns HTTP 500; (2) `addon_manifest` uses a shallow `MANIFEST.copy()`, so a single manifest request without Live TV or Realtime removes those catalogs for every later request until the container restarts.
- CI compiles the image but does not launch it. Smoke testing was intentionally excluded: the owner performs manual verification on CasaOS.

## 12. References

- [Upstream repository](https://github.com/UrloMythus/MammaMia)
- [Container packaging fork](https://github.com/lightwalker01/MammaMia)
- [GHCR packages](https://github.com/lightwalker01?tab=packages)
- [PR #1](https://github.com/lightwalker01/MammaMia/pull/1) — Docker/CasaOS infrastructure
- [PR #2](https://github.com/lightwalker01/MammaMia/pull/2) — locally hosted graphics
- [PR #4](https://github.com/lightwalker01/MammaMia/pull/4) — `X.Y.Z-lw.N` image versioning
- [Corrective plan (December 2026)](CORRECTIVE-PLAN.md)
- [CasaOS AppManagement source](https://github.com/IceWhaleTech/CasaOS-AppManagement)
- [Docker Compose file reference](https://docs.docker.com/reference/compose-file/)
