"""Render prototype .dc.html screens as standalone pages and screenshot them with headless Chrome.
Usage: python3 render.py <project_dir> <logo.png> <out_dir>"""
import html
import json
import os
import re
import shutil
import subprocess
import sys

from PIL import Image

PROJ, LOGO, OUT = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3])
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
os.makedirs(OUT, exist_ok=True)
shutil.copy(LOGO, os.path.join(OUT, "logo.png"))

# (file, output name, width, props, [(css selector, badge number)])
SCREENS = [
    ("Login.dc.html", "01-login", 1440, {"initialStep": "signin"}, []),
    ("ClientOverview.dc.html", "02-overview", 1440, {}, [
        ("nav[aria-label=Portal]", 1), ("label[for=period]", 2), ("main > a", 3), ("section[aria-label='Key results']", 4),
        ("section[aria-labelledby=trend-h]", 5), ("section[aria-labelledby=ch-h]", 6), ("section[aria-labelledby=act-h]", 7),
        ("section[aria-labelledby=ads-h]", 8)]),
    ("ClientAds.dc.html", "03-ads", 1440, {}, [
        ("label[for=ads-period]", 1), ("div[aria-label=Platform]", 2), ("label[for=ads-status]", 3), ("section[aria-label=Totals]", 4), ("div[aria-label='Sort by']", 5), ("section[aria-label='Ads table']", 6), ("aside[aria-label='Selected ad']", 7)]),
    ("ClientLeads.dc.html", "04-leads", 1440, {}, [
        ("section[aria-labelledby=fun-h]", 1), ("section[aria-labelledby=src-h]", 2), ("section[aria-labelledby=area-h]", 3),
        ("section[aria-labelledby=heard-h]", 4), ("section[aria-labelledby=rec-h]", 5)]),
    ("ClientActivity.dc.html", "05-activity", 1440, {}, [
        ("section[aria-labelledby=ok-h]", 1), ("section[aria-labelledby=tests-h]", 2), ("section[aria-labelledby=log-h]", 3), ("section[aria-labelledby=req-h]", 4)]),
    ("ClientBudget.dc.html", "06-budget", 1440, {}, [
        ("section[aria-labelledby=pace-h]", 1), ("section[aria-labelledby=sim-h]", 2), ("section[aria-labelledby=rep-h]", 3)]),
    ("ClientMobile.dc.html", "07-mobile", 390, {}, []),
    ("Settings.dc.html", "08-settings", 1440, {}, []),
]

SHIM = r"""
<script>
class DCLogic { constructor(p) { this.props = p || {}; this.state = {}; } setState(s) { Object.assign(this.state, s); } }
function ev(expr, scope) { try { return new Function(...Object.keys(scope), 'return (' + expr + ')')(...Object.values(scope)); } catch (e) { return undefined; } }
function esc(v) { return String(v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
function subst(s, scope) {
  s = s.replace(/\s(on[A-Za-z]+)="\{\{[^}]*\}\}"/g, '');
  s = s.replace(/\s(checked|disabled|selected)="\{\{([^}]*)\}\}"/g, (m, a, e) => ev(e, scope) ? ' ' + a : '');
  return s.replace(/\{\{([^}]*)\}\}/g, (m, e) => { const v = ev(e, scope); return v === undefined || v === null || typeof v === 'function' ? '' : esc(v); });
}
function attr(tag, name) { const m = tag.match(new RegExp(name + '="([^"]*)"')); return m ? m[1] : null; }
function proc(str, scope) {
  let out = '', i = 0; const re = /<sc-(for|if)\b[^>]*>/g; let m;
  while ((m = re.exec(str))) {
    const t = m[1]; out += subst(str.slice(i, m.index), scope);
    let depth = 1, j = m.index + m[0].length; const open = new RegExp('<sc-' + t + '\\b', 'g'), close = '</sc-' + t + '>';
    let k = j;
    while (depth) { open.lastIndex = k; const o = open.exec(str); const c = str.indexOf(close, k);
      if (o && o.index < c) { depth++; k = o.index + 5; } else { depth--; k = c + close.length; if (!depth) break; } }
    const inner = str.slice(j, k - close.length);
    if (t === 'for') { const list = ev(attr(m[0], 'list').slice(2, -2), scope) || []; const as = attr(m[0], 'as');
      for (const it of list) out += proc(inner, Object.assign({}, scope, { [as]: it })); }
    else if (ev(attr(m[0], 'value').slice(2, -2), scope)) out += proc(inner, scope);
    i = k; re.lastIndex = k;
  }
  return out + subst(str.slice(i), scope);
}
window.addEventListener('DOMContentLoaded', () => {
  eval(document.getElementById('logic').textContent + '; window.__C = Component;');
  const c = new window.__C(__PROPS__); const vals = c.renderVals();
  document.getElementById('root').innerHTML = proc(document.getElementById('tpl').textContent, vals);
  document.querySelectorAll('img').forEach((im) => { if (im.getAttribute('src').startsWith('/_blob/')) im.src = 'logo.png'; });
  const badges = __BADGES__;
  requestAnimationFrame(() => setTimeout(() => {
    for (const [sel, n] of badges) { const el = document.querySelector(sel); if (!el) continue; const r = el.getBoundingClientRect();
      const b = document.createElement('div'); b.textContent = n;
      b.style.cssText = 'position:absolute;z-index:99;width:30px;height:30px;border-radius:50%;background:#D3262C;color:#fff;font:700 15px/30px Inter,Arial,sans-serif;text-align:center;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.35);left:' + (r.left + scrollX - 18) + 'px;top:' + (r.top + scrollY - 12) + 'px';
      document.body.appendChild(b); }
    document.title = 'ready';
  }, 300));
});
</script>"""


def build(fname, name, width, props, badges):
    src = open(os.path.join(PROJ, fname)).read()
    helmet = re.search(r"<helmet>(.*?)</helmet>", src, re.S).group(1)
    xdc = re.search(r"<x-dc>(.*?)</x-dc>", src, re.S).group(1)
    tpl = re.sub(r"<helmet>.*?</helmet>", "", xdc, flags=re.S)
    logic = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', src, re.S).group(1)
    shim = SHIM.replace("__PROPS__", json.dumps(props)).replace("__BADGES__", json.dumps(badges))
    tpl_safe = tpl.replace("</script", "<\\/script")
    page = (f"<!doctype html><html><head><meta charset='utf-8'>{helmet}"
            f"<style>body{{margin:0}} *{{animation:none!important;transition:none!important}}</style>"
            f"<script type='text/x-template' id='tpl'>{tpl_safe}</script>"
            f"<script type='text/x-logic' id='logic'>{logic}</script>{shim}</head><body><div id='root'></div></body></html>")
    path = os.path.join(OUT, name + ".html")
    open(path, "w").write(page)
    png = os.path.join(OUT, name + ".png")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={width},3600",
                    "--force-device-scale-factor=2", "--virtual-time-budget=6000", f"--screenshot={png}", "file://" + path],
                   check=True, capture_output=True)
    trim(png)
    return png


def trim(png):
    """Cut the empty area below the content (rows equal to the bottom row's color)."""
    im = Image.open(png).convert("RGB")
    w, h = im.size
    bg = im.getpixel((w // 2, h - 1))
    px = im.load()
    y = h - 1
    while y > 0 and all(px[x, y] == bg for x in range(0, w, 7)):
        y -= 1
    im.crop((0, 0, w, min(h, y + 60))).save(png, optimize=True)


for s in SCREENS:
    print(build(*s), Image.open(os.path.join(OUT, s[1] + ".png")).size)
