import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Table, TableStyle, PageBreak, KeepTogether, NextPageTemplate)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

OUT = sys.argv[1]
W, H = A4

NAVY = colors.HexColor("#14213D")
ACC = colors.HexColor("#E85D2A")
TEAL = colors.HexColor("#1F7A8C")
GRAY = colors.HexColor("#5B6170")
LIGHT = colors.HexColor("#F2F4F7")
LINE = colors.HexColor("#D5D9E0")
GOOG = colors.HexColor("#2F6FD6")
META = colors.HexColor("#6A4FD6")
TIK = colors.HexColor("#111318")

base = dict(fontName="Helvetica", fontSize=9.6, leading=14, textColor=colors.HexColor("#1E2230"))
P = ParagraphStyle("p", **base, spaceAfter=6)
PS = ParagraphStyle("ps", **{**base, "fontSize": 8.6, "leading": 12})
PSW = ParagraphStyle("psw", parent=PS, textColor=colors.white, fontName="Helvetica-Bold")
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=19, leading=23, textColor=NAVY, spaceBefore=4, spaceAfter=4)
KICK = ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=ACC, spaceAfter=2)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=NAVY, spaceBefore=10, spaceAfter=4)
H3 = ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=10.5, leading=14, textColor=TEAL, spaceBefore=6, spaceAfter=2)
BUL = ParagraphStyle("b", parent=P, leftIndent=12, bulletIndent=2, spaceAfter=2)


def bullets(items, style=BUL):
    return [Paragraph(t, style, bulletText="•") for t in items]


def section(kicker, title):
    return [Paragraph(kicker.upper(), KICK), Paragraph(title, H1),
            Table([[""]], colWidths=[28 * mm], rowHeights=[2.2],
                  style=[("BACKGROUND", (0, 0), (-1, -1), ACC)], hAlign="LEFT"),
            Spacer(1, 8)]


def table(rows, widths, header_bg=NAVY, zebra=True):
    data = []
    for i, r in enumerate(rows):
        st = PSW if i == 0 else PS
        data.append([Paragraph(str(c), st) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), header_bg),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
             ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
             ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE)]
    if zebra:
        for i in range(1, len(rows)):
            if i % 2 == 0:
                style.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
    t.setStyle(TableStyle(style))
    return t


def callout(text, color=TEAL):
    t = Table([[Paragraph(text, P)]], colWidths=[W - 40 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, color),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def agent_card(code, name, layer_color, mission, tasks, tools, autonomy, kpi):
    head = Table([[Paragraph(f"<font color='white'><b>{code}</b></font>", PS),
                   Paragraph(f"<font color='white'><b>{name}</b></font>", ParagraphStyle("x", parent=P, fontSize=11))]],
                 colWidths=[16 * mm, W - 56 * mm])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), layer_color),
                              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                              ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    lab = ParagraphStyle("lab", parent=PS, fontName="Helvetica-Bold", textColor=GRAY)
    body = Table([
        [Paragraph("Missão", lab), Paragraph(mission, PS)],
        [Paragraph("Tarefas", lab), [Paragraph(t, PS, bulletText="•") for t in tasks]],
        [Paragraph("Ferramentas", lab), Paragraph(tools, PS)],
        [Paragraph("Autonomia", lab), Paragraph(autonomy, PS)],
        [Paragraph("KPI do agente", lab), Paragraph(kpi, PS)],
    ], colWidths=[26 * mm, W - 66 * mm])
    body.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("LINEBELOW", (0, 0), (-1, -2), 0.3, LINE),
                              ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                              ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return KeepTogether([head, body, Spacer(1, 10)])


# ---------- diagram ----------
def arch_diagram():
    dw, dh = W - 40 * mm, 290
    d = Drawing(dw, dh)

    def box(x, y, w, h, fill, title, sub=None, tc=colors.white):
        d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=fill, strokeColor=None))
        d.add(String(x + w / 2, y + h / 2 + (3 if sub else -3), title, fontName="Helvetica-Bold",
                     fontSize=8.2, fillColor=tc, textAnchor="middle"))
        if sub:
            d.add(String(x + w / 2, y + h / 2 - 8, sub, fontName="Helvetica", fontSize=6.6,
                         fillColor=tc, textAnchor="middle"))

    def arrow(x1, y1, x2, y2, c=GRAY):
        d.add(Line(x1, y1, x2, y2, strokeColor=c, strokeWidth=1))
        d.add(Polygon([x2, y2, x2 - 3, y2 + 5, x2 + 3, y2 + 5], fillColor=c, strokeColor=None))

    # human layer
    box(0, dh - 22, dw, 20, colors.HexColor("#FDEBE4"), "HUMANO  -  Gestor de Tráfego / Account Manager (aprova, decide, fala com o cliente)", tc=NAVY)
    # orchestrator
    ow = 120 * mm
    ox = (dw - ow) / 2
    box(ox, dh - 54, ow, 24, NAVY, "A0  ORQUESTRADOR (Chief of Staff)", "recebe pedidos, roteia, aplica regras, guarda memória do cliente")
    arrow(dw / 2, dh - 22, dw / 2, dh - 30)

    # layers
    ly = dh - 162
    lw = (dw - 3 * 6) / 4
    layers = [
        ("PLANEJAR", TEAL, [("A1 Onboarding", 0), ("A2 Estrategista", 0), ("A3 Pesquisa", 0),
                            ("A15 Tendências/Creators", 1), ("A18 Novos Negócios", 1)]),
        ("CRIAR", ACC, [("A4 Criativo/Copy", 0), ("A5 Google Builder", 0), ("A6 Meta Builder", 0),
                        ("A13 TikTok Builder", 1), ("A17 Landing Pages/CRO", 1), ("A19 Landing WordPress", 1)]),
        ("OTIMIZAR", GOOG, [("A7 Tracking", 0), ("A8 Otimizador Google", 0), ("A9 Otimizador Meta", 0),
                            ("A14 Otimizador TikTok", 1), ("A16 Experimentos", 1)]),
        ("PROVAR", META, [("A10 Analista", 0), ("A11 Leads/CRM", 0), ("A12 Guardião QA", 0)]),
    ]
    bh = 95
    for i, (name, col, items) in enumerate(layers):
        x = i * (lw + 6)
        arrow(dw / 2, dh - 54, x + lw / 2, ly + bh - 4, c=LINE)
        d.add(Rect(x, ly - 4, lw, bh, rx=5, ry=5, fillColor=colors.white, strokeColor=col, strokeWidth=1.2))
        d.add(Rect(x, ly + bh - 18, lw, 14, rx=5, ry=5, fillColor=col, strokeColor=None))
        d.add(String(x + lw / 2, ly + bh - 14, name, fontName="Helvetica-Bold", fontSize=8, fillColor=colors.white, textAnchor="middle"))
        for j, (it, new) in enumerate(items):
            d.add(String(x + 6, ly + bh - 32 - j * 11, it, fontName="Helvetica-Bold" if new else "Helvetica",
                         fontSize=7.4, fillColor=ACC if new else NAVY))
    d.add(String(dw, ly - 14, "em laranja: agentes adicionados a partir da versão 2.0", fontName="Helvetica-Oblique", fontSize=6.8,
                 fillColor=ACC, textAnchor="end"))

    # intelligence layer
    iy = 64
    d.add(Rect(0, iy, dw, 34, rx=5, ry=5, fillColor=colors.HexColor("#FFF4EE"), strokeColor=ACC, strokeWidth=1.2))
    d.add(String(dw / 2, iy + 22, "CAMADA DE INTELIGÊNCIA  (8 melhorias incorporadas)", fontName="Helvetica-Bold",
                 fontSize=8.2, fillColor=ACC, textAnchor="middle"))
    d.add(String(dw / 2, iy + 9, "M1 Biblioteca  |  M2 Avaliação  |  M3 Incrementalidade  |  M4 Tracking servidor  |  "
                 "M5 Portal  |  M6 Verba preditiva  |  M7 Landing pages  |  M8 Vendas", fontName="Helvetica",
                 fontSize=6.6, fillColor=NAVY, textAnchor="middle"))
    arrow(dw / 2, ly - 4, dw / 2, iy + 34)

    # tool layer
    ty = 34
    box(0, ty, dw, 20, colors.HexColor("#E8EEF8"), "FERRAMENTAS:  Google Ads API + MCP oficial  |  Meta API  |  TikTok API  |  GTM server-side  |  n8n  |  CRM", tc=NAVY)
    arrow(dw / 2, iy, dw / 2, ty + 20)
    cw = (dw - 12) / 3
    box(0, 4, cw, 22, GOOG, "Contas Google Ads", "via MCC da Astoundz")
    box(cw + 6, 4, cw, 22, META, "Contas Meta Ads", "via Business Manager")
    box(2 * (cw + 6), 4, cw, 22, TIK, "Contas TikTok Ads", "via TikTok Business Center")
    return d


def loop_diagram():
    dw, dh = W - 40 * mm, 50
    d = Drawing(dw, dh)
    steps = [("Briefing", TEAL), ("Plano", TEAL), ("Criativos", ACC), ("Montagem\n(pausada)", ACC),
             ("Aprovação\nhumana", colors.HexColor("#C0392B")), ("Ativar", GOOG), ("Otimizar", GOOG), ("Relatório", META)]
    n = len(steps)
    bw = (dw - (n - 1) * 5) / n
    for i, (s, c) in enumerate(steps):
        x = i * (bw + 5)
        d.add(Rect(x, 14, bw, 30, rx=4, ry=4, fillColor=c, strokeColor=None))
        lines = s.split("\n")
        for k, ln in enumerate(lines):
            d.add(String(x + bw / 2, 30 - (k * 9) + (4 if len(lines) > 1 else 0), ln, fontName="Helvetica-Bold",
                         fontSize=7.2, fillColor=colors.white, textAnchor="middle"))
    d.add(Line(dw - bw / 2, 14, dw - bw / 2, 4, strokeColor=GRAY))
    d.add(Line(dw - bw / 2, 4, (bw + 5) * 6 + bw / 2, 4, strokeColor=GRAY))
    d.add(Line((bw + 5) * 6 + bw / 2, 4, (bw + 5) * 6 + bw / 2, 12, strokeColor=GRAY))
    d.add(Polygon([(bw + 5) * 6 + bw / 2, 14, (bw + 5) * 6 + bw / 2 - 3, 9, (bw + 5) * 6 + bw / 2 + 3, 9], fillColor=GRAY, strokeColor=None))
    d.add(String(dw - 2 * bw, -4, "ciclo contínuo de aprendizado", fontName="Helvetica-Oblique", fontSize=7, fillColor=GRAY, textAnchor="middle"))
    return d


def gantt():
    rows = [("M1 Biblioteca de aprendizados", 7, 9, 26), ("M2 Avaliação dos agentes", 1, 13, 26),
            ("M3 Incrementalidade", 14, 20, 26), ("M4 Tracking no servidor", 4, 6, 17),
            ("M5 Portal do cliente", 10, 13, 26), ("M6 Verba preditiva", 4, 6, 26),
            ("M7 Landing pages e CRO", 7, 9, 26), ("M8 Vendas da agência", 18, 22, 26),
            ("Google Ads MCP oficial", 1, 3, 26, 1), ("n8n (automação)", 1, 6, 26, 1),
            ("Algoritmos de otimização", 10, 17, 26, 1), ("Medição avançada", 14, 22, 26, 1),
            ("A19 Landing pages WordPress", 4, 9, 26, 1)]
    dw = W - 40 * mm
    lab = 52 * mm
    rh = 15
    top = 16
    dh = top + rh * len(rows) + 4
    d = Drawing(dw, dh)
    gx, gw = lab, dw - lab
    wk = gw / 26.0
    for m in range(6):
        x = gx + m * gw / 6
        d.add(Rect(x, 0, gw / 6, dh - top, fillColor=LIGHT if m % 2 == 0 else colors.white, strokeColor=None))
        d.add(String(x + gw / 12, dh - 11, f"Mês {m + 1}", fontName="Helvetica-Bold", fontSize=7.5,
                     fillColor=NAVY, textAnchor="middle"))
    for i, row in enumerate(rows):
        name, s0, s1, s2 = row[:4]
        tool = len(row) > 4
        dark, light = (TEAL, colors.HexColor("#BFDDE3")) if tool else (ACC, colors.HexColor("#F8C9B5"))
        y = dh - top - (i + 1) * rh + 3
        d.add(String(0, y + 3, name, fontName="Helvetica-Bold" if tool else "Helvetica", fontSize=7.6,
                     fillColor=TEAL if tool else NAVY))
        d.add(Rect(gx + (s0 - 1) * wk, y, (s2 - s0 + 1) * wk, 9, rx=3, ry=3, fillColor=light, strokeColor=None))
        d.add(Rect(gx + (s0 - 1) * wk, y, (s1 - s0 + 1) * wk, 9, rx=3, ry=3, fillColor=dark, strokeColor=None))
    return d


def lp_flow():
    dw, dh = W - 40 * mm, 58
    d = Drawing(dw, dh)
    steps = [("1 Briefing", "A17 + A4", TEAL), ("2 Template", "Biblioteca Divi", TEAL), ("3 Montagem", "A19 rascunho", ACC),
             ("4 Formulário", "Gravity + UTMs", ACC), ("5 QA", "A12", colors.HexColor("#C0392B")),
             ("6 Aprovação", "gestor + cliente", colors.HexColor("#C0392B")), ("7 Publicar", "cache + anúncios", GOOG)]
    n = len(steps)
    bw = (dw - (n - 1) * 6) / n
    for i, (t, sub, c) in enumerate(steps):
        x = i * (bw + 6)
        d.add(Rect(x, 14, bw, 36, rx=4, ry=4, fillColor=c, strokeColor=None))
        d.add(String(x + bw / 2, 34, t, fontName="Helvetica-Bold", fontSize=7.6, fillColor=colors.white, textAnchor="middle"))
        d.add(String(x + bw / 2, 22, sub, fontName="Helvetica", fontSize=6.4, fillColor=colors.white, textAnchor="middle"))
        if i < n - 1:
            d.add(Polygon([x + bw + 1, 28, x + bw + 5, 32, x + bw + 1, 36], fillColor=GRAY, strokeColor=None))
    d.add(String(dw / 2, 2, "a página só vai ao ar depois das etapas 5 e 6; até lá fica como rascunho no WordPress",
                 fontName="Helvetica-Oblique", fontSize=7, fillColor=GRAY, textAnchor="middle"))
    return d


def improvement_card(code, name, owner, how, deliver, tools, when, kpi, color=None):
    color = color or ACC
    head = Table([[Paragraph(f"<font color='white'><b>{code}</b></font>", PS),
                   Paragraph(f"<font color='white'><b>{name}</b></font>", ParagraphStyle("xm", parent=P, fontSize=11)),
                   Paragraph(f"<font color='white'>Dono: <b>{owner}</b></font>", ParagraphStyle("xo", parent=PS, alignment=2))]],
                 colWidths=[14 * mm, W - 110 * mm, 56 * mm])
    head.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                              ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    lab = ParagraphStyle("labm", parent=PS, fontName="Helvetica-Bold", textColor=GRAY)
    body = Table([
        [Paragraph("Como funciona", lab), [Paragraph(t, PS, bulletText="•") for t in how]],
        [Paragraph("Entregáveis", lab), Paragraph(deliver, PS)],
        [Paragraph("Ferramentas", lab), Paragraph(tools, PS)],
        [Paragraph("Quando", lab), Paragraph(when, PS)],
        [Paragraph("Indicador", lab), Paragraph(kpi, PS)],
    ], colWidths=[26 * mm, W - 66 * mm])
    body.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -2), 0.3, LINE),
                              ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                              ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return KeepTogether([head, body, Spacer(1, 10)])


# ---------- page decorations ----------
def cover(c, doc):
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(ACC)
    c.rect(0, H - 14 * mm, W, 14 * mm, fill=1, stroke=0)
    c.rect(20 * mm, 120 * mm, 40 * mm, 3, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(20 * mm, H - 9.3 * mm, "ASTOUNDZ  |  PLANEJAMENTO INTERNO")
    c.setFont("Helvetica-Bold", 34)
    c.drawString(20 * mm, 190 * mm, "Estrutura de")
    c.drawString(20 * mm, 176 * mm, "Agentes de IA")
    c.setFont("Helvetica", 17)
    c.setFillColor(colors.HexColor("#C9D3E6"))
    c.drawString(20 * mm, 160 * mm, "para gestão de campanhas Google Ads, Meta Ads e TikTok Ads")
    c.setFont("Helvetica", 10.5)
    c.setFillColor(colors.white)
    y = 108 * mm
    for ln in ["19 agentes especializados + 1 orquestrador",
               "Google Ads, Meta Ads e TikTok Ads integrados",
               "Camada de inteligência com 8 melhorias incorporadas",
               "Google Ads MCP oficial, medição avançada, algoritmos e n8n",
               "Novo: A19 cria landing pages no WordPress com o template do site",
               "Fluxos, regras de segurança e aprovação humana",
               "Stack técnica, cronograma e roadmap de 6 meses"]:
        c.drawString(20 * mm, y, "-  " + ln)
        y -= 7 * mm
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#9AA6BF"))
    c.drawString(20 * mm, 20 * mm, "astoundz.com  |  Houston, TX  |  Versão 3.2  |  Novembro 2026")
    c.restoreState()


def page(c, doc):
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, H - 8 * mm, W, 8 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(20 * mm, H - 5.3 * mm, "ASTOUNDZ  |  ESTRUTURA DE AGENTES DE IA  -  GOOGLE ADS, META ADS & TIKTOK ADS")
    c.setFillColor(GRAY)
    c.setFont("Helvetica", 7.5)
    c.drawRightString(W - 20 * mm, 10 * mm, f"{doc.page}")
    c.setStrokeColor(LINE)
    c.line(20 * mm, 14 * mm, W - 20 * mm, 14 * mm)
    c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm,
                      bottomMargin=20 * mm, title="Estrutura de Agentes de IA - Astoundz",
                      author="Astoundz", subject="Agentes para Google Ads, Meta Ads e TikTok Ads")
fr = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate("cover", [fr], onPage=cover), PageTemplate("body", [fr], onPage=page)])

s = [NextPageTemplate("body"), PageBreak()]

# ---------- 1. Sumário executivo ----------
s += section("01  Sumário executivo", "Por que uma estrutura de agentes")
s.append(Paragraph(
    "A Astoundz gerencia Google Ads, Meta Ads e TikTok Ads para vários clientes ao mesmo tempo: negócios locais, franquias, "
    "e-commerce, B2B, imobiliárias, escritórios de advocacia e outros. A maior parte do tempo do gestor vai para "
    "tarefas repetitivas: revisar termos de busca, checar ritmo de verba, trocar criativos cansados, montar relatórios. "
    "Este documento propõe uma <b>equipe de agentes de IA</b>, cada um com uma função clara, coordenados por um "
    "orquestrador e sempre sob supervisão humana.", P))
s.append(Paragraph("Objetivos", H2))
s += bullets([
    "<b>Escala:</b> cada gestor passa a cuidar de 2 a 3 vezes mais contas, sem cair a qualidade.",
    "<b>Velocidade:</b> problemas (verba estourando, conversão parada, anúncio reprovado) detectados em horas, não em dias.",
    "<b>Padrão:</b> toda conta segue o mesmo checklist de boas práticas da agência.",
    "<b>Transparência:</b> relatórios automáticos e claros para o cliente, alinhados à promessa \"sem surpresas\" da Astoundz.",
    "<b>Segurança:</b> nenhum agente gasta dinheiro do cliente sem regra ou aprovação humana.",
    "<b>Inteligência:</b> a agência aprende com todos os clientes ao mesmo tempo e prova, com testes, o valor real da mídia.",
    "<b>Crescimento:</b> a mesma estrutura ajuda a conquistar clientes novos e a reter os atuais.",
])
s.append(Spacer(1, 6))
s.append(callout(
    "<b>Princípio central:</b> os agentes <b>preparam, analisam e recomendam</b>. O humano <b>aprova e decide</b>. "
    "A autonomia aumenta aos poucos, só depois que cada agente provar que acerta."))
s.append(Spacer(1, 8))
s.append(Paragraph("A equipe em resumo", H2))
s.append(table([
    ["Camada", "Agentes", "O que resolve"],
    ["Coordenação", "A0 Orquestrador", "Um único ponto de entrada; roteia tarefas e guarda o contexto de cada cliente"],
    ["Planejar", "A1 Onboarding, A2 Estrategista, A3 Pesquisa, <b>A15 Tendências/Creators, A18 Novos Negócios</b>", "Entender o cliente, definir mídia/verba, achar palavras-chave, tendências e novos clientes"],
    ["Criar", "A4 Criativo/Copy, A5 Google Builder, A6 Meta Builder, <b>A13 TikTok Builder, A17 Landing Pages/CRO, A19 Construtor WordPress</b>", "Textos, vídeos, landing pages no WordPress e montagem das campanhas (sempre pausadas)"],
    ["Otimizar", "A7 Tracking, A8 Otim. Google, A9 Otim. Meta, <b>A14 Otim. TikTok, A16 Experimentos</b>", "Medição correta, otimização diária e testes que provam o que funciona"],
    ["Provar", "A10 Analista, A11 Leads/CRM, A12 Guardião QA", "Relatórios, qualidade dos leads, políticas e limites de risco"],
    ["Inteligência (transversal)", "M1 a M8: biblioteca, avaliação dos agentes, incrementalidade, tracking no servidor, portal, verba preditiva, landing pages, vendas",
     "Sistemas que todos os agentes usam; cada melhoria tem um agente responsável (seção 08)"],
], [24 * mm, 70 * mm, W - 134 * mm]))
s.append(Spacer(1, 6))
s.append(Paragraph("<i>Em negrito: agentes novos da versão 2.0. A versão 3.0 incorpora as 8 melhorias (M1 a M8) como parte do projeto.</i>",
                   ParagraphStyle("note0", parent=PS, textColor=GRAY)))

# ---------- 2. Arquitetura ----------
s.append(PageBreak())
s += section("02  Arquitetura", "Como os agentes se organizam")
s.append(Paragraph(
    "A estrutura é em camadas. O humano fala com o <b>Orquestrador</b>, que distribui o trabalho para os agentes "
    "especialistas. Os agentes nunca acessam as contas diretamente: usam ferramentas (MCP/APIs) com permissões "
    "controladas, e toda ação que altera verba ou publica anúncio passa pelo <b>Guardião QA</b>.", P))
s.append(Spacer(1, 4))
s.append(arch_diagram())
s.append(Spacer(1, 10))
s.append(Paragraph("Ciclo de vida de uma campanha", H2))
s.append(loop_diagram())
s.append(Spacer(1, 12))
s.append(Paragraph("Regras de arquitetura", H2))
s += bullets([
    "<b>Uma pasta (ou página) por cliente</b> com a \"memória\" do cliente: briefing, tom de voz, ofertas, metas de CPA/ROAS, histórico de decisões. Todos os agentes leem dali antes de agir.",
    "<b>Especialização:</b> cada agente faz poucas coisas e faz bem. Agentes de Google, Meta e TikTok são separados, porque as plataformas e as regras são diferentes.",
    "<b>Tudo é registrado:</b> cada ação gera um log (quem, o quê, por quê, antes/depois). Isso protege a agência e alimenta o relatório ao cliente.",
    "<b>Campanhas nascem pausadas.</b> Ativar, aumentar verba ou mudar segmentação sempre passa por regra ou aprovação.",
    "<b>Camada de inteligência compartilhada:</b> biblioteca de aprendizados, avaliações, previsões e portal são usados por todos os agentes, mas cada um tem um único dono responsável.",
])

# ---------- 3. Agentes ----------
s.append(PageBreak())
s += section("03  Os agentes", "Ficha de cada agente")
s.append(Paragraph(
    "Níveis de autonomia usados abaixo: <b>N0</b> só leitura | <b>N1</b> sugere, humano executa | "
    "<b>N2</b> executa após aprovação | <b>N3</b> executa sozinho dentro de limites definidos.", P))
s.append(Spacer(1, 4))

s.append(agent_card("A0", "Orquestrador (Chief of Staff)", NAVY,
    "Ponto único de contato do time. Entende o pedido, quebra em tarefas, chama os agentes certos e consolida a resposta.",
    ["Rotear pedidos (\"crie campanha de Search para o cliente X\") para A2 - A5 - A12.",
     "Carregar o contexto do cliente antes de cada tarefa.",
     "Manter fila de aprovações pendentes e lembrar o gestor.",
     "Disparar rotinas agendadas (diária, semanal, mensal) a partir do n8n."],
    "Memória do cliente (pastas/Notion), n8n (agendamento, alertas e aprovações), todos os demais agentes.",
    "N1 - não altera contas; apenas coordena.",
    "Tempo médio de resposta a pedidos; % de tarefas concluídas sem retrabalho."))

s.append(agent_card("A1", "Onboarding de Cliente", TEAL,
    "Transformar um cliente novo em um \"perfil\" completo que todos os agentes conseguem usar.",
    ["Conduzir questionário de briefing (oferta, público, região, ticket, margem, sazonalidade).",
     "Ler site, redes sociais e Google Business Profile do cliente.",
     "Auditar contas existentes (estrutura, tracking, histórico, desperdício); no Google, via MCP oficial.",
     "Gerar o documento do cliente: tom de voz, palavras proibidas, metas de CPA/ROAS, verba."],
    "Navegador/leitura de sites, Google Ads API e Meta API (leitura), formulário de briefing.",
    "N0/N1 - só leitura nas contas.",
    "Onboarding concluído em até 48h; auditoria com lista priorizada de correções."))

s.append(agent_card("A2", "Estrategista de Mídia", TEAL,
    "Definir onde, quanto e como investir: plano de mídia por cliente.",
    ["Dividir verba entre Google (demanda existente), Meta e TikTok (geração de demanda), usando o modelo de mix de mídia quando o cliente tiver dados suficientes.",
     "Desenhar funil: topo (alcance/vídeo), meio (tráfego/engajamento), fundo (conversão/remarketing).",
     "Escolher tipos de campanha: Search, Performance Max, Demand Gen, Local Services; Advantage+, Leads, Vendas; TikTok Smart+, Spark Ads, Lead Generation.",
     "Consultar a biblioteca de aprendizados (M1) do setor antes de montar o plano.",
     "Projetar resultados (cliques, leads, CPA) com base em benchmarks e histórico."],
    "Dados de A1 e A3, histórico das contas, benchmarks do setor.",
    "N1 - entrega plano para aprovação do gestor e do cliente.",
    "Diferença entre projeção e resultado real após 60 dias."))

s.append(agent_card("A3", "Pesquisa: Palavras-chave e Concorrência", TEAL,
    "Encontrar oportunidades e entender o que os concorrentes estão fazendo.",
    ["Pesquisar palavras-chave, volumes e CPC estimado (Keyword Planner).",
     "Montar listas de palavras negativas iniciais por setor.",
     "Analisar anúncios ativos dos concorrentes na Biblioteca de Anúncios da Meta e no TikTok Creative Center.",
     "Mapear ofertas, preços e ângulos de comunicação da concorrência."],
    "Google Ads Keyword Planner, Meta Ad Library, TikTok Creative Center, pesquisa web.",
    "N0 - só leitura.",
    "% das palavras sugeridas que geram conversão; ideias de ângulo aproveitadas."))

s.append(agent_card("A4", "Criativo e Copywriter", ACC,
    "Produzir textos e variações de criativos dentro do tom de voz do cliente e dos limites de cada plataforma.",
    ["Google: 15 títulos (até 30 caracteres) e 4 descrições (até 90) por anúncio responsivo; sitelinks e extensões.",
     "Meta: texto principal, título, descrição, CTA; roteiros curtos para Reels/Stories.",
     "TikTok: roteiros nativos em vídeo vertical (gancho nos 3 primeiros segundos, linguagem de creator, legenda e CTA).",
     "Gerar variações para testes A/B (ângulo de dor, prova social, oferta, urgência), partindo dos vencedores da biblioteca (M1).",
     "Briefing de imagens/vídeos para o designer ou geração de variações de imagem."],
    "Documento de tom de voz (A1), dados de criativos vencedores (A9), geração de imagem.",
    "N2 - todo criativo é revisado por humano antes de subir.",
    "CTR e taxa de conversão dos criativos do agente vs. média da conta."))

s.append(agent_card("A5", "Construtor Google Ads", GOOG,
    "Montar campanhas Google Ads tecnicamente corretas, seguindo o padrão da agência.",
    ["Criar campanhas, grupos de anúncios, palavras-chave, anúncios e extensões.",
     "Configurar localização, horário, dispositivos, lances e conversões principais.",
     "Montar Performance Max com grupos de recursos e sinais de público.",
     "Aplicar convenção de nomes da Astoundz (ex.: CLIENTE_GOOG_SEARCH_SERVICO_CIDADE)."],
    "Google Ads API via conta MCC da agência.",
    "N2 - cria tudo <b>pausado</b>; ativação só após aprovação.",
    "Zero erros de configuração encontrados pelo Guardião QA."))

s.append(agent_card("A6", "Construtor Meta Ads", META,
    "Montar campanhas Meta (Facebook e Instagram) corretas e prontas para aprovação.",
    ["Criar campanha, conjuntos de anúncios e anúncios (imagem, vídeo, carrossel).",
     "Configurar públicos: personalizados, semelhantes (lookalike), Advantage+.",
     "Criar formulários de lead instantâneo e conectar ao CRM.",
     "Marcar a <b>Categoria Especial de Anúncio</b> quando exigido (imóveis, emprego, crédito)."],
    "Meta Marketing API via Business Manager da agência. Atenção: verba da Meta é informada em centavos.",
    "N2 - cria tudo <b>pausado</b>; ativação só após aprovação.",
    "Taxa de anúncios aprovados na primeira tentativa."))

s.append(agent_card("A7", "Tracking e Mensuração", GOOG,
    "Garantir que cada conversão é medida corretamente. Sem dado bom, nenhuma otimização funciona.",
    ["Auditar GA4, Google Tag Manager, tag do Google Ads, Pixel da Meta e Pixel do TikTok.",
     "Configurar Conversões Otimizadas (Google), API de Conversões (Meta CAPI) e Events API (TikTok).",
     "<b>Dono da M4:</b> implantar tracking no servidor (GTM server-side) em todos os clientes e manter o padrão único de UTMs.",
     "Importar conversões offline do CRM (lead que virou venda).",
     "Alertar quando uma conversão para de registrar."],
    "GA4, GTM web e server-side, Google Ads API, Meta Events Manager/CAPI, TikTok Events Manager/Events API, CRM.",
    "N1/N2 - sugere e implementa com aprovação.",
    "% de contas com tracking verde; qualidade de correspondência de eventos; tempo até detectar conversão quebrada."))

s.append(agent_card("A8", "Otimizador Google Ads", GOOG,
    "Melhorar o desempenho diário das contas Google.",
    ["Revisar termos de busca e adicionar negativas.",
     "Ajustar lances e metas (CPA/ROAS desejado) e controlar ritmo de verba.",
     "Pausar palavras e anúncios com gasto alto e zero conversão.",
     "Acompanhar Índice de Qualidade, parcela de impressões e recomendações do Google (filtrando as que só aumentam gasto)."],
    "Google Ads MCP oficial (consultas e diagnóstico), Google Ads API, controlador de ritmo de verba, regras do cliente.",
    "N3 dentro de limites (ex.: negativas e pausas de itens sem conversão); N2 para mudanças de verba acima de 20%.",
    "Redução do CPA e do gasto desperdiçado mês a mês."))

s.append(agent_card("A9", "Otimizador Meta Ads", META,
    "Melhorar o desempenho diário das contas Meta.",
    ["Detectar fadiga criativa (CTR caindo + frequência subindo) e pedir novos criativos ao A4.",
     "Realocar verba entre conjuntos e escalar vencedores aos poucos (até 20% a cada 3 dias).",
     "Pausar anúncios com CPA acima de 2x a meta após volume mínimo.",
     "Monitorar saúde do Pixel/CAPI e qualidade de correspondência de eventos."],
    "Meta Marketing API, regras do cliente.",
    "N3 dentro de limites (pausas e realocações pequenas); N2 para aumentos de verba.",
    "Redução do CPA; tempo de reação à fadiga criativa."))

s.append(agent_card("A10", "Analista e Relatórios", META,
    "Transformar dados em relatórios claros para o cliente e insights para o time.",
    ["Relatório semanal resumido e mensal completo, em inglês para o cliente, com marca Astoundz.",
     "Explicar o \"porquê\" das variações, não só os números.",
     "Detectar anomalias (queda brusca, pico de custo) e alertar o gestor.",
     "<b>Dono da M5:</b> manter o portal do cliente atualizado todos os dias (Google + Meta + TikTok).",
     "<b>Dono da M6:</b> prever gasto e resultado até o fim do mês e alertar desvios aos otimizadores."],
    "Google Ads MCP oficial, Meta API, TikTok API, GA4, Supabase (dados sincronizados pelo n8n), portal do cliente.",
    "N1 - o gestor revisa antes de enviar relatórios; dados do portal são publicados automaticamente.",
    "Relatórios no prazo; erro da previsão de verba; uso do portal pelos clientes."))

s.append(agent_card("A11", "Qualidade de Leads e CRM", META,
    "Fechar o ciclo: saber quais campanhas geram clientes de verdade, não só leads.",
    ["Enviar leads de formulários Meta, Google e TikTok para o CRM em tempo real.",
     "Classificar leads (qualificado, sem perfil, spam) com base nas respostas.",
     "Medir velocidade de resposta do cliente ao lead e alertar quando estiver lenta.",
     "Devolver dados de venda às plataformas (conversões offline)."],
    "Fluxos n8n (lead em tempo real e conversões offline), CRM do cliente (HubSpot, GoHighLevel etc.), A7.",
    "N2.",
    "Custo por lead qualificado e custo por venda."))

s.append(agent_card("A12", "Guardião QA, Compliance e Avaliação", colors.HexColor("#C0392B"),
    "A última barreira antes de qualquer mudança chegar à conta do cliente, e o \"auditor\" dos outros agentes.",
    ["Checar cada campanha antes de ativar: URL, tracking, ortografia, segmentação, verba diária.",
     "Validar políticas: Categorias Especiais da Meta, regras de saúde, jurídico, finanças e imóveis no Google, setores restritos no TikTok.",
     "Bloquear ações fora dos limites (verba acima do teto mensal, mudança grande sem aprovação).",
     "Verificar promessas proibidas nos anúncios (ex.: \"resultado garantido\").",
     "<b>Dono da M2:</b> rodar os casos de teste, dar nota mensal a cada agente e propor mudanças de autonomia."],
    "Leitura de todas as APIs, checklist da agência, regras de cada cliente, pasta avaliacoes/.",
    "Pode <b>bloquear</b> ações; nunca cria ou ativa nada.",
    "Zero incidentes de verba estourada ou conta bloqueada."))

# ---------- TikTok ----------
s.append(PageBreak())
s += section("03b  TikTok Ads", "Integrando o TikTok à estrutura")
s.append(Paragraph(
    "O TikTok entra como o terceiro canal, focado em <b>alcance e geração de demanda</b> entre públicos mais jovens "
    "e em produtos visuais. Ele funciona diferente do Google e da Meta: o criativo é o principal fator de resultado "
    "e os vídeos cansam muito rápido. Por isso a estrutura ganha dois agentes dedicados e os agentes existentes "
    "passam a cobrir o TikTok também.", P))
s.append(Paragraph("Papel de cada plataforma", H2))
s.append(table([
    ["", "Google Ads", "Meta Ads", "TikTok Ads"],
    ["Papel no funil", "Captura demanda existente (quem já procura)", "Gera e reaquece demanda", "Gera demanda e descoberta"],
    ["Fator nº 1 de resultado", "Palavra-chave e intenção", "Público + criativo", "Criativo nativo (parece conteúdo, não anúncio)"],
    ["Vida útil do criativo", "Meses", "2 a 6 semanas", "7 a 14 dias"],
    ["Melhor para", "Serviços locais, B2B, urgência", "E-commerce, leads, remarketing", "E-commerce, marcas de consumo, público 18-34"],
    ["Formatos-chave", "Search, PMax, Demand Gen", "Advantage+, Reels, Leads", "Smart+, Spark Ads, Lead Gen, TikTok Shop"],
], [32 * mm, (W - 72 * mm) / 3, (W - 72 * mm) / 3, (W - 72 * mm) / 3]))
s.append(Spacer(1, 4))
s.append(Paragraph("<i>A vida útil dos criativos é uma referência de mercado; o Otimizador mede a fadiga real de cada conta.</i>",
                   ParagraphStyle("note1", parent=PS, textColor=GRAY)))
s.append(Paragraph("O que muda nos agentes existentes", H2))
s.append(table([
    ["Agente", "Nova responsabilidade com TikTok"],
    ["A2 Estrategista", "Decide se o cliente tem perfil para TikTok e quanto da verba vai para lá (sugestão inicial: 10-20% como teste)"],
    ["A3 Pesquisa", "Monitora tendências, sons e anúncios que mais performam no TikTok Creative Center"],
    ["A4 Criativo", "Escreve roteiros nativos de 9-34 segundos com gancho forte nos 3 primeiros segundos"],
    ["A7 Tracking", "Instala Pixel do TikTok + Events API e valida eventos"],
    ["A10 Analista", "Inclui TikTok no relatório consolidado, com métricas de vídeo (retenção, visualização de 2s e 6s)"],
    ["A11 Leads/CRM", "Conecta os formulários de lead do TikTok ao CRM"],
    ["A12 Guardião QA", "Verifica políticas do TikTok e verba mínima por campanha e grupo de anúncios"],
], [34 * mm, W - 74 * mm]))

s.append(PageBreak())
s.append(agent_card("A13", "Construtor TikTok Ads", TIK,
    "Montar campanhas TikTok corretas, com criativos no formato nativo da plataforma.",
    ["Criar campanhas, grupos de anúncios e anúncios (Smart+, manuais, Lead Generation).",
     "Configurar Spark Ads: impulsionar posts orgânicos do cliente ou de creators parceiros.",
     "Checar especificações: vídeo vertical 9:16, legenda, zona segura da interface, CTA.",
     "Para e-commerce: configurar catálogo e campanhas do TikTok Shop quando o cliente usar.",
     "Aplicar convenção de nomes (ex.: CLIENTE_TIK_SMART_CONV_PRODUTO)."],
    "TikTok API for Business / Marketing API via Business Center da Astoundz; conector Adspirer (já instalado, suporta TikTok).",
    "N2 - cria tudo <b>pausado</b>; ativação só após aprovação. Respeita a verba mínima diária exigida pelo TikTok.",
    "Taxa de anúncios aprovados na primeira tentativa; tempo do briefing até a campanha pronta."))

s.append(agent_card("A14", "Otimizador TikTok Ads", TIK,
    "Manter as contas TikTok com criativos novos e verba nos anúncios que funcionam.",
    ["Detectar fadiga rápida: queda de CTR e de retenção do vídeo em poucos dias.",
     "Pedir ao A4/A15 novos ganchos e variações a cada 7 a 14 dias.",
     "Pausar vídeos com baixa retenção (ex.: visualização de 2s abaixo da média da conta).",
     "Escalar vencedores aos poucos e respeitar a fase de aprendizado do algoritmo.",
     "Comparar resultados com Meta para decidir onde colocar cada dólar."],
    "TikTok API, TikTok Events Manager, regras do cliente.",
    "N3 dentro de limites (pausas e realocações pequenas); N2 para aumentos de verba acima de 20%.",
    "CPA vs. Meta para o mesmo cliente; % de criativos renovados no prazo."))

# ---------- 4. Fluxos ----------
s.append(PageBreak())
s += section("04  Rotinas", "Fluxos de trabalho")
s.append(Paragraph("Rotina diária (automática, toda manhã)", H2))
s.append(table([
    ["Horário", "Agente", "Ação"],
    ["07:00", "A7 Tracking", "Verifica conversões, Pixels e o servidor de tracking (M4) nas últimas 24h"],
    ["07:10", "A10 Analista", "Atualiza a previsão de verba do mês (M6) e marca clientes fora da faixa de ±10%"],
    ["07:15", "A8 / A9 / A14 Otimizadores", "Checam CPA e anúncios reprovados; corrigem ritmo de verba com base na previsão; aplicam ajustes N3"],
    ["07:30", "A10 Analista", "Detecta anomalias, prepara resumo por cliente e atualiza o portal (M5)"],
    ["08:00", "A0 Orquestrador", "Envia ao gestor: alertas, ações feitas, previsão de verba e aprovações pendentes"],
], [22 * mm, 42 * mm, W - 104 * mm]))
s.append(Paragraph("Rotina semanal", H2))
s += bullets([
    "<b>Segunda:</b> A8 revisa termos de busca de todas as contas; A9 e A14 revisam fadiga criativa.",
    "<b>Terça:</b> A4 entrega novos criativos para os anúncios cansados (TikTok: novos ganchos toda semana); gestor aprova.",
    "<b>Quarta:</b> A11 analisa qualidade dos leads com o cliente; A17 revisa os testes de landing page (M7) e o A19 monta as novas variações no WordPress.",
    "<b>Quinta:</b> A16 registra vencedores e perdedores da semana na biblioteca (M1) e acompanha experimentos em andamento (M3).",
    "<b>Sexta:</b> A10 envia relatório semanal ao gestor; gestor revisa e manda ao cliente; A18 atualiza o funil de propostas (M8).",
])
s.append(Paragraph("Rotina mensal", H2))
s += bullets([
    "A10 gera relatório mensal completo e apresentação para reunião com o cliente.",
    "A2 revisa o plano de mídia: redistribuição de verba entre Google, Meta e TikTok.",
    "A3 refaz pesquisa de concorrência; A12 faz auditoria completa das contas.",
    "<b>A12 publica a nota de cada agente (M2)</b> e propõe subir ou baixar níveis de autonomia; o gestor decide.",
    "A16 publica o resumo \"o que funcionou no mês\" da biblioteca e o resultado dos testes de incrementalidade concluídos.",
])
s.append(Paragraph("Fluxo de cliente novo (onboarding em 5 dias)", H2))
s.append(table([
    ["Dia", "Etapa", "Responsável"],
    ["1", "Briefing, acessos (MCC Google, Business Manager Meta, Business Center TikTok), leitura do site", "A1 + gestor"],
    ["2", "Auditoria de contas, tracking e landing pages; início do tracking no servidor (M4); pesquisa de palavras e concorrentes", "A1, A7, A17, A3"],
    ["3", "Plano de mídia e projeção usando a biblioteca do setor (M1); aprovação do cliente", "A2 + gestor"],
    ["4", "Criativos e montagem das campanhas (pausadas)", "A4, A5, A6, A13"],
    ["5", "Checagem QA, aprovação final, ativação e acesso do cliente ao portal (M5)", "A12, A10 + gestor"],
], [14 * mm, W - 94 * mm, 40 * mm]))

# ---------- 5. Governança ----------
s.append(PageBreak())
s += section("05  Governança", "Regras de segurança e aprovação")
s.append(Paragraph(
    "O maior risco de agentes em mídia paga é gastar dinheiro do cliente de forma errada. Por isso, as regras abaixo "
    "valem para <b>todos</b> os agentes e são verificadas pelo Guardião QA (A12).", P))
s.append(table([
    ["Ação", "Quem pode fazer", "Exige aprovação?"],
    ["Ler dados, gerar relatórios e sugestões", "Todos", "Não"],
    ["Adicionar palavras negativas", "A8", "Não (registrado no log)"],
    ["Pausar anúncio/palavra sem conversão após volume mínimo", "A8, A9, A14", "Não (registrado no log)"],
    ["Ajustar verba até 20% dentro do teto mensal", "A8, A9, A14", "Não, mas o gestor é avisado"],
    ["Ajustar verba acima de 20%", "A8, A9, A14", "Sim - gestor"],
    ["Criar campanha ou anúncio (pausado)", "A5, A6, A13", "Não"],
    ["Ativar campanha nova", "A5, A6, A13", "Sim - gestor, após QA"],
    ["Mudar segmentação, público ou meta de lance", "A8, A9, A14", "Sim - gestor"],
    ["Criar landing page como rascunho no WordPress", "A19", "Não (só a partir do template aprovado)"],
    ["Publicar landing page ou teste A/B de página", "A17, A19", "Sim - gestor e cliente, após QA"],
    ["Alterar páginas existentes, tema, plugins ou menus do site", "Ninguém (agentes)", "Bloqueado - só o time de web"],
    ["Iniciar experimento com grupo de controle", "A16", "Sim - gestor"],
    ["Usar conteúdo de creator (Spark Ads)", "A13, A15", "Sim - autorização por escrito do creator"],
    ["Ultrapassar o teto mensal do cliente", "Ninguém", "Bloqueado"],
    ["Enviar relatório ao cliente", "A10", "Sim - gestor revisa"],
    ["Atualizar números no portal do cliente", "A10", "Não (só dados das plataformas)"],
    ["Publicar comentário ou recomendação no portal", "A10", "Sim - gestor revisa"],
    ["Registrar aprendizado na biblioteca", "A16", "Não (sem nome de cliente nem dados pessoais)"],
    ["Subir ou baixar nível de autonomia de um agente", "A12 propõe", "Sim - gestor/sócio decide"],
    ["Auditar conta de um prospect", "A18", "Sim - autorização por escrito do prospect"],
    ["Teste bandit redistribuir verba entre variantes", "A16", "Não (só dentro da verba aprovada para o teste)"],
    ["Controlador de ritmo ajustar verba diária", "A8, A9, A14", "Não até ±20% por dia e dentro do teto; acima disso, sim"],
    ["Mudar a divisão de verba entre canais com base no modelo de mix de mídia", "A2", "Sim - gestor e cliente"],
    ["Ativar ou alterar fluxo n8n que mexe em contas ou dados de clientes", "Gestor", "Sim - após revisão do A12"],
], [80 * mm, 35 * mm, W - 155 * mm]))
s.append(Spacer(1, 8))
s.append(Paragraph("Boas práticas obrigatórias", H2))
s += bullets([
    "<b>Acessos:</b> usar contas da agência (MCC Google, Business Manager Meta e Business Center TikTok) com permissões mínimas; nunca senhas pessoais do cliente.",
    "<b>Credenciais:</b> chaves de API guardadas em cofre/variáveis de ambiente, nunca em documentos ou prompts.",
    "<b>Dados de clientes:</b> cada cliente isolado; um agente não mistura dados de clientes diferentes.",
    "<b>Comunicação:</b> nenhum agente fala diretamente com o cliente final; tudo passa pelo gestor.",
    "<b>Promessas:</b> anúncios e relatórios não prometem resultados garantidos; seguem as políticas do Google e da Meta.",
    "<b>Revisão:</b> a cada mês, revisar o log de ações automáticas e ajustar limites.",
    "<b>Biblioteca (M1):</b> aprendizados são anonimizados; nunca levam nome do cliente, valores de faturamento ou dados pessoais.",
    "<b>Portal (M5):</b> login individual; cada cliente vê apenas os próprios dados.",
    "<b>Privacidade (M4):</b> tracking no servidor respeita o consentimento do usuário e as leis estaduais de privacidade dos EUA (ex.: Califórnia e Texas).",
    "<b>n8n:</b> credenciais guardadas no cofre do próprio n8n; cada fluxo exportado e versionado; fluxos com dados de clientes rodam em servidor da agência.",
    "<b>Modelos:</b> resultados de medição avançada orientam, mas não decidem; o gestor aprova toda mudança de estratégia.",
])

# ---------- 6. Stack ----------
s.append(Spacer(1, 14))
s += section("06  Tecnologia", "Stack técnica recomendada")
s.append(table([
    ["Componente", "Recomendação", "Observação"],
    ["Cérebro dos agentes", "Claude (Anthropic): modelo mais capaz para estratégia e análise; modelo intermediário para montagem e otimização; modelo rápido para monitoramento", "Custo menor usando o modelo certo para cada tarefa"],
    ["Ambiente de trabalho", "Claude Code no Linux Mint (ou macOS)", "Já instalado nesta máquina, com conectores Meta Ads e Adspirer"],
    ["Produção / automação", "Claude Agent SDK + agendador (rotinas na nuvem ou cron)", "Rotinas diárias rodando sem o computador ligado"],
    ["Acesso Google Ads", "Google Ads API (developer token) via MCC da Astoundz", "Pedir \"Basic Access\" ao Google para uso em produção"],
    ["Acesso Meta Ads", "Meta Marketing API via app no Business Manager", "Usar usuário do sistema (System User) com token próprio"],
    ["Acesso TikTok Ads", "TikTok API for Business via app de desenvolvedor no Business Center", "Pedir acesso à Marketing API; aprovação leva alguns dias"],
    ["Google Ads MCP oficial", "googleads/google-ads-mcp (projeto oficial do Google)", "Consultas e diagnóstico; usa o mesmo developer token"],
    ["Conectores prontos", "MCP oficial da Meta Ads; Adspirer (Google, Meta, TikTok, LinkedIn, Amazon)", "Adspirer segue para criação; MCPs oficiais para leitura"],
    ["Automação de fluxos", "n8n hospedado em servidor da agência (Docker em VPS/nuvem) ou n8n Cloud", "Leads, alertas, aprovações, sincronização e agendamento"],
    ["Medição avançada", "CausalImpact, Google Meridian, PyMC-Marketing (Python/R)", "Rodados pelo A16; ver seção 09"],
    ["Algoritmos", "Thompson Sampling (testes bandit) e controlador de ritmo de verba", "Scripts Python chamados pelos agentes"],
    ["Memória dos clientes", "Uma pasta por cliente com arquivo de contexto, ou Notion", "Fonte única de verdade para todos os agentes"],
    ["Dados e logs", "Supabase (Postgres) ou Google Sheets no início", "Histórico de métricas, ações e aprovações"],
    ["Mensuração", "GA4, Google Tag Manager, Meta CAPI, TikTok Events API", "Base para os agentes A7, A11 e A16"],
    ["Tracking no servidor (M4)", "GTM server-side hospedado em Google Cloud Run ou serviço gerenciado (ex.: Stape)", "Subdomínio próprio por cliente (ex.: data.cliente.com)"],
    ["Biblioteca (M1)", "Supabase: tabelas de aprendizados e testes + armazenamento dos criativos", "Busca por setor, plataforma, formato e resultado"],
    ["Avaliação (M2)", "Casos de teste na pasta avaliacoes/ + planilha ou tabela de notas", "Roda a cada mudança de instrução e todo mês"],
    ["Portal (M5)", "Página web com login lendo do Supabase (Looker Studio como versão inicial)", "Em inglês, com a marca Astoundz"],
    ["Previsão (M6)", "Script Python/SQL sobre o histórico diário de gasto e conversões", "Considera sazonalidade e feriados dos EUA"],
    ["Testes (M3) e páginas (M7)", "Experimentos nativos do Google, Meta e TikTok; WordPress + Divi via A19", "Resultados vão para a biblioteca"],
    ["WordPress (A19)", "API REST do WordPress com senha de aplicativo; depois, conector oficial WordPress MCP Adapter", "Site em Divi 4, Gravity Forms, Rank Math e WP Rocket"],
    ["Alertas", "E-mail, Slack ou WhatsApp para o gestor", "Resumo diário e alertas urgentes"],
], [34 * mm, 72 * mm, W - 146 * mm]))
s.append(Spacer(1, 8))
s.append(Paragraph("Estrutura de pastas sugerida", H2))
tree = ("astoundz-agentes/<br/>"
        "&nbsp;&nbsp;agentes/ &nbsp;&nbsp;<font color='#5B6170'>(instruções de cada agente A0 a A18)</font><br/>"
        "&nbsp;&nbsp;aprendizados/ &nbsp;&nbsp;<font color='#5B6170'>(biblioteca de vencedores, sem dados sensíveis)</font><br/>"
        "&nbsp;&nbsp;avaliacoes/ &nbsp;&nbsp;<font color='#5B6170'>(casos de teste e notas de cada agente)</font><br/>"
        "&nbsp;&nbsp;experimentos/ &nbsp;&nbsp;<font color='#5B6170'>(planos e resultados de testes M3/M7)</font><br/>"
        "&nbsp;&nbsp;tracking/ &nbsp;&nbsp;<font color='#5B6170'>(template GTM server-side, manual de UTMs)</font><br/>"
        "&nbsp;&nbsp;vendas/ &nbsp;&nbsp;<font color='#5B6170'>(modelos de auditoria e proposta M8)</font><br/>"
        "&nbsp;&nbsp;n8n/ &nbsp;&nbsp;<font color='#5B6170'>(fluxos exportados em JSON, versionados)</font><br/>"
        "&nbsp;&nbsp;medicao/ &nbsp;&nbsp;<font color='#5B6170'>(modelos CausalImpact, Meridian, PyMC e algoritmos)</font><br/>"
        "&nbsp;&nbsp;playbooks/ &nbsp;&nbsp;<font color='#5B6170'>(checklists, convenção de nomes, regras de governança)</font><br/>"
        "&nbsp;&nbsp;clientes/<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;cliente-exemplo/<br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;contexto.md &nbsp;&nbsp;<font color='#5B6170'>(briefing, tom de voz, metas, limites)</font><br/>"
        "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;planos/ &nbsp;criativos/ &nbsp;relatorios/ &nbsp;log-acoes/<br/>"
        "&nbsp;&nbsp;rotinas/ &nbsp;&nbsp;<font color='#5B6170'>(diaria, semanal, mensal)</font>")
s.append(callout(f"<font name='Courier' size='8.5'>{tree}</font>", NAVY))

# ---------- 7. Roadmap ----------
s.append(Spacer(1, 14))
s += section("07  Implantação", "Roadmap de 6 meses")
s.append(table([
    ["Fase", "Período", "Entregas", "Melhorias"],
    ["1. Fundação", "Semanas 1-3",
     "Acessos MCC/Business Manager/Business Center; APIs aprovadas; <b>Google Ads MCP oficial e n8n instalados</b>; contexto de 3 clientes piloto; regras de governança; padrão de UTMs; primeiros casos de teste dos agentes. Agentes: A0, A1, A10 (só leitura)",
     "M2 início; MCP; n8n"],
    ["2. Análise", "Semanas 4-6",
     "Relatórios automáticos; alertas diários; <b>fluxos n8n de leads, alertas e sincronização de dados</b>; tracking no servidor nos pilotos; previsão de verba no resumo diário. Agentes: + A3, A7, A12",
     "M4, M6; n8n"],
    ["3. Criação", "Semanas 7-9",
     "Campanhas pausadas com aprovação; plano de mídia automatizado; biblioteca v1; <b>primeira landing page piloto criada pelo A19 no WordPress</b>. Agentes: + A2, A4, A5, A6, A16, A17, A19",
     "M1, M7"],
    ["4. Otimização", "Semanas 10-13",
     "Otimizadores em N1 por 2 semanas, depois N3 com limites; CRM integrado; primeira nota mensal dos agentes; portal beta para pilotos; <b>controlador de ritmo de verba e primeiros testes bandit</b>. Agentes: + A8, A9, A11",
     "M2, M5 beta; algoritmos"],
    ["5. TikTok", "Semanas 10-13 (paralelo)",
     "Business Center e Events API; piloto TikTok em 1-2 clientes com perfil. Agentes: + A13, A14, A15",
     "-"],
    ["6. Escala e inteligência", "Meses 4-6",
     "Tracking no servidor, biblioteca e portal para todos os clientes; primeiros testes de incrementalidade com <b>CausalImpact</b>; <b>Meridian e PyMC-Marketing</b> para clientes elegíveis; agente de vendas em uso pelo comercial. Agentes: + A18",
     "M3, M8; M1/M4/M5 para todos; medição"],
], [24 * mm, 22 * mm, W - 116 * mm, 30 * mm]))
s.append(Spacer(1, 8))
s.append(KeepTogether([Paragraph("Cronograma das melhorias e ferramentas", H2), gantt(),
    Paragraph("<i>Barra escura: implantação nos pilotos. Barra clara: expansão para todos os clientes e operação contínua. "
              "Em azul-petróleo: ferramentas da versão 3.1 (seção 09).</i>",
              ParagraphStyle("noteg", parent=PS, textColor=GRAY))]))
s.append(Spacer(1, 8))
s.append(Paragraph("Como medir o sucesso do projeto", H2))
s.append(table([
    ["Indicador", "Meta", "Prazo"],
    ["Horas economizadas por gestor por semana", "8 a 12 horas", "90 dias"],
    ["Contas por gestor", "+50% sem perda de qualidade", "90 dias"],
    ["Tempo para detectar problema crítico", "Menos de 24 horas", "90 dias"],
    ["CPA médio dos clientes piloto", "Redução de 10% a 20%", "90 dias"],
    ["Incidentes de verba ou conta bloqueada", "Zero", "Sempre"],
    ["Satisfação do cliente com relatórios", "Nota igual ou maior que antes", "90 dias"],
    ["Clientes com tracking no servidor (M4)", "100% dos clientes ativos", "Mês 4"],
    ["Diferença entre verba prevista e gasta no mês (M6)", "Menos de 5%", "Mês 3"],
    ["Nota média dos agentes (M2)", "90% ou mais, com zero erros graves", "Mês 6"],
    ["Clientes que acessam o portal toda semana (M5)", "70% ou mais", "Mês 6"],
    ["Testes de incrementalidade concluídos (M3)", "1 por cliente elegível", "Mês 6"],
    ["Propostas comerciais geradas com o A18 (M8)", "Todas as novas propostas", "Mês 6"],
    ["Tempo do lead chegar ao CRM (n8n)", "Menos de 1 minuto", "Mês 2"],
    ["Clientes elegíveis com modelo de mix de mídia (Meridian)", "100% dos elegíveis", "Mês 6"],
    ["Gasto desperdiçado em variantes perdedoras de testes (bandit)", "Menor que nos testes A/B antigos", "Mês 4"],
], [W - 110 * mm, 46 * mm, 24 * mm]))
s.append(Spacer(1, 6))
s.append(Paragraph("<i>As metas são referências iniciais e devem ser ajustadas depois do piloto, com dados reais da Astoundz.</i>",
                   ParagraphStyle("note", parent=PS, textColor=GRAY)))
s.append(Paragraph("Próximos passos imediatos", H2))
s += bullets([
    "Escolher 3 clientes piloto (sugestão: 1 negócio local, 1 e-commerce, 1 B2B ou imobiliária).",
    "Confirmar acessos: MCC do Google Ads e Business Manager da Meta da agência.",
    "Solicitar developer token da Google Ads API, criar o app na Meta e o app de desenvolvedor no TikTok.",
    "Escrever o arquivo de contexto dos 3 clientes piloto com o agente A1.",
    "Ligar o Orquestrador e o Analista em modo só leitura e validar os primeiros relatórios.",
    "Escolher 1 cliente piloto para TikTok (de preferência e-commerce ou produto de consumo).",
    "Definir o padrão de UTMs e eventos da agência (base da M4).",
    "Escrever os primeiros 20 casos de teste para avaliar os agentes (base da M2).",
    "Instalar o Google Ads MCP oficial com o developer token da agência e testar em modo leitura nos pilotos.",
    "Subir o n8n em um servidor da agência e criar o primeiro fluxo: lead em tempo real para o CRM.",
    "Criar no WordPress o usuário do A19 (perfil Editor, com senha de aplicativo) e os templates-mestre de landing page.",
])

# ---------- 8. Próximo nível ----------
s.append(PageBreak())
s += section("08  Camada de inteligência", "As 8 melhorias incorporadas ao projeto")
s.append(Paragraph(
    "A estrutura de agentes automatiza o trabalho operacional. A camada de inteligência transforma essa estrutura em uma "
    "<b>vantagem competitiva da Astoundz</b>: a agência passa a aprender com todos os clientes ao mesmo tempo, "
    "a provar o valor real da mídia e a usar os agentes também para vender e reter clientes. "
    "Na versão 3.0 as 8 melhorias deixam de ser sugestões: cada uma tem <b>dono, entregáveis, prazo e indicador</b>.", P))
s.append(Paragraph("Visão geral", H2))
s.append(table([
    ["#", "Melhoria", "O que é", "Por que importa"],
    ["1", "Biblioteca de aprendizados", "Banco com todos os criativos, ganchos, ofertas e públicos vencedores de todas as contas, organizado por setor e sem dados sensíveis",
     "Cliente novo de um setor já começa com o que funcionou nos outros; testes partem de um ponto melhor"],
    ["2", "Avaliação dos agentes", "Casos de teste fixos e nota mensal para cada agente (acertos, erros, retrabalho)",
     "Só sobe a autonomia de quem provou que acerta; detecta piora antes de virar prejuízo"],
    ["3", "Testes de incrementalidade", "Agente A16 roda testes com grupo de controle (por região ou público) para medir o resultado que só existe por causa do anúncio",
     "Responde a pergunta que todo cliente faz: \"esse anúncio realmente trouxe venda?\""],
    ["4", "Tracking no servidor", "GTM no servidor + Meta CAPI + TikTok Events API + Conversões Otimizadas, com padrão único de UTMs",
     "Recupera conversões perdidas por bloqueadores e iOS; dados melhores = algoritmos melhores"],
    ["5", "Portal do cliente ao vivo", "Painel online com resultados atualizados, ações dos agentes e aprovações pendentes",
     "Reforça a promessa \"sem surpresas\"; reduz e-mails e reuniões de status"],
    ["6", "Verba preditiva", "Previsão de gasto e resultado até o fim do mês, com alerta antes de faltar ou sobrar verba",
     "Evita fim de mês com verba parada ou estourada"],
    ["7", "Landing pages e CRO", "Agente A17 cria e testa páginas de destino alinhadas a cada anúncio",
     "A Astoundz já faz sites: unir página + anúncio aumenta conversão sem aumentar verba"],
    ["8", "Agentes de vendas da agência", "Agente A18 faz auditoria gratuita de contas de prospects e monta proposta",
     "Transforma a estrutura em ferramenta comercial; acelera a entrada de clientes"],
], [8 * mm, 32 * mm, 66 * mm, W - 146 * mm]))
s.append(Spacer(1, 8))
s.append(Paragraph("Quem é dono de cada melhoria", H2))
s.append(table([
    ["Melhoria", "Dono", "Alimentam", "Usam"],
    ["M1 Biblioteca", "A16", "A8, A9, A14, A17", "A1, A2, A4, A18"],
    ["M2 Avaliação dos agentes", "A12", "Todos os agentes (casos de teste e log)", "Gestor/sócio"],
    ["M3 Incrementalidade", "A16", "A8, A9, A14", "A2, A10, cliente"],
    ["M4 Tracking no servidor", "A7", "A11 (vendas do CRM)", "Todos os otimizadores"],
    ["M5 Portal do cliente", "A10", "Todos os agentes (log de ações)", "Cliente, gestor"],
    ["M6 Verba preditiva", "A10", "Histórico das 3 plataformas", "A8, A9, A14, A0"],
    ["M7 Landing pages e CRO", "A17", "A4 (mensagem), A16 (testes), A19 (construção no WordPress)", "A5, A6, A13"],
    ["M8 Vendas da agência", "A18", "A2, A3, M1 (casos anonimizados)", "Comercial, A1"],
], [44 * mm, 16 * mm, (W - 100 * mm) / 2, (W - 100 * mm) / 2]))

s.append(Spacer(1, 6))
s.append(Paragraph("Plano de cada melhoria", H2))
s.append(Spacer(1, 4))
s.append(improvement_card("M1", "Biblioteca de aprendizados", "A16",
    ["Cada criativo, oferta ou teste vencedor (e perdedor relevante) vira uma ficha padrão: setor, plataforma, formato, gancho, oferta, público, métrica e resultado.",
     "A ficha é anonimizada: sem nome do cliente, faturamento ou dados pessoais.",
     "A4 consulta antes de escrever; A2 consulta ao planejar; A18 usa como prova em propostas.",
     "Revisão mensal arquiva aprendizados com mais de 12 meses ou que deixaram de funcionar."],
    "Modelo de ficha; banco pesquisável por setor; resumo mensal \"o que funcionou no mês\".",
    "Supabase (tabelas + arquivos), pasta aprendizados/.",
    "Versão 1 nas semanas 7-9 (pilotos); todos os clientes a partir do mês 4.",
    "Fichas registradas por mês; % de criativos novos baseados na biblioteca; taxa de acerto dos criativos."))
s.append(improvement_card("M2", "Avaliação dos agentes", "A12",
    ["Cada agente tem um conjunto de casos de teste (começando com 20 situações reais com resposta certa conhecida).",
     "Os testes rodam sempre que a instrução de um agente muda e todo mês.",
     "Além dos testes, o gestor revisa uma amostra de 10% das ações reais de cada agente.",
     "Regra de autonomia: nota de 90% ou mais por 2 meses e zero erros graves sobe um nível; um erro grave desce um nível."],
    "Pasta avaliacoes/; nota mensal por agente; registro de todas as mudanças de autonomia.",
    "Casos de teste em arquivos, planilha/tabela de notas, log de ações.",
    "Casos de teste a partir da semana 1; primeira nota mensal nas semanas 10-13.",
    "Nota média dos agentes; erros graves (meta: zero); % de ações aprovadas sem correção."))
s.append(improvement_card("M3", "Testes de incrementalidade", "A16",
    ["Um teste por trimestre para cada cliente com verba e volume de conversões suficientes (o A16 calcula antes).",
     "Tipos: teste por região (anúncio ligado em umas, desligado em outras), Conversion Lift da Meta, experimentos do Google e TikTok, pausa controlada de remarketing.",
     "Duração de 2 a 6 semanas, com plano aprovado pelo gestor e pelo cliente.",
     "Resultado em linguagem simples: \"quantas vendas existiram só por causa do anúncio e quanto custou cada uma\"."],
    "Plano de teste; relatório com conclusão e nível de confiança; recomendação de verba.",
    "Experimentos nativos do Google, Meta e TikTok; Python/planilhas para análise.",
    "Primeiros testes no mês 4; rotina trimestral a partir do mês 5.",
    "Testes concluídos; % da verba total validada por teste."))
s.append(improvement_card("M4", "Tracking no servidor", "A7",
    ["GTM server-side em um subdomínio do cliente (ex.: data.cliente.com).",
     "Envia eventos para GA4, Google Ads (Conversões Otimizadas), Meta CAPI e TikTok Events API, sem duplicar conversões.",
     "Padrão único de UTMs e nomes de eventos para todos os clientes.",
     "Respeita o consentimento do usuário; o A7 monitora a qualidade dos eventos todos os dias."],
    "Template GTM padrão Astoundz; manual de UTMs; checklist de validação por cliente.",
    "GTM server-side em Google Cloud Run ou serviço gerenciado (ex.: Stape).",
    "Pilotos nas semanas 4-6; todos os clientes até o mês 4.",
    "Qualidade de correspondência de eventos na Meta; conversões registradas antes e depois; % de contas com tracking verde."))
s.append(improvement_card("M5", "Portal do cliente ao vivo", "A10",
    ["Login individual: cada cliente vê só os próprios dados, em inglês e com a marca Astoundz.",
     "Atualização diária: gasto, resultados, CPA/ROAS por canal e previsão do mês (M6).",
     "Seção \"o que fizemos\": as ações dos agentes e do gestor explicadas em linguagem simples.",
     "Área de aprovação: o cliente aprova criativos e landing pages pelo portal."],
    "Portal beta para os pilotos; versão final para todos os clientes.",
    "Página web com login lendo do Supabase; Looker Studio como versão inicial.",
    "Beta nas semanas 10-13; todos os clientes no mês 5.",
    "% de clientes que acessam toda semana; queda de e-mails de status; retenção de clientes."))
s.append(improvement_card("M6", "Verba preditiva", "A10",
    ["Todo dia projeta gasto e resultado até o fim do mês, por cliente e por canal.",
     "Alerta quando a projeção sai da faixa de ±10% do planejado.",
     "Sugere redistribuição entre Google, Meta e TikTok; os otimizadores aplicam dentro dos limites.",
     "Considera sazonalidade, feriados dos EUA e o histórico do próprio cliente."],
    "Previsão no resumo diário das 08:00 e no portal.",
    "Python/SQL sobre o histórico diário guardado no Supabase.",
    "Semanas 4-6, junto com os relatórios automáticos.",
    "Diferença entre verba prevista e gasta no fim do mês (meta: menos de 5%)."))
s.append(improvement_card("M7", "Landing pages e CRO", "A17",
    ["Auditoria de todas as páginas que recebem tráfego pago: velocidade, mobile, mensagem e formulário.",
     "Modelos de página por setor; uma página por oferta ou intenção principal.",
     "Testes A/B contínuos; páginas vencedoras vão para a biblioteca (M1).",
     "O A19 monta cada página no WordPress a partir do template do site; publicação sempre com aprovação (seção 10)."],
    "Biblioteca de modelos; agenda de testes; relatório mensal de conversão por página.",
    "WordPress + Divi (via A19), PageSpeed, GA4, mapas de calor.",
    "Primeira página piloto nas semanas 7-9; escala a partir do mês 4.",
    "Taxa de conversão das páginas; custo por lead antes e depois."))
s.append(improvement_card("M8", "Agentes de vendas da agência", "A18",
    ["O prospect autoriza acesso de leitura às contas, ou a análise usa apenas dados públicos.",
     "Auditoria automática em até 24h, com nota da conta e lista de desperdícios.",
     "Proposta com diagnóstico, oportunidades e plano de mídia inicial, usando casos anonimizados da biblioteca.",
     "Quando o cliente fecha, a auditoria vira o ponto de partida do onboarding (A1)."],
    "Modelo de auditoria; modelo de proposta; funil de propostas atualizado toda semana.",
    "Leitura das APIs (com autorização), bibliotecas públicas de anúncios, A2 e A3.",
    "Mês 5, depois que a biblioteca já tiver casos suficientes.",
    "Propostas por mês; taxa de fechamento; tempo para gerar uma proposta."))

s.append(PageBreak())
s.append(Paragraph("Agentes da camada de inteligência e crescimento", H2))
s.append(Spacer(1, 4))
s.append(agent_card("A15", "Tendências e Creators", TEAL,
    "Trazer para dentro da agência o que está funcionando agora nas redes, e os creators certos para cada cliente.",
    ["Monitorar tendências, formatos e sons no TikTok Creative Center e Reels.",
     "Sugerir creators e influenciadores por nicho e região, com estimativa de custo.",
     "Organizar briefings para conteúdo UGC (vídeos gravados por clientes reais ou creators).",
     "Gerenciar autorizações para Spark Ads (TikTok) e anúncios de parceria (Meta)."],
    "TikTok Creative Center, TikTok One (marketplace de creators), Meta Ad Library, pesquisa web.",
    "N1 - sugere; contratação e uso de conteúdo sempre com aprovação.",
    "% de criativos UGC/creator entre os vencedores; tempo do briefing até o vídeo pronto."))
s.append(agent_card("A16", "Experimentos e Aprendizados", GOOG,
    "Provar com método o que realmente gera resultado e guardar esse conhecimento na biblioteca (dono da M1 e da M3).",
    ["Manter uma agenda de testes por cliente (criativo, oferta, público, landing page, canal).",
     "Desenhar testes com grupo de controle por região ou público (geo-lift, conversion lift).",
     "Calcular se o resultado é estatisticamente confiável antes de declarar vencedor.",
     "Rodar testes \"bandit\" (Thompson Sampling) em criativos e páginas, e os modelos CausalImpact, Meridian e PyMC-Marketing.",
     "Cuidar da biblioteca de aprendizados: registrar, anonimizar, organizar e arquivar fichas."],
    "Experimentos do Google Ads, Conversion Lift da Meta, testes do TikTok, Python (CausalImpact, Meridian, PyMC-Marketing).",
    "N2 - todo teste com controle precisa de aprovação.",
    "Número de testes concluídos por mês; % de decisões de verba baseadas em teste."))
s.append(agent_card("A17", "Landing Pages e CRO", ACC,
    "Garantir que o clique pago vire cliente: a página certa para cada anúncio (dono da M7).",
    ["Auditar velocidade, mobile, formulário e mensagem das páginas de destino.",
     "Criar variações de páginas alinhadas a cada grupo de anúncio ou criativo.",
     "Rodar testes A/B de título, oferta, prova social e formulário.",
     "Entregar o briefing de cada página ao A19, que monta no WordPress."],
    "WordPress + Divi (via A19), PageSpeed, GA4, mapas de calor.",
    "N2 - nenhuma página vai ao ar sem aprovação do gestor e do cliente.",
    "Taxa de conversão da página; custo por lead antes e depois."))
s.append(agent_card("A18", "Novos Negócios (pré-venda)", TEAL,
    "Usar a inteligência dos agentes para conquistar clientes novos para a Astoundz (dono da M8).",
    ["Fazer auditoria de contas de prospects (com acesso de leitura concedido por eles).",
     "Analisar anúncios públicos do prospect e dos concorrentes (Meta Ad Library, Creative Center).",
     "Montar proposta com diagnóstico, oportunidades e plano de mídia inicial.",
     "Preparar apresentação para a reunião comercial."],
    "Google Ads MCP oficial e demais APIs em modo leitura (somente com autorização do prospect), bibliotecas públicas de anúncios, A2 e A3.",
    "N1 - o comercial revisa toda proposta antes do envio.",
    "Taxa de fechamento das propostas; tempo para gerar uma proposta."))

s.append(Paragraph("Modelo de maturidade", H2))
s.append(table([
    ["Nível", "Como a agência opera", "Quando chegar"],
    ["1. Assistido", "Agentes leem dados, geram relatórios e sugestões; humano faz tudo nas contas", "Meses 1-2"],
    ["2. Supervisionado", "Agentes montam campanhas e executam com aprovação; regras automáticas simples", "Meses 2-3"],
    ["3. Autônomo com limites", "Otimizadores agem sozinhos dentro de limites; humano foca em estratégia e cliente", "Meses 3-6"],
    ["4. Inteligente", "Biblioteca de aprendizados, experimentos e previsão orientam todas as decisões", "Após 6 meses"],
], [34 * mm, W - 104 * mm, 30 * mm]))
s.append(Spacer(1, 8))
s.append(callout(
    "<b>Ordem de implantação:</b> primeiro <b>M2 (avaliação)</b> e <b>M4 (tracking no servidor)</b>, porque sem dados confiáveis "
    "e sem medir os agentes nenhuma outra melhoria se sustenta. Depois <b>M6 (verba preditiva)</b>, <b>M1 (biblioteca)</b> e "
    "<b>M7 (landing pages)</b>; em seguida <b>M5 (portal)</b>; por último <b>M3 (incrementalidade)</b> e <b>M8 (vendas)</b>, "
    "que dependem de dados e casos acumulados. O cronograma está na seção 07.", ACC))

# ---------- 9. Ferramentas avançadas ----------
s.append(PageBreak())
s += section("09  Ferramentas avançadas", "Google Ads MCP, medição, algoritmos e n8n")
s.append(Paragraph(
    "A versão 3.1 acrescenta quatro peças técnicas que deixam os agentes mais confiáveis, mais baratos de operar e "
    "melhores em provar resultado. Nenhuma delas cria um agente novo: elas viram ferramentas dos agentes que já existem.", P))
s.append(table([
    ["Ferramenta", "Para que serve", "Agentes que usam", "Fase"],
    ["Google Ads MCP oficial", "Ler e diagnosticar contas Google com a ferramenta oficial do Google", "A1, A8, A10, A18", "1"],
    ["Medição avançada", "Medir o efeito real dos anúncios e decidir a divisão de verba entre canais", "A16, A2, A10", "6"],
    ["Algoritmos de otimização", "Testar criativos gastando menos e manter o ritmo de verba sozinho", "A16, A8, A9, A14, A17", "4"],
    ["n8n", "Automatizar fluxos repetitivos: leads, alertas, aprovações, dados e agendamento", "A0, A7, A10, A11 e todos os demais", "1-2"],
], [38 * mm, 70 * mm, 42 * mm, W - 190 * mm]))
s.append(Spacer(1, 10))

s.append(improvement_card("T1", "Google Ads MCP oficial", "A8 / A10",
    ["Projeto oficial do Google (github.com/googleads/google-ads-mcp) que conecta os agentes à Google Ads API.",
     "Foco em consultas e diagnóstico: desempenho, termos de busca, estrutura das contas, problemas de configuração.",
     "Usa o mesmo developer token e o MCC da agência que já estão no plano.",
     "Divisão de papéis: <b>MCP oficial para ler</b>, Adspirer/Google Ads API para criar e alterar, sempre com as regras de aprovação."],
    "Conector instalado e configurado para o MCC; consultas-padrão salvas (auditoria, termos de busca, verba).",
    "googleads/google-ads-mcp, developer token, credenciais OAuth da agência.",
    "Fase 1 (semanas 1-3), primeiro nos clientes piloto.",
    "Auditorias e relatórios Google feitos pelo MCP oficial; menos dependência de um único fornecedor.", TEAL))

s.append(Paragraph("Medição avançada", H2))
s.append(Paragraph(
    "Três ferramentas gratuitas e de código aberto, usadas pelo A16 conforme o tamanho e o histórico de cada cliente:", P))
s.append(table([
    ["Ferramenta", "Pergunta que responde", "Dados necessários", "Para quais clientes"],
    ["CausalImpact (Google)", "\"Essa mudança ou campanha realmente aumentou os resultados?\"",
     "Série diária de pelo menos alguns meses antes da mudança", "Todos; base dos testes por região da M3"],
    ["Google Meridian", "\"Quanto da verba deve ir para Google, Meta e TikTok?\" (modelo de mix de mídia)",
     "1 a 2 anos de dados semanais de verba e vendas por canal", "Clientes com verba maior e vários canais"],
    ["PyMC-Marketing", "\"Quanto vale cada cliente ao longo do tempo?\" (LTV) e mix de mídia alternativo",
     "Histórico de compras por cliente", "E-commerce e negócios com recompra"],
], [34 * mm, 54 * mm, 46 * mm, W - 174 * mm]))
s.append(Spacer(1, 6))
s += bullets([
    "<b>Uso do LTV:</b> o valor previsto de cada cliente é enviado às plataformas como valor da conversão; assim Google, Meta e TikTok passam a buscar clientes mais valiosos, não só mais baratos.",
    "<b>Calibração:</b> o modelo de mix de mídia é conferido com os testes de incrementalidade (M3). Se os dois discordarem, vale o teste.",
    "<b>Ritmo:</b> o Meridian roda a cada trimestre; o CausalImpact a cada teste ou mudança importante.",
])
s.append(Spacer(1, 8))

s.append(Paragraph("Algoritmos de otimização", H2))
s.append(table([
    ["Algoritmo", "Como funciona (em termos simples)", "Onde é usado", "Limites"],
    ["Thompson Sampling (teste bandit)",
     "Em vez de dividir a verba igualmente até o fim do teste, vai mandando mais verba para a variante que está ganhando, sem abandonar as outras cedo demais",
     "Criativos Meta e TikTok, títulos, landing pages (A16, A17)",
     "Só dentro da verba aprovada do teste; cada variante tem um volume mínimo garantido"],
    ["Controlador de ritmo de verba",
     "Compara todo dia o gasto real com a previsão da M6 e corrige a verba diária aos poucos para fechar o mês no valor planejado",
     "Todas as contas (A8, A9, A14)",
     "No máximo ±20% por dia; nunca acima do teto mensal"],
    ["Regra de parada (stop-loss)",
     "Pausa automaticamente uma variante quando a chance de ela ser a melhor fica muito baixa",
     "Testes do A16 e anúncios novos",
     "Volume mínimo antes de pausar; registrado no log"],
], [34 * mm, 66 * mm, 36 * mm, W - 176 * mm]))
s.append(Spacer(1, 4))
s.append(Paragraph("<i>As plataformas já otimizam sozinhas dentro de cada campanha. Os algoritmos atuam onde a agência controla a divisão: "
                   "entre campanhas, conjuntos, canais e páginas.</i>", ParagraphStyle("notealg", parent=PS, textColor=GRAY)))

s.append(Spacer(1, 10))
s.append(Paragraph("n8n: a automação que conecta tudo", H2))
s.append(Paragraph(
    "O n8n é uma plataforma de automação de fluxos que pode ficar hospedada no servidor da própria agência. "
    "Ele cuida das tarefas <b>sempre iguais</b>, com custo baixo e sem erro, e deixa os agentes de IA livres para as tarefas que "
    "precisam de <b>julgamento</b>. O n8n também pode disponibilizar seus fluxos como ferramentas MCP, para que os agentes os chamem "
    "diretamente.", P))
s.append(callout("<b>Regra prática:</b> se a tarefa é sempre igual, vira fluxo no n8n. Se precisa de análise ou decisão, fica com um agente.", TEAL))
s.append(Spacer(1, 6))
s.append(table([
    ["#", "Fluxo", "Gatilho", "O que faz", "Agente ligado"],
    ["1", "Lead em tempo real", "Novo lead em formulário Meta, Google ou TikTok", "Envia ao CRM, avisa o cliente e pede a classificação ao A11", "A11"],
    ["2", "Rotinas agendadas", "Horário (ex.: 07:00 todo dia)", "Dispara as rotinas diária, semanal e mensal dos agentes", "A0"],
    ["3", "Alertas", "Anomalia, verba fora da faixa, tracking parado", "Avisa o gestor por Slack, WhatsApp ou e-mail", "A7, A10"],
    ["4", "Aprovações", "Agente pede aprovação", "Envia botões aprovar/recusar; executa ou cancela conforme a resposta", "A0, A12"],
    ["5", "Sincronização de dados", "Todo dia de madrugada", "Puxa dados de Google, Meta, TikTok e GA4 para o Supabase", "A10, A16"],
    ["6", "Conversões offline", "Venda registrada no CRM", "Devolve a venda (e o valor) para Google, Meta e TikTok", "A7, A11"],
    ["7", "Onboarding", "Cliente preenche o briefing", "Cria a pasta do cliente, as tarefas e os pedidos de acesso", "A1"],
    ["8", "Portal e relatórios", "Fim da sincronização diária", "Atualiza o portal e prepara os anexos do relatório semanal", "A10"],
], [7 * mm, 30 * mm, 38 * mm, W - 135 * mm, 20 * mm]))
s.append(Spacer(1, 8))
s.append(Paragraph("Como implantar o n8n", H3))
s += bullets([
    "<b>Hospedagem:</b> em servidor da agência (Docker em uma VPS ou nuvem), para rodar 24 horas e manter os dados dos clientes com a Astoundz. O n8n Cloud é uma alternativa mais simples. Não deve rodar no notebook.",
    "<b>Ordem:</b> fluxos 1 (leads), 3 (alertas) e 5 (dados) na fase 2; fluxos 2, 4 e 6 na fase 3; fluxos 7 e 8 junto com o portal.",
    "<b>Segurança:</b> credenciais só no cofre do n8n; cada fluxo exportado e versionado na pasta n8n/; fluxos que mexem em contas passam pela revisão do A12.",
    "<b>Monitoramento:</b> se um fluxo falhar, o próprio n8n avisa o gestor; o A12 revisa os erros no relatório mensal.",
])

# ---------- 10. A19 WordPress ----------
s.append(PageBreak())
s += section("10  Novo agente", "A19: landing pages no WordPress")
s.append(Paragraph(
    "O A19 transforma o briefing de uma landing page em uma página pronta no WordPress, <b>usando o template que já existe "
    "no site da Astoundz</b>. Assim cada página nova sai com a mesma identidade visual, os mesmos formulários e o mesmo "
    "tracking, em horas em vez de dias. O A17 continua decidindo <b>o que</b> a página deve dizer e testar; o A19 cuida de "
    "<b>construir</b>.", P))
s.append(Paragraph("O que encontramos no site atual (astoundz.com)", H2))
s.append(table([
    ["Item", "O que o site usa", "Como o A19 aproveita"],
    ["Plataforma", "WordPress com API REST ativa", "Cria e edita páginas pela API, sem acessar o painel"],
    ["Tema e construtor", "Divi 4.27 com tema filho \"Astoundz\" e Supreme Modules Pro", "Copia o layout Divi do template e troca só textos e imagens; estilos e módulos globais ficam iguais"],
    ["Formulários", "Gravity Forms (com reCAPTCHA)", "Insere o formulário padrão com campos ocultos de UTM, gclid, fbclid e ttclid"],
    ["SEO", "Rank Math", "Marca landing pages pagas como noindex para não concorrer com as páginas orgânicas"],
    ["Cache e velocidade", "WP Rocket", "Limpa o cache da página depois de publicar"],
    ["Cookies", "CookieYes (cookie-law-info)", "Mantém o banner de consentimento, exigido pelo tracking (M4)"],
], [30 * mm, 58 * mm, W - 128 * mm]))
s.append(Spacer(1, 8))
s.append(Paragraph("Fluxo de criação de uma página", H2))
s.append(lp_flow())
s.append(Spacer(1, 10))

s.append(agent_card("A19", "Construtor de Landing Pages WordPress", ACC,
    "Montar landing pages no WordPress a partir do template do site, prontas para aprovação e para receber tráfego pago.",
    ["Receber o briefing do A17 e os textos do A4 (título, subtítulo, benefícios, prova social, FAQ, CTA).",
     "Duplicar o template-mestre certo da Biblioteca Divi e preencher os campos marcados no template.",
     "Inserir o formulário Gravity Forms padrão, com campos ocultos de UTM e IDs de clique, ligado ao fluxo de leads do n8n.",
     "Configurar endereço padrão (ex.: /lp/servico-cidade), noindex no Rank Math e título/descrição da página.",
     "Salvar como <b>rascunho</b>, gerar link de pré-visualização e enviar ao A12 e ao portal para aprovação.",
     "Depois de aprovada: publicar, limpar o cache do WP Rocket e entregar a URL final aos agentes A5, A6 e A13.",
     "Criar variações para testes A/B (uma mudança por variação) quando o A17 pedir."],
    "API REST do WordPress com senha de aplicativo; mais adiante, WordPress MCP Adapter (conector oficial). Divi, Gravity Forms, Rank Math, WP Rocket, PageSpeed.",
    "N2 - cria rascunhos sozinho; publicar exige aprovação do gestor e do cliente. Nunca altera páginas existentes, tema, plugins ou menus.",
    "Tempo do briefing até a página pronta (meta: menos de 1 dia útil); % de páginas aprovadas sem retrabalho; nota mobile no PageSpeed; taxa de conversão."))

s.append(Paragraph("Templates-mestre de landing page", H2))
s.append(Paragraph(
    "O ponto mais importante para o A19 funcionar bem é ter <b>poucos templates bem feitos</b>, criados uma vez pelo time de web "
    "a partir do visual atual do site. Cada template tem campos marcados (ex.: {{TITULO}}, {{BENEFICIO_1}}, {{IMAGEM_HERO}}) que o "
    "A19 preenche. Ele não cria layout do zero: isso mantém a qualidade e evita quebrar o Divi.", P))
s.append(table([
    ["Template", "Para que tipo de campanha", "Seções"],
    ["1. Serviço local", "Google Search e Local Services (ex.: advogado, clínica, reforma)", "Título com cidade, benefícios, prova social, área atendida, formulário curto, telefone clicável"],
    ["2. Geração de leads B2B", "LinkedIn, Google Search, Meta Leads", "Problema e solução, casos, logos de clientes, formulário com qualificação"],
    ["3. Oferta / promoção", "Meta e TikTok", "Oferta em destaque, contador ou prazo, depoimentos em vídeo, CTA repetido"],
    ["4. Evento / webinar", "Meta, LinkedIn, e-mail", "Data e agenda, palestrantes, formulário de inscrição"],
    ["5. Auditoria gratuita (Astoundz)", "Campanhas da própria agência e A18", "Diagnóstico oferecido, provas, formulário para pedir auditoria"],
], [36 * mm, 50 * mm, W - 126 * mm]))
s.append(Spacer(1, 8))
s.append(Paragraph("Regras específicas do A19", H2))
s += bullets([
    "<b>Usuário próprio:</b> o A19 usa um usuário do WordPress com perfil <b>Editor</b> (nunca Administrador) e senha de aplicativo, que pode ser revogada a qualquer momento.",
    "<b>Só cria, não mexe no que existe:</b> o A19 só altera páginas que ele mesmo criou. Tema, plugins, menus e páginas do site ficam bloqueados.",
    "<b>Rascunho primeiro:</b> toda página nasce como rascunho e só é publicada depois da checagem do A12 e da aprovação do gestor e do cliente.",
    "<b>Checagem do A12:</b> links e botões, envio de teste do formulário (o lead precisa chegar ao CRM), versão mobile, velocidade, ortografia e promessas proibidas.",
    "<b>Ambiente de testes:</b> recomendado ter uma cópia do site (staging) para validar templates novos antes de usar no site oficial.",
    "<b>Sites de clientes:</b> o mesmo processo vale para clientes com WordPress + Divi. Para outros construtores (Elementor, Gutenberg), é preciso adaptar os templates.",
    "<b>Mudança de versão do Divi:</b> o Divi 5 grava as páginas em outro formato. Se o site for migrado, os templates e o A19 precisam ser ajustados antes.",
])

doc.build(s)
print("ok", OUT)
