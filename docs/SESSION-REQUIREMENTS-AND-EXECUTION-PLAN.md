# MammaMia self-hosting fork — requirements, specifications and execution plan

> **Purpose:** preserve the requirements, design decisions, implementation plan, delivered changes, operating procedures, and known limitations from the self-hosting work. This document is intended to make the work understandable and reproducible without the original conversation.
>
> **Repository:** https://github.com/lightwalker01/MammaMia  
> **Upstream:** https://github.com/UrloMythus/MammaMia  
> **Last checked:** 8 December 2026  
> **Scope:** Docker packaging, CasaOS deployment, upstream synchronization, GHCR publishing, locally served branding assets, repository protection.

---

## 1. Executive summary

This repository is an **unofficial packaging and container-publishing fork** of the MammaMia Stremio add-on. Its purpose is deliberately narrow:

1. Retain a copy of upstream source code in the fork.
2. Periodically merge upstream changes without force-pushing or discarding fork-specific packaging files.
3. Build a minimal, self-hostable Docker image for **Linux AMD64 only**.
4. Publish rolling and revision-specific images to GitHub Container Registry (GHCR).
5. Provide a CasaOS-compatible Compose definition.
6. Keep upstream application source files unchanged in Git wherever possible.
7. Serve the pizza icon and Italian-pattern background from the container itself instead of relying on third-party image hosts at runtime.
8. Document the complete design and recovery process.

This is **not** a feature-development fork or a replacement for the upstream project. Application functionality, provider integrations, and application credits remain upstream's responsibility.

At the time this document was prepared, main pointed to commit **066ead3f3a509bcb77d2ea3f1eeea58f1b8d2df3**.

The two foundational pull requests were merged:

- [PR #1 — Publish minimal AMD64 Docker image to GHCR with safe upstream sync](https://github.com/lightwalker01/MammaMia/pull/1), merge commit 2f72c95835de9932aff0f32ccfc468715b093ee8.
- [PR #2 — Self-host original pizza icon and background; document Docker/CasaOS architecture](https://github.com/lightwalker01/MammaMia/pull/2), merge commit 066ead3f3a509bcb77d2ea3f1eeea58f1b8d2df3.

This document complements [Docker & CasaOS technical architecture](DOCKER-CASAOS-ARCHITECTURE.md), which describes implementation files and deployment details. Here the emphasis is on requirements, rationale, session decisions, execution sequence, and operational policy.

## 2. Original requirements and user needs

### 2.1 Self-hosting on CasaOS

- The target host runs CasaOS with Docker underneath.
- Installation should use a ready-to-import Compose YAML; the CasaOS host must not need a local source checkout.
- The image must be pulled from a registry, not built locally on the NAS.
- Application configuration must survive container recreation and image updates.
- The initial configuration file must be created automatically. The user must not need to copy it manually from inside the image.
- CasaOS metadata should identify the application consistently.

### 2.2 Registry distribution and updates

- Publish the image as ghcr.io/lightwalker01/mammamia.
- Provide latest and immutable revision-specific tags.
- Build and publish automatically after changes to main.
- Build pull requests for validation without publishing their images.
- Support manual workflow execution.
- Rebuild after a successful scheduled upstream synchronization.
- Make clear that publishing a new image does not replace an already-running CasaOS container. The host must pull and recreate the container unless a separate updater is configured.

### 2.3 Upstream continuity

A key concern was that upstream might become unavailable or stop accepting changes. The fork must retain its own source history and remain buildable from the source already present in the fork.

The synchronization process must:
- fetch upstream main;
- merge it into the fork's main;
- preserve fork-specific packaging files;
- never use git reset --hard to replace the fork branch;
- never use git push --force;
- stop and report merge conflicts instead of silently discarding either side.

A GitHub fork is not an independent backup. A separate mirror or backup outside the GitHub repository is recommended if recovery from deletion of the fork itself matters.

### 2.4 Platform and image size

- ARM support is not required.
- Build only for linux/amd64.
- Prefer a lightweight Linux base while preserving compatibility with Python dependencies that use native or precompiled components.
- Avoid unnecessary runtime services, databases, and volumes.

### 2.5 Branding assets and network independence

Two image resources previously depended on external URLs:
- the pizza icon hosted on Creazilla, which returned AccessDenied;
- the Italian-pattern background hosted on Postimg.

The user recovered the pizza icon through the Wayback Machine and supplied the original background image. Both assets should be stored in the repository and included in the Docker image.

The web UI and Stremio manifest should use assets served by the running MammaMia instance. CasaOS metadata is a separate case: at import time CasaOS does not know the future LAN address or hostname of the running instance, so its icon and thumbnail use the GitHub Raw URL for the image stored in this repository.

This requirement concerns the application's general interface graphics only. It does **not** mean MammaMia operates offline. Metadata providers, streaming providers, EPG services, CAPTCHA-related services, and video streams may still require external network access.

### 2.6 Maintainability

- Keep upstream application source files unmodified in Git for clean synchronization.
- Put packaging-specific modifications in a dedicated script executed during image construction.
- Make the repository understandable and recoverable by a future maintainer.
- Document not only what was done, but why it was done and how to reproduce it.

## 3. Scope boundaries and non-goals

Included:
- Docker packaging and CasaOS Compose metadata;
- persistent configuration initialization;
- AMD64 image builds and GHCR publishing;
- upstream source synchronization;
- build-time branding patching;
- repository and workflow documentation.

Not included:
- changing provider logic, stream extraction, catalogs, or application features;
- permanently rewriting upstream Python or frontend files in the fork;
- ARM64 support;
- converting the application into an offline service;
- adding a database or another persistent data store;
- automatically updating a running CasaOS container after an image is published;
- runtime smoke tests as part of PR #2. The owner explicitly chose to test the container manually after deployment on CasaOS.

## 4. Architecture at a glance

    Upstream UrloMythus/MammaMia main
        |
        | scheduled or manual fetch + merge
        v
    Fork lightwalker01/MammaMia main
        |
        | push to main OR successful sync workflow
        v
    GitHub Actions / Docker Buildx
        |
        | linux/amd64 image
        v
    GHCR: ghcr.io/lightwalker01/mammamia
        |
        | pull and recreate
        v
    CasaOS / Docker host
        |
        +---- bind mount /DATA/AppData/mammamia -> /app/data
        |
        +---- MammaMia application
                 |
                 +---- /icon.png
                 +---- /background.png
                 +---- manifest logo points to this instance

The GitHub repository is the source of truth for the packaged image. The CasaOS host needs the Compose definition for deployment and access to GHCR; it does not need a local Git checkout.

## 5. Repository layout and responsibility

| Path | Responsibility |
|---|---|
| Dockerfile.ghcr | AMD64 image, runtime packages, Python dependencies, build-time patch, default config, and symlink |
| Dockerfile.ghcr.dockerignore | Docker build-context exclusions specific to this Dockerfile |
| docker-entrypoint.sh | Initializes persistent configuration on first startup and launches the application |
| docker-assets/patch_branding.py | Patches branding references and application routes inside the image build |
| docker-assets/pizza.png | Pizza icon recovered by the user from an archived source |
| docker-assets/background.png | Optimized derivative of the user-supplied original Italian-pattern background |
| compose.casaos.yml | CasaOS-compatible Compose file and application metadata |
| .github/workflows/sync-upstream.yml | Scheduled/manual upstream fetch and merge |
| .github/workflows/publish-ghcr.yml | PR build checks and GHCR build/publish pipeline |
| README.md | Explains the fork's limited purpose and links to deployment/technical documentation |
| docs/DOCKER-CASAOS-ARCHITECTURE.md | Detailed Docker/CasaOS implementation and deployment reference |
| docs/SESSION-REQUIREMENTS-AND-EXECUTION-PLAN.md | This requirements, decisions, and execution record |

Application files such as run.py, static/*, and Src/* are upstream-owned source. The build-time patch changes copies of these files inside the image layer, not the tracked source files in the fork.

## 6. Docker image specification

### 6.1 Base image

The current Dockerfile uses python:3.11-slim-bookworm. This compact Debian-based Python runtime was selected because Debian uses glibc, generally compatible with precompiled Python wheels used by dependencies such as curl_cffi and lxml.

Alpine was considered but not selected. Its musl-based environment can require compatibility work or compilation for some Python packages. A distroless image was also not selected because the application requires Tesseract and a straightforward Python runtime.

### 6.2 Runtime packages and Python dependencies

The Dockerfile installs tesseract-ocr and ca-certificates using apt-get with --no-install-recommends. It then installs the upstream requirements plus pytesseract using pip with --no-cache-dir.

Tesseract is required by the application's OCR-related functionality. The runtime package is installed; development headers are not deliberately added.

The requirements file is copied before the rest of the source tree to improve Docker dependency-layer caching.

### 6.3 Architecture, port, and startup

- Target platform: linux/amd64.
- Container port: 8080.
- Entrypoint: /bin/sh /app/docker-entrypoint.sh.
- Default command: python run.py.
- Python bytecode generation is disabled and Python output is unbuffered.

No ARM image is configured or promised.

## 7. Persistent configuration design

The application expects its configuration at /app/config.json. The user wanted this file persisted on the CasaOS host without having to copy it manually from the image.

The implementation uses a directory bind mount and a symbolic link:

1. During image build, the original configuration is copied to /app/defaults/config.json.
2. The image removes the original /app/config.json path and creates the symlink /app/config.json -> /app/data/config.json.
3. Compose mounts the host directory /DATA/AppData/mammamia at /app/data.
4. At startup, the entrypoint creates /app/data/config.json from the image default only if the file is absent.
5. The application continues to access its expected /app/config.json path, transparently reaching the persistent host file.

The entrypoint refuses to start if /app/data/config.json exists as a directory rather than a file.

### Why not mount the host directory on /app?

Mounting /DATA/AppData/mammamia:/app would hide the application source code and runtime files bundled into the image. Mounting a single file can also be error-prone when the host-side file does not exist yet, because Docker may create a directory at the mount source path. The dedicated /app/data directory avoids both problems.

### Update behavior and configuration migration

The bind-mounted configuration survives image replacement. The entrypoint does not overwrite user settings.

New keys introduced upstream are **not automatically merged** into an existing config.json. If upstream changes the configuration schema, compare the new default configuration with the persistent file and migrate settings deliberately. Back up the host configuration before manual edits or migrations.

## 8. CasaOS Compose specification

The deployment file is compose.casaos.yml.

| Setting | Value |
|---|---|
| Compose project name | mammamia |
| Service name | mammamia |
| Explicit container name | mammamia |
| Image | ghcr.io/lightwalker01/mammamia:latest |
| Platform | linux/amd64 |
| Published/container port | 8080:8080/tcp |
| Persistent host directory | /DATA/AppData/mammamia |
| Container data directory | /app/data |
| Time zone | Europe/Rome |
| CasaOS store app ID | lightwalker01-mammamia |
| Application launch path | /configure (CasaOS metadata) |

The Compose file includes CasaOS metadata for title, description, author/developer attribution, architecture, category, icon, thumbnail, ports, volumes, environment variables, and pre-install guidance.

### Required deployment input

The TMDB_KEY environment variable must be populated with a valid TMDB API key. The placeholder CHANGE_ME_TMDB_KEY must be replaced in the CasaOS installation configuration. Do not commit private API keys or credentials to the public repository.

The GHCR package must be public for anonymous pulls. If private, the Docker host needs valid registry authentication.

### CasaOS icon versus in-app icon

CasaOS's icon and thumbnail use the GitHub Raw URL:

https://raw.githubusercontent.com/lightwalker01/MammaMia/main/docker-assets/pizza.png

This is intentional. A CasaOS catalog definition cannot assume the future LAN IP, DNS name, or reverse-proxy hostname of an individual installation.

The running web application instead serves the icon locally at /icon.png and the background at /background.png.

The exact filesystem location where CasaOS stores an imported Compose definition can vary by CasaOS version and import method. The app ID is explicit, but should not be treated as a guarantee of a particular host-side YAML filename.

## 9. Local branding assets and build-time patch

### 9.1 Asset provenance

The original external pizza icon URL was:

https://creazilla-store.fra1.digitaloceanspaces.com/emojis/49647/pizza-emoji-clipart-md.png

It returned AccessDenied. The user found and supplied an archived copy through the Wayback Machine. The resulting asset is stored as docker-assets/pizza.png.

The original external background URL was:

https://i.postimg.cc/ry3p76HY/italian-seamless-free-vector-pattern3.png

The user supplied the original 800×800 background image. To reduce repository and image size, the committed PNG is a 256×256 derivative using a three-color palette. It preserves the original pattern artwork, but not the original resolution or all tonal detail.

The availability of an asset in an archive does not, by itself, establish permission to redistribute it. Asset licensing should be checked independently.

### 9.2 Why patch during the image build?

A permanent edit to upstream files such as run.py or static/* would create recurring conflicts when upstream synchronization imports new versions of those files.

Instead, docker-assets/patch_branding.py runs from Dockerfile.ghcr after the source tree is copied into the image. It edits only the build filesystem. The tracked upstream source remains clean in Git.

The script currently:
- replaces the external icon URL with /icon.png in relevant static Python/HTML files;
- replaces the external background URL with /background.png;
- corrects the favicon content type to image/png;
- adds FastAPI FileResponse routes for /icon.png and /background.png;
- changes the manifest helper signature to receive the request;
- sets the manifest logo to an absolute URL derived from the request scheme and host, using forwarded protocol/host headers when present.

The script checks expected upstream code anchors and raises an error if they are missing. If upstream restructures relevant code, the image build should fail visibly rather than silently omit local-asset behavior.

### 9.3 Reverse proxy considerations

The manifest URL uses the incoming request's scheme and host, with X-Forwarded-Proto and X-Forwarded-Host considered when supplied.

A reverse proxy should set and sanitize these headers. Do not blindly trust arbitrary forwarded headers from untrusted Internet clients. If the proxy does not forward the correct public hostname and protocol, the manifest may advertise an internal or incorrect asset URL.

The client requesting the Stremio manifest must be able to reach the URL advertised by the manifest. A private LAN IP is not reachable by a client outside that LAN unless suitable routing, VPN, or reverse-proxy access exists.

## 10. Upstream synchronization workflow

Workflow file: .github/workflows/sync-upstream.yml.

### 10.1 Triggers

- Scheduled daily at 03:23 UTC using cron 23 3 * * *.
- Manual execution through workflow_dispatch.

### 10.2 Permissions and synchronization strategy

The workflow declares contents: write. It checks out the fork's main with full history, configures the GitHub Actions bot identity, adds the upstream remote, fetches upstream main, and merges it into the checked-out fork branch.

The essential Git operations are:

    git remote add upstream https://github.com/UrloMythus/MammaMia.git
    git fetch upstream main
    git merge --no-edit upstream/main
    git push origin HEAD:main

The push is made only if the merge produces a new commit compared with origin/main.

There is no git reset --hard and no force push. A merge conflict causes the workflow to fail. The fork's remote main is not overwritten by a failed local merge.

### 10.3 Workflow permissions and branch protection compatibility

This workflow pushes directly to main. Therefore, branch rules that require all changes to arrive through pull requests would block the current synchronization process unless a carefully scoped bypass or a different sync design is introduced.

The user later enabled basic protection recommendations for main: block force pushes and restrict deletions, while leaving required pull requests and required status checks disabled. This was chosen to protect the branch without disrupting the direct non-force synchronization push.

The exact active ruleset configuration was not independently re-read after the user applied it. Treat the settings described here as the intended configuration, not as an independently verified live snapshot.

### 10.4 Upstream disappearance and conflict handling

If upstream becomes unavailable, the scheduled sync may fail, but the fork retains its last successfully synchronized source tree and can still be used to build an image from that retained source.

If a merge conflict occurs, inspect the Actions log and resolve it deliberately. Do not solve conflicts by resetting the fork to upstream, because doing so could remove packaging files.

### 10.5 Backup recommendation

A GitHub fork is not an independent backup. For stronger disaster recovery, periodically mirror the repository to another provider or storage location, for example:

    git clone --mirror https://github.com/lightwalker01/MammaMia.git

Store that mirror somewhere separate from the GitHub account and repository.

## 11. GHCR build and publishing workflow

Workflow file: .github/workflows/publish-ghcr.yml.

### 11.1 Triggers

- Push to main: build and publish.
- Pull request targeting main: build only; do not publish.
- Manual workflow_dispatch: build and publish.
- Successful completion of the Sync upstream sources workflow: build and publish the synchronized main.

The workflow_run trigger is important because a push performed using the repository's GITHUB_TOKEN does not necessarily trigger another workflow through the ordinary push event.

### 11.2 Permissions

The workflow declares contents: read and packages: write. It uses GITHUB_TOKEN to authenticate to GHCR. The publishing job is skipped for pull-request events, so PR builds validate the Docker build without publishing an image.

### 11.3 Image tags and platform

The workflow builds using Docker Buildx and targets linux/amd64 only.

It publishes:
- ghcr.io/lightwalker01/mammamia:latest
- ghcr.io/lightwalker01/mammamia:sha-<12-character-revision>

The SHA-specific tag makes it possible to refer to a particular build, provided the package/tag remains available. The latest tag is mutable.

### 11.4 Image publishing is not deployment

A successful GHCR workflow only publishes an image to the registry. It does not remotely pull or recreate the container on CasaOS.

To deploy a new version:
1. Pull the updated image in CasaOS or with Docker Compose.
2. Recreate/redeploy the service while retaining the same host bind mount.
3. Verify that the application starts and the persistent configuration remains present.

Do not delete /DATA/AppData/mammamia during an ordinary image update.

## 12. Repository protection and branch management

During this work GitHub displayed a repository security/protection warning. The repository rulesets endpoint was checked and returned an empty list at that point. The branch-protection endpoint could not be inspected through the connected integration because GitHub returned a permissions error. Therefore, the original warning's exact cause was not conclusively established from the integration.

The recommended initial protection was intentionally conservative:

- Create a branch ruleset targeting main.
- Set enforcement to Active.
- Enable Block force pushes.
- Enable Restrict deletions.
- Leave Require a pull request before merging disabled while the sync workflow pushes directly to main.
- Leave Require status checks to pass disabled until the sync/publish workflows are redesigned to satisfy the required checks.
- Leave Require linear history disabled because the sync process uses merge commits.

The user reported applying these recommendations. The live configuration was not independently verified afterwards.

### Future hardening option

A stronger design would change synchronization to:
1. fetch upstream;
2. create/update a dedicated synchronization branch;
3. open a pull request from that branch into main;
4. run the Docker build as a required check;
5. merge automatically only if checks pass and policy permits, or wait for manual approval.

That architecture would make it possible to require PRs and CI checks on main without granting the sync workflow a direct-push bypass. It is **not** the current implementation and should be treated as a future enhancement.

### Branch cleanup

After a PR is merged, its head branch can be deleted. A squash merge leaves the changes and resulting commit in the target branch, and the PR remains visible in GitHub history. Deleting the source branch does not delete merged changes from main.

The two historical work branches were:
- chore/ghcr-amd64-selfhosting (PR #1);
- fix/selfhost-static-assets (PR #2).

The user was advised to delete them and optionally enable GitHub's Automatically delete head branches setting. Whether those branches were actually deleted was not confirmed in the repository state inspected for this document. Never delete main.

## 13. Historical execution plan and delivered milestones

### Phase A — Establish the packaging fork

**Need:** install the application on CasaOS without building from source on the NAS.

**Plan:** fork upstream; add a dedicated AMD64 Dockerfile; add a startup entrypoint for configuration initialization; add a CasaOS Compose file; add GitHub Actions workflows for source synchronization and GHCR publishing; explain the fork's purpose in README.

**Delivered:** PR #1 was merged. It introduced Docker/CasaOS packaging and automated workflows.

### Phase B — Resolve persistent configuration behavior

**Need:** make the default configuration available automatically while keeping user settings outside the replaceable container.

**Decision:** preserve the application's expected /app/config.json path through a symlink to a file in a bind-mounted directory. Initialize the host-side file only on first run.

**Delivered:** Dockerfile, entrypoint, and Compose bind mount implement this design.

### Phase C — Restore branding assets and remove runtime image-host dependency

**Need:** the external pizza image host returned AccessDenied, and the user wanted the in-app icon, background, and Stremio manifest logo served locally.

**Plan:** recover the original icon and background; commit the assets to the fork; patch the application only during Docker image construction; add local image endpoints; derive the manifest logo URL from the current request; keep CasaOS's static catalog icon on the GitHub Raw URL.

**Delivered:** PR #2 added the assets and build-time patch. The background was optimized to 256×256 with a three-color palette.

### Phase D — Preserve implementation knowledge

**Need:** ensure the system could be rebuilt without relying on the original conversation.

**Delivered:** docs/DOCKER-CASAOS-ARCHITECTURE.md, linked from README.

### Phase E — Translate the technical document

**Need:** make the technical documentation accessible in English.

**Delivered:** the architecture document was translated into English before PR #2 was merged.

### Phase F — Merge and publish

- PR #2 was squash-merged into main.
- Merge commit: 066ead3f3a509bcb77d2ea3f1eeea58f1b8d2df3.
- The merge triggered the GHCR publishing workflow. At the time of the last session check, the workflow run was still in progress; this document does not claim that particular run completed successfully.
- The owner planned to perform runtime verification manually on CasaOS; no smoke test was added to the PR.

### Phase G — Repository protection

**Need:** respond to GitHub's warning that the repository was not sufficiently protected.

**Decision:** apply basic main protections (block force pushes and restrict deletion) without enabling required PRs or checks that would block the current direct-push sync workflow.

**Status:** the user reported applying the recommendations. Live settings were not independently verified.

## 14. Reconstructing the project from scratch

### 14.1 Prerequisites

- GitHub account with permission to administer the fork.
- Fork source history or a backup.
- GitHub Actions enabled.
- Workflow permissions that allow the sync workflow to write repository contents and the publish workflow to write packages.
- Public GHCR package for anonymous CasaOS pulls, or Docker registry credentials on the CasaOS host.
- CasaOS host running Docker on AMD64.
- Valid TMDB API key.
- Domain/reverse proxy only if the add-on should be reachable outside the local network.

### 14.2 Restore or create the fork

1. Fork UrloMythus/MammaMia, or restore the repository and Git history from the independent mirror.
2. Ensure the default branch is main.
3. Preserve upstream source history.
4. Add the packaging files listed in section 5, using the current repository as the implementation reference.
5. Do not permanently patch tracked upstream application files.

### 14.3 Build and publish

1. Enable GitHub Actions.
2. Inspect publish-ghcr.yml and confirm repository/package permissions.
3. Run the workflow manually or push a change to main.
4. Confirm the build uses Dockerfile.ghcr and targets linux/amd64.
5. Confirm that the GHCR package exists and has latest and SHA-specific tags.
6. Set package visibility to Public if CasaOS will pull anonymously.

### 14.4 Deploy on CasaOS

1. Open the Compose import workflow in CasaOS.
2. Import compose.casaos.yml.
3. Replace CHANGE_ME_TMDB_KEY with the actual TMDB API key.
4. Confirm host port 8080 is available or change the published host port if required.
5. Start the service.
6. Confirm the container is named mammamia and uses the AMD64 image.
7. Confirm /DATA/AppData/mammamia/config.json was created automatically.
8. Back up the configuration file.
9. Open the application configuration page at /configure.

### 14.5 Validate local assets and manifest

From a browser or host that can reach the instance, check:

- http://<host>:8080/icon.png
- http://<host>:8080/background.png
- http://<host>:8080/configure
- the Stremio manifest endpoint used by the application.

The manifest may be parameterized or redirected, depending on upstream. Inspect the returned manifest's logo value and verify that it points to the same reachable instance.

If the service is behind a reverse proxy, verify that the proxy supplies the intended host and scheme headers and sanitizes client-supplied forwarded headers.

### 14.6 Verify persistence and update behavior

1. Change a harmless application setting.
2. Recreate the container using the same Compose service and bind mount.
3. Confirm the setting remains present.
4. Pull a newer image and recreate the container.
5. Confirm the configuration remains present and the image is the expected new tag.

Never use destructive cleanup of the AppData directory as part of an ordinary update.

## 15. Troubleshooting reference

| Symptom | Checks |
|---|---|
| CasaOS cannot pull the image | GHCR package visibility; registry login if private; image name/tag; outbound connectivity |
| Container exits immediately | docker logs mammamia; entrypoint output; whether config path is a directory; bind-mount permissions |
| Configuration appears reset or missing | Confirm host path is /DATA/AppData/mammamia; verify /app/data bind mount; do not replace data directory |
| In-app pizza icon missing | Request /icon.png; inspect container image version and browser network errors |
| Background missing | Request /background.png; verify that image contains current branding assets |
| Manifest logo points to wrong host | Inspect Host, X-Forwarded-Host, X-Forwarded-Proto, and reverse-proxy configuration |
| Sync workflow fails | Read Actions logs; check upstream availability and merge conflicts; resolve conflicts without resetting the fork |
| Docker build fails after upstream update | Inspect Python dependency changes and expected source anchors in patch_branding.py |
| GHCR image does not change on CasaOS | Confirm workflow completed; pull image and recreate service; publishing alone does not update a running container |
| CasaOS icon remains stale | Check GitHub Raw asset URL and refresh/reimport metadata if CasaOS caches the old icon |

Useful commands on the Docker host:

    docker ps --filter name=mammamia
    docker logs --tail=100 mammamia
    docker inspect mammamia --format '{{ .Config.Image }}'
    docker inspect mammamia --format '{{ json .Mounts }}'
    curl -I http://127.0.0.1:8080/icon.png
    curl -I http://127.0.0.1:8080/background.png

Some HTTP frameworks may not implement HEAD for every route. If curl -I returns 405, try a normal GET request and discard the response body:

    curl -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/icon.png

## 16. Security, reliability, and operational caveats

1. **Do not commit secrets.** The TMDB key belongs in CasaOS deployment configuration or an appropriately managed secret, not in the public Compose file with a real value.
2. **Limit workflow permissions.** Keep workflow-level permissions explicit and as small as possible. The sync workflow needs content write access; the publishing workflow needs package write access.
3. **Protect the default branch.** Block force pushes and deletion. Do not require PRs while the current sync workflow pushes directly to main, unless the workflow is redesigned or a deliberate scoped bypass is configured.
4. **Trust upstream changes deliberately.** A scheduled merge can introduce new application code and dependency changes. Monitor workflow results and be prepared to stop or revert an unsafe update.
5. **Keep a separate backup.** A fork does not protect against deletion of the GitHub account or repository.
6. **Use HTTPS for public access.** If the add-on is exposed beyond the LAN, use a properly configured HTTPS reverse proxy and review upstream application endpoints before exposing them.
7. **Do not assume the app is offline.** The container serves general branding assets locally, but the application still makes external requests as required by its features.
8. **Check asset redistribution rights.** Recovering an image from an archive does not prove that it is licensed for redistribution.
9. **Keep runtime testing distinct from build testing.** A successful Docker build proves that the image can be assembled; it does not prove that all runtime paths work on the user's CasaOS installation.

## 17. Future improvements (not part of the delivered implementation)

These are optional future tasks, not features that should be assumed to exist today.

- Change upstream synchronization to open a pull request instead of pushing directly to main. This would permit required PR reviews and CI checks on the default branch.
- Make the Docker build a required status check after the synchronization workflow has been adapted to that PR-based process.
- Keep a separate, independently stored Git mirror for disaster recovery.
- Add a documented and tested configuration migration procedure if upstream changes the configuration schema.
- Consider automated deployment/update tooling only if the owner explicitly wants running CasaOS containers to update without manual recreation.
- Add runtime smoke tests only if a suitable test environment and test expectations are agreed. Manual CasaOS validation was the selected approach for the work recorded here.

## 18. References and authoritative implementation files

- [Fork repository](https://github.com/lightwalker01/MammaMia)
- [Upstream repository](https://github.com/UrloMythus/MammaMia)
- [PR #1 — Docker, CasaOS, sync and GHCR](https://github.com/lightwalker01/MammaMia/pull/1)
- [PR #2 — self-hosted branding assets and architecture documentation](https://github.com/lightwalker01/MammaMia/pull/2)
- [Docker/CasaOS technical architecture](DOCKER-CASAOS-ARCHITECTURE.md)
- [CasaOS Compose file](../compose.casaos.yml)
- [Dockerfile](../Dockerfile.ghcr)
- [Entrypoint](../docker-entrypoint.sh)
- [Build-time branding patch](../docker-assets/patch_branding.py)
- [Upstream synchronization workflow](../.github/workflows/sync-upstream.yml)
- [GHCR publishing workflow](../.github/workflows/publish-ghcr.yml)
- [Docker Compose specification](https://docs.docker.com/reference/compose-file/)
- [GitHub Actions workflow permissions](https://docs.github.com/actions/security-guides/automatic-token-authentication)
- [GitHub branch rulesets](https://docs.github.com/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets)

## 19. Final state checklist

- [ ] Fork source history is present and the default branch is main.
- [ ] Upstream remote is https://github.com/UrloMythus/MammaMia.git.
- [ ] Sync workflow fetches and merges upstream without force-pushing.
- [ ] Sync workflow has only the repository permissions it needs.
- [ ] Dockerfile uses the intended Debian Slim Python runtime.
- [ ] Build target is linux/amd64.
- [ ] Tesseract and Python requirements install successfully.
- [ ] Default configuration is copied to /app/defaults/config.json.
- [ ] /app/config.json points to persistent /app/data/config.json.
- [ ] Entrypoint initializes the config only when absent.
- [ ] CasaOS Compose uses app ID lightwalker01-mammamia.
- [ ] CasaOS bind mount maps /DATA/AppData/mammamia to /app/data.
- [ ] A real TMDB key is supplied at deployment, not committed.
- [ ] Pizza icon and background are present under docker-assets/.
- [ ] Build-time patch adds local asset routes and updates manifest logo.
- [ ] Upstream application source files are not permanently patched in Git.
- [ ] PR builds do not publish images.
- [ ] Main-branch and successful-sync builds publish GHCR tags.
- [ ] GHCR package visibility/authentication matches the CasaOS deployment.
- [ ] Main blocks force pushes and deletion.
- [ ] Stronger PR/status-check rules, if enabled later, are compatible with sync.
- [ ] CasaOS runtime and persistence checks are performed after deployment.
- [ ] A separate backup exists if recovery from GitHub repository deletion is required.

**End of document.**
