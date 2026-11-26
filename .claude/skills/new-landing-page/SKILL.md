---
name: new-landing-page
description: Create a landing page in WordPress from a master template - brief (A17), copy (A4), draft build (A19), QA (A12), and approval before publishing.
---

# New landing page: $ARGUMENTS

1. **A17:** brief from `clients/_template/landing-pages/lp-brief-template.md` → save it to `clients/<slug>/landing-pages/<lp-slug>-brief.md`. Pick the master template (`playbooks/landing-page-templates.md`).
2. **A19:** `python3 tools/wp_landing.py placeholders --template-id <ID>` → the list of required fields.
3. **A4:** write the copy for every placeholder → `clients/<slug>/landing-pages/<lp-slug>-values.json`.
   Images: `python3 tools/wp_landing.py upload-media --file <path> --alt "<alt>"` → use the returned URL.
4. **A19:** `python3 tools/wp_landing.py create --template-id <ID> --values <values.json> --title "<title>" --slug <lp-slug>` → draft + preview link.
5. **A12:** landing page QA (including a test form submission that reaches the CRM).
6. **APPROVAL NEEDED** to the manager (and the client) with the preview link.
7. After approval only: `python3 tools/wp_landing.py publish --page-id <ID> --confirm` → final URL to A5/A6/A13. Log it.
