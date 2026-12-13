"""
Gera dark_mode.svg e light_mode.svg no estilo "neofetch" para o perfil do GitHub.

Para editar o card: mude só o bloco CONFIG abaixo e dê push.
As estatísticas do GitHub são atualizadas sozinhas pela Action (.github/workflows/build.yml).
"""

import datetime as dt
import json
import os
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent

# ============================== CONFIG ==============================
USER = "JoaoBah"
PROMPT = "joao@bah"

# Linhas da parte de cima. ("", "") vira uma linha em branco.
# "{uptime}" é trocado pelo tempo desde a criação da conta no GitHub.
SOBRE = [
    ("Uptime", "{uptime}"),
    ("Host", "IFPR Campus Cascavel"),
    ("Kernel", "TADS · 1º ano"),
    ("Server", "Oracle Cloud ARM64 · Ubuntu · Docker"),
    ("", ""),
    ("Linguagens.Código", "JavaScript, C, SQL"),
    ("Linguagens.Marcação", "HTML, CSS, LaTeX, JSON"),
    ("Linguagens.Faladas", "Português"),
    ("", ""),
    ("Stack.Backend", "n8n, PostgreSQL"),
    ("Stack.Infra", "Docker, Nginx, Cloudflare"),
    ("", ""),
    ("Projetos.Trabalho", "SGE Frota, Escala, SSO"),
    ("Projetos.Pessoal", "Pingou (finanças pessoais)"),
    ("Hobbies.Garagem", "Vectra 2008 + peças em 3D"),
]

# Deixe vazio ("") o que não quiser mostrar.
CONTATO = [
    ("GitHub", USER),
    ("E-mail", ""),
    ("LinkedIn", ""),
    ("Instagram", ""),
]

LARGURA = 58  # caracteres por linha na coluna da direita

# ASCII art (arquivo ascii.txt). O tamanho da fonte se ajusta sozinho ao espaço.
# ascii.txt usa caractere denso = parte clara da foto (bom para fundo escuro).
# No modo claro os caracteres são invertidos para a foto não virar negativo.
ASCII_RAMPA = " .:-=+*#%@"
INVERTER_NO_CLARO = True

TEMAS = {
    "dark_mode.svg": dict(bg="#161b22", border="#30363d", text="#c9d1d9", ascii="#2dd4bf",
                          key="#5eead4", value="#e6edf3", cc="#484f58",
                          add="#3fb950", dele="#f85149"),
    "light_mode.svg": dict(bg="#f6f8fa", border="#d0d7de", text="#24292f", ascii="#0f766e",
                           key="#0d9488", value="#1f2328", cc="#c0c8d2",
                           add="#1a7f37", dele="#cf222e"),
}
# ====================================================================

CACHE = ROOT / "cache" / "stats.json"
API = "https://api.github.com/graphql"


def gql(query, variables, token):
    req = urllib.request.Request(
        API,
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    return data["data"]


def buscar_stats(token):
    base = gql(
        """query($login:String!){ user(login:$login){
             id createdAt followers{totalCount}
             repositoriesContributedTo(first:1, includeUserRepositories:false,
               contributionTypes:[COMMIT,PULL_REQUEST,REPOSITORY,PULL_REQUEST_REVIEW]){totalCount}
        }}""",
        {"login": USER}, token)["user"]

    repos, cursor = [], None
    while True:
        page = gql(
            """query($login:String!,$after:String){ user(login:$login){
                 repositories(first:50, after:$after, ownerAffiliations:OWNER){
                   totalCount pageInfo{hasNextPage endCursor}
                   nodes{ name stargazerCount isFork
                     defaultBranchRef{ target{ ... on Commit { oid } } } }
            }}}""",
            {"login": USER, "after": cursor}, token)["user"]["repositories"]
        repos += page["nodes"]
        total_repos = page["totalCount"]
        if not page["pageInfo"]["hasNextPage"]:
            break
        cursor = page["pageInfo"]["endCursor"]

    commits = add = dele = 0
    for repo in repos:
        if repo["isFork"] or not repo["defaultBranchRef"]:
            continue
        after = None
        while True:
            h = gql(
                """query($owner:String!,$name:String!,$id:ID!,$after:String){
                     repository(owner:$owner,name:$name){ defaultBranchRef{ target{ ... on Commit {
                       history(first:100, after:$after, author:{id:$id}){
                         totalCount pageInfo{hasNextPage endCursor}
                         nodes{ additions deletions } } } } } } }""",
                {"owner": USER, "name": repo["name"], "id": base["id"], "after": after},
                token)["repository"]["defaultBranchRef"]["target"]["history"]
            if after is None:
                commits += h["totalCount"]
            for n in h["nodes"]:
                add += n["additions"]
                dele += n["deletions"]
            if not h["pageInfo"]["hasNextPage"]:
                break
            after = h["pageInfo"]["endCursor"]

    extra = {}
    try:
        extra = buscar_extra(token)
    except Exception as e:  # painel de atividade é opcional
        print("Falha ao buscar atividade/linguagens:", e)

    return {
        **extra,
        "created_at": base["createdAt"],
        "followers": base["followers"]["totalCount"],
        "contributed": base["repositoriesContributedTo"]["totalCount"],
        "repos": total_repos,
        "stars": sum(r["stargazerCount"] for r in repos),
        "commits": commits,
        "add": add,
        "del": dele,
    }


def buscar_extra(token):
    d = gql(
        """query($login:String!){ user(login:$login){
             contributionsCollection{ contributionCalendar{ weeks{ contributionDays{ date contributionCount } } } }
             repositories(first:100, ownerAffiliations:OWNER, isFork:false){ nodes{
               languages(first:8, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } } }
        }}""", {"login": USER}, token)["user"]
    dias = [(x["date"], x["contributionCount"])
            for w in d["contributionsCollection"]["contributionCalendar"]["weeks"]
            for x in w["contributionDays"]]
    por = {}
    for r in d["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            nome = e["node"]["name"]
            atual = por.setdefault(nome, {"name": nome, "color": e["node"]["color"], "size": 0})
            atual["size"] += e["size"]
    return {"calendar": dias, "langs": sorted(por.values(), key=lambda l: -l["size"])}


def uptime(created_at):
    import calendar
    ini = dt.date.fromisoformat(created_at[:10])
    hoje = dt.date.today()

    def soma_meses(d, m):
        a, mes = divmod(d.month - 1 + m, 12)
        ano = d.year + a
        return dt.date(ano, mes + 1, min(d.day, calendar.monthrange(ano, mes + 1)[1]))

    meses = (hoje.year - ini.year) * 12 + hoje.month - ini.month
    if soma_meses(ini, meses) > hoje:
        meses -= 1
    dias = (hoje - soma_meses(ini, meses)).days
    anos, meses = divmod(meses, 12)
    plural = lambda n, s, p: f"{n} {s if n == 1 else p}"
    return f"{plural(anos, 'ano', 'anos')}, {plural(meses, 'mês', 'meses')}, {plural(dias, 'dia', 'dias')}"


def n(v):
    return f"{v:,}".replace(",", ".")


# ---------------- montagem das linhas (lista de pedaços (classe, texto)) ----------------

def kv(key, value, largura=LARGURA):
    partes = key.split(".")
    chave = [("key", partes[0])]
    for p in partes[1:]:
        chave += [(None, "."), ("key", p)]
    usado = 2 + len(key) + 1 + 2 + len(value)
    pontos = max(1, largura - usado)
    return [("cc", ". ")] + chave + [(None, ":"), ("cc", " " + "." * pontos + " "), ("value", value)]


def dupla(k1, v1, k2, v2, cls1="value", cls2="value", meio=30):
    # ". K1: ..... v1 | K2: ..... v2"
    esq = 2 + len(k1) + 1 + 2 + len(v1)
    p1 = max(1, meio - esq)
    dir_ = 3 + len(k2) + 1 + 2 + len(v2)
    p2 = max(1, LARGURA - meio - dir_)
    return [("cc", ". "), ("key", k1), (None, ":"), ("cc", " " + "." * p1 + " "), (cls1, v1),
            (None, " | "), ("key", k2), (None, ":"), ("cc", " " + "." * p2 + " "), (cls2, v2)]


def titulo(txt):
    return [(None, txt + " "), (None, "-" + "—" * (LARGURA - len(txt) - 3) + "-—-")]


def linhas(stats):
    out = [titulo(PROMPT)]
    for k, v in SOBRE:
        if not k:
            out.append([("cc", ". ")])
            continue
        out.append(kv(k, v.replace("{uptime}", uptime(stats["created_at"])) if stats else v))
    contatos = [(k, v) for k, v in CONTATO if v]
    if contatos:
        out += [[], titulo("- Contato")]
        out += [kv(k, v) for k, v in contatos]
    if stats:
        loc = stats["add"] - stats["del"]
        out += [[], titulo("- GitHub Stats")]
        repos_txt = f"{stats['repos']} {{Contribuí: {stats['contributed']}}}"
        out.append(dupla("Repos", repos_txt, "Stars", n(stats["stars"])))
        out.append(dupla("Commits", n(stats["commits"]), "Seguidores", n(stats["followers"])))
        lado = f" ( {n(stats['add'])}++, {n(stats['del'])}-- )"
        base = kv("Linhas de código", n(loc), LARGURA - len(lado))
        base += [(None, " ( "), ("add", n(stats["add"]) + "++"), (None, ", "),
                 ("del", n(stats["del"]) + "--"), (None, " )")]
        out.append(base)
    return out


# ---------------------------------- SVG ----------------------------------

def svg(tema, linhas_dir, ascii_art):
    t = TEMAS[tema]
    rx, ry, r_step, topo = 400, 32 + 36, 20, 36
    h = int(ry + (len(linhas_dir) + 1) * r_step - 2)
    w = 985
    # cabe a arte em ~365 x (h - 24) px, mantendo a proporção de célula 0.6 x 1.2 em
    cols = max(len(l) for l in ascii_art)
    a_font = min(365 / (cols * 0.6), (h - topo - 24) / (len(ascii_art) * 1.2), 12)
    a_step = a_font * 1.2
    ax = 18 + (365 - cols * a_font * 0.6) / 2
    ay = topo + (h - topo - len(ascii_art) * a_step) / 2 + a_step * 0.8
    if tema.startswith("light") and INVERTER_NO_CLARO:
        tabela = str.maketrans(ASCII_RAMPA, ASCII_RAMPA[::-1])
        ascii_art = [l.translate(tabela) for l in ascii_art]

    css = f"""
text, tspan {{ white-space: pre; }}
.ascii {{ fill: {t['ascii']}; font-size: {a_font:.2f}px; }}
.key {{ fill: {t['key']}; }}
.value {{ fill: {t['value']}; }}
.cc {{ fill: {t['cc']}; }}
.add {{ fill: {t['add']}; }}
.del {{ fill: {t['dele']}; }}
.l {{ animation: in .35s ease-out both; }}
.cur {{ fill: {t['key']}; animation: blink 1s steps(1) infinite; }}
.scan {{ fill: {t['ascii']}; opacity: .0; animation: varre 7s ease-in-out 2.2s infinite; }}
.glitch {{ animation: gl 9s steps(1) 4s infinite; }}
@keyframes varre {{ 0% {{ transform: translateY(0); opacity: 0; }} 8% {{ opacity: .55; }}
  45% {{ transform: translateY({{ALT}}px); opacity: .55; }} 52%, 100% {{ transform: translateY({{ALT}}px); opacity: 0; }} }}
@keyframes gl {{ 0%, 100% {{ transform: none; }} 96% {{ transform: translateX(3px); }} 97% {{ transform: translateX(-2px); }} 98% {{ transform: none; }} }}
@keyframes in {{ from {{ opacity: 0; transform: translateX(-6px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes blink {{ 50% {{ opacity: 0; }} }}
@media (prefers-reduced-motion: reduce) {{ .l {{ animation: none; }} .cur {{ animation: none; }} }}
"""
    partes = [
        "<?xml version='1.0' encoding='UTF-8'?>",
        f'<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" width="{w}px" height="{h}px" '
        f'font-family="Consolas,\'DejaVu Sans Mono\',Menlo,\'Courier New\',monospace" font-size="16px">',
        f"<style>{css}</style>",
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="15" fill="{t["bg"]}" stroke="{t["border"]}"/>',
        '<circle cx="26" cy="22" r="6" fill="#ff5f56"/><circle cx="46" cy="22" r="6" fill="#ffbd2e"/>'
        '<circle cx="66" cy="22" r="6" fill="#27c93f"/>',
        f'<text x="{w / 2}" y="27" text-anchor="middle" fill="{t["cc"]}" style="font-size:13px">{escape(PROMPT)}: ~ — neofetch</text>',
        f'<line x1="0" x2="{w}" y1="{topo - 4}" y2="{topo - 4}" stroke="{t["border"]}"/>',
    ]
    alt = int(len(ascii_art) * a_step)
    partes[2] = partes[2].replace("{ALT}", str(alt))
    partes.append('<g class="glitch">')
    for i, linha in enumerate(ascii_art):
        partes.append(f'<text class="ascii l" x="{ax:.1f}" y="{ay + i * a_step:.1f}" '
                      f'style="animation-delay:{i * 0.012:.3f}s">{escape(linha)}</text>')
    partes.append("</g>")
    partes.append(f'<rect class="scan" x="{ax - 4:.1f}" y="{ay - a_step:.1f}" width="{cols * a_font * 0.6 + 8:.1f}" height="2.5"/>')
    for i, linha in enumerate(linhas_dir):
        if not linha:
            continue
        spans = "".join(
            f'<tspan class="{c}">{escape(txt)}</tspan>' if c else f"<tspan>{escape(txt)}</tspan>"
            for c, txt in linha)
        partes.append(f'<text class="l" x="{rx}" y="{ry + i * r_step}" fill="{t["text"]}" '
                      f'style="animation-delay:{0.6 + i * 0.07:.2f}s">{spans}</text>')
    ultimo = len(linhas_dir)
    partes.append(f'<text class="l" x="{rx}" y="{ry + ultimo * r_step}" fill="{t["text"]}" '
                  f'style="animation-delay:{0.6 + ultimo * 0.07:.2f}s">'
                  f'<tspan class="key">{escape(PROMPT)}</tspan><tspan>:~$ </tspan>'
                  f'<tspan class="cur">_</tspan></text>')
    partes.append("</svg>")
    return "\n".join(partes)


def main():
    token = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    stats = None
    if token:
        try:
            stats = buscar_stats(token)
            CACHE.parent.mkdir(exist_ok=True)
            CACHE.write_text(json.dumps(stats, indent=2))
        except Exception as e:  # mantém os números anteriores se a API falhar
            print("Falha ao buscar stats:", e)
    if stats is None and CACHE.exists():
        stats = json.loads(CACHE.read_text())

    ascii_art = (ROOT / "ascii.txt").read_text(encoding="utf-8").rstrip("\n").split("\n")
    ls = linhas(stats)
    for nome in TEMAS:
        (ROOT / nome).write_text(svg(nome, ls, ascii_art), encoding="utf-8")
    import extras
    extras.gerar(stats)
    # muda o ?v= no README para o GitHub não mostrar a imagem antiga do cache
    import re, time
    readme = ROOT / "README.md"
    txt = readme.read_text(encoding="utf-8")
    novo = re.sub(r"(/main/[\w/]+\.svg)(\?v=\d+)?", rf"\g<1>?v={int(time.time())}", txt)
    readme.write_text(novo, encoding="utf-8")
    print("SVGs gerados.", stats)


if __name__ == "__main__":
    main()
