#!/usr/bin/env python3
"""A19 WordPress landing page builder (Divi master templates + {{PLACEHOLDERS}}).

Commands:
  placeholders  --template-id ID                     List the placeholders a master template expects
  create        --template-id ID --values FILE.json --title T --slug S [--index] [--parent-id ID] [--schema FILE.json]
                                                     Create a DRAFT page from the template (parent = hub page for
                                                     /service/city/ URLs; schema = JSON-LD printed by the mu-plugin)
  upload-media  --file PATH [--alt TEXT]             Upload an image to the media library, print its URL
  list                                               List pages created by A19
  publish       --page-id ID --confirm               Publish an A19 draft (only after QA + approval)

Requirements:
  * Environment: WP_BASE_URL, WP_USER (Editor role), WP_APP_PASSWORD (application password)
  * The "Astoundz A19 Bridge" mu-plugin (wordpress/mu-plugins/astoundz-a19-bridge.php) installed on the site.
    It exposes the Divi builder flags, Rank Math robots and the A19 marker to the REST API, and adds a
    WP Rocket purge endpoint. Without it, pages won't render as Divi builder pages.

Safety:
  * Only creates new pages, always as drafts, tagged with meta _astoundz_a19 = true.
  * Refuses to publish or modify any page that does not carry the A19 marker.
  * Never edits the template, existing pages, theme, plugins or menus.
No third-party dependencies.
"""
import argparse
import base64
import html
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.request
from typing import Dict, List, Optional, Tuple

PLACEHOLDER_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
DIVI_META_KEYS = ("_et_pb_use_builder", "_et_pb_page_layout", "_et_pb_side_nav", "_et_pb_post_hide_nav")
A19_MARKER = "_astoundz_a19"


# ---------------------------------------------------------------- pure helpers (unit tested)

def find_placeholders(content: str) -> List[str]:
    """Unique placeholder names in order of first appearance."""
    seen: List[str] = []
    for name in PLACEHOLDER_RE.findall(content):
        if name not in seen:
            seen.append(name)
    return seen


def escape_value(key: str, value: str) -> str:
    """Make a value safe inside Divi shortcode content and attributes.

    * HTML-escaped (including quotes), so it can't break attributes or inject markup.
    * Square brackets are encoded, so it can't open or close shortcodes.
    * Keys ending in _URL must be http(s) URLs.
    """
    value = str(value)
    if key.endswith("_URL"):
        if not re.match(r"^https?://", value):
            raise ValueError(f"{key} must be an http(s) URL")
        value = value.replace('"', "%22").replace("[", "%5B").replace("]", "%5D").replace("<", "%3C").replace(">", "%3E")
        return value
    value = html.escape(value, quote=True)
    return value.replace("[", "&#91;").replace("]", "&#93;")


def fill_template(content: str, values: Dict[str, str]) -> Tuple[str, List[str], List[str]]:
    """Replace placeholders. Returns (filled_content, missing_keys, unused_keys)."""
    needed = find_placeholders(content)
    missing = [k for k in needed if k not in values or values[k] in (None, "")]
    unused = [k for k in values if k not in needed]
    if missing:
        return content, missing, unused

    def repl(m: "re.Match") -> str:
        key = m.group(1)
        return escape_value(key, values[key])

    return PLACEHOLDER_RE.sub(repl, content), [], unused


def validate_slug(slug: str) -> str:
    if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", slug):
        raise ValueError("slug must be lowercase letters, numbers and hyphens (e.g. lp-roofing-houston)")
    return slug


# ---------------------------------------------------------------- WordPress REST client

class WP:
    def __init__(self, base: str, user: str, app_password: str):
        self.base = base.rstrip("/")
        token = base64.b64encode(f"{user}:{app_password}".encode()).decode()
        self.headers = {"Authorization": f"Basic {token}", "User-Agent": "astoundz-a19/1.0"}

    def request(self, method: str, path: str, body: Optional[dict] = None,
                raw: Optional[bytes] = None, extra_headers: Optional[dict] = None) -> dict:
        url = f"{self.base}/wp-json{path}"
        headers = dict(self.headers)
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        elif raw is not None:
            data = raw
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode() or "{}")
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:500]
            raise RuntimeError(f"{method} {path} -> HTTP {e.code}: {detail}") from None

    def get_page(self, page_id: int) -> dict:
        return self.request("GET", f"/wp/v2/pages/{page_id}?context=edit")


def client_from_env() -> WP:
    missing = [k for k in ("WP_BASE_URL", "WP_USER", "WP_APP_PASSWORD") if not os.environ.get(k)]
    if missing:
        raise RuntimeError(f"missing environment variables: {', '.join(missing)}")
    return WP(os.environ["WP_BASE_URL"], os.environ["WP_USER"], os.environ["WP_APP_PASSWORD"])


def is_a19_page(page: dict) -> bool:
    return bool((page.get("meta") or {}).get(A19_MARKER))


# ---------------------------------------------------------------- commands

def cmd_placeholders(wp: WP, a) -> int:
    page = wp.get_page(a.template_id)
    names = find_placeholders(page["content"]["raw"])
    print(json.dumps({"template_id": a.template_id, "title": page["title"]["raw"], "placeholders": names}, indent=2))
    if not names:
        print("warning: no {{PLACEHOLDERS}} found. Is this a master template?", file=sys.stderr)
    return 0


def cmd_create(wp: WP, a) -> int:
    slug = validate_slug(a.slug)
    with open(a.values) as f:
        values = json.load(f)
    tpl = wp.get_page(a.template_id)
    filled, missing, unused = fill_template(tpl["content"]["raw"], values)
    if missing:
        print(f"error: missing values for: {', '.join(missing)}", file=sys.stderr)
        return 2
    if unused:
        print(f"warning: values not used by the template: {', '.join(unused)}", file=sys.stderr)

    tpl_meta = tpl.get("meta") or {}
    meta = {k: tpl_meta[k] for k in DIVI_META_KEYS if k in tpl_meta}
    meta.setdefault("_et_pb_use_builder", "on")
    meta[A19_MARKER] = True
    if not a.index:
        meta["rank_math_robots"] = ["noindex", "nofollow"]
    if getattr(a, "schema", None):
        with open(a.schema) as f:
            meta["_astoundz_schema_jsonld"] = json.dumps(json.load(f))

    body = {"title": a.title, "slug": slug, "status": "draft", "content": filled, "meta": meta}
    if tpl.get("template"):
        body["template"] = tpl["template"]
    if getattr(a, "parent_id", None):
        parent = wp.get_page(a.parent_id)
        if not is_a19_page(parent):
            print("error: --parent-id must be an A19 page (the hub page created for this service)", file=sys.stderr)
            return 2
        body["parent"] = a.parent_id
    elif tpl.get("parent"):
        body["parent"] = tpl["parent"]

    page = wp.request("POST", "/wp/v2/pages", body)
    ok_marker = is_a19_page(page)
    print(json.dumps({
        "page_id": page["id"],
        "status": page["status"],
        "preview": f"{wp.base}/?page_id={page['id']}&preview=true",
        "edit": f"{wp.base}/wp-admin/post.php?post={page['id']}&action=edit",
        "a19_marker_saved": ok_marker,
        "noindex": not a.index,
    }, indent=2))
    if not ok_marker:
        print("warning: A19 marker/meta not saved. Install the 'Astoundz A19 Bridge' mu-plugin "
              "(wordpress/mu-plugins/). The page may not render as a Divi builder page.", file=sys.stderr)
    return 0


def cmd_upload_media(wp: WP, a) -> int:
    path = a.file
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    if not mime.startswith("image/"):
        print("error: only images can be uploaded", file=sys.stderr)
        return 2
    with open(path, "rb") as f:
        raw = f.read()
    name = os.path.basename(path)
    media = wp.request("POST", "/wp/v2/media", raw=raw, extra_headers={
        "Content-Type": mime, "Content-Disposition": f'attachment; filename="{name}"'})
    if a.alt:
        wp.request("POST", f"/wp/v2/media/{media['id']}", {"alt_text": a.alt})
    print(json.dumps({"media_id": media["id"], "url": media.get("source_url")}, indent=2))
    return 0


def cmd_list(wp: WP, a) -> int:
    pages = wp.request("GET", "/wp/v2/pages?context=edit&per_page=100&status=draft,pending,publish,private")
    rows = [{"id": p["id"], "status": p["status"], "slug": p["slug"], "title": p["title"]["raw"]}
            for p in pages if is_a19_page(p)]
    print(json.dumps(rows, indent=2))
    return 0


def cmd_publish(wp: WP, a) -> int:
    if not a.confirm:
        print("error: publishing requires --confirm (after QA PASS and human approval)", file=sys.stderr)
        return 2
    page = wp.get_page(a.page_id)
    if not is_a19_page(page):
        print("error: refusing to publish a page that was not created by A19", file=sys.stderr)
        return 3
    page = wp.request("POST", f"/wp/v2/pages/{a.page_id}", {"status": "publish"})
    result = {"page_id": page["id"], "status": page["status"], "url": page.get("link")}
    try:
        result["cache"] = wp.request("POST", f"/astoundz-a19/v1/purge/{a.page_id}")
    except RuntimeError as e:
        result["cache"] = {"purged": False, "reason": str(e)[:200]}
    print(json.dumps(result, indent=2))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("placeholders"); s.add_argument("--template-id", type=int, required=True)
    s = sub.add_parser("create")
    s.add_argument("--template-id", type=int, required=True)
    s.add_argument("--values", required=True, help="JSON file: {\"PLACEHOLDER\": \"value\", ...}")
    s.add_argument("--title", required=True)
    s.add_argument("--slug", required=True)
    s.add_argument("--index", action="store_true", help="Allow search indexing (default: noindex for paid pages)")
    s.add_argument("--parent-id", type=int, help="Parent A19 page (hub), for /service/city/ URLs")
    s.add_argument("--schema", help="JSON file with JSON-LD for the page (printed in <head> by the mu-plugin)")
    s = sub.add_parser("upload-media"); s.add_argument("--file", required=True); s.add_argument("--alt")
    sub.add_parser("list")
    s = sub.add_parser("publish"); s.add_argument("--page-id", type=int, required=True)
    s.add_argument("--confirm", action="store_true")
    a = p.parse_args(argv)

    try:
        wp = client_from_env()
        return {"placeholders": cmd_placeholders, "create": cmd_create, "upload-media": cmd_upload_media,
                "list": cmd_list, "publish": cmd_publish}[a.cmd](wp, a)
    except (RuntimeError, ValueError, OSError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
