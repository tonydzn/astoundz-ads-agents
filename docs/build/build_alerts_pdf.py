import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, KeepTogether, NextPageTemplate)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

OUT = sys.argv[1]
W, H = A4
NAVY = colors.HexColor("#14213D"); ACC = colors.HexColor("#E85D2A"); TEAL = colors.HexColor("#1F7A8C")
GRAY = colors.HexColor("#5B6170"); LIGHT = colors.HexColor("#F2F4F7"); LINE = colors.HexColor("#D5D9E0")
WA = colors.HexColor("#128C7E"); WA_BUBBLE = colors.HexColor("#DCF8C6"); RED = colors.HexColor("#C0392B")
AMBER = colors.HexColor("#D68910"); BLUE = colors.HexColor("#2F6FD6"); GREEN = colors.HexColor("#27AE60")

base = dict(fontName="Helvetica", fontSize=9.6, leading=14, textColor=colors.HexColor("#1E2230"))
P = ParagraphStyle("p", **base, spaceAfter=6)
PS = ParagraphStyle("ps", **{**base, "fontSize": 8.4, "leading": 11.5})
PSW = ParagraphStyle("psw", parent=PS, textColor=colors.white, fontName="Helvetica-Bold")
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=19, leading=23, textColor=NAVY, spaceBefore=4, spaceAfter=4)
KICK = ParagraphStyle("k", fontName="Helvetica-Bold", fontSize=8, leading=10, textColor=ACC, spaceAfter=2)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=NAVY, spaceBefore=10, spaceAfter=4)
BUL = ParagraphStyle("b", parent=P, leftIndent=12, bulletIndent=2, spaceAfter=2)
NOTE = ParagraphStyle("note", parent=PS, textColor=GRAY)
MONO = ParagraphStyle("mono", parent=PS, fontName="Courier", fontSize=8.2, leading=11)


def bullets(items):
    return [Paragraph(t, BUL, bulletText="•") for t in items]


def section(kicker, title):
    return [Paragraph(kicker.upper(), KICK), Paragraph(title, H1),
            Table([[""]], colWidths=[28 * mm], rowHeights=[2.2], style=[("BACKGROUND", (0, 0), (-1, -1), ACC)], hAlign="LEFT"),
            Spacer(1, 8)]


def table(rows, widths, sev_col=None):
    data = [[Paragraph(str(c), PSW if i == 0 else PS) for c in r] for i, r in enumerate(rows)]
    if sev_col is not None:
        for i in range(1, len(rows)):
            sev = str(rows[i][sev_col])
            if sev[:2] in ("P1", "P2", "P3", "P4"):
                data[i][sev_col] = Paragraph(f"<font color='white'><b>{sev}</b></font>", PS)
    t = Table(data, colWidths=widths, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), NAVY), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE)]
    for i in range(1, len(rows)):
        if i % 2 == 0:
            st.append(("BACKGROUND", (0, i), (-1, i), LIGHT))
        if sev_col is not None:
            sev = str(rows[i][sev_col])
            c = {"P1": RED, "P2": AMBER, "P3": BLUE, "P4": GREEN}.get(sev[:2])
            if c:
                st.append(("BACKGROUND", (sev_col, i), (sev_col, i), c))
    t.setStyle(TableStyle(st))
    return t


def callout(text, color=TEAL):
    t = Table([[Paragraph(text, P)]], colWidths=[W - 40 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("LINEBEFORE", (0, 0), (0, -1), 3, color),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def bubble(title, lines, width=82 * mm):
    body = "<br/>".join(lines)
    t = Table([[Paragraph(f"<b>{title}</b>", NOTE)], [Paragraph(body, MONO)]], colWidths=[width])
    t.setStyle(TableStyle([("BACKGROUND", (0, 1), (-1, 1), WA_BUBBLE), ("BOX", (0, 1), (-1, 1), 0.5, colors.HexColor("#B5D9A8")),
                           ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                           ("TOPPADDING", (0, 1), (-1, 1), 6), ("BOTTOMPADDING", (0, 1), (-1, 1), 6)]))
    return t


def arch():
    dw, dh = W - 40 * mm, 238
    d = Drawing(dw, dh)

    def box(x, y, w, h, fill, t, sub=None, tc=colors.white, fs=8):
        d.add(Rect(x, y, w, h, rx=5, ry=5, fillColor=fill, strokeColor=None))
        d.add(String(x + w / 2, y + h / 2 + (3 if sub else -3), t, fontName="Helvetica-Bold", fontSize=fs, fillColor=tc, textAnchor="middle"))
        if sub:
            for k, s in enumerate(sub.split("\n")):
                d.add(String(x + w / 2, y + h / 2 - 8 - k * 8, s, fontName="Helvetica", fontSize=6.5, fillColor=tc, textAnchor="middle"))

    def arrow(x1, y1, x2, y2, c=GRAY, label=None):
        d.add(Line(x1, y1, x2, y2, strokeColor=c, strokeWidth=1.1))
        if x1 == x2:
            s = -1 if y2 < y1 else 1
            d.add(Polygon([x2, y2, x2 - 3, y2 - 5 * s, x2 + 3, y2 - 5 * s], fillColor=c, strokeColor=None))
        else:
            s = 1 if x2 > x1 else -1
            d.add(Polygon([x2, y2, x2 - 5 * s, y2 + 3, x2 - 5 * s, y2 - 3], fillColor=c, strokeColor=None))
        if label:
            d.add(String((x1 + x2) / 2, min(y1, y2) - 9, label, fontName="Helvetica-Oblique", fontSize=6.5, fillColor=ACC, textAnchor="middle"))

    # sources
    sw = (dw - 3 * 6) / 4
    srcs = [("Agentes", "A7, A8, A9, A10\nA11, A12, A14"), ("Sincronização", "n8n fluxo 5\n(dados das plataformas)"),
            ("Monitor de sites", "landing pages e\nservidor de tracking"), ("Erros do n8n", "qualquer fluxo\nque falhar")]
    for i, (t, s) in enumerate(srcs):
        box(i * (sw + 6), dh - 40, sw, 36, TEAL, t, s)
        arrow(i * (sw + 6) + sw / 2, dh - 40, dw / 2 - 60 + i * 40, dh - 66, c=LINE)
    d.add(String(dw / 2, dh - 50, "alerta no formato padrão (JSON)", fontName="Helvetica-Oblique", fontSize=6.8, fillColor=GRAY, textAnchor="middle"))
    # router
    box(dw / 2 - 150, dh - 112, 300, 46, NAVY, "n8n  -  Fluxo 9: Roteador de Alertas",
        "valida, remove duplicados, define severidade, horário silencioso,\nescolhe destinatários, formata, envia e registra; escalona P1")
    # supabase side
    box(dw - 92, dh - 112, 92, 46, colors.HexColor("#3B4A6B"), "Supabase", "alerts, recipients,\nalert_events")
    arrow(dw / 2 + 150, dh - 89, dw - 92, dh - 89)
    # evolution
    box(dw / 2 - 110, dh - 168, 220, 38, WA, "Evolution API (v2)", "instância 'astoundz-alertas'  |  POST /message/sendText")
    arrow(dw / 2, dh - 112, dw / 2, dh - 130)
    # whatsapp recipients
    rw = (dw - 2 * 6) / 3
    recips = [("Grupo interno", "Astoundz - Alertas\n(P1, P2, resumo)"), ("Gestor da conta", "mensagem direta\n(P1, aprovações)"),
              ("Cliente (opcional)", "somente com opt-in\n(resumo semanal)")]
    for i, (t, s) in enumerate(recips):
        box(i * (rw + 6), 26, rw, 34, colors.HexColor("#25D366"), t, s, tc=NAVY)
        arrow(dw / 2, dh - 168, i * (rw + 6) + rw / 2, 60, c=LINE)
    # inbound
    box(0, dh - 168, 120, 38, ACC, "n8n  -  Fluxo 10", "recebe respostas: OK,\nAPROVAR, REJEITAR, STATUS")
    arrow(dw / 2 - 110, dh - 149, 120, dh - 149, c=ACC)
    d.add(String(dw / 2, 8, "WhatsApp", fontName="Helvetica-Bold", fontSize=8, fillColor=WA, textAnchor="middle"))
    return d


def cover(c, doc):
    c.saveState()
    c.setFillColor(NAVY); c.rect(0, 0, W, H, fill=1, stroke=0)
    c.setFillColor(WA); c.rect(0, H - 14 * mm, W, 14 * mm, fill=1, stroke=0)
    c.setFillColor(ACC); c.rect(20 * mm, 120 * mm, 40 * mm, 3, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 11)
    c.drawString(20 * mm, H - 9.3 * mm, "ASTOUNDZ  |  PROPOSTA PARA APROVAÇÃO")
    c.setFont("Helvetica-Bold", 32)
    c.drawString(20 * mm, 190 * mm, "Alertas de Campanhas")
    c.drawString(20 * mm, 176 * mm, "pelo WhatsApp")
    c.setFont("Helvetica", 16); c.setFillColor(colors.HexColor("#C9D3E6"))
    c.drawString(20 * mm, 160 * mm, "Evolution API + n8n integrados à estrutura de agentes")
    c.setFont("Helvetica", 10.5); c.setFillColor(colors.white)
    y = 108 * mm
    for ln in ["25 alertas definidos em 4 níveis de severidade",
               "Arquitetura, formato das mensagens e comandos por WhatsApp",
               "Regras anti-ruído, segurança e escolha do tipo de conexão",
               "O que muda no projeto e cronograma de 4 semanas",
               "9 decisões para você aprovar (seção 10)"]:
        c.drawString(20 * mm, y, "-  " + ln); y -= 7 * mm
    c.setFont("Helvetica", 9); c.setFillColor(colors.HexColor("#9AA6BF"))
    c.drawString(20 * mm, 20 * mm, "astoundz-ads-agents  |  Proposta v1.0  |  Novembro 2026  |  Status: aguardando aprovação")
    c.restoreState()


def page(c, doc):
    c.saveState()
    c.setFillColor(NAVY); c.rect(0, H - 8 * mm, W, 8 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 7.5)
    c.drawString(20 * mm, H - 5.3 * mm, "ASTOUNDZ  |  ALERTAS DE CAMPANHAS PELO WHATSAPP  -  EVOLUTION API + N8N  |  PROPOSTA")
    c.setFillColor(GRAY); c.setFont("Helvetica", 7.5)
    c.drawRightString(W - 20 * mm, 10 * mm, f"{doc.page}")
    c.setStrokeColor(LINE); c.line(20 * mm, 14 * mm, W - 20 * mm, 14 * mm)
    c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title="Alertas de Campanhas pelo WhatsApp - Astoundz", author="Astoundz",
                      subject="Evolution API + n8n: proposta para aprovação")
fr = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate("cover", [fr], onPage=cover), PageTemplate("body", [fr], onPage=page)])
s = [NextPageTemplate("body"), PageBreak()]
CW = W - 40 * mm

# 1 -------------------------------------------------------------------------------------------
s += section("01  Resumo", "O que estamos propondo")
s.append(Paragraph(
    "Hoje os agentes já detectam problemas: verba estourando, conversões zeradas, anúncio reprovado, lead que não chegou. "
    "Falta <b>avisar a pessoa certa, na hora certa, no canal que ela olha</b>. A proposta é enviar esses alertas pelo "
    "<b>WhatsApp</b>, usando a <b>Evolution API</b> (código aberto, hospedada pela agência) conectada ao <b>n8n</b>.", P))
s += bullets([
    "<b>Agentes e verificações detectam</b> o problema e geram um alerta num formato padrão.",
    "<b>O n8n decide</b>: a gravidade, quem recebe, se é hora de mandar, se já foi avisado, e como escrever.",
    "<b>A Evolution API entrega</b> no WhatsApp: no grupo interno, para o gestor da conta e, se o cliente quiser, para o cliente.",
    "<b>A equipe responde pelo WhatsApp</b>: \"OK\" para assumir o alerta, \"APROVAR\" ou \"REJEITAR\" para pedidos de aprovação.",
])
s.append(Spacer(1, 6))
s.append(callout("<b>Princípio:</b> poucos alertas, todos importantes. Um alerta que toca toda hora acaba sendo ignorado. "
                 "Por isso só os problemas críticos chegam na hora; o resto vai num resumo diário às 08:00.", WA))
s.append(Paragraph("Por que WhatsApp, Evolution API e n8n", H2))
s.append(table([
    ["Peça", "Por que"],
    ["WhatsApp", "É onde a equipe e os clientes realmente olham, inclusive fora do computador."],
    ["Evolution API", "Código aberto, gratuito, hospedado no servidor da agência (dados ficam com a Astoundz). Suporta a API oficial do WhatsApp e a conexão via WhatsApp Web. Versão atual: 2.3.8 (nov/2026)."],
    ["n8n", "Já faz parte do projeto. Ele concentra as regras de envio, evita duplicados, agenda o resumo e recebe as respostas."],
], [30 * mm, CW - 30 * mm]))

# 2 -------------------------------------------------------------------------------------------
s.append(PageBreak())
s += section("02  Arquitetura", "Como os alertas chegam ao WhatsApp")
s.append(arch())
s.append(Spacer(1, 8))
s.append(Paragraph("Passo a passo de um alerta", H2))
s.append(table([
    ["#", "Etapa", "Quem faz"],
    ["1", "Detecta o problema (ex.: 0 conversões em 24h) e envia um alerta padrão para o webhook do n8n", "Agente ou verificação automática"],
    ["2", "Valida o formato, procura alerta igual nas últimas 6 horas e agrupa se já existir", "n8n - Fluxo 9"],
    ["3", "Define severidade e destinatários; respeita o horário silencioso (só P1 de madrugada)", "n8n - Fluxo 9"],
    ["4", "Formata a mensagem e chama POST /message/sendText/{instância} com a chave da API", "n8n - Fluxo 9"],
    ["5", "Entrega no WhatsApp e registra o envio no Supabase", "Evolution API + n8n"],
    ["6", "Se for P1 e ninguém responder \"OK\" em 30 minutos, avisa a segunda pessoa (escalonamento)", "n8n - Fluxo 9"],
    ["7", "Respostas (OK, APROVAR, REJEITAR, STATUS) voltam pelo webhook da Evolution e são processadas", "n8n - Fluxo 10"],
    ["8", "Quando o problema some, envia \"Resolvido\" no mesmo grupo e fecha o alerta", "n8n - Fluxo 9"],
], [8 * mm, CW - 52 * mm, 44 * mm]))
s.append(Paragraph("Formato padrão do alerta (o que os agentes enviam ao n8n)", H2))
s.append(callout("<font name='Courier' size='8'>{<br/>"
                 "&nbsp;&nbsp;\"alert_code\": \"AL-05\", \"severity\": \"P1\", \"client\": \"acme\",<br/>"
                 "&nbsp;&nbsp;\"platform\": \"meta\", \"title\": \"Zero conversions in 24h\",<br/>"
                 "&nbsp;&nbsp;\"metric\": \"conversions_24h\", \"value\": 0, \"threshold\": \"avg 7d = 11/day\",<br/>"
                 "&nbsp;&nbsp;\"evidence\": \"Pixel last event 26h ago; CAPI ok\", \"action_taken\": \"none\",<br/>"
                 "&nbsp;&nbsp;\"suggested_action\": \"Check pixel on /thank-you page\", \"link\": \"https://...\",<br/>"
                 "&nbsp;&nbsp;\"source_agent\": \"tracking-measurement\", \"detected_at\": \"2026-11-26T07:02:00-06:00\"<br/>}</font>", NAVY))

# 3 -------------------------------------------------------------------------------------------
s.append(PageBreak())
s += section("03  Severidade", "Quatro níveis de alerta")
s.append(table([
    ["Nível", "Significado", "Quando envia", "Para quem", "Repetição / escalonamento"],
    ["P1 Crítico", "Dinheiro sendo perdido agora, conta parada ou leads se perdendo", "Na hora, 24h por dia", "Grupo interno + gestor da conta (mensagem direta)", "Sem \"OK\" em 30 min: avisa a 2ª pessoa. Lembra a cada 2h até resolver"],
    ["P2 Alto", "Problema sério que precisa de ação no mesmo dia", "Na hora, das 07:00 às 21:00 (Central). De madrugada, espera até 07:00", "Grupo interno", "Lembrete se não houver \"OK\" em 4h"],
    ["P3 Médio", "Precisa de atenção, mas não é urgente", "No resumo diário das 08:00", "Grupo interno", "Não repete; aparece no próximo resumo se continuar"],
    ["P4 Informativo", "Bom saber: resumo, ações feitas, oportunidades", "Resumo semanal (segunda, 08:00)", "Grupo interno; cliente com opt-in", "Não repete"],
], [22 * mm, 38 * mm, 36 * mm, 36 * mm, CW - 132 * mm], sev_col=0))
s.append(Spacer(1, 8))
s.append(callout("<b>Meta de ruído:</b> no máximo <b>5 alertas P1/P2 por dia</b> para a agência inteira em operação normal. "
                 "Se passar disso por uma semana, os limites são revisados (o A12 faz essa análise no fechamento do mês).", AMBER))

# 4 -------------------------------------------------------------------------------------------
s.append(Spacer(1, 6))
s += section("04  Catálogo", "Os 25 alertas importantes")
s.append(Paragraph("Os limites abaixo são valores iniciais. Cada cliente pode ter limites próprios no seu arquivo de contexto.", NOTE))
s.append(Spacer(1, 4))

cats = [
    ("Verba e gasto", [
        ["AL-01", "Teto mensal quase atingido", "Gasto do mês chegou a 90% do teto", "P2", "A10", "Rever ritmo; decidir se pausa ou reduz verba"],
        ["AL-02", "Teto mensal atingido", "Gasto chegou a 100% do teto (ou vai chegar hoje pela previsão)", "P1", "A10", "Pausar campanhas (ver decisão D6)"],
        ["AL-03", "Gasto anormal no dia", "Gasto de hoje acima de 150% do orçamento diário ou 2x a média de 7 dias", "P1", "A8/A9/A14", "Verificar se houve mudança, erro ou leilão fora do normal"],
        ["AL-04", "Previsão fora do plano", "Projeção do mês fora de +/-10% (P3) ou de +/-25% (P2)", "P2/P3", "A10", "Ajustar verba diária (controlador de ritmo)"],
    ]),
    ("Conversões e tracking", [
        ["AL-05", "Conversões zeradas", "0 conversões em 24h quando a média de 7 dias é de 3 ou mais por dia", "P1", "A7", "Checar pixel, formulário e página de obrigado"],
        ["AL-06", "Queda forte de conversões", "Conversões caíram mais de 50% vs. a média de 7 dias", "P2", "A7/A10", "Separar problema de tracking de queda real"],
        ["AL-07", "Tracking fora do ar", "Pixel, CAPI, Events API ou servidor de tracking (GTM server) com erro", "P1", "A7", "Restabelecer o tracking antes de otimizar qualquer coisa"],
        ["AL-08", "Qualidade dos eventos baixa", "Event Match Quality da Meta abaixo de 6", "P3", "A7", "Enviar mais dados (e-mail/telefone com hash)"],
    ]),
    ("Conta e entrega", [
        ["AL-09", "Conta suspensa ou em revisão", "Conta de anúncios desativada, restrita ou anunciante sob verificação", "P1", "A8/A9/A14", "Abrir contestação; avisar o cliente pelo gestor"],
        ["AL-10", "Problema de pagamento", "Pagamento recusado, saldo baixo ou limite de gasto da conta perto do fim", "P1", "A8/A9/A14", "Falar com o cliente sobre o cartão ou saldo"],
        ["AL-11", "Anúncios reprovados", "1 ou mais anúncios reprovados (P2); campanha sem nenhum anúncio ativo (P1)", "P1/P2", "A8/A9/A14", "Corrigir o anúncio com o A4 e reenviar"],
        ["AL-12", "Campanha sem entrega", "Campanha ativa com 0 impressões em 6h dentro do horário de veiculação", "P2", "A8/A9/A14", "Checar lances, público, aprovação e orçamento"],
    ]),
    ("Desempenho", [
        ["AL-13", "CPA muito acima da meta", "CPA acima de 2x a meta por 2 dias seguidos (com volume mínimo)", "P2", "A8/A9/A14", "Pausar o que está ruim; rever segmentação"],
        ["AL-14", "ROAS muito abaixo da meta", "ROAS abaixo de 50% da meta por 3 dias (e-commerce)", "P2", "A8/A9/A14", "Rever produtos, lances e públicos"],
        ["AL-15", "Queda de CTR ou conversão", "Queda acima de 30% vs. a média de 7 dias", "P3", "A10", "Investigar criativos e página"],
        ["AL-16", "Fadiga criativa", "Frequência subindo e CTR caindo (Meta); retenção caindo (TikTok)", "P3", "A9/A14", "Pedir novos criativos ao A4"],
        ["AL-17", "Oportunidade de escala", "Campanha limitada pelo orçamento com CPA abaixo da meta", "P4", "A8/A10", "Avaliar aumento de verba (aprovação)"],
    ]),
    ("Leads", [
        ["AL-18", "Lead não chegou ao CRM", "Falha no fluxo 1 do n8n ou lead sem registro no CRM após 5 min", "P1", "A11", "Reprocessar o lead e corrigir a integração"],
        ["AL-19", "Cliente demorando a responder", "Tempo mediano de resposta ao lead acima de 15 minutos no dia", "P2", "A11", "Gestor conversa com o cliente"],
        ["AL-20", "Leads de baixa qualidade", "Taxa de leads qualificados abaixo do limite do cliente por 7 dias", "P3", "A11", "Ajustar perguntas do formulário e segmentação"],
    ]),
    ("Site e landing pages", [
        ["AL-21", "Landing page fora do ar", "Página com erro (diferente de 200) em 2 verificações seguidas de 5 min", "P1", "Monitor", "Pausar anúncios que apontam para ela e acionar o time de web"],
        ["AL-22", "Página muito lenta", "PageSpeed mobile abaixo de 50", "P3", "A17", "Otimizar imagens e scripts"],
    ]),
    ("Operação da estrutura", [
        ["AL-23", "Fluxo do n8n falhou", "Qualquer fluxo com erro (P1 se for o fluxo de leads ou o próprio roteador)", "P1/P2", "n8n", "Corrigir e reprocessar"],
        ["AL-24", "Ação bloqueada pelo QA", "O A12 bloqueou um lançamento ou mudança", "P2", "A12", "Ver o motivo e corrigir"],
        ["AL-25", "Aprovação pendente", "Pedido de aprovação sem resposta há mais de 4 horas", "P2", "A0", "Responder APROVAR ou REJEITAR"],
    ]),
]
for name, rows in cats:
    s.append(KeepTogether([Paragraph(name, H2), table([["ID", "Alerta", "Regra de disparo", "Nível", "Fonte", "Ação sugerida"]] + rows,
                                                      [13 * mm, 30 * mm, 54 * mm, 14 * mm, 18 * mm, CW - 129 * mm], sev_col=3)]))
s.append(Spacer(1, 6))
s.append(Paragraph("Além dos alertas: <b>resumo diário (08:00)</b> com o ritmo de verba de cada cliente, ações automáticas feitas pelos "
                   "agentes, alertas P3 e aprovações pendentes; e <b>resumo semanal (segunda, 08:00)</b> com resultados da semana e oportunidades.", P))

# 5 -------------------------------------------------------------------------------------------
s.append(PageBreak())
s += section("05  Mensagens", "Como as mensagens vão aparecer")
s.append(Paragraph("Exemplos com dados fictícios. No WhatsApp de verdade, os níveis aparecem com emojis coloridos "
                   "(vermelho, laranja, azul) para facilitar a leitura.", NOTE))
s.append(Spacer(1, 6))
b1 = bubble("P1 - alerta crítico (grupo + gestor)", [
    "[P1 CRITICO] #A7K2P", "ACME Roofing - Meta Ads", "<b>0 conversoes nas ultimas 24h</b>",
    "Media 7 dias: 11/dia", "Pixel sem eventos ha 26h; CAPI ok", "", "Sugestao: checar pixel na pagina",
    "/thank-you (mudou ontem?)", "", "Responda: OK A7K2P para assumir", "https://portal.../acme"])
b2 = bubble("P2 - alerta alto (grupo)", [
    "[P2 ALTO] #Q9M3D", "Lakeside Dental - Google Ads", "<b>CPA 2,4x acima da meta ha 2 dias</b>",
    "CPA $192 (meta $80) | gasto 2d: $768", "Campanha: LKD_GOOG_SEARCH_IMPLANTS", "", "Feito: 3 termos negativados (A8)",
    "Sugestao: revisar lance tCPA", "", "Responda: OK Q9M3D"])
b3 = bubble("Pedido de aprovação (gestor)", [
    "[APROVACAO] #R2D8X", "ACME Roofing - Google Ads", "<b>Aumentar verba de $300 para $420/dia</b>",
    "(+40%, acima do limite automatico)", "Por que: CPA $52 (meta $80),", "limitada por orcamento", "Teto: cabe ($8.940 de $9.500)",
    "QA (A12): PASS", "", "Responda: APROVAR R2D8X", "ou REJEITAR R2D8X"])
b4 = bubble("Resumo diário 08:00 (grupo)", [
    "[RESUMO 26/11] 6 clientes", "Ritmo: 4 ok | 1 acima | 1 abaixo", "  ACME: +12% (acima)", "  Bayou Law: -18% (abaixo)",
    "Acoes automaticas: 14", "  9 negativas, 3 pausas, 2 verbas", "Atencao (P3): 3", "  Fadiga: Lakeside (2 anuncios)",
    "  EMQ 5.4: Bayou Law", "Aprovacoes pendentes: 1 (#R2D8X)"])
grid = Table([[b1, b2], [b3, b4]], colWidths=[CW / 2, CW / 2])
grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
s.append(grid)
s.append(Paragraph("Regras de texto", H2))
s += bullets([
    "Primeira linha sempre com nível e código curto do alerta (ex.: #A7K2P), usado para responder.",
    "Cliente e plataforma na segunda linha; o problema em uma frase; números com a comparação (meta ou média).",
    "Sempre dizer <b>o que já foi feito</b> pelos agentes e <b>o que sugerimos</b>.",
    "<b>Nunca</b> incluir dados pessoais de leads (nome, telefone, e-mail) nem senhas ou links com token.",
    "Mensagem curta: no máximo 12 linhas. Detalhes ficam no link do portal.",
])

# 6 -------------------------------------------------------------------------------------------
s.append(PageBreak())
s += section("06  Respostas", "Comandos pelo WhatsApp")
s.append(Paragraph("A equipe pode responder às mensagens. A Evolution API envia cada resposta ao n8n (webhook de mensagens recebidas), "
                   "que interpreta o comando e responde confirmando.", P))
s.append(table([
    ["Comando", "O que faz", "Quem pode usar"],
    ["OK &lt;código&gt;", "Assume o alerta: para o escalonamento e registra quem assumiu e quando", "Equipe (números autorizados)"],
    ["RESOLVIDO &lt;código&gt;", "Fecha o alerta manualmente (com registro)", "Equipe"],
    ["APROVAR &lt;código&gt;", "Aprova um pedido pendente; o agente executa e confirma no mesmo chat", "Gestor da conta e sócios"],
    ["REJEITAR &lt;código&gt; [motivo]", "Recusa o pedido; o agente registra o motivo", "Gestor da conta e sócios"],
    ["STATUS &lt;cliente&gt;", "Devolve gasto do mês, previsão, CPA vs. meta e alertas abertos", "Equipe"],
    ["SILENCIAR &lt;cliente&gt; &lt;horas&gt;", "Suspende P2/P3 daquele cliente (P1 continua chegando), no máximo 24h", "Gestor da conta"],
    ["AJUDA", "Lista os comandos", "Equipe"],
], [42 * mm, CW - 92 * mm, 50 * mm]))
s.append(Paragraph("Segurança dos comandos", H2))
s += bullets([
    "Só números cadastrados na lista de autorizados são aceitos; mensagens de outros números são ignoradas e registradas.",
    "Aprovações usam o código único do pedido (5 caracteres aleatórios) e valem por no máximo 24 horas.",
    "<b>Pelo WhatsApp só se aprova o que está na fila de aprovações</b> (verba, pausas, ajustes). Não existe comando para criar campanha, "
    "mudar segmentação ou publicar página: isso continua no Claude Code ou no portal (ver decisão D5).",
    "Toda resposta e decisão é gravada no Supabase (tabela de aprovações e log de ações), igual a uma aprovação feita no portal.",
])

# 7 -------------------------------------------------------------------------------------------
s += section("07  Anti-ruído", "Regras para os alertas não virarem barulho")
s.append(table([
    ["Regra", "Como funciona"],
    ["Sem duplicados", "O mesmo alerta (código + cliente + campanha) não é reenviado em 6 horas; o contador é atualizado"],
    ["Agrupamento", "Vários alertas P2 do mesmo cliente em 10 minutos viram uma única mensagem"],
    ["Horário silencioso", "Das 21:00 às 07:00 (horário de Houston) só P1 é enviado; P2 fica para as 07:00"],
    ["Fim de semana", "Sábado e domingo: P1 normal; P2 só às 09:00 e 17:00; P3 no resumo de segunda"],
    ["Limite por hora", "Máximo de 10 mensagens por hora no grupo; acima disso, envia um resumo único"],
    ["Resolução automática", "Quando a métrica volta ao normal, envia \"Resolvido\" e fecha o alerta"],
    ["Revisão mensal", "O A12 mede alertas por tipo, falsos alarmes e tempo de reação, e propõe ajustes de limites"],
], [36 * mm, CW - 36 * mm]))

# 8 -------------------------------------------------------------------------------------------
s.append(PageBreak())
s += section("08  Infraestrutura", "Conexão com o WhatsApp, servidor e riscos")
s.append(Paragraph("Tipo de conexão: decisão mais importante", H2))
s.append(table([
    ["", "WhatsApp Web (Baileys)", "API oficial (WhatsApp Cloud API)"],
    ["Custo", "Gratuito", "Meta cobra por conversa iniciada pela empresa (mensagens de modelo)"],
    ["Configuração", "Ler QR Code com um celular; pronto em minutos", "Conta Meta Business verificada, número dedicado e modelos de mensagem aprovados"],
    ["Mensagens livres", "Sim, qualquer texto a qualquer hora", "Fora da janela de 24h só com modelos pré-aprovados"],
    ["Risco de bloqueio", "<b>Existe</b>: não é oficial e pode ter o número banido, principalmente com muitas mensagens ou denúncias", "Baixo, desde que siga as regras da Meta"],
    ["Uso recomendado", "<b>Alertas internos</b> (grupo da equipe e gestores), volume baixo", "<b>Mensagens para clientes</b>, se forem ativadas"],
], [28 * mm, (CW - 28 * mm) / 2, (CW - 28 * mm) / 2]))
s.append(Spacer(1, 6))
s.append(callout("<b>Recomendação:</b> começar com <b>WhatsApp Web (Baileys) em um número dedicado</b> (chip só para isso, nunca o número pessoal "
                 "nem o número comercial principal da agência), enviando <b>apenas para a equipe interna</b>. Se no futuro os clientes "
                 "forem receber mensagens, usar a <b>API oficial</b> numa segunda instância da mesma Evolution API.", WA))
s.append(Paragraph("Servidor", H2))
s += bullets([
    "<b>Evolution API v2</b> em Docker (imagem oficial <font name='Courier'>evoapicloud/evolution-api</font>), no <b>mesmo servidor do n8n</b>.",
    "Banco <b>PostgreSQL</b> e cache <b>Redis</b> (recomendados pela própria Evolution).",
    "Acesso só por HTTPS (proxy reverso); painel administrativo protegido; chave da API (apikey) guardada no cofre do n8n.",
    "Webhook da Evolution apontando para o n8n apenas com o evento de mensagens recebidas, protegido por um segredo.",
    "Backup diário do banco da Evolution (sessão do WhatsApp) para não precisar ler o QR Code de novo após falhas.",
    "Monitor: se a instância desconectar do WhatsApp, o n8n avisa por e-mail (o alerta não pode depender só do canal que caiu).",
])
s.append(Paragraph("Riscos e como reduzimos", H2))
s.append(table([
    ["Risco", "Como reduzimos"],
    ["Número banido (conexão não oficial)", "Número dedicado e \"aquecido\"; só mensagens para contatos que salvaram o número; volume baixo; nada de mensagens em massa"],
    ["Alerta não chega (WhatsApp ou servidor fora)", "Canal reserva por e-mail para P1; alerta AL-23 se o roteador falhar; teste diário automático"],
    ["Excesso de alertas", "Regras anti-ruído (seção 7) e revisão mensal"],
    ["Vazamento de dados", "Sem dados pessoais de leads nas mensagens; números autorizados; logs no Supabase com acesso restrito"],
    ["Aprovação indevida pelo celular", "Código único por pedido, validade de 24h, lista de quem pode aprovar e escopo limitado (seção 6)"],
], [52 * mm, CW - 52 * mm]))

# 9 -------------------------------------------------------------------------------------------
s.append(Spacer(1, 14))
s += section("09  Implementação", "O que muda no projeto depois da aprovação")
s.append(table([
    ["Onde", "Mudança"],
    ["playbooks/alerts.md (novo)", "Catálogo dos 25 alertas, níveis, limites padrão, regras anti-ruído e comandos"],
    ["n8n/README.md", "Novos fluxos: <b>9 Roteador de Alertas</b> e <b>10 Comandos do WhatsApp</b>; fluxo 3 (alertas) passa a usar o 9"],
    ["n8n/workflows/", "Exportação dos fluxos 9 e 10 depois de montados e testados"],
    ["evolution/ (novo)", "docker-compose com Evolution API + PostgreSQL + Redis, .env de exemplo e guia de instalação"],
    ["supabase/schema.sql", "Tabelas <b>alerts</b> (alertas e status), <b>alert_recipients</b> (quem recebe o quê) e <b>alert_events</b> (envios, OK, escalonamentos)"],
    ["tools/send_alert.py (novo)", "Ferramenta que os agentes usam para enviar um alerta padrão ao n8n (com validação do formato)"],
    ["Agentes", "A7, A8, A9, A10, A11, A12 e A14 passam a enviar alertas pelos códigos AL-xx; A0 envia aprovações pelo WhatsApp"],
    ["clients/_template/context.md", "Limites de alerta por cliente e se o cliente quer receber o resumo semanal"],
    ["playbooks/governance.md", "Regras de aprovação pelo WhatsApp e lista de quem pode aprovar"],
    [".env.example", "EVOLUTION_API_URL, EVOLUTION_API_KEY, EVOLUTION_INSTANCE, ALERTS_WEBHOOK_URL"],
    ["Skill /test-alert (nova)", "Envia um alerta de teste para conferir toda a cadeia"],
], [46 * mm, CW - 46 * mm]))
s.append(Paragraph("Cronograma (4 semanas)", H2))
s.append(table([
    ["Semana", "Entregas"],
    ["1", "Número dedicado; servidor com Evolution API, PostgreSQL e Redis; conexão do WhatsApp; grupo \"Astoundz - Alertas\"; teste de envio pelo n8n"],
    ["2", "Fluxo 9 (roteador) com os alertas P1: AL-02, 03, 05, 07, 09, 10, 11, 18, 21, 23; escalonamento e canal reserva por e-mail"],
    ["3", "Alertas P2 e P3, resumo diário e semanal; fluxo 10 (comandos OK, STATUS, APROVAR, REJEITAR)"],
    ["4", "Ajuste fino dos limites com dados reais, revisão de ruído; documentação e exportação dos fluxos para o repositório"],
], [18 * mm, CW - 18 * mm]))
s.append(KeepTogether([Paragraph("Como vamos medir", H2), table([
    ["Indicador", "Meta"],
    ["Tempo entre o problema e o alerta (P1)", "Menos de 15 minutos"],
    ["Tempo até alguém assumir um P1 (OK)", "Menos de 30 minutos"],
    ["Alertas P1/P2 por dia (agência toda)", "5 ou menos em operação normal"],
    ["Falsos alarmes", "Menos de 10% dos alertas"],
    ["Alertas perdidos (problema sem alerta)", "Zero, verificado na revisão mensal"],
], [CW - 60 * mm, 60 * mm])]))

# 10 ------------------------------------------------------------------------------------------
s.append(Spacer(1, 16))
s += section("10  Aprovação", "Decisões para você aprovar")
s.append(Paragraph("Marque a opção escolhida. As recomendadas estão em negrito; se você aprovar como está, seguimos com elas.", P))
s.append(table([
    ["#", "Decisão", "Opções", "Recomendação"],
    ["D1", "Tipo de conexão do WhatsApp", "( ) WhatsApp Web (Baileys)  ( ) API oficial  ( ) As duas", "<b>Baileys para alertas internos</b>; API oficial só se clientes forem receber"],
    ["D2", "Número usado", "( ) Chip novo dedicado  ( ) Número existente", "<b>Chip novo dedicado</b>"],
    ["D3", "Idioma dos alertas internos", "( ) Português  ( ) Inglês", "<b>Português</b> para a equipe; relatórios a clientes seguem em inglês"],
    ["D4", "Quem recebe P1 e quem é a 2ª pessoa do escalonamento", "Nomes e números: ____________", "Gestor da conta + 1 sócio como 2º nível"],
    ["D5", "Aprovações pelo WhatsApp", "( ) Sim, para a fila de aprovações  ( ) Não, só alertas", "<b>Sim</b>, só verba, pausas e ajustes (não lançamentos)"],
    ["D6", "Ao atingir 100% do teto mensal", "( ) Pausar tudo automaticamente e avisar  ( ) Só avisar (P1)", "<b>Pausar automaticamente</b> (é a regra de nunca estourar o teto)"],
    ["D7", "Horário silencioso", "( ) 21:00-07:00  ( ) Outro: _____", "<b>21:00-07:00</b> (Houston), só P1"],
    ["D8", "Clientes recebem mensagens", "( ) Não  ( ) Só resumo semanal, com opt-in  ( ) Resumo + alertas", "<b>Não, por enquanto</b>; reavaliar após 1 mês"],
    ["D9", "Limites iniciais do catálogo (seção 4)", "( ) Aprovar como estão  ( ) Ajustar: _____", "<b>Aprovar</b> e ajustar após 4 semanas com dados reais"],
], [10 * mm, 42 * mm, 62 * mm, CW - 114 * mm]))
s.append(Spacer(1, 14))
s.append(table([
    ["Aprovação", ""],
    ["Aprovado por:", "______________________________________"],
    ["Data:", "____ / ____ / ________"],
    ["Observações:", "______________________________________<br/><br/>______________________________________"],
], [36 * mm, CW - 36 * mm]))

doc.build(s)
print("ok", OUT)
