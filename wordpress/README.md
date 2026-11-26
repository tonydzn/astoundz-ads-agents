# WordPress setup for A19 (landing page builder)

A19 builds landing pages on astoundz.com (WordPress + Divi 4) by cloning **master templates** and filling their
`{{PLACEHOLDERS}}`. Pages are always created as **drafts**.

## One-time setup

1. **Install the bridge mu-plugin**
   Copy `mu-plugins/astoundz-a19-bridge.php` to `wp-content/mu-plugins/` on the server (SFTP or the host's file manager).
   It exposes the Divi builder flags, Rank Math robots and the A19 marker to the REST API, and adds a WP Rocket purge
   endpoint that only works on A19 pages. **Test it on staging first.**

2. **Create the A19 user**
   Users → Add New → username `astoundz-a19`, role **Editor** (never Administrator).
   Then Users → astoundz-a19 → *Application Passwords* → name it `A19 agent` → copy the password into `.env` as `WP_APP_PASSWORD`.
   You can revoke it at any time from the same screen.

3. **Create the master templates** (web team)
   Build each template as a normal Divi page, using the current site design, and keep it as a **draft or private** page.
   Use placeholders in every editable spot:
   - Text: `{{TITLE}}`, `{{SUBTITLE}}`, `{{BENEFIT_1}}` … `{{FAQ_3_ANSWER}}`, `{{CTA_TEXT}}`
   - URLs (must end in `_URL`): `{{HERO_IMAGE_URL}}`, `{{CTA_URL}}`
   - Form: put the standard Gravity Form module in the template; hidden fields capture `utm_source`, `utm_medium`,
     `utm_campaign`, `utm_content`, `utm_term`, `gclid`, `fbclid`, `ttclid` (Gravity Forms → field → Advanced →
     *Allow field to be populated dynamically*, with the parameter name).
   Record each template's page ID in `playbooks/landing-page-templates.md`.

4. **Test**
   ```bash
   set -a; source .env; set +a
   python3 tools/wp_landing.py placeholders --template-id 1234
   python3 tools/wp_landing.py create --template-id 1234 --values wordpress/example-values.json \
       --title "LP Test - Roofing Houston" --slug lp-test-roofing-houston
   python3 tools/wp_landing.py list
   ```
   Open the preview link, check the layout, then delete the test draft in WP admin.

## Notes
- Paid-only pages are created with Rank Math `noindex, nofollow` (use `--index` to override).
- Publishing: `python3 tools/wp_landing.py publish --page-id ID --confirm`, only after an A12 QA PASS and approval.
  The publish command also purges the page from the WP Rocket cache.
- **Divi 5** stores pages in a different format. If the site migrates, update the templates and re-test before using A19.
- Optional hardening: restrict the A19 user with a role editor plugin so it can only edit its own pages.
