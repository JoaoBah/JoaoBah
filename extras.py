"""
Gera assets/sessao_dark.svg e assets/sessao_light.svg: uma sessão de terminal animada
com stack, projetos, atividade e linguagens. Os números vêm do cache de stats (Action).
Chamado pelo today.py. Para mudar texto ou projetos, edite o bloco CONFIG.
"""

import datetime as dt
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "assets"
W = 985
CW = 9.0      # largura de um caractere (fonte 15px)
LH = 23       # altura da linha
FONTE = "Consolas,'DejaVu Sans Mono',Menlo,'Courier New',monospace"
PROMPT = "joao@bah:~$ "

# ============================== CONFIG ==============================
STACK = [
    ("código", "JavaScript · C · SQL"),
    ("marcação", "HTML · CSS · LaTeX · JSON"),
    ("automação", "n8n · PostgreSQL · Google Sheets"),
    ("servidor", "Docker · Nginx · Cloudflare · Ubuntu na Oracle Cloud (ARM)"),
]

# (pasta, tipo, descrição)
PROJETOS = [
    ("sge-frota/", "trabalho", "estoque e manutenção da frota, webapp + n8n + Sheets"),
    ("escala/", "trabalho", "escala de motoristas e ajudantes, com leva e traz"),
    ("sso/", "trabalho", "login único entre sistemas, JWT em cookie de sessão"),
    ("pingou/", "pessoal", "finanças pessoais (a marca também fui eu que fiz)"),
    ("painel-12v/", "garagem", "tomada + voltímetro no lugar do cinzeiro do Vectra"),
    ("smart-frota/", "escola", "projeto do CEEP, feito com a Neli"),
]

TEMAS = {
    "dark": dict(bg="#161b22", border="#30363d", text="#c9d1d9", sub="#6e7681", prompt="#5eead4",
                 cmd="#e6edf3", dir="#14b8a6", hi="#e6edf3", bar="#14b8a6", off="#2b323b", warn="#f0b429"),
    "light": dict(bg="#f6f8fa", border="#d0d7de", text="#24292f", sub="#8c959f", prompt="#0d9488",
                  cmd="#1f2328", dir="#0f766e", hi="#1f2328", bar="#0d9488", off="#dde3ea", warn="#9a6700"),
}
# ====================================================================


def sequencias(dias):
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


def sessao(tema, stats):
    t = TEMAS[tema]
    X = 28
    el, y, tempo = [], 82, 0.5   # y: linha de base atual; tempo: quando a próxima coisa aparece

    def cmd(texto):
        nonlocal y, tempo
        n = len(texto)
        d = max(0.4, n * 0.045)
        vals = ";".join(f"{i * CW:.1f}" for i in range(n + 1))
        kt = ";".join(f"{i / n:.4f}" for i in range(n + 1))
        k = len(el)
        el.append(f'<text class="o" x="{X}" y="{y}" fill="{t["prompt"]}" style="animation-delay:{tempo:.2f}s">{escape(PROMPT.rstrip())}</text>')
        px = X + len(PROMPT) * CW
        el.append(f'<clipPath id="k{k}"><rect x="{px:.1f}" y="{y - 17}" height="24" width="0">'
                  f'<animate attributeName="width" calcMode="discrete" values="{vals}" keyTimes="{kt}" '
                  f'begin="{tempo + 0.15:.2f}s" dur="{d:.2f}s" fill="freeze"/></rect></clipPath>')
        el.append(f'<text x="{px:.1f}" y="{y}" fill="{t["cmd"]}" clip-path="url(#k{k})" '
                  f'textLength="{n * CW:.1f}" lengthAdjust="spacing">{escape(texto)}</text>')
        tempo += 0.15 + d + 0.25
        y += LH

    def saida(partes, extra=0):
        """partes: lista de (cor, texto, x_em_caracteres)"""
        nonlocal y, tempo
        for cor, txt, col in partes:
            el.append(f'<text class="o" x="{X + col * CW:.1f}" y="{y}" fill="{t[cor]}" '
                      f'style="animation-delay:{tempo:.2f}s">{escape(txt)}</text>')
        tempo += 0.09
        y += LH + extra

    def vazio(n=1):
        nonlocal y
        y += LH * n * 0.6

    # --- stack
    cmd("cat stack.txt")
    for k, v in STACK:
        saida([("sub", k, 2), ("text", v, 14)])
    vazio()

    # --- projetos
    cmd("ls -l projetos/")
    saida([("sub", f"total {len(PROJETOS)}", 0)])
    for nome, tipo, desc in PROJETOS:
        saida([("sub", "drwxr-xr-x", 0), ("sub", tipo, 11), ("dir", nome, 20), ("text", desc, 34)])
    vazio()

    # --- atividade
    cal = (stats or {}).get("calendar") or []
    cmd("git log --stat --since='26 weeks ago'")
    if len(cal) >= 182:
        sem = [sum(c for _, c in cal[i:i + 7]) for i in range(len(cal) - 182, len(cal), 7)]
        mx = max(sem + [1])
        base = y + 10
        for i, v in enumerate(sem):
            alt = 3 + 30 * v / mx if v else 2
            x = X + 2 * CW + i * 13
            cor = t["bar"] if v else t["off"]
            el.append(f'<rect class="b" x="{x:.1f}" y="{base - alt:.1f}" width="9" height="{alt:.1f}" rx="1.5" '
                      f'fill="{cor}" style="animation-delay:{tempo + i * 0.03:.2f}s"/>')
        tempo += 26 * 0.03 + 0.2
        y += 44
        total = sum(c for _, c in cal)
        atual, maior = sequencias(cal)
        saida([("sub", "contribuições:", 2), ("hi", f"{total:,}".replace(",", "."), 17),
               ("sub", "· sequência atual:", 24), ("hi", f"{atual} d", 43),
               ("sub", "· maior:", 49), ("hi", f"{maior} d", 58)])
    else:
        saida([("sub", "(os números aparecem depois da primeira execução da Action)", 2)])
    vazio()

    # --- linguagens
    langs = (stats or {}).get("langs") or []
    cmd("./linguagens --top 5")
    if langs:
        tot = sum(l["size"] for l in langs) or 1
        for l in sorted(langs, key=lambda l: -l["size"])[:5]:
            p = 100 * l["size"] / tot
            cheio = round(p / 100 * 30)
            saida([("text", l["name"], 2), ("bar", "█" * cheio, 15), ("off", "░" * (30 - cheio), 15 + cheio),
                   ("hi", f"{p:4.1f}%", 47)])
    else:
        saida([("sub", "(aparece depois da primeira execução)", 2)])
    vazio()

    # --- prompt final
    k = len(el)
    el.append(f'<text class="o" x="{X}" y="{y}" fill="{t["prompt"]}" style="animation-delay:{tempo:.2f}s">{escape(PROMPT)}'
              f'<tspan class="cur">█</tspan></text>')
    h = y + 26

    css = f"""
text {{ white-space: pre; font-size: 15px; }}
.o {{ animation: show .25s ease-out both; }}
.b {{ transform-box: fill-box; transform-origin: bottom; animation: cresce .7s cubic-bezier(.2,.8,.2,1) both; }}
.cur {{ fill: {t['prompt']}; animation: pisca 1s steps(1) infinite; }}
@keyframes show {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
@keyframes cresce {{ from {{ transform: scaleY(0); }} to {{ transform: scaleY(1); }} }}
@keyframes pisca {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .o, .b, .cur {{ animation: none; }} }}
"""
    topo = [
        f"<?xml version='1.0' encoding='UTF-8'?>",
        f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" width="{W}" height="{h}" '
        f'viewBox="0 0 {W} {h}" font-family="{FONTE}"><style>{css}</style>',
        f'<rect x=".5" y=".5" width="{W - 1}" height="{h - 1}" rx="12" fill="{t["bg"]}" stroke="{t["border"]}"/>',
        f'<circle cx="24" cy="24" r="6" fill="#ff5f56"/><circle cx="44" cy="24" r="6" fill="#ffbd2e"/>'
        f'<circle cx="64" cy="24" r="6" fill="#27c93f"/>',
        f'<text x="{W / 2}" y="29" text-anchor="middle" fill="{t["sub"]}" style="font-size:13px">joao@bah: ~</text>',
        f'<line x1="0" x2="{W}" y1="46" y2="46" stroke="{t["border"]}"/>',
    ]
    return "\n".join(topo + el + ["</svg>"])


def gerar(stats):
    OUT.mkdir(exist_ok=True)
    for velho in OUT.glob("*.svg"):
        velho.unlink()
    for tema in TEMAS:
        (OUT / f"sessao_{tema}.svg").write_text(sessao(tema, stats), encoding="utf-8")
