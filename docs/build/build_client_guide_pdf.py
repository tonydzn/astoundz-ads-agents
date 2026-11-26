"""Client Portal User Guide (English, for Astoundz clients).
Usage: python3 docs/build/build_client_guide_pdf.py <screenshots_dir> <logo.png> out.pdf
Screenshots: 01-login 02-overview 03-ads 04-leads 05-activity 06-budget 07-mobile 08-settings (.png), sample data."""
import os
import sys

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle)

SHOTS, LOGO, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = A4
CW = W - 40 * mm
INK = colors.HexColor("#1F2023")
RED = colors.HexColor("#D3262C")
GRAY = colors.HexColor("#5E6068")
LIGHT = colors.HexColor("#F4F4F6")
LINE = colors.HexColor("#E3E4E8")
GREEN = colors.HexColor("#E9F6EE")

P = ParagraphStyle("p", fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK, spaceAfter=6)
PS = ParagraphStyle("ps", parent=P, fontSize=9, leading=12.5, spaceAfter=0)
SMALL = ParagraphStyle("sm", parent=P, fontSize=8, leading=11, textColor=GRAY)
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=INK, spaceAfter=4)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=INK, spaceBefore=8, spaceAfter=4)
KICK = ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=RED, spaceAfter=2)
BUL = ParagraphStyle("b", parent=P, leftIndent=12, bulletIndent=2, spaceAfter=3)
NUM = ParagraphStyle("n", fontName="Helvetica-Bold", fontSize=10, leading=12, textColor=colors.white, alignment=1)


def shot(name, max_w=CW, max_h=150 * mm, crop_h=None):
    path = os.path.join(SHOTS, name + ".png")
    im = PILImage.open(path)
    if crop_h and im.size[1] > crop_h:
        path = os.path.join(SHOTS, name + "-crop.png")
        im.crop((0, 0, im.size[0], crop_h)).save(path)
        im = PILImage.open(path)
    w, h = im.size
    scale = min(max_w / w, max_h / h)
    img = Image(path, width=w * scale, height=h * scale)
    t = Table([[img]], colWidths=[w * scale + 2])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINE), ("LEFTPADDING", (0, 0), (-1, -1), 1),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 1), ("TOPPADDING", (0, 0), (-1, -1), 1),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    return t


def legend(items):
    rows = []
    for i, (title, text) in enumerate(items, 1):
        badge = Table([[Paragraph(str(i), NUM)]], colWidths=[7 * mm], rowHeights=[7 * mm])
        badge.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), RED), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                   ("ROUNDEDCORNERS", [10, 10, 10, 10]), ("TOPPADDING", (0, 0), (-1, -1), 0),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        rows.append([badge, Paragraph(f"<b>{title}.</b> {text}", PS)])
    t = Table(rows, colWidths=[11 * mm, CW - 11 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 4),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE)]))
    return t


def section(kicker, title, lead):
    return [Paragraph(kicker.upper(), KICK), Paragraph(title, H1), Paragraph(lead, P), Spacer(1, 4)]


def bullets(items):
    return [Paragraph(t, BUL, bulletText="•") for t in items]


def box(text, fill=LIGHT, edge=RED):
    t = Table([[Paragraph(text, P)]], colWidths=[CW])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), fill), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


def table(rows, widths):
    data = [[Paragraph(str(c), ParagraphStyle("th", parent=PS, textColor=colors.white, fontName="Helvetica-Bold") if i == 0 else PS)
             for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
          ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]
    st += [("BACKGROUND", (0, i), (-1, i), LIGHT) for i in range(2, len(rows), 2)]
    t.setStyle(TableStyle(st))
    return t


story = []
# ---------------------------------------------------------------- cover
lw, lh = PILImage.open(LOGO).size
story += [Spacer(1, 40), Image(LOGO, width=70 * mm, height=70 * mm * lh / lw, hAlign="LEFT"), Spacer(1, 40),
          Paragraph("CLIENT PORTAL", KICK),
          Paragraph("Your User Guide", ParagraphStyle("t", parent=H1, fontSize=32, leading=38)),
          Paragraph("How to read your results, approve changes, talk to your team and keep your account secure.",
                    ParagraphStyle("s", parent=P, fontSize=13, leading=18, textColor=GRAY)),
          Spacer(1, 24),
          table([["In this guide", "Page"],
                 ["1. Signing in", "2"], ["2. Overview: how is my month going?", "3"], ["3. Ads: which ads bring me leads?", "4"],
                 ["4. Leads: from lead to job", "5"], ["5. Activity: approvals, team updates and requests", "6"],
                 ["6. Budget & reports", "7"], ["7. On your phone", "8"], ["8. Settings & access", "9"],
                 ["9. Your daily WhatsApp recap", "10"], ["10. Understanding your numbers", "11"], ["11. Privacy and getting help", "12"]],
                [CW - 25 * mm, 25 * mm]),
          Spacer(1, 16),
          Paragraph("The screens in this guide use sample data from a fictional company. Your portal shows your own numbers.", SMALL),
          PageBreak()]

# ---------------------------------------------------------------- 1 sign in
story += section("1 · Getting started", "Signing in",
                 "Open <b>portal.astoundz.com</b> on your computer or phone. Your account manager sends you an email invite the first time.")
story += [shot("01-login", max_h=105 * mm), Spacer(1, 8)]
story += bullets([
    "<b>Email and password</b>, or tap <b>Email me a sign-in link</b> to get a one-time link without typing a password.",
    "<b>Forgot password?</b> Enter your email and we send a reset link. It expires after 1 hour.",
    "<b>2-step verification:</b> after your password, enter the 6-digit code from your authenticator app. We recommend it for "
    "everyone who can approve changes. Keep your recovery codes in a safe place.",
    "<b>Keep me signed in</b> only on your own devices. You can sign out of other devices any time in Settings.",
    "<b>Invites:</b> the link in your invite email works once and expires in 7 days. Ask your manager for a new one if needed."])
story.append(PageBreak())

# ---------------------------------------------------------------- 2 overview
story += section("2 · Overview", "How is my month going?",
                 "The first screen answers one question in a few seconds. Numbers are updated every morning by 6:30 AM Central Time.")
story += [shot("02-overview", max_h=118 * mm), Spacer(1, 6), legend([
    ("Menu", "Overview, Ads, Leads, Activity (the red number shows items waiting for you), Budget &amp; reports and Settings."),
    ("Period and platform", "Choose this month, the last 7 days or yesterday, and all platforms or only Google, Meta or TikTok. "
     "Every number on the page follows your choice and is compared with the period just before it."),
    ("Items that need your OK", "When your team proposes a change that needs your approval, it shows here. Tap Review now."),
    ("Key results", "Up to four numbers: leads, cost per lead, money invested and, if your CRM is connected, revenue from ads. "
     "Green means better than the previous period or the target. Each card says it in words too."),
    ("Leads per day", "Blue bars are this period; grey bars are the previous one. Hover a bar to see the day."),
    ("Cost per lead by channel", "How much each lead costs on each platform. The black line is your target; left of it is good."),
    ("What your team did", "The latest work on your account. Your account is reviewed every day."),
    ("Your best ads", "The ads that brought the most leads. Tap one to see it in the Ads section.")])]
story.append(PageBreak())

# ---------------------------------------------------------------- 3 ads
story += section("3 · Ads", "Which ads bring me leads?",
                 "Every ad in your account, with its results for the period you choose and what we are doing with it.")
story += [shot("03-ads", max_h=118 * mm), Spacer(1, 6), legend([
    ("Period", "This month, last 7 days, yesterday, last month or a custom range. Everything on the page follows it and is "
     "compared with the period just before."),
    ("Platform", "All platforms or only Google, Meta or TikTok."),
    ("Show and search", "All ads, only ads with results, active ones, or paused, scheduled and in-review ones. Type to find an ad by name."),
    ("Totals", "Invested, impressions (times your ads were shown), clicks, CTR (clicks ÷ impressions), cost per click, leads and "
     "cost per lead. Green is better, amber is worse; invested is neutral."),
    ("Sort", "Most leads, lowest cost per lead, most invested or best CTR."),
    ("All your ads", "Each ad with its status and numbers. \u2713 below $40 means it beats your target cost per lead; "
     "! above means we are working on it. Ads without results in the period show a dash. The list loads 10 at a time: "
     "tap Load more to see the rest."),
    ("Selected ad", "Preview and detail: cost per click, lead rate (leads ÷ clicks) and, by platform, impression share and "
     "top-of-page rate (Google) or reach, frequency and video views (Meta and TikTok), the ad's versions (what changed, why and "
     "how it did) and what your team is doing with it. "
     "Reach and frequency appear for the standard periods only.")])]
story.append(PageBreak())

# ---------------------------------------------------------------- 4 leads
story += section("4 · Leads", "From lead to job",
                 "Follow your leads all the way to won jobs. The last steps appear when your CRM is connected.")
story += [shot("04-leads", max_h=128 * mm), Spacer(1, 6), legend([
    ("Your funnel", "Leads, qualified leads, estimates and jobs won. Under each step: the share that moved on from the step before."),
    ("How leads reach you", "Phone calls, website forms and Facebook forms, plus how fast your team answers."),
    ("Top areas", "Where your leads come from, so we can focus the budget on the best areas."),
    ("How customers say they found you", "Answers to \"How did you hear about us?\" (asked on forms and calls) next to what "
     "the ad platforms report. It shows what platforms can't see, like friends and family or your trucks. Use it as a second opinion: "
     "people remember the last thing that stuck."),
    ("Latest leads", "The newest leads, what they said brought them, and their status in your CRM. Only you and your team can see names.")])]
story.append(PageBreak())

# ---------------------------------------------------------------- 5 activity
story += section("5 · Activity", "Approvals, team updates and requests",
                 "Everything your team does on your account, and the place to approve changes or ask for something new.")
story += [shot("05-activity", max_h=122 * mm), Spacer(1, 6), legend([
    ("Needs your OK", "Each proposal says what will change and why, with the numbers. Tap Approve or Not now. "
     "Nothing that needs your approval goes live without it. Proposals expire after a few days."),
    ("Tests we are running", "Each test changes one thing and measures one number: what we are testing, why, how we measure it, "
     "when it ends and, at the end, what we learned."),
    ("What your team did", "A day-by-day log of every optimization, with the platform. This is the same log we use internally."),
    ("Ask your team", "Write a request in plain words (a promotion, new photos, holiday hours). You can follow its status: "
     "Received, In progress, Done.")])]
story.append(PageBreak())

# ---------------------------------------------------------------- 6 budget
story += section("6 · Budget & reports", "Where your budget is going",
                 "Track the month's budget, test what a bigger budget could bring, and open past monthly reports.")
story += [shot("06-budget", max_h=120 * mm), Spacer(1, 6), legend([
    ("Monthly plan", "The blue bar is what has been spent; the black line is how much of the month has passed. "
     "If the bar is close to the line, spending is on pace. Spend never goes over your monthly limit: ads pause automatically at 100%."),
    ("What if you invest more?", "Move the slider to see an estimate of leads and cost per lead at another budget, based on your "
     "last 90 days. It is an estimate, not a promise; talk to your manager before changing your plan."),
    ("Monthly reports", "A summary of every month in three parts: Facts (the numbers, the same ones you see in the portal), "
     "What we think (our reading, and how we will check it) and What we don't know yet (missing data and how we'll fix it).")])]
story.append(PageBreak())

# ---------------------------------------------------------------- 7 mobile
mob = shot("07-mobile", max_w=62 * mm, max_h=170 * mm, crop_h=2760)
txt = [Paragraph("7 · ON YOUR PHONE", KICK), Paragraph("The portal in your pocket", H1),
       Paragraph("The portal works in your phone's browser; there is nothing to install. Open <b>portal.astoundz.com</b> and sign in.", P)]
txt += bullets(["The menu moves to the bottom of the screen: Overview, Ads, Leads, Activity and Budget.",
                "The same numbers, filters and approvals as on a computer.",
                "Tip: add it to your home screen. On iPhone tap Share, then Add to Home Screen; on Android tap the menu, then Add to Home screen.",
                "Approvals can be done from the phone in two taps."])
t = Table([[txt, mob]], colWidths=[CW - 68 * mm, 68 * mm])
t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
story += [t, PageBreak()]

# ---------------------------------------------------------------- 8 settings
story += section("8 · Settings & access", "Control who sees what",
                 "Open Settings from the menu at the top. Owners manage the team; everyone manages their own notifications.")
story += [shot("08-settings", max_h=112 * mm), Spacer(1, 6)]
story += [table([
    ["Area", "What you can do"],
    ["Your notifications", "Turn on or off the daily WhatsApp recap, weekly and monthly emails, approval requests and request updates; choose the recap time."],
    ["Security", "2-step verification, change password, new recovery codes, see where you are signed in and sign out of other devices."],
    ["Team & access", "Owners invite people and choose their role, locations, whether they see money figures, and an optional end date."],
    ["Access history", "Who signed in, invited someone or changed access, and when."],
    ["Your data", "Download your results and reports at any time."]], [38 * mm, CW - 38 * mm])]
story += [Spacer(1, 6), table([
    ["Role", "Can do"],
    ["Owner", "Everything, plus team, roles and security. At least one per company."],
    ["Approver", "Sees everything and approves or rejects proposed changes."],
    ["Viewer", "Sees results and activity. No approvals, no invites."],
    ["Reports only", "Downloads reports. Good for an accountant; access can end on a date."]], [38 * mm, CW - 38 * mm])]
story.append(PageBreak())

# ---------------------------------------------------------------- 9 whatsapp
story += section("9 · WhatsApp", "Your daily recap and quick answers",
                 "Every morning you can get a short WhatsApp message with yesterday's results. You can also ask questions about your account "
                 "at any time, in plain words.")
bubble = Table([[Paragraph("Good morning Mark! Yesterday your ads brought <b>19 leads</b> at <b>$25.79</b> each, below your $40 target. "
                           "This month: 412 leads, on pace with your plan. Today we blocked 6 irrelevant searches to keep the budget "
                           "on homeowners. Have a great day!", P)]], colWidths=[120 * mm])
bubble.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), GREEN), ("ROUNDEDCORNERS", [12, 12, 12, 2]),
                            ("LEFTPADDING", (0, 0), (-1, -1), 12), ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                            ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
story += [Paragraph("Example recap (sample data)", SMALL), Spacer(1, 3), bubble, Spacer(1, 10)]
story += [Paragraph("Commands", H2), table([
    ["Send", "What happens"],
    ["REPORT", "You get yesterday's recap right away."],
    ["STOP", "No more daily recaps. You can still ask questions."],
    ["START", "Daily recaps start again."]], [30 * mm, CW - 30 * mm])]
story += [Paragraph("What you can ask", H2)]
story += bullets(["\"How much did we spend yesterday?\" · \"How many leads this month?\" · \"Which platform is working best?\"",
                  "\"Are we on budget?\" · \"What did the team change this week?\""])
story += [Spacer(1, 4), box("The assistant only uses your real account numbers and never shares other clients' information. "
                            "For anything it can't answer (contracts, invoices, new services), it passes your message to your "
                            "account manager, who replies personally. Messages are saved in your portal.")]
story.append(PageBreak())

# ---------------------------------------------------------------- 10 numbers
story += section("10 · Your numbers", "Understanding your numbers", "A few words you will see in the portal and in your reports.")
story += [table([
    ["Term", "What it means"],
    ["Lead", "A person who called, filled a form or sent a message because of an ad."],
    ["Cost per lead", "Money invested divided by leads. Lower is better. Your target is set with your account manager."],
    ["Invested", "What the platforms charged for your ads in the period (your monthly plan has a hard limit)."],
    ["Qualified lead", "A lead your team marked as a real opportunity in your CRM."],
    ["Revenue from ads", "Value of jobs won from ad leads, from your CRM. Shown only when your CRM is connected."],
    ["Back per $1", "Revenue from ads divided by money invested."],
    ["Click rate", "Share of people who saw an ad and clicked it."],
    ["Pacing / on pace", "Whether spending is on track to use the monthly plan by the end of the month, without going over."]],
    [36 * mm, CW - 36 * mm]), Spacer(1, 8)]
story += [Paragraph("Common questions", H2)]
faq = [("When are the numbers updated?", "Every morning by 6:30 AM Central Time, with complete data for the previous day. "
        "Today's numbers appear tomorrow."),
       ("Why is a number a bit different from the Google or Facebook app?", "Platforms keep adjusting the last few days (late "
        "conversions, invalid clicks) and some use a different time zone. The portal uses Central Time and refreshes daily, so small "
        "differences for recent days are normal and disappear after a few days."),
       ("Why don't I see revenue or jobs?", "They appear when your CRM is connected. Sections without data are hidden, not zero."),
       ("Can spending go over my plan?", "No. Your monthly limit is a hard stop: ads pause automatically if it is reached.")]
for q, a in faq:
    story += [Paragraph(f"<b>{q}</b>", P), Paragraph(a, P)]
story.append(PageBreak())

# ---------------------------------------------------------------- 11 privacy & help
story += section("11 · Privacy and help", "Your data is safe, and help is one message away", "")
story += bullets(["Only people you invite can see your portal, and only what their role allows.",
                  "Lead names and contact details are visible only to your company. They never appear in alerts or reports we share.",
                  "Your passwords are never seen by Astoundz. Use 2-step verification for extra protection.",
                  "Every sign-in and access change is recorded in Access history.",
                  "You can download your data at any time from Settings."])
story += [Spacer(1, 8), Paragraph("Getting help", H2)]
story += bullets(["<b>Your account manager</b> is shown at the top of the Overview. Reply on WhatsApp or use <b>Ask your team</b> in Activity.",
                  "<b>Can't sign in?</b> Use Forgot password or Email me a sign-in link. If your invite expired, ask your manager for a new one.",
                  "<b>Something looks wrong?</b> Send a request in Activity with a short description; we answer within 1 business day."])
story += [Spacer(1, 14), box("Astoundz · Houston, TX · astoundz.com", fill=LIGHT, edge=INK)]


def on_page(c, doc):
    c.saveState()
    if doc.page > 1:
        c.drawImage(LOGO, 20 * mm, H - 14 * mm, width=28 * mm, height=28 * mm * lh / lw, mask="auto")
        c.setStrokeColor(LINE)
        c.line(20 * mm, H - 16 * mm, W - 20 * mm, H - 16 * mm)
        c.line(20 * mm, 14 * mm, W - 20 * mm, 14 * mm)
        c.setFont("Helvetica", 7.5)
        c.setFillColor(GRAY)
        c.drawRightString(W - 20 * mm, H - 12.5 * mm, "Client Portal · User Guide")
        c.drawString(20 * mm, 9.5 * mm, "Sample data in screenshots. Your portal shows your own numbers.")
        c.drawRightString(W - 20 * mm, 9.5 * mm, str(doc.page))
    else:
        c.setFillColor(RED)
        c.rect(0, 0, W, 6 * mm, stroke=0, fill=1)
    c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=22 * mm, bottomMargin=20 * mm,
                      title="Astoundz Client Portal - User Guide", author="Astoundz")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)], onPage=on_page)])
doc.build(story)
print("ok", OUT)
