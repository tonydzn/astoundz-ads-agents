"""Manual de infraestrutura e implantação (pt-BR).  Uso: python3 docs/build/build_infra_pdf.py saida.pdf"""
import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, KeepTogether, NextPageTemplate, Preformatted)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

OUT = sys.argv[1] if len(sys.argv) > 1 else "manual-infraestrutura-pt-BR.pdf"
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
    d.add(String(sx + sw / 2, 280, "SERVIDOR DA AGÊNCIA (Ubuntu + Docker)", fontName="Helvetica-Bold", fontSize=7.6, fillColor=RED, textAnchor="middle"))
    iw = (sw - 30) / 2
    box(d, sx + 10, 232, sw - 20, 38, "Caddy (HTTPS automático)", ["n8n. · wa. · portal.astoundz.com"], INK)
    box(d, sx + 10, 178, iw, 44, "n8n", ["workflows 1–13", "alertas, sync"], BLUE)
    box(d, sx + 20 + iw, 178, iw, 44, "Evolution API", ["WhatsApp", "alertas + clientes"], GREEN)
    box(d, sx + 10, 124, iw, 44, "Concierge A20", ["Python + Claude", "só rede interna"], ORANGE)
    box(d, sx + 20 + iw, 124, iw, 44, "Portal (fase 2)", ["cliente + gestor", "Next.js"], GRAY)
    box(d, sx + 10, 80, sw - 20, 34, "Rotinas dos agentes (cron)", ["Postgres + Redis · Uptime Kuma · backup"], colors.HexColor("#8A8C93"))
    box(d, 0, 222, 104, 48, "Clientes", ["portal no navegador", "WhatsApp"], colors.HexColor("#3E4047"))
    box(d, 0, 140, 104, 66, "Gestores (Mac)", ["Claude Code", "20 agentes", "alertas no WhatsApp", "editor do n8n"], colors.HexColor("#3E4047"))
    box(d, rx, 222, rw, 48, "Supabase", ["dados, login, RLS, logs"], OKG)
    box(d, rx, 160, rw, 52, "APIs de anúncios", ["Google Ads (MCP)", "Meta · TikTok · GA4"], BLUE)
    box(d, rx, 104, rw, 46, "Anthropic API", ["Claude (A20 e rotinas)"], ORANGE)
    box(d, rx, 48, rw, 46, "WordPress", ["landing pages (A19)"], GRAY)
    box(d, sx, 6, sw, 50, "Armazenamento de backup", ["Backblaze B2 / S3 (restic)"], colors.HexColor("#8A8C93"))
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
story += [Spacer(1, 70), Paragraph("ASTOUNDZ · AGENTES DE ANÚNCIOS", KICK),
          Paragraph("Manual de infraestrutura e implantação", ParagraphStyle("t", parent=H1, fontSize=28, leading=33)),
          Spacer(1, 6),
          Paragraph("Como rodar o projeto em produção: servidor, serviços, segurança, backups, custos, rotina de operação e o "
                    "passo a passo para colocar tudo no ar.", ParagraphStyle("s", parent=P, fontSize=12, leading=17, textColor=GRAY)),
          Spacer(1, 24),
          table([["Item", "Detalhe"],
                 ["Projeto", "github.com/tonydzn/astoundz-ads-agents (privado)"],
                 ["Pasta de implantação", "deploy/ (docker-compose, Caddy, setup do servidor, backup)"],
                 ["Versão do manual", "1.0 · 26 de novembro de 2026"],
                 ["Público", "Dono da agência, gestores de conta e quem vai instalar o servidor"]],
                [45 * mm, W - 85 * mm]),
          Spacer(1, 20),
          callout("<b>Resumo da recomendação.</b> Um servidor Linux na nuvem (Ubuntu 24.04, 4 vCPU, 8 GB) roda 24 horas tudo o que "
                  "não pode parar: n8n, WhatsApp (Evolution API), o assistente A20 e, depois, o portal. Os dados dos clientes, logins e "
                  "históricos ficam no <b>Supabase</b> (gerenciado, com backup diário). Os 20 agentes rodam no <b>Claude Code</b>: no Mac "
                  "dos gestores para o trabalho do dia a dia e em modo automático no servidor para as rotinas diárias. "
                  "Custo estimado: <b>US$ 120 a 330 por mês</b> para até cerca de 30 clientes, mais as assinaturas do Claude dos gestores.", RED),
          PageBreak()]

# 1. Arquitetura
story += section("1 · Visão geral", "Arquitetura recomendada")
story += [Paragraph("O projeto tem três partes, cada uma no lugar certo para ela:", P)]
story += bullets([
    "<b>Servidor da agência (sempre ligado):</b> recebe webhooks, envia WhatsApp, roda as automações e o assistente do cliente. "
    "Precisa estar no ar 24/7, por isso nunca deve rodar num notebook.",
    "<b>Serviços gerenciados:</b> Supabase (banco, login, segurança por cliente), APIs do Google, Meta e TikTok, API do Claude e o WordPress atual. "
    "Ninguém da agência precisa manter esses servidores.",
    "<b>Estações dos gestores:</b> o Claude Code com os 20 agentes, onde o gestor pede análises, campanhas e aprova mudanças."])
story += [Spacer(1, 6), diagram(), Spacer(1, 6),
          Paragraph("Só o Caddy fica exposto na internet (portas 80 e 443, com HTTPS automático). n8n, WhatsApp, concierge e bancos "
                    "internos conversam numa rede privada do Docker. O concierge nem tem endereço público: só o n8n fala com ele.", P),
          PageBreak()]

# 2. Componentes
story += section("2 · Componentes", "O que roda onde")
story += [table([
    ["Componente", "Função", "Onde roda", "Por quê"],
    ["Claude Code + agentes A0–A20", "Planejar, criar, otimizar, analisar, QA", "Mac dos gestores; rotinas no servidor (usuário \"agents\")", "Trabalho com aprovação humana; rotinas sem depender de alguém ligado"],
    ["Google Ads MCP oficial", "Leitura do Google Ads via GAQL", "Junto do Claude Code (pipx)", "Somente leitura no projeto; escrita passa por aprovação"],
    ["n8n", "Workflows 1–13: alertas, sync, aprovações, comandos, resumo diário", "Servidor (Docker)", "Precisa estar no ar 24/7 para webhooks e horários"],
    ["Evolution API", "WhatsApp: número de alertas e número de clientes", "Servidor (Docker)", "Sessões e fila ficam com a agência"],
    ["Concierge A20", "Responde clientes e monta o resumo diário", "Servidor (Docker, rede interna)", "Fica ao lado do n8n e nunca é público"],
    ["Postgres + Redis internos", "Banco do n8n e do Evolution", "Servidor (Docker)", "Separado dos dados dos clientes"],
    ["Supabase", "Clientes, métricas, alertas, logs, portal, login", "Nuvem Supabase (plano Pro)", "Backup diário, RLS, login pronto, sem manutenção"],
    ["Portal do cliente e do gestor", "Telas do protótipo v2", "Servidor (fase 2) atrás do Caddy", "Hospedagem própria, como decidido"],
    ["WordPress", "Landing pages do A19", "Hospedagem atual do site", "Usa os templates Divi existentes"],
    ["Uptime Kuma", "Avisa se algo sair do ar", "Servidor (só localhost)", "Monitora n8n, WhatsApp, concierge e portal"],
    ["Backups", "Cópia diária criptografada", "Backblaze B2 ou AWS S3", "Fora do servidor; sobrevive à perda dele"]],
    [32 * mm, 44 * mm, 42 * mm, W - 158 * mm]), PageBreak()]

# 3. Servidor
story += section("3 · Servidor", "Qual servidor contratar")
story += [table([
    ["Item", "Recomendação"],
    ["Sistema", "Ubuntu Server 24.04 LTS (suporte até 2029)"],
    ["Tamanho inicial", "4 vCPU · 8 GB RAM · 160 GB SSD. Folga para n8n, Evolution, concierge, portal e monitor."],
    ["Quando crescer", "Acima de ~40 clientes ou muitos workflows pesados: 8 vCPU · 16 GB, ou separar o portal em outro servidor."],
    ["Região", "Estados Unidos, de preferência região central ou leste (Dallas, Chicago, Virginia): perto dos clientes de Houston."],
    ["Provedores bons", "Hetzner Cloud (melhor preço), DigitalOcean (mais simples), AWS Lightsail/EC2 (se já usam AWS). Todos funcionam com este projeto."],
    ["Snapshots", "Ativar snapshot semanal do provedor, além do backup diário do projeto."],
    ["DNS", "Cloudflare (grátis) para astoundz.com, com registros A para n8n., wa. e portal. apontando para o IP do servidor."],
    ["Acesso", "SSH só com chave, sem senha e sem login de root. Feito automaticamente pelo deploy/setup-server.sh."]],
    [38 * mm, W - 78 * mm]), Spacer(1, 8),
    callout("<b>Por que não rodar no Mac do escritório?</b> Os alertas de verba, os comandos APPROVE/REJECT e as mensagens dos clientes "
            "chegam a qualquer hora. Se o computador dormir, reiniciar ou perder internet, tudo para sem ninguém perceber. "
            "O Mac continua sendo o lugar certo para o gestor conversar com os agentes.", ORANGE),
    Spacer(1, 6)]
story += [Paragraph("Contas e acessos que precisam existir antes da instalação", H2)]
story += [table([
    ["Conta", "Para quê", "Observação"],
    ["Google Cloud + Google Ads API", "MCP oficial e sincronização", "Developer token com acesso Basic (pedido na MCC da Astoundz); projeto GCP com a API ativada"],
    ["Meta Business Manager", "Leitura/escrita das contas dos clientes", "Acesso de parceiro em cada conta de anúncio; app com Marketing API"],
    ["TikTok for Business", "Contas TikTok dos clientes", "Business Center da agência com acesso às contas"],
    ["Supabase (plano Pro)", "Banco, login, portal", "Rodar supabase/schema.sql e supabase/portal_auth.sql"],
    ["Anthropic Console", "Chave da API para o A20 e rotinas", "Definir limite mensal de gasto e alerta de uso"],
    ["Assinatura Claude", "Claude Code nos Macs dos gestores", "Um acesso por gestor"],
    ["2 números de WhatsApp", "Alertas (equipe) e clientes (A20)", "Número de clientes de preferência na API oficial (Cloud API)"],
    ["Backblaze B2 ou AWS S3", "Backups criptografados", "Bucket privado, chave só com permissão nesse bucket"],
    ["GitHub", "Código do projeto", "Repositório privado tonydzn/astoundz-ads-agents"]],
    [38 * mm, 44 * mm, W - 122 * mm]), PageBreak()]

# 4. Instalação
story += section("4 · Instalação", "Passo a passo para colocar no ar")
steps = [
    ("Passo 1 · Criar o servidor e o DNS",
     "Crie o servidor Ubuntu 24.04 com sua chave SSH. No Cloudflare, crie os registros A <b>n8n</b>, <b>wa</b> e <b>portal</b> apontando "
     "para o IP do servidor (nuvem cinza, sem proxy, para o Caddy emitir o certificado).", None),
    ("Passo 2 · Proteger o servidor (uma vez)",
     "Instala Docker, firewall (só 22, 80 e 443), fail2ban, atualizações automáticas, rotação de logs e fuso America/Chicago.",
     "ssh root@IP_DO_SERVIDOR\n"
     "git clone https://github.com/tonydzn/astoundz-ads-agents.git /opt/astoundz/astoundz-ads-agents\n"
     "bash /opt/astoundz/astoundz-ads-agents/deploy/setup-server.sh gestor\n"
     "# daqui em diante: ssh gestor@IP_DO_SERVIDOR"),
    ("Passo 3 · Preencher os segredos",
     "Todos os valores ficam só no arquivo .env do servidor, que nunca vai para o GitHub. Gere cada segredo com openssl.",
     "cd /opt/astoundz/astoundz-ads-agents/deploy\n"
     "cp .env.example .env && chmod 600 .env\n"
     "openssl rand -hex 32      # repita para cada segredo\n"
     "nano .env"),
    ("Passo 4 · Subir os serviços",
     "Fixe as versões do n8n e do Evolution no .env antes (versões testadas, nunca \"latest\").",
     "docker compose up -d --build\n"
     "docker compose ps          # todos running/healthy\n"
     "curl -I https://n8n.astoundz.com"),
    ("Passo 5 · Supabase",
     "No painel do Supabase (SQL editor), rode supabase/schema.sql e depois supabase/portal_auth.sql. Cadastre os gestores em "
     "agency_staff e, para cada cliente, o gestor responsável em alert_recipients e os contatos em client_contacts (com data de consentimento).", None),
    ("Passo 6 · WhatsApp (Evolution API)",
     "Crie as duas instâncias e conecte cada número. Configure o webhook de cada instância para o n8n "
     "(rede interna: http://n8n:5678/webhook/wa-commands e .../webhook/wa-clients). Detalhes em evolution/README.md.",
     "curl -X POST https://wa.astoundz.com/instance/create \\\n"
     "  -H \"apikey: $EVOLUTION_API_KEY\" -H \"Content-Type: application/json\" \\\n"
     "  -d '{\"instanceName\":\"astoundz-alerts\",\"integration\":\"WHATSAPP-BAILEYS\",\"qrcode\":true}'\n"
     "# escaneie o QR code com o celular do número de alertas"),
    ("Passo 7 · n8n",
     "Abra https://n8n.astoundz.com, crie o usuário dono e ative 2FA. Cadastre as credenciais (Evolution, Supabase, SMTP, segredos) "
     "e monte os workflows na ordem: 11 (saúde do canal) → 9 (alertas) → 10 (comandos) → 5 (sincronização) → 14 (vigia de hora em hora) → 2 (rotinas) → 12 e 13 (A20). "
     "Use os endereços internos: http://evolution-api:8080 e http://concierge:8090.", None),
    ("Passo 8 · Testar de ponta a ponta",
     "Envie um alerta de teste pelo skill /test-alert e confira: chegou no WhatsApp do gestor, apareceu no portal, OK pelo WhatsApp fecha o alerta.",
     "python3 tools/send_alert.py --code AL-00 --client astoundz --title \"Teste\" --severity P4"),
    ("Passo 9 · Backup e monitor",
     "Agende o backup diário e configure o Uptime Kuma para checar n8n, wa e o /health do concierge a cada minuto, avisando por e-mail.",
     "crontab -e\n"
     "30 2 * * *  /opt/astoundz/astoundz-ads-agents/deploy/backup.sh >> /var/log/astoundz-backup.log 2>&1\n"
     "ssh -L 3001:localhost:3001 gestor@IP_DO_SERVIDOR   # abrir o Uptime Kuma em http://localhost:3001")]
for title, text, cmd in steps:
    blk = [Paragraph(title, H2), Paragraph(text, P)]
    if cmd:
        blk.append(code(cmd))
    story.append(KeepTogether(blk))
story.append(PageBreak())

# 5. Agentes
story += section("5 · Agentes", "Onde e como rodar os agentes do Claude Code")
story += [Paragraph("Estação de cada gestor (Mac)", H2)]
story += bullets([
    "Instale o Claude Code, clone o repositório e abra a pasta: o CLAUDE.md carrega o orquestrador A0, os 20 agentes e os skills.",
    "Instale o Google Ads MCP oficial com pipx e faça login com <i>gcloud auth application-default login</i> (somente leitura).",
    "O arquivo .env local fica só no Mac do gestor. O projeto já bloqueia a leitura do .env pelos agentes (.claude/settings.json).",
    "Conecte o Meta Ads / Adspirer quando for escrever nas contas. Toda escrita continua exigindo aprovação, conforme as regras do CLAUDE.md."])
story += [Paragraph("Rotinas automáticas no servidor", H2),
          Paragraph("A revisão diária (/daily-check) precisa rodar todo dia às 07:00, mesmo com todos fora do escritório. "
                    "Por isso ela roda no servidor, num usuário separado <b>agents</b>, com o Claude Code em modo não interativo:", P),
          code("sudo adduser --disabled-password agents\n"
               "sudo -iu agents\n"
               "git clone https://github.com/tonydzn/astoundz-ads-agents.git ~/astoundz-ads-agents\n"
               "# instalar Claude Code e o Google Ads MCP (pipx); credenciais em ~/astoundz-ads-agents/.env\n"
               "crontab -e\n"
               "0 7 * * *   cd ~/astoundz-ads-agents && claude -p \"/daily-check\" --output-format json | python3 tools/usage_log.py --task daily-check >> ~/daily-check.log 2>&1\n"
               "0 8 * * 1   cd ~/astoundz-ads-agents && claude -p \"/weekly-review\" --output-format json | python3 tools/usage_log.py --task weekly-review >> ~/weekly.log 2>&1"),
          Spacer(1, 6),
          callout("Nas rotinas automáticas os agentes ficam no nível N3 só para o que já é permitido (ajuste de verba de até ±20% ao dia "
                  "dentro do teto, pausar no limite de 100%). Todo o resto vira pedido de aprovação no WhatsApp ou no portal. "
                  "Revise as permissões do .claude/settings.json antes de ligar as rotinas.", ORANGE),
          PageBreak()]

# 6. Segurança
story += section("6 · Segurança", "Regras de segurança da operação")
story += [table([
    ["Área", "Regra"],
    ["Servidor", "SSH só com chave; firewall com 22/80/443; atualizações automáticas; fail2ban; nenhum serviço interno com porta pública."],
    ["Segredos", "Só no .env (chmod 600) do servidor e no .env do Mac; nunca em arquivos do repositório, prompts ou logs. Trocar a cada 90 dias."],
    ["Supabase", "RLS ativo em todas as tabelas; a chave service-role só no servidor e nunca no navegador; o portal usa a chave anon + login."],
    ["Contas de anúncio", "Preferir login oficial (OAuth) e acesso de parceiro; chaves coladas ficam criptografadas no cofre (Supabase Vault) e mascaradas."],
    ["n8n", "Usuário dono com 2FA; credenciais só no cofre do n8n; webhooks conferem o segredo no cabeçalho."],
    ["WhatsApp", "Número de clientes separado do de alertas; só contatos com consentimento; STOP respeitado na hora; nada de dados pessoais de leads em alertas."],
    ["Portal", "Login com verificação em 2 etapas para gestores; convites expiram; auditoria de acessos; sessão expira por inatividade."],
    ["Pessoas", "Ao desligar alguém: remover do agency_staff, n8n, GitHub, Business Managers e trocar os segredos que essa pessoa conhecia."]],
    [30 * mm, W - 70 * mm]), PageBreak()]

# 7. Backup + monitor
story += section("7 · Continuidade", "Backups, recuperação e monitoramento")
story += [table([
    ["O quê", "Como", "Frequência", "Guarda"],
    ["Bancos do n8n e Evolution", "deploy/backup.sh (pg_dumpall) → restic → B2/S3", "Diário 02:30", "14 diários, 8 semanais, 12 mensais"],
    ["Arquivos do n8n e sessões do WhatsApp", "Mesmo script (volumes compactados)", "Diário 02:30", "Igual acima"],
    ["Dados dos clientes (Supabase)", "Backup automático do plano Pro", "Diário", "7 dias (ampliar com PITR se necessário)"],
    ["Servidor inteiro", "Snapshot do provedor", "Semanal", "4 semanas"],
    ["Código e configuração", "GitHub", "A cada mudança", "Histórico completo"]],
    [42 * mm, 58 * mm, 26 * mm, W - 166 * mm]), Spacer(1, 6)]
story += [Paragraph("Recuperar o servidor do zero (meta: menos de 2 horas)", H2)]
story += bullets(["Criar servidor novo e rodar o setup-server.sh.", "Clonar o repositório e copiar o .env guardado no gerenciador de senhas.",
                  "restic restore latest e restaurar o banco: gunzip -c postgres.sql.gz | docker compose exec -T postgres psql -U astoundz.",
                  "Restaurar os volumes n8n_data e evolution_instances, subir com docker compose up -d e apontar o DNS para o IP novo.",
                  "Testar com um alerta de teste. Se a sessão do WhatsApp não voltar, escanear o QR code de novo."])
story += [Paragraph("Teste de recuperação: uma vez por trimestre, restaure o backup num servidor temporário e apague depois.", P)]
story += [Paragraph("Monitoramento", H2)]
story += bullets(["<b>Uptime Kuma:</b> n8n, wa, /health do concierge e portal, a cada minuto, com aviso por e-mail.",
                  "<b>Workflow 11:</b> confere a conexão do WhatsApp a cada 5 minutos e manda e-mail se cair (não depende do próprio WhatsApp).",
                  "<b>Workflow 14 (vigia):</b> a cada hora confere gasto de hoje, teto do mês (pausa tudo em 100%), status da conta, pagamento, anúncios reprovados, entrega e rastreamento de cada cliente, sem IA.",
                  "<b>Execuções com erro no n8n:</b> o ramo de erro de cada workflow avisa o gestor por e-mail.",
                  "<b>Gasto de API:</b> alerta de uso no Anthropic Console e no Google Cloud."])
story.append(PageBreak())

# 8. Operação
story += section("8 · Operação", "Rotina de quem cuida da infraestrutura")
story += [table([
    ["Quando", "O que fazer", "Tempo"],
    ["Todo dia", "Olhar o painel do gestor (G1) e os alertas P1/P2; conferir que o /daily-check rodou (log)", "5 min"],
    ["Toda semana", "Uptime Kuma sem quedas; e-mail do backup ok; execuções com erro no n8n; aprovações paradas", "15 min"],
    ["Todo mês", "Atualizar o servidor e as imagens (depois do backup); custos de API e servidor; revisar quem tem acesso", "1 h"],
    ["A cada 3 meses", "Teste de recuperação do backup; troca dos segredos; revisão das permissões dos agentes (scorecards do A12)", "2 h"]],
    [28 * mm, W - 88 * mm, 20 * mm]), Spacer(1, 6)]
story += [Paragraph("Atualizar sem dor", H2),
          code("cd /opt/astoundz/astoundz-ads-agents/deploy\n./backup.sh                       # sempre antes\ngit pull\n"
               "nano .env                         # nova versão testada de N8N_VERSION / EVOLUTION_IMAGE\n"
               "docker compose pull && docker compose up -d --build\ndocker compose ps && docker compose logs --tail 50 n8n"),
          PageBreak()]

# 9. Custos
story += section("9 · Custos", "Custo mensal estimado")
story += [Paragraph("Valores aproximados em dólar, para até cerca de 30 clientes. Confira os preços atuais de cada fornecedor antes de contratar.", P),
          table([
              ["Item", "Estimativa / mês", "Observação"],
              ["Servidor 4 vCPU / 8 GB", "US$ 15 – 50", "Hetzner no menor valor, DigitalOcean/AWS no maior"],
              ["Snapshots do servidor", "US$ 3 – 10", "Proporcional ao disco"],
              ["Supabase Pro", "US$ 25 – 40", "Inclui backup diário; cresce com uso"],
              ["API do Claude (A20 + rotinas)", "US$ 50 – 200", "Depende do número de clientes e mensagens; definir limite no Console"],
              ["WhatsApp Cloud API (clientes)", "US$ 10 – 30", "Cobrança por mensagem de template da Meta; respostas dentro de 24 h custam menos"],
              ["Backblaze B2", "US$ 1 – 5", "Poucos GB de backup"],
              ["Domínio e Cloudflare", "US$ 0", "Já existentes / plano grátis"],
              ["Total infraestrutura", "≈ US$ 120 – 330", "Sem contar as assinaturas do Claude dos gestores"]],
              [55 * mm, 35 * mm, W - 130 * mm]), Spacer(1, 8),
          callout("Para controlar o gasto com o Claude: o A20 faz uma única chamada por mensagem, com cache do prompt fixo; o modelo pode "
                  "trocar por variável (CONCIERGE_MODEL) e o esforço por CONCIERGE_EFFORT. Comece com o limite mensal no Console e ajuste "
                  "depois de 30 dias de uso real.", GREEN),
          PageBreak()]

# 10. Plano
story += section("10 · Implantação", "Plano em 8 semanas")
story += [table([
    ["Semana", "Entrega", "Pronto quando"],
    ["1", "Servidor, DNS, Supabase com os dois SQLs, n8n no ar com 2FA", "https://n8n.astoundz.com abre com cadeado e backup diário rodando"],
    ["2", "WhatsApp de alertas + workflows 11, 9 e 10", "Alerta de teste chega ao gestor e OK pelo WhatsApp fecha o alerta"],
    ["3", "Sincronização diária (workflow 5) e vigia de hora em hora (workflow 14)", "Métricas de ontem no Supabase às 03:30; teto, gasto e status das contas conferidos a cada hora"],
    ["4", "Rotinas no servidor (/daily-check 07:00) + workflow 2", "Log diário com client_summary para todos os clientes"],
    ["5", "A20 em modo sombra para 2 clientes piloto (workflows 12 e 13)", "Gestor recebe os rascunhos e aprova sem precisar editar"],
    ["6 – 7", "Portal (cliente + gestor) a partir do protótipo v2", "Clientes piloto entram com login e veem os próprios dados"],
    ["8", "A20 ao vivo nos pilotos; abrir para a carteira", "2 semanas sem incidentes P1 da infraestrutura"]],
    [16 * mm, 72 * mm, W - 128 * mm]), Spacer(1, 10)]
story += [Paragraph("Checklist antes de ligar para clientes", H2)]
story += bullets(["HTTPS válido em n8n, wa e portal", "Backup diário com sucesso e um teste de recuperação feito",
                  "Uptime Kuma avisando por e-mail", "Todos os segredos trocados dos valores de exemplo",
                  "RLS testado: um cliente não vê dados de outro", "Teto mensal (monthly_cap_usd) cadastrado para cada cliente",
                  "Contatos com data de consentimento para WhatsApp", "Modo sombra do A20 aprovado pelo gestor responsável"])
story.append(PageBreak())

# 11. Problemas
story += section("11 · Suporte", "Problemas comuns e o que fazer")
story += [table([
    ["Sintoma", "Causa provável", "Solução"],
    ["Site sem cadeado / erro de certificado", "DNS ainda não aponta para o servidor ou proxy laranja do Cloudflare ligado", "Conferir o registro A; deixar a nuvem cinza; docker compose restart caddy"],
    ["WhatsApp parou de enviar", "Sessão desconectada (celular sem internet ou número bloqueado)", "Workflow 11 avisa por e-mail; reconectar com QR code; se bloqueado, usar a API oficial"],
    ["Alertas não chegam", "Segredo do webhook diferente ou gestor sem alert_recipients", "Ver execução no n8n; conferir X-Alert-Secret e o cadastro do gestor"],
    ["Resumo diário do A20 não saiu", "Sincronização das 03:00 falhou ou cliente em modo off", "Ver workflow 5 e o concierge_mode do cliente; rodar REPORT para testar"],
    ["/daily-check não rodou", "Token expirado ou cron do usuário agents", "Ver ~/daily-check.log; renovar login do Google (ADC) ou a chave"],
    ["Servidor lento", "Execuções antigas do n8n ou disco cheio", "Conferir df -h; a limpeza de execuções já guarda só 14 dias; aumentar o plano se preciso"],
    ["Cliente vê dados errados", "Contato ou usuário ligado ao cliente errado", "Corrigir em portal_users/client_contacts; registrar no histórico de alterações"]],
    [40 * mm, 52 * mm, W - 132 * mm])]


def on_page(c, doc):
    c.saveState()
    if doc.page > 1:
        c.setStrokeColor(LINE)
        c.line(20 * mm, 14 * mm, W - 20 * mm, 14 * mm)
        c.setFont("Helvetica", 7.5)
        c.setFillColor(GRAY)
        c.drawString(20 * mm, 9.5 * mm, "Astoundz · Manual de infraestrutura e implantação")
        c.drawRightString(W - 20 * mm, 9.5 * mm, str(doc.page))
    else:
        c.setFillColor(RED)
        c.rect(0, H - 8 * mm, W, 8 * mm, stroke=0, fill=1)
    c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title="Astoundz - Manual de infraestrutura e implantação", author="Astoundz")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=on_page)])
doc.build(story)
print("ok", OUT)
