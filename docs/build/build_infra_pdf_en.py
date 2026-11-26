"""Infrastructure and deployment manual (English).  Usage: python3 docs/build/build_infra_pdf_en.py out.pdf"""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, KeepTogether, NextPageTemplate, Preformatted)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

OUT = sys.argv[1] if len(sys.argv) > 1 else "infrastructure-manual-en.pdf"
W, H = A4
INK = colors.HexColor("#26272B")
RED = colors.HexColor("#D3262C")
BLUE = colors.HexColor("#2a78d6")
ORANGE = colors.HexColor("#eb6834")
GREEN = colors.HexColor("#1baf7a")
GRAY = colors.HexColor("#5E6068")
LIGHT = colors.HexColor("#F4F4F6")
LINE = colors.HexColor("#D6D8DD")
OKG = colors.HexColor("#15803D")

base = dict(fontName="Helvetica", fontSize=9.6, leading=14, textColor=INK)
P = ParagraphStyle("p", **base, spaceAfter=6)
PS = ParagraphStyle("ps", **{**base, "fontSize": 8.6, "leading": 12})
PSW = ParagraphStyle("psw", parent=PS, textColor=colors.white, fontName="Helvetica-Bold")
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=19, leading=23, textColor=INK, spaceBefore=4, spaceAfter=4)
KICK = ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=RED, spaceAfter=2)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=INK, spaceBefore=10, spaceAfter=4)
BUL = ParagraphStyle("b", parent=P, leftIndent=12, bulletIndent=2, spaceAfter=2)
CODE = ParagraphStyle("code", fontName="Courier", fontSize=7.8, leading=10.2, textColor=INK)


def bullets(items):
    return [Paragraph(t, BUL, bulletText="•") for t in items]


def section(kicker, title):
    return [Paragraph(kicker.upper(), KICK), Paragraph(title, H1),
            Table([[""]], colWidths=[28 * mm], rowHeights=[2.2], style=[("BACKGROUND", (0, 0), (-1, -1), RED)], hAlign="LEFT"),
            Spacer(1, 8)]


def table(rows, widths):
    data = [[Paragraph(str(c), PSW if i == 0 else PS) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
          ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
          ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE)]
    st += [("BACKGROUND", (0, i), (-1, i), LIGHT) for i in range(2, len(rows), 2)]
    t.setStyle(TableStyle(st))
    return t


def callout(text, color=BLUE):
    t = Table([[Paragraph(text, P)]], colWidths=[W - 40 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEBEFORE", (0, 0), (0, -1), 3, color),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def code(text):
    t = Table([[Preformatted(text.strip("\n"), CODE)]], colWidths=[W - 40 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#EEEFF2")),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def box(d, x, y, w, h, title, sub, fill, fg=colors.white):
    d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=fill, strokeColor=None))
    d.add(String(x + w / 2, y + h - 14, title, fontName="Helvetica-Bold", fontSize=8.6, fillColor=fg, textAnchor="middle"))
    for i, s in enumerate(sub):
        d.add(String(x + w / 2, y + h - 26 - i * 10, s, fontName="Helvetica", fontSize=7, fillColor=fg, textAnchor="middle"))


def arrow(d, x1, y1, x2, y2, color=GRAY):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.1))
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - 6 * math.cos(a - 0.4), y2 - 6 * math.sin(a - 0.4))
    p2 = (x2 - 6 * math.cos(a + 0.4), y2 - 6 * math.sin(a + 0.4))
    d.add(Polygon([x2, y2, p1[0], p1[1], p2[0], p2[1]], fillColor=color, strokeColor=None))


def diagram():
    dw, dh = W - 40 * mm, 300
    d = Drawing(dw, dh)
    sx, sw = 122, 222                      # server frame
    rx = sx + sw + 18                      # right column
    rw = dw - rx
    d.add(Rect(sx, 70, sw, 222, rx=8, ry=8, fillColor=colors.HexColor("#FBEDEE"), strokeColor=RED, strokeWidth=1.2))
    d.add(String(sx + sw / 2, 280, "AGENCY SERVER (Ubuntu + Docker)", fontName="Helvetica-Bold", fontSize=7.6, fillColor=RED, textAnchor="middle"))
    iw = (sw - 30) / 2
    box(d, sx + 10, 232, sw - 20, 38, "Caddy (automatic HTTPS)", ["n8n. · wa. · portal.astoundz.com"], INK)
    box(d, sx + 10, 178, iw, 44, "n8n", ["workflows 1–13", "alerts, sync"], BLUE)
    box(d, sx + 20 + iw, 178, iw, 44, "Evolution API", ["WhatsApp", "alerts + clients"], GREEN)
    box(d, sx + 10, 124, iw, 44, "Concierge A20", ["Python + Claude", "internal network only"], ORANGE)
    box(d, sx + 20 + iw, 124, iw, 44, "Portal (phase 2)", ["client + manager", "Next.js"], GRAY)
    box(d, sx + 10, 80, sw - 20, 34, "Agent routines (cron)", ["Postgres + Redis · Uptime Kuma · backup"], colors.HexColor("#8A8C93"))
    box(d, 0, 222, 104, 48, "Clients", ["portal in the browser", "WhatsApp"], colors.HexColor("#3E4047"))
    box(d, 0, 140, 104, 66, "Managers (Mac)", ["Claude Code", "20 agents", "WhatsApp alerts", "n8n editor"], colors.HexColor("#3E4047"))
    box(d, rx, 222, rw, 48, "Supabase", ["data, login, RLS, logs"], OKG)
    box(d, rx, 160, rw, 52, "Ad platform APIs", ["Google Ads (MCP)", "Meta · TikTok · GA4"], BLUE)
    box(d, rx, 104, rw, 46, "Anthropic API", ["Claude (A20 and routines)"], ORANGE)
    box(d, rx, 48, rw, 46, "WordPress", ["landing pages (A19)"], GRAY)
    box(d, sx, 6, sw, 50, "Backup storage", ["Backblaze B2 / S3 (restic)"], colors.HexColor("#8A8C93"))
    arrow(d, 104, 246, sx + 10, 251)
    arrow(d, 104, 180, sx + 10, 240)
    arrow(d, 104, 160, rx, 180)
    arrow(d, sx + sw - 10, 252, rx, 246)
    arrow(d, sx + sw - 10, 200, rx, 186)
    arrow(d, sx + sw - 10, 146, rx, 127)
    arrow(d, sx + sw - 10, 97, rx, 72)
    arrow(d, sx + sw / 2, 80, sx + sw / 2, 56)
    return d


story = []
# Cover
story += [Spacer(1, 70), Paragraph("ASTOUNDZ · ADS AGENTS", KICK),
          Paragraph("Infrastructure and deployment manual", ParagraphStyle("t", parent=H1, fontSize=28, leading=33)),
          Spacer(1, 6),
          Paragraph("How to run the project in production: server, services, security, backups, costs, day-to-day operations and "
                    "the step-by-step guide to put everything online.", ParagraphStyle("s", parent=P, fontSize=12, leading=17, textColor=GRAY)),
          Spacer(1, 24),
          table([["Item", "Detail"],
                 ["Project", "github.com/tonydzn/astoundz-ads-agents (private)"],
                 ["Deployment folder", "deploy/ (docker-compose, Caddy, server setup, backup)"],
                 ["Manual version", "1.0 · November 26, 2026"],
                 ["Audience", "Agency owner, account managers and whoever installs the server"]],
                [45 * mm, W - 85 * mm]),
          Spacer(1, 20),
          callout("<b>The recommendation in short.</b> One Linux cloud server (Ubuntu 24.04, 4 vCPU, 8 GB) runs 24/7 everything that "
                  "can't stop: n8n, WhatsApp (Evolution API), the A20 assistant and, later, the portal. Client data, logins and history "
                  "live in <b>Supabase</b> (managed, with daily backups). The 20 agents run in <b>Claude Code</b>: on the managers' Macs "
                  "for day-to-day work, and in automatic mode on the server for the daily routines. "
                  "Estimated cost: <b>US$ 120 to 330 per month</b> for up to about 30 clients, plus the managers' Claude subscriptions.", RED),
          PageBreak()]

# 1. Architecture
story += section("1 · Overview", "Recommended architecture")
story += [Paragraph("The project has three parts, each in the right place for it:", P)]
story += bullets([
    "<b>Agency server (always on):</b> receives webhooks, sends WhatsApp messages, runs the automations and the client assistant. "
    "It has to be online 24/7, so it should never run on a laptop.",
    "<b>Managed services:</b> Supabase (database, login, per-client security), the Google, Meta and TikTok APIs, the Claude API and the "
    "existing WordPress site. Nobody at the agency has to maintain those servers.",
    "<b>Managers' workstations:</b> Claude Code with the 20 agents, where managers ask for analysis and campaigns and approve changes."])
story += [Spacer(1, 6), diagram(), Spacer(1, 6),
          Paragraph("Only Caddy is exposed to the internet (ports 80 and 443, with automatic HTTPS). n8n, WhatsApp, the concierge and the "
                    "internal databases talk over a private Docker network. The concierge has no public address at all: only n8n talks to it.", P),
          PageBreak()]

# 2. Components
story += section("2 · Components", "What runs where")
story += [table([
    ["Component", "Role", "Where it runs", "Why"],
    ["Claude Code + agents A0–A20", "Plan, build, optimize, analyze, QA", "Managers' Macs; routines on the server (\"agents\" user)", "Work with human approval; routines don't depend on someone being online"],
    ["Official Google Ads MCP", "Reads Google Ads through GAQL", "Next to Claude Code (pipx)", "Read-only in this project; writes go through approval"],
    ["n8n", "Workflows 1–13: alerts, sync, approvals, commands, daily recap", "Server (Docker)", "Must be online 24/7 for webhooks and schedules"],
    ["Evolution API", "WhatsApp: alerts number and clients number", "Server (Docker)", "Sessions and queues stay with the agency"],
    ["Concierge A20", "Answers clients and builds the daily recap", "Server (Docker, internal network)", "Sits next to n8n and is never public"],
    ["Internal Postgres + Redis", "Databases for n8n and Evolution", "Server (Docker)", "Kept apart from client data"],
    ["Supabase", "Clients, metrics, alerts, logs, portal, login", "Supabase cloud (Pro plan)", "Daily backups, RLS, built-in login, no maintenance"],
    ["Client and manager portal", "Screens from prototype v2", "Server (phase 2) behind Caddy", "Self-hosted, as decided"],
    ["WordPress", "A19 landing pages", "Current website hosting", "Uses the existing Divi templates"],
    ["Uptime Kuma", "Warns when something goes down", "Server (localhost only)", "Monitors n8n, WhatsApp, concierge and portal"],
    ["Backups", "Encrypted daily copy", "Backblaze B2 or AWS S3", "Off the server; survives losing it"]],
    [32 * mm, 44 * mm, 42 * mm, W - 158 * mm]), PageBreak()]

# 3. Server
story += section("3 · Server", "Which server to rent")
story += [table([
    ["Item", "Recommendation"],
    ["Operating system", "Ubuntu Server 24.04 LTS (supported until 2029)"],
    ["Starting size", "4 vCPU · 8 GB RAM · 160 GB SSD. Room for n8n, Evolution, concierge, portal and monitor."],
    ["When to grow", "Above ~40 clients or many heavy workflows: 8 vCPU · 16 GB, or move the portal to its own server."],
    ["Region", "United States, ideally central or east (Dallas, Chicago, Virginia): close to the Houston clients."],
    ["Good providers", "Hetzner Cloud (best price), DigitalOcean (simplest), AWS Lightsail/EC2 (if you already use AWS). All work with this project."],
    ["Snapshots", "Turn on the provider's weekly snapshot, in addition to the project's daily backup."],
    ["DNS", "Cloudflare (free) for astoundz.com, with A records for n8n., wa. and portal. pointing to the server IP."],
    ["Access", "SSH with keys only, no passwords and no root login. Done automatically by deploy/setup-server.sh."]],
    [38 * mm, W - 78 * mm]), Spacer(1, 8),
    callout("<b>Why not run it on the office Mac?</b> Budget alerts, APPROVE/REJECT commands and client messages arrive at any hour. "
            "If the computer sleeps, restarts or loses internet, everything stops and nobody notices. "
            "The Mac is still the right place for managers to talk to the agents.", ORANGE),
    Spacer(1, 6)]
story += [Paragraph("Accounts and access needed before installing", H2)]
story += [table([
    ["Account", "What for", "Note"],
    ["Google Cloud + Google Ads API", "Official MCP and data sync", "Developer token with Basic access (requested from the Astoundz MCC); GCP project with the API enabled"],
    ["Meta Business Manager", "Read/write on client ad accounts", "Partner access on each ad account; app with the Marketing API"],
    ["TikTok for Business", "Client TikTok accounts", "Agency Business Center with access to the accounts"],
    ["Supabase (Pro plan)", "Database, login, portal", "Run supabase/schema.sql and supabase/portal_auth.sql"],
    ["Anthropic Console", "API key for A20 and routines", "Set a monthly spend limit and a usage alert"],
    ["Claude subscription", "Claude Code on the managers' Macs", "One seat per manager"],
    ["2 WhatsApp numbers", "Alerts (team) and clients (A20)", "Clients number preferably on the official API (Cloud API)"],
    ["Backblaze B2 or AWS S3", "Encrypted backups", "Private bucket, key limited to that bucket"],
    ["GitHub", "Project code", "Private repository tonydzn/astoundz-ads-agents"]],
    [38 * mm, 44 * mm, W - 122 * mm]), PageBreak()]

# 4. Install
story += section("4 · Installation", "Step by step to go live")
steps = [
    ("Step 1 · Create the server and DNS",
     "Create the Ubuntu 24.04 server with your SSH key. In Cloudflare, create A records <b>n8n</b>, <b>wa</b> and <b>portal</b> pointing "
     "to the server IP (grey cloud, no proxy, so Caddy can issue the certificate).", None),
    ("Step 2 · Harden the server (once)",
     "Installs Docker, a firewall (22, 80 and 443 only), fail2ban, automatic updates, log rotation and the America/Chicago time zone.",
     "ssh root@SERVER_IP\n"
     "git clone https://github.com/tonydzn/astoundz-ads-agents.git /opt/astoundz/astoundz-ads-agents\n"
     "bash /opt/astoundz/astoundz-ads-agents/deploy/setup-server.sh manager\n"
     "# from now on: ssh manager@SERVER_IP"),
    ("Step 3 · Fill in the secrets",
     "Every value lives only in the server's .env file, which never goes to GitHub. Generate each secret with openssl.",
     "cd /opt/astoundz/astoundz-ads-agents/deploy\n"
     "cp .env.example .env && chmod 600 .env\n"
     "openssl rand -hex 32      # repeat for each secret\n"
     "nano .env"),
    ("Step 4 · Start the services",
     "Pin the n8n and Evolution versions in .env first (tested versions, never \"latest\").",
     "docker compose up -d --build\n"
     "docker compose ps          # all running/healthy\n"
     "curl -I https://n8n.astoundz.com"),
    ("Step 5 · Supabase",
     "In the Supabase dashboard (SQL editor), run supabase/schema.sql and then supabase/portal_auth.sql. Register the managers in "
     "agency_staff and, for each client, the responsible manager in alert_recipients and the contacts in client_contacts (with consent date).", None),
    ("Step 6 · WhatsApp (Evolution API)",
     "Create both instances and connect each number. Point each instance's webhook to n8n "
     "(internal network: http://n8n:5678/webhook/wa-commands and .../webhook/wa-clients). Details in evolution/README.md.",
     "curl -X POST https://wa.astoundz.com/instance/create \\\n"
     "  -H \"apikey: $EVOLUTION_API_KEY\" -H \"Content-Type: application/json\" \\\n"
     "  -d '{\"instanceName\":\"astoundz-alerts\",\"integration\":\"WHATSAPP-BAILEYS\",\"qrcode\":true}'\n"
     "# scan the QR code with the alerts phone"),
    ("Step 7 · n8n",
     "Open https://n8n.astoundz.com, create the owner user and turn on 2FA. Add the credentials (Evolution, Supabase, SMTP, secrets) "
     "and build the workflows in this order: 11 (channel health) → 9 (alerts) → 10 (commands) → 5 (sync) → 14 (hourly guard) → 2 (routines) → 12 and 13 (A20). "
     "Use the internal addresses: http://evolution-api:8080 and http://concierge:8090.", None),
    ("Step 8 · Test end to end",
     "Send a test alert with the /test-alert skill and check: it reached the manager's WhatsApp, it shows in the portal, and replying OK closes it.",
     "python3 tools/send_alert.py --code AL-00 --client astoundz --title \"Test\" --severity P4"),
    ("Step 9 · Backup and monitor",
     "Schedule the daily backup and set up Uptime Kuma to check n8n, wa and the concierge /health every minute, with email alerts.",
     "crontab -e\n"
     "30 2 * * *  /opt/astoundz/astoundz-ads-agents/deploy/backup.sh >> /var/log/astoundz-backup.log 2>&1\n"
     "ssh -L 3001:localhost:3001 manager@SERVER_IP   # open Uptime Kuma at http://localhost:3001")]
for title, text, cmd in steps:
    blk = [Paragraph(title, H2), Paragraph(text, P)]
    if cmd:
        blk.append(code(cmd))
    story.append(KeepTogether(blk))
story.append(PageBreak())

# 5. Agents
story += section("5 · Agents", "Where and how to run the Claude Code agents")
story += [Paragraph("Each manager's workstation (Mac)", H2)]
story += bullets([
    "Install Claude Code, clone the repository and open the folder: CLAUDE.md loads the A0 orchestrator, the 20 agents and the skills.",
    "Install the official Google Ads MCP with pipx and sign in with <i>gcloud auth application-default login</i> (read-only).",
    "The local .env file stays only on the manager's Mac. The project already blocks agents from reading .env (.claude/settings.json).",
    "Connect Meta Ads / Adspirer when writing to accounts. Every write still needs approval, as the CLAUDE.md rules require."])
story += [Paragraph("Automatic routines on the server", H2),
          Paragraph("The daily review (/daily-check) must run every day at 7:00 AM, even with everyone out of the office. "
                    "So it runs on the server, under a separate <b>agents</b> user, with Claude Code in non-interactive mode:", P),
          code("sudo adduser --disabled-password agents\n"
               "sudo -iu agents\n"
               "git clone https://github.com/tonydzn/astoundz-ads-agents.git ~/astoundz-ads-agents\n"
               "# install Claude Code and the Google Ads MCP (pipx); credentials in ~/astoundz-ads-agents/.env\n"
               "crontab -e\n"
               "0 7 * * *   cd ~/astoundz-ads-agents && claude -p \"/daily-check\" --output-format json | python3 tools/usage_log.py --task daily-check >> ~/daily-check.log 2>&1\n"
               "0 8 * * 1   cd ~/astoundz-ads-agents && claude -p \"/weekly-review\" --output-format json | python3 tools/usage_log.py --task weekly-review >> ~/weekly.log 2>&1"),
          Spacer(1, 6),
          callout("In the automatic routines, agents act at level N3 only for what is already allowed (budget changes up to ±20% per day "
                  "within the cap, pausing at 100%). Everything else becomes an approval request on WhatsApp or in the portal. "
                  "Review the permissions in .claude/settings.json before turning the routines on.", ORANGE),
          PageBreak()]

# 6. Security
story += section("6 · Security", "Security rules for operations")
story += [table([
    ["Area", "Rule"],
    ["Server", "SSH with keys only; firewall with 22/80/443; automatic updates; fail2ban; no internal service with a public port."],
    ["Secrets", "Only in the server's .env (chmod 600) and the Mac's .env; never in repository files, prompts or logs. Rotate every 90 days."],
    ["Supabase", "RLS on every table; the service-role key only on the server and never in the browser; the portal uses the anon key + login."],
    ["Ad accounts", "Prefer official sign-in (OAuth) and partner access; pasted keys are encrypted in the vault (Supabase Vault) and masked."],
    ["n8n", "Owner user with 2FA; credentials only in the n8n vault; webhooks check the secret header."],
    ["WhatsApp", "Clients number separate from the alerts number; only contacts who gave consent; STOP honored immediately; no lead personal data in alerts."],
    ["Portal", "2-step verification for managers; invites expire; access audit; sessions expire after inactivity."],
    ["People", "When someone leaves: remove them from agency_staff, n8n, GitHub and the Business Managers, and rotate the secrets they knew."]],
    [30 * mm, W - 70 * mm]), PageBreak()]

# 7. Backup + monitoring
story += section("7 · Continuity", "Backups, recovery and monitoring")
story += [table([
    ["What", "How", "Frequency", "Retention"],
    ["n8n and Evolution databases", "deploy/backup.sh (pg_dumpall) → restic → B2/S3", "Daily 2:30 AM", "14 daily, 8 weekly, 12 monthly"],
    ["n8n files and WhatsApp sessions", "Same script (compressed volumes)", "Daily 2:30 AM", "Same as above"],
    ["Client data (Supabase)", "Automatic backup on the Pro plan", "Daily", "7 days (extend with PITR if needed)"],
    ["Whole server", "Provider snapshot", "Weekly", "4 weeks"],
    ["Code and configuration", "GitHub", "Every change", "Full history"]],
    [42 * mm, 58 * mm, 26 * mm, W - 166 * mm]), Spacer(1, 6)]
story += [Paragraph("Rebuild the server from scratch (goal: under 2 hours)", H2)]
story += bullets(["Create a new server and run setup-server.sh.", "Clone the repository and copy the .env kept in the password manager.",
                  "restic restore latest, then restore the database: gunzip -c postgres.sql.gz | docker compose exec -T postgres psql -U astoundz.",
                  "Restore the n8n_data and evolution_instances volumes, start with docker compose up -d and point DNS to the new IP.",
                  "Test with a test alert. If the WhatsApp session doesn't come back, scan the QR code again."])
story += [Paragraph("Recovery test: once a quarter, restore the backup on a temporary server and delete it afterwards.", P)]
story += [Paragraph("Monitoring", H2)]
story += bullets(["<b>Uptime Kuma:</b> n8n, wa, the concierge /health and the portal, every minute, with email alerts.",
                  "<b>Workflow 11:</b> checks the WhatsApp connection every 5 minutes and emails if it drops (it doesn't rely on WhatsApp itself).",
                  "<b>Workflow 14 (guard):</b> every hour checks each client's spend today, monthly cap (pauses everything at 100%), account status, billing, disapproved ads, delivery and tracking, with no AI.",
                  "<b>Failed executions in n8n:</b> each workflow's error branch emails the manager.",
                  "<b>API spend:</b> usage alerts in the Anthropic Console and Google Cloud."])
story.append(PageBreak())

# 8. Operations
story += section("8 · Operations", "Routine for whoever runs the infrastructure")
story += [table([
    ["When", "What to do", "Time"],
    ["Every day", "Check the manager dashboard (G1) and P1/P2 alerts; confirm /daily-check ran (log)", "5 min"],
    ["Every week", "No downtime in Uptime Kuma; backup email ok; failed executions in n8n; stuck approvals", "15 min"],
    ["Every month", "Update the server and images (after a backup); API and server costs; review who has access", "1 h"],
    ["Every 3 months", "Backup recovery test; secret rotation; review agent permissions (A12 scorecards)", "2 h"]],
    [28 * mm, W - 88 * mm, 20 * mm]), Spacer(1, 6)]
story += [Paragraph("Painless updates", H2),
          code("cd /opt/astoundz/astoundz-ads-agents/deploy\n./backup.sh                       # always first\ngit pull\n"
               "nano .env                         # new tested N8N_VERSION / EVOLUTION_IMAGE\n"
               "docker compose pull && docker compose up -d --build\ndocker compose ps && docker compose logs --tail 50 n8n"),
          PageBreak()]

# 9. Costs
story += section("9 · Costs", "Estimated monthly cost")
story += [Paragraph("Approximate values in US dollars, for up to about 30 clients. Check each provider's current prices before signing up.", P),
          table([
              ["Item", "Estimate / month", "Note"],
              ["Server 4 vCPU / 8 GB", "US$ 15 – 50", "Hetzner at the low end, DigitalOcean/AWS at the high end"],
              ["Server snapshots", "US$ 3 – 10", "Proportional to disk size"],
              ["Supabase Pro", "US$ 25 – 40", "Includes daily backups; grows with usage"],
              ["Claude API (A20 + routines)", "US$ 50 – 200", "Depends on the number of clients and messages; set a limit in the Console"],
              ["WhatsApp Cloud API (clients)", "US$ 10 – 30", "Meta charges per template message; replies within 24 h cost less"],
              ["Backblaze B2", "US$ 1 – 5", "A few GB of backups"],
              ["Domain and Cloudflare", "US$ 0", "Already owned / free plan"],
              ["Infrastructure total", "≈ US$ 120 – 330", "Not counting the managers' Claude subscriptions"]],
              [55 * mm, 35 * mm, W - 130 * mm]), Spacer(1, 8),
          callout("To control Claude spend: A20 makes a single call per message, with the fixed prompt cached; the model can be changed "
                  "with a variable (CONCIERGE_MODEL) and the effort with CONCIERGE_EFFORT. Start with a monthly limit in the Console and "
                  "adjust after 30 days of real usage.", GREEN),
          PageBreak()]

# 10. Rollout
story += section("10 · Rollout", "8-week plan")
story += [table([
    ["Week", "Deliverable", "Done when"],
    ["1", "Server, DNS, Supabase with both SQL files, n8n online with 2FA", "https://n8n.astoundz.com opens with a padlock and the daily backup runs"],
    ["2", "Alerts WhatsApp + workflows 11, 9 and 10", "A test alert reaches the manager and replying OK closes it"],
    ["3", "Daily sync (workflow 5) and hourly guard (workflow 14)", "Yesterday's metrics by 3:30 AM; cap, spend and account status checked every hour"],
    ["4", "Server routines (/daily-check at 7:00 AM) + workflow 2", "Daily log with client_summary for every client"],
    ["5", "A20 in shadow mode for 2 pilot clients (workflows 12 and 13)", "The manager receives the drafts and approves them without edits"],
    ["6 – 7", "Portal (client + manager) built from prototype v2", "Pilot clients sign in and see their own data"],
    ["8", "A20 live for the pilots; open to the whole portfolio", "2 weeks without P1 infrastructure incidents"]],
    [16 * mm, 72 * mm, W - 128 * mm]), Spacer(1, 10)]
story += [Paragraph("Checklist before turning it on for clients", H2)]
story += bullets(["Valid HTTPS on n8n, wa and portal", "Daily backup succeeding and one recovery test done",
                  "Uptime Kuma sending email alerts", "Every secret changed from the example values",
                  "RLS tested: one client can't see another client's data", "Monthly cap (monthly_cap_usd) set for every client",
                  "Contacts with a WhatsApp consent date", "A20 shadow mode approved by the responsible manager"])
story.append(PageBreak())

# 11. Troubleshooting
story += section("11 · Support", "Common problems and what to do")
story += [table([
    ["Symptom", "Likely cause", "Fix"],
    ["No padlock / certificate error", "DNS doesn't point to the server yet, or Cloudflare's orange-cloud proxy is on", "Check the A record; use the grey cloud; docker compose restart caddy"],
    ["WhatsApp stopped sending", "Session disconnected (phone offline or number blocked)", "Workflow 11 emails you; reconnect with the QR code; if blocked, move to the official API"],
    ["Alerts don't arrive", "Wrong webhook secret, or the manager isn't in alert_recipients", "Check the execution in n8n; verify X-Alert-Secret and the manager record"],
    ["A20 daily recap didn't go out", "The 3:00 AM sync failed, or the client is in off mode", "Check workflow 5 and the client's concierge_mode; send REPORT to test"],
    ["/daily-check didn't run", "Expired token, or the agents user's cron", "Check ~/daily-check.log; renew the Google sign-in (ADC) or the key"],
    ["Slow server", "Old n8n executions or a full disk", "Check df -h; execution pruning already keeps only 14 days; upgrade the plan if needed"],
    ["Client sees the wrong data", "Contact or user linked to the wrong client", "Fix it in portal_users/client_contacts; record it in the change history"]],
    [40 * mm, 52 * mm, W - 132 * mm])]


def on_page(c, doc):
    c.saveState()
    if doc.page > 1:
        c.setStrokeColor(LINE)
        c.line(20 * mm, 14 * mm, W - 20 * mm, 14 * mm)
        c.setFont("Helvetica", 7.5)
        c.setFillColor(GRAY)
        c.drawString(20 * mm, 9.5 * mm, "Astoundz · Infrastructure and deployment manual")
        c.drawRightString(W - 20 * mm, 9.5 * mm, str(doc.page))
    else:
        c.setFillColor(RED)
        c.rect(0, H - 8 * mm, W, 8 * mm, stroke=0, fill=1)
    c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title="Astoundz - Infrastructure and deployment manual", author="Astoundz")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=on_page)])
doc.build(story)
print("ok", OUT)
