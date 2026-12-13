"""
Gera os SVGs animados do README (pasta assets/), em versão escura e clara:
banner, rodapé, skills (letreiro), projetos e painel de atividade.
Chamado pelo today.py. Tudo é desenhado aqui, sem serviço externo.
"""

import datetime as dt
import math
import textwrap
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "assets"
W = 985
FONTE = "Consolas,'DejaVu Sans Mono',Menlo,'Courier New',monospace"

# ============================== CONFIG ==============================
FRASES = [
    "Estudante de TADS no IFPR",
    "Automação com n8n e Docker",
    "Backend, banco de dados e C",
    "Fuçando em carro e peça 3D",
]

SKILLS_1 = ["JavaScript", "C", "SQL", "HTML", "CSS", "LaTeX", "JSON", "Git"]
SKILLS_2 = ["n8n", "PostgreSQL", "Docker", "Nginx", "Cloudflare", "Oracle Cloud", "Ubuntu", "Google Sheets"]

# (nome, descrição, tags, tipo)
PROJETOS = [
    ("SGE Frota", "Estoque e manutenção da frota num webapp ligado ao n8n e ao Google Sheets.",
     ["n8n", "Sheets", "JavaScript"], "trabalho"),
    ("Escala", "Site de escala de motoristas e ajudantes, com leva e traz. Dados no PostgreSQL.",
     ["PostgreSQL", "n8n", "HTML"], "trabalho"),
    ("SSO", "Login único entre vários sistemas, com JWT guardado em cookie de sessão.",
     ["n8n", "PostgreSQL", "JWT"], "trabalho"),
    ("Pingou", "App de finanças pessoais. A marca e a identidade visual saíram daqui também.",
     ["Design", "Finanças"], "pessoal"),
    ("Painel 12V", "Tomada, botão e voltímetro no lugar do cinzeiro do Vectra. Peça impressa em 3D.",
     ["3D", "Eletrônica"], "garagem"),
    ("Smart Frota", "Projeto do CEEP feito com a Neli: telas e documentação de um controle de frota.",
     ["Telas", "Docs"], "escola"),
]

TEMAS = {
    "dark": dict(bg1="#0b3b3a", bg2="#161b22", bg="#161b22", card="#0d1117", border="#30363d",
                 text="#c9d1d9", sub="#8b949e", accent="#14b8a6", accent2="#5eead4", title="#e6edf3",
                 wave="#14b8a6", bar="#14b8a6", bar_off="#21262d"),
    "light": dict(bg1="#ccfbf1", bg2="#f6f8fa", bg="#f6f8fa", card="#ffffff", border="#d0d7de",
                  text="#24292f", sub="#57606a", accent="#0d9488", accent2="#0f766e", title="#1f2328",
                  wave="#14b8a6", bar="#0d9488", bar_off="#eaeef2"),
}
CORES_LING = ["#14b8a6", "#f59e0b", "#6366f1", "#ec4899", "#84cc16", "#8b949e"]
# ====================================================================


def cab(w, h, css, defs=""):
    return (f"<?xml version='1.0' encoding='UTF-8'?>\n"
            f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="{FONTE}">\n'
            f"<style>text{{white-space:pre}}\n{css}\n"
            f"@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}</style>\n"
            f"<defs>{defs}</defs>\n")


def onda(w, base, amp, ciclos, fase=0.0):
    # caminho com 2 períodos para dar para deslizar w px sem emenda
    pts = []
    for x in range(0, 2 * w + 10, 10):
        y = base + amp * math.sin(2 * math.pi * ciclos * x / w + fase)
        pts.append(f"{x},{y:.1f}")
    return "M" + " L".join(pts) + f" L{2 * w + 10},900 L0,900 Z"


# ------------------------------ banner / rodapé ------------------------------

def eventos_digitacao(frases, cw):
    """Linha do tempo única (0..1) da digitação: escreve, segura, apaga."""
    K = len(frases)
    L = 1 / K
    ev = [(0.0, 0, -1)]  # (tempo, largura, índice da frase dona)
    for i, f in enumerate(frases):
        n = len(f)
        a = i * L
        for j in range(1, n + 1):
            ev.append((a + (j / n) * 0.38 * L, j * cw, i))
        ev.append((a + 0.38 * L + 1e-6, n * cw, i))
        for j in range(n - 1, -1, -1):
            ev.append((a + 0.86 * L + ((n - j) / n) * 0.12 * L, j * cw, i if j else -1))
    # tempos estritamente crescentes
    out, ult = [], -1
    for t, w, i in ev:
        t = max(t, ult + 1e-7) if out else 0.0
        out.append((t, w, i))
        ult = t
    if out[-1][0] < 1:
        out.append((1.0, 0, -1))
    return out


def banner(tema, nome, frases, h=210, topo=True, y_nome=None, tam=54):
    t = TEMAS[tema]
    cw, fs = 13.2, 22
    ev = eventos_digitacao(frases, cw) if frases else []
    dur = 4.2 * len(frases) if frases else 1
    css = f"""
.nome {{ fill: {t['title']}; font-size: {tam}px; font-weight: 700; animation: subir 1s ease-out both; }}
.pre {{ fill: {t['accent']}; font-size: 18px; animation: subir .8s ease-out both; }}
.fra {{ fill: {t['accent2']}; font-size: {fs}px; }}
.cur {{ fill: {t['accent']}; animation: pisca 1s steps(1) infinite; }}
.w1 {{ animation: desliza 14s linear infinite; }}
.w2 {{ animation: desliza 22s linear infinite reverse; }}
.w3 {{ animation: desliza 32s linear infinite; }}
.g {{ fill: {t['accent']}; font-size: 15px; opacity: 0; animation: flutua 9s ease-in infinite; }}
@keyframes desliza {{ to {{ transform: translateX(-{W}px); }} }}
@keyframes subir {{ from {{ opacity:0; transform: translateY(14px); }} to {{ opacity:1; transform:none; }} }}
@keyframes pisca {{ 50% {{ opacity: 0; }} }}
@keyframes flutua {{ 0% {{ opacity:0; transform: translateY(0); }} 20% {{ opacity:.55; }}
  100% {{ opacity:0; transform: translateY(-{h * 0.75:.0f}px); }} }}
"""
    defs = (f'<linearGradient id="fundo" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="{t["bg1"]}"/><stop offset="1" stop-color="{t["bg2"]}"/></linearGradient>'
            f'<clipPath id="moldura"><rect width="{W}" height="{h}" rx="15"/></clipPath>')
    for i in range(len(frases)):
        defs += (f'<clipPath id="c{i}"><rect x="60" y="0" height="{h}" width="0">'
                 f'{anim_largura(ev, i, dur)}</rect></clipPath>')

    s = [cab(W, h, css, defs), '<g clip-path="url(#moldura)">',
         f'<rect width="{W}" height="{h}" fill="url(#fundo)"/>']
    base = h - 38 if topo else 26
    for cls, amp, ciclos, op, dy, fase in (("w3", 14, 2, .16, -10, 1.0), ("w2", 11, 3, .22, 0, 2.2),
                                           ("w1", 9, 2, .32, 12, 0)):
        d = onda(W, base + dy, amp, ciclos, fase)
        if not topo:  # espelha para o rodapé: onda pendurada no topo
            d = d.replace(",900 L0,900", ",-900 L0,-900")
        s.append(f'<path class="{cls}" d="{d}" fill="{t["wave"]}" fill-opacity="{op}"/>')
    glifos = ["{ }", "</>", "01", "SQL", "C;", "docker", "n8n", "$_"]
    for i, g in enumerate(glifos if topo else []):
        x = 120 + i * 105 + (i % 3) * 14
        s.append(f'<text class="g" x="{x}" y="{h - 14}" style="animation-delay:{i * 1.15:.2f}s">{escape(g)}</text>')
    yn = y_nome or (h * 0.42)
    if topo:
        s.append(f'<text class="pre" x="60" y="{yn - 52:.0f}">$ whoami</text>')
    s.append(f'<text class="nome" x="60" y="{yn:.0f}">{escape(nome)}</text>')
    yf = yn + 46
    for i, f in enumerate(frases):
        s.append(f'<text class="fra" x="60" y="{yf:.0f}" clip-path="url(#c{i})" textLength="{len(f) * cw:.1f}" '
                 f'lengthAdjust="spacing" font-size="{fs}">{escape(f)}</text>')
    if frases:
        s.append(f'<rect class="cur" x="60" y="{yf - 19:.0f}" width="10" height="24">'
                 f'{anim_x(ev, 60, dur)}</rect>')
    s.append("</g>")
    s.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15" fill="none" stroke="{t["border"]}"/>')
    s.append("</svg>")
    return "\n".join(s)


def _smil(attr, valores, tempos, dur):
    return (f'<animate attributeName="{attr}" calcMode="discrete" dur="{dur}s" repeatCount="indefinite" '
            f'values="{";".join(f"{v:.1f}" for v in valores)}" '
            f'keyTimes="{";".join(f"{x:.6f}" for x in tempos)}"/>')


def anim_largura(ev, i, dur):
    return _smil("width", [w if d == i else 0 for _, w, d in ev], [e[0] for e in ev], dur)


def anim_x(ev, x0, dur):
    return _smil("x", [x0 + w for _, w, _ in ev], [e[0] for e in ev], dur)


# ---------------------------------- skills ----------------------------------

def skills(tema):
    t = TEMAS[tema]
    h = 112

    def fila(itens, y, cls):
        x, pecas, larg = 0, [], []
        for it in itens:
            w = len(it) * 8.4 + 34
            pecas.append((it, x, w))
            x += w + 12
        total = x
        # repete o conjunto até cobrir a largura + 1 volta
        reps = int(W / total) + 2
        g = []
        for r in range(reps):
            for it, px, w in pecas:
                ox = px + r * total
                g.append(f'<g transform="translate({ox:.1f},{y})">'
                         f'<rect width="{w:.1f}" height="34" rx="17" fill="{t["card"]}" stroke="{t["border"]}"/>'
                         f'<circle cx="17" cy="17" r="4" fill="{t["accent"]}"/>'
                         f'<text x="30" y="22" font-size="14" fill="{t["text"]}">{escape(it)}</text></g>')
        return f'<g class="{cls}" style="--d:-{total:.1f}px">{"".join(g)}</g>'

    css = f"""
.a {{ animation: corre 28s linear infinite; }}
.b {{ animation: corre 34s linear infinite reverse; }}
@keyframes corre {{ to {{ transform: translateX(var(--d)); }} }}
"""
    defs = (f'<linearGradient id="fade"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="m"><rect width="{W}" height="{h}" fill="url(#fade)"/></mask>')
    return (cab(W, h, css, defs) + '<g mask="url(#m)">' + fila(SKILLS_1, 12, "a") + fila(SKILLS_2, 62, "b")
            + "</g></svg>")


# --------------------------------- projetos ---------------------------------

def projetos(tema):
    t = TEMAS[tema]
    cw, ch, gap = 318, 168, 15
    linhas = (len(PROJETOS) + 2) // 3
    h = linhas * ch + (linhas - 1) * gap + 4
    css = f"""
.card {{ animation: entra .6s ease-out both; }}
.nome {{ fill: {t['title']}; font-size: 17px; font-weight: 700; }}
.desc {{ fill: {t['text']}; font-size: 12.5px; }}
.tag {{ fill: {t['accent2']}; font-size: 11.5px; }}
.sts {{ fill: {t['sub']}; font-size: 11.5px; }}
.dot {{ fill: {t['accent']}; animation: pulsa 2s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }}
.borda {{ stroke-dasharray: 60 600; animation: gira 6s linear infinite; }}
@keyframes entra {{ from {{ opacity:0; transform: translateY(14px); }} to {{ opacity:1; transform:none; }} }}
@keyframes pulsa {{ 50% {{ transform: scale(1.7); opacity:.45; }} }}
@keyframes gira {{ to {{ stroke-dashoffset: -660; }} }}
"""
    s = [cab(W, h, css)]
    for i, (nome, desc, tags, tipo) in enumerate(PROJETOS):
        x = (i % 3) * (cw + gap)
        y = (i // 3) * (ch + gap) + 2
        s.append(f'<g transform="translate({x},{y})"><g class="card" style="animation-delay:{i * .12:.2f}s">')
        s.append(f'<rect width="{cw}" height="{ch}" rx="12" fill="{t["card"]}" stroke="{t["border"]}"/>')
        s.append(f'<rect class="borda" width="{cw}" height="{ch}" rx="12" fill="none" stroke="{t["accent"]}" '
                 f'stroke-width="1.6" style="animation-delay:-{i * 1.3:.1f}s" pathLength="660"/>')
        s.append(f'<text class="nome" x="20" y="32">{escape(nome)}</text>')
        s.append(f'<circle class="dot" cx="{cw - 18 - len(tipo) * 7 - 10}" cy="27" r="3.5"/>')
        s.append(f'<text class="sts" x="{cw - 18}" y="31" text-anchor="end">{escape(tipo)}</text>')
        for k, ln in enumerate(textwrap.wrap(desc, 35)[:3]):
            s.append(f'<text class="desc" x="20" y="{60 + k * 18}">{escape(ln)}</text>')
        tx = 20
        for tg in tags[:3]:
            w = len(tg) * 7.2 + 18
            s.append(f'<rect x="{tx:.0f}" y="{ch - 38}" width="{w:.0f}" height="22" rx="11" fill="{t["accent"]}" '
                     f'fill-opacity=".14"/><text class="tag" x="{tx + 9:.0f}" y="{ch - 23}">{escape(tg)}</text>')
            tx += w + 8
        s.append("</g></g>")
    s.append("</svg>")
    return "\n".join(s)


# ------------------------------ painel de atividade ------------------------------

def sequencias(dias):
    """dias: lista [(data iso, contribuições)] em ordem. Devolve (atual, maior)."""
    maior = atual = 0
    for _, c in dias:
        atual = atual + 1 if c > 0 else 0
        maior = max(maior, atual)
    atual, resto = 0, list(reversed(dias))
    if resto and resto[0][1] == 0:  # hoje ainda pode estar zerado
        resto = resto[1:]
    for _, c in resto:
        if c > 0:
            atual += 1
        else:
            break
    return atual, maior


def painel(tema, stats):
    t = TEMAS[tema]
    h = 330
    cal = (stats or {}).get("calendar") or []
    langs = (stats or {}).get("langs") or []
    css = f"""
.num {{ fill: {t['title']}; font-size: 30px; font-weight: 700; }}
.lab {{ fill: {t['sub']}; font-size: 12.5px; }}
.tit {{ fill: {t['accent2']}; font-size: 14px; }}
.txt {{ fill: {t['text']}; font-size: 13px; }}
.t {{ animation: sobe .7s ease-out both; }}
.bar {{ transform-box: fill-box; transform-origin: bottom; animation: cresce .9s cubic-bezier(.2,.8,.2,1) both; }}
.lh {{ transform-box: fill-box; transform-origin: left; animation: larga 1.1s cubic-bezier(.2,.8,.2,1) both; }}
@keyframes sobe {{ from {{ opacity:0; transform: translateY(10px); }} to {{ opacity:1; transform:none; }} }}
@keyframes cresce {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
@keyframes larga {{ from {{ transform: scaleX(0); }} to {{ transform: scaleX(1); }} }}
"""
    s = [cab(W, h, css),
         f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="15" fill="{t["bg"]}" stroke="{t["border"]}"/>']

    # linha de números
    if cal:
        total = sum(c for _, c in cal)
        atual, maior = sequencias(cal)
        melhor = max(cal, key=lambda d: d[1])
        tiles = [(f"{total:,}".replace(",", "."), "contribuições em 12 meses"),
                 (f"{atual}", "dias seguidos agora"),
                 (f"{maior}", "maior sequência"),
                 (f"{melhor[1]}", "melhor dia (" + dt.date.fromisoformat(melhor[0]).strftime("%d/%m") + ")")]
    else:
        tiles = [("—", "contribuições em 12 meses"), ("—", "dias seguidos agora"),
                 ("—", "maior sequência"), ("—", "melhor dia")]
    for i, (n, lab) in enumerate(tiles):
        x = 36 + i * 236
        s.append(f'<g class="t" style="animation-delay:{i * .12:.2f}s"><text class="num" x="{x}" y="58">{escape(n)}</text>'
                 f'<text class="lab" x="{x}" y="80">{escape(lab)}</text></g>')
    s.append(f'<line x1="36" x2="{W - 36}" y1="104" y2="104" stroke="{t["border"]}"/>')

    # barras: últimas 26 semanas
    s.append(f'<text class="tit" x="36" y="134">atividade · últimas 26 semanas</text>')
    if cal:
        sem = [sum(c for _, c in cal[i:i + 7]) for i in range(len(cal) - 7 * 26, len(cal), 7)] if len(cal) >= 182 else []
        mx = max(sem + [1])
        bw, gp, base = 14, 6, 300
        for i, v in enumerate(sem):
            alt = max(3, 130 * v / mx)
            x = 36 + i * (bw + gp)
            cor = t["bar"] if v else t["bar_off"]
            s.append(f'<rect class="bar" x="{x}" y="{base - alt:.1f}" width="{bw}" height="{alt:.1f}" rx="3" '
                     f'fill="{cor}" fill-opacity="{0.35 + 0.65 * v / mx:.2f}" style="animation-delay:{i * .035:.3f}s"/>')
        s.append(f'<text class="lab" x="36" y="{base + 18}">{escape(dt.date.fromisoformat(cal[-182][0]).strftime("%b/%y") if len(cal) >= 182 else "")}</text>')
        s.append(f'<text class="lab" x="{36 + 26 * (bw + gp) - gp}" y="{base + 18}" text-anchor="end">hoje</text>')
    else:
        s.append(f'<text class="txt" x="36" y="210">Os números aparecem depois da primeira execução da Action.</text>')

    # linguagens
    x0, larg = 600, 349
    s.append(f'<text class="tit" x="{x0}" y="134">linguagens mais usadas</text>')
    if langs:
        tot = sum(l["size"] for l in langs) or 1
        top = sorted(langs, key=lambda l: -l["size"])[:5]
        outros = tot - sum(l["size"] for l in top)
        itens = [(l["name"], l["size"], l.get("color")) for l in top]
        if outros > 0:
            itens.append(("Outras", outros, "#8b949e"))
        s.append(f'<clipPath id="lb"><rect x="{x0}" y="150" width="{larg}" height="14" rx="7"/></clipPath>')
        x = x0
        s.append('<g clip-path="url(#lb)">')
        for i, (nome, tam, cor) in enumerate(itens):
            cor = cor or CORES_LING[i % len(CORES_LING)]
            w = larg * tam / tot
            s.append(f'<rect class="lh" x="{x:.1f}" y="150" width="{max(w, 1):.1f}" height="14" fill="{cor}" '
                     f'style="animation-delay:{i * .12:.2f}s"/>')
            x += w
        s.append("</g>")
        for i, (nome, tam, cor) in enumerate(itens):
            cor = cor or CORES_LING[i % len(CORES_LING)]
            y = 196 + i * 24
            pct = 100 * tam / tot
            s.append(f'<g class="t" style="animation-delay:{.5 + i * .1:.2f}s"><circle cx="{x0 + 6}" cy="{y - 4}" r="5" fill="{cor}"/>'
                     f'<text class="txt" x="{x0 + 20}" y="{y}">{escape(nome)}</text>'
                     f'<text class="lab" x="{x0 + larg}" y="{y}" text-anchor="end">{pct:.1f}%</text></g>')
    else:
        s.append(f'<text class="txt" x="{x0}" y="210">Aparece depois da primeira execução.</text>')
    s.append("</svg>")
    return "\n".join(s)


# ------------------------------------ saída ------------------------------------

def gerar(stats):
    OUT.mkdir(exist_ok=True)
    for tema in TEMAS:
        arquivos = {
            "banner": banner(tema, "João Vitor", FRASES, h=210),
            "rodape": banner(tema, "Valeu por passar por aqui.", [], h=124, topo=False, y_nome=96, tam=32),
            "skills": skills(tema),
            "projetos": projetos(tema),
            "painel": painel(tema, stats),
        }
        for nome, conteudo in arquivos.items():
            (OUT / f"{nome}_{tema}.svg").write_text(conteudo, encoding="utf-8")
