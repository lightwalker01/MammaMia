"""Rewrite references only in Docker build layer, never in git-tracked upstream files.

Every expected anchor must be found: if upstream changes a template or run.py,
the build fails instead of producing a partially patched image.
"""
import os
from pathlib import Path

ROOT = Path(os.environ.get("APP_ROOT", "/app"))
OLD_ICON = "https://creazilla-store.fra1.digitaloceanspaces.com/emojis/49647/pizza-emoji-clipart-md.png"
OLD_BACKGROUND = "https://i.postimg.cc/ry3p76HY/italian-seamless-free-vector-pattern3.png"
OLD_FAVICON = 'href="/icon.png" type="image/x-icon"'
EXTERNAL_HOSTS = ("creazilla", "postimg")
TEMPLATES = ("static/static.py", "static/configure.py", "static/uprot.html")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


for filename in TEMPLATES:
    path = ROOT / filename
    source = path.read_text(encoding="utf-8")
    for old, new in ((OLD_ICON, "/icon.png"),
                     (OLD_BACKGROUND, "/background.png"),
                     (OLD_FAVICON, 'href="/icon.png" type="image/png"')):
        require(old in source, f"{filename}: expected upstream reference not found: {old}")
        source = source.replace(old, new)
    path.write_text(source, encoding="utf-8")

path = ROOT / "run.py"
source = path.read_text(encoding="utf-8")
import_line = "from fastapi.responses import JSONResponse,RedirectResponse,HTMLResponse"
require(import_line in source, "Cannot locate upstream FastAPI response import")
source = source.replace(import_line, import_line + ",FileResponse", 1)

anchor = "@app.get('/configure',response_class=HTMLResponse)"
require(anchor in source, "Cannot locate configure route")
routes = """@app.get('/icon.png', include_in_schema=False)
def local_icon():
    return FileResponse('/app/docker-assets/pizza.png', media_type='image/png')

@app.get('/background.png', include_in_schema=False)
def local_background():
    return FileResponse('/app/docker-assets/background.png', media_type='image/png')

"""
source = source.replace(anchor, routes + anchor, 1)

anchor = "def addon_manifest(config: str):"
require(anchor in source, "Cannot find upstream addon_manifest signature")
source = source.replace(anchor, "def addon_manifest(config: str, request: Request):", 1)
anchor = "    manifest_copy = MANIFEST.copy()"
require(anchor in source, "Cannot find manifest initialization")
injected = """    # Advertise an icon served by this instance (not an external image host).
    # Strip comma-separated proxy header values to avoid malformed URLs.
    proto = request.headers.get('x-forwarded-proto', request.url.scheme).split(',')[0].strip()
    host = request.headers.get('x-forwarded-host', request.headers.get('host', request.url.netloc)).split(',')[0].strip()
    manifest_copy['logo'] = f"{proto}://{host}/icon.png"
"""
source = source.replace(anchor, anchor + "\n" + injected.rstrip("\n"), 1)
# Prevent a stale external logo URL in the default manifest object as well.
require(OLD_ICON in source, "Cannot find default manifest logo URL")
source = source.replace(OLD_ICON, "/icon.png")
path.write_text(source, encoding="utf-8")

# Final guard: no reference to the old external image hosts may survive.
for filename in TEMPLATES + ("run.py",):
    text = (ROOT / filename).read_text(encoding="utf-8").lower()
    leftovers = [host for host in EXTERNAL_HOSTS if host in text]
    require(not leftovers, f"{filename}: external image host still referenced: {', '.join(leftovers)}")

print("Applied build-only, self-hosted image asset patches")
