"""Génère assets/terminal.svg : une carte « terminal » animée pour le profil GitHub.

Sections : ./contributions.sh (calendrier des contributions), whoami (présentation façon neofetch
+ statistiques + activité hebdomadaire), ./links.sh (liens). Données publiques uniquement.
Bibliothèque standard Python seulement. Lancé chaque jour par .github/workflows/terminal.yml.
"""
import base64
import datetime as dt
import html
import json
import os
import re
import urllib.request

USER = "IbtissamIraoui"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "terminal.svg")
TOKEN = os.environ.get("GITHUB_TOKEN")

# ---------- données ----------
def get(url, api=False):
    headers = {"User-Agent": "terminal-card"}
    if api:
        headers["Accept"] = "application/vnd.github+json"
        if TOKEN:
            headers["Authorization"] = f"Bearer {TOKEN}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")

def contributions():
    """Jours du calendrier public : [(date, niveau 0-4, nombre)]."""
    page = get(f"https://github.com/users/{USER}/contributions")
    counts = {}
    for cid, text in re.findall(r'<tool-tip[^>]*for="(contribution-day-component-[\d-]+)"[^>]*>([^<]*)', page):
        m = re.match(r"\s*(\d+)\s+contribution", text)
        counts[cid] = int(m.group(1)) if m else 0
    days = []
    for attrs in re.findall(r"<td[^>]*data-date=[^>]*>", page):
        date = re.search(r'data-date="([\d-]+)"', attrs).group(1)
        cid = re.search(r'id="([^"]+)"', attrs).group(1)
        level = int(re.search(r'data-level="(\d)"', attrs).group(1))
        days.append((dt.date.fromisoformat(date), level, counts.get(cid, 0)))
    days.sort()
    return days

def profile():
    user = json.loads(get(f"https://api.github.com/users/{USER}", api=True))
    repos, page = [], 1
    while True:
        batch = json.loads(get(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}", api=True))
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r.get("fork")]
    return {
        "repos": user["public_repos"],
        "stars": sum(r["stargazers_count"] for r in own),
        "followers": user["followers"],
        "since": user["created_at"][:4],
        "by_name": {r["name"]: r for r in repos},
    }

def streaks(days):
    today = days[-1][0]
    longest = run = 0
    for _, _, n in days:
        run = run + 1 if n > 0 else 0
        longest = max(longest, run)
    current = 0
    for d, _, n in reversed(days):
        if n > 0:
            current += 1
        elif d == today:          # aujourd'hui n'est pas encore terminé
            continue
        else:
            break
    return current, longest

# ---------- rendu SVG ----------
W, H = 1000, 660
MONO = "ui-monospace,'SFMono-Regular','JetBrains Mono',Consolas,'Liberation Mono',monospace"
BG, PANEL, LINE, TEXT, DIM = "#0d1117", "#161b22", "#30363d", "#e6edf3", "#8b949e"
GREEN, BLUE, ORANGE = "#3fb950", "#58a6ff", "#ff7a45"
LEVELS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

AVATAR = os.path.join(os.path.dirname(__file__), "..", "assets", "avatar.png")   # avatar dessiné, fond transparent

def t(x, y, s, fill=TEXT, size=14, weight=400, anchor="start", cls=""):
    c = f' class="{cls}"' if cls else ""
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" font-family="{MONO}" xml:space="preserve"{c}>{html.escape(s)}</text>')

def prompt(x, y, cmd):
    return (f'<text x="{x}" y="{y}" font-size="14" font-family="{MONO}" xml:space="preserve">'
            f'<tspan fill="{GREEN}" font-weight="700">ibtissam@github</tspan><tspan fill="{DIM}"> </tspan>'
            f'<tspan fill="{BLUE}" font-weight="700">~</tspan><tspan fill="{TEXT}"> $ {html.escape(cmd)}</tspan></text>')

def render(days, prof):
    total = sum(n for _, _, n in days)
    active = sum(1 for _, _, n in days if n > 0)
    cur, best = streaks(days)
    weeks = [days[i:i + 7] for i in range(0, len(days), 7)]
    weekly = [sum(n for _, _, n in w) for w in weeks][-16:]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="Carte terminal de {USER} : {total} contributions sur un an">',
         "<style>",
         ".s{animation:in .6s ease backwards}.s1{animation-delay:.1s}.s2{animation-delay:.9s}"
         ".s3{animation-delay:1.7s}.s4{animation-delay:2.3s}"
         "@keyframes in{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
         ".cur{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
         "@media (prefers-reduced-motion:reduce){.s,.cur{animation:none}}",
         "</style>",
         f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="{BG}" stroke="{LINE}"/>',
         f'<path d="M1 15a14 14 0 0 1 14-14h{W - 30}a14 14 0 0 1 14 14v23H1z" fill="{PANEL}"/>',
         f'<line x1="1" y1="38" x2="{W - 1}" y2="38" stroke="{LINE}"/>',
         '<circle cx="24" cy="20" r="6" fill="#ff5f57"/><circle cx="44" cy="20" r="6" fill="#febc2e"/><circle cx="64" cy="20" r="6" fill="#28c840"/>',
         t(W / 2, 25, "ibtissam@github: ~", DIM, 13, anchor="middle")]

    # 1) ./contributions.sh
    o.append('<g class="s s1">')
    o.append(prompt(32, 72, "./contributions.sh"))
    cell, gap = 12, 3
    gx = (W - len(weeks) * (cell + gap)) / 2
    gy = 108
    last_month = None
    for wi, w in enumerate(weeks):
        m = w[0][0].month
        if m != last_month and w[0][0].day <= 7:
            o.append(t(gx + wi * (cell + gap), gy - 8, MOIS[m - 1], DIM, 11))
        last_month = m
        for di, (d, lvl, n) in enumerate(w):
            o.append(f'<rect x="{gx + wi * (cell + gap):.1f}" y="{gy + di * (cell + gap)}" width="{cell}" height="{cell}" '
                     f'rx="2.5" fill="{LEVELS[lvl]}"><title>{n} contribution(s) le {d.isoformat()}</title></rect>')
    o.append(t(gx, gy + 7 * (cell + gap) + 18, f"{total} contributions sur les 12 derniers mois", DIM, 12))
    lx = gx + len(weeks) * (cell + gap) - 5 * 15 - 70
    o.append(t(lx - 8, gy + 7 * (cell + gap) + 18, "moins", DIM, 11, anchor="end"))
    for i, c in enumerate(LEVELS):
        o.append(f'<rect x="{lx + i * 15:.1f}" y="{gy + 7 * (cell + gap) + 8}" width="11" height="11" rx="2" fill="{c}"/>')
    o.append(t(lx + 5 * 15 + 2, gy + 7 * (cell + gap) + 18, "plus", DIM, 11))
    o.append("</g>")

    # 2) whoami
    y0 = 262
    o.append('<g class="s s2">')
    o.append(prompt(32, y0, "whoami"))
    with open(AVATAR, "rb") as f:
        avatar = base64.b64encode(f.read()).decode()
    cx, cy, rad = 152, y0 + 122, 98
    o.append(f'<defs><linearGradient id="fond" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffb37a"/>'
             f'<stop offset="1" stop-color="{ORANGE}"/></linearGradient>'
             f'<clipPath id="rond"><circle cx="{cx}" cy="{cy}" r="{rad}"/></clipPath></defs>'
             f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="url(#fond)"/>'
             f'<g clip-path="url(#rond)"><image x="{cx - 66}" y="{cy - 88}" width="132" height="213" '
             f'preserveAspectRatio="xMidYMin meet" href="data:image/png;base64,{avatar}"/></g>'
             f'<circle cx="{cx}" cy="{cy}" r="{rad + 5}" fill="none" stroke="{ORANGE}" stroke-width="2"/>')
    o.append(t(cx, cy + rad + 28, "Ibtissam Iraoui", TEXT, 14, 700, anchor="middle"))
    info = [("", "ibtissam@github", GREEN), ("", "─" * 22, LINE),
            ("Rôle", "Full Stack · IA · Automatisation", TEXT), ("École", "ENSA El Jadida (ISIC)", TEXT),
            ("PFE", "6 mois, dès février 2027", GREEN),
            ("Web", "Angular · Spring Boot · React", TEXT), ("IA", "Agents · RAG · ML / DL", TEXT),
            ("Projets", "VeriClaim AI · Hayat", TEXT),
            ("Dépôts", f"{prof['repos']} publics · ★ {prof['stars']}", TEXT),
            ("GitHub", f"depuis {prof['since']}", TEXT)]
    for i, (k, v, col) in enumerate(info):
        yy = y0 + 34 + i * 19
        if k:
            o.append(t(300, yy, f"{k} :", ORANGE, 14, 700))
            o.append(t(380, yy, v, col, 14))
        else:
            o.append(t(300, yy, v, col, 14, 700))
    for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840", BLUE, ORANGE, "#d2a8ff", "#e6edf3", "#484f58"]):
        o.append(f'<rect x="{300 + i * 22}" y="{y0 + 34 + len(info) * 19 - 4}" width="18" height="10" rx="2" fill="{c}"/>')

    # statistiques (chiffres en vert) + activité hebdomadaire
    bx, by = 660, y0 + 18
    stats = [("contributions / an", total), ("jours actifs", active), ("série actuelle", f"{cur} j"), ("meilleure série", f"{best} j")]
    for i, (label, val) in enumerate(stats):
        x, y = bx + (i % 2) * 150, by + (i // 2) * 62
        o.append(f'<rect x="{x}" y="{y}" width="140" height="54" rx="8" fill="{PANEL}" stroke="{LINE}"/>')
        o.append(t(x + 12, y + 28, str(val), GREEN, 22, 800))
        o.append(t(x + 12, y + 45, label, DIM, 11))
    cy, chh = by + 140, 70
    o.append(t(bx, cy, "activité · 16 dernières semaines", DIM, 11))
    mx = max(weekly) or 1
    bw = 290 / len(weekly)
    for i, n in enumerate(weekly):
        hh = max(2, n / mx * chh)
        o.append(f'<rect x="{bx + i * bw:.1f}" y="{cy + 10 + chh - hh:.1f}" width="{bw - 4:.1f}" height="{hh:.1f}" rx="2" '
                 f'fill="{GREEN if n else LEVELS[0]}"><title>{n} contribution(s)</title></rect>')
    o.append("</g>")

    # 3) ./links.sh
    y3 = 548
    o.append('<g class="s s3">')
    o.append(prompt(32, y3, "./links.sh"))
    x = 48
    for label, col in [("in/ibtissam-ira", "#0a66c2"), ("ibtissam-iraoui.netlify.app", ORANGE),
                       ("github.com/IbtissamIraoui", "#30363d"), ("iraouiibtissam05@gmail.com", "#d14836")]:
        wdt = len(label) * 7.5 + 26
        o.append(f'<rect x="{x}" y="{y3 + 14}" width="{wdt:.0f}" height="26" rx="13" fill="{col}"/>')
        o.append(t(x + wdt / 2, y3 + 32, label, "#ffffff", 12.5, 700, anchor="middle"))
        x += wdt + 10
    o.append("</g>")

    # invite finale avec curseur clignotant
    o.append('<g class="s s4">')
    o.append(prompt(32, 630, ""))
    o.append(f'<rect class="cur" x="{32 + 20 * 8.4:.0f}" y="617" width="9" height="17" fill="{TEXT}"/>')
    o.append(t(W - 32, 630, f"mis à jour le {days[-1][0].strftime('%d/%m/%Y')}", DIM, 11, anchor="end"))
    o.append("</g>")
    o.append("</svg>")
    return "\n".join(o)

# ---------- cartes de projets (même style terminal, aucun service externe) ----------
PROJECTS = ["syoweb", "Chatbot-ENSA", "lingualearn", "boutique"]
LANG_COLORS = {"JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Python": "#3572a5", "Java": "#b07219",
               "PHP": "#4f5d95", "HTML": "#e34c26", "CSS": "#663399", "Kotlin": "#a97bff", "Dart": "#00b4ab"}

def wrap(text, width, lines):
    out, cur = [], ""
    for word in (text or "").split():
        if len(cur) + len(word) + 1 > width:
            out.append(cur)
            cur = word
            if len(out) == lines:
                break
        else:
            cur = f"{cur} {word}".strip()
    else:
        if cur:
            out.append(cur)
    if len(out) == lines and len(" ".join(out)) < len(text or ""):
        out[-1] = out[-1].rstrip(" ,.;:") + "…"
    return out[:lines]

def repo_card(r):
    cw, ch = 490, 150
    lang = r.get("language") or ""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}" role="img" '
         f'aria-label="{html.escape(r["name"])} : {html.escape(r.get("description") or "")}">',
         f'<rect x="1" y="1" width="{cw - 2}" height="{ch - 2}" rx="12" fill="{BG}" stroke="{LINE}"/>',
         f'<path d="M1 13a12 12 0 0 1 12-12h{cw - 26}a12 12 0 0 1 12 12v17H1z" fill="{PANEL}"/>',
         f'<line x1="1" y1="30" x2="{cw - 1}" y2="30" stroke="{LINE}"/>',
         '<circle cx="18" cy="16" r="4.5" fill="#ff5f57"/><circle cx="33" cy="16" r="4.5" fill="#febc2e"/><circle cx="48" cy="16" r="4.5" fill="#28c840"/>',
         t(cw / 2, 20, f"~/{r['name']}", DIM, 11.5, anchor="middle"),
         f'<text x="18" y="56" font-size="15" font-family="{MONO}" xml:space="preserve"><tspan fill="{GREEN}" font-weight="700">$</tspan>'
         f'<tspan fill="{TEXT}"> cat </tspan><tspan fill="{ORANGE}" font-weight="700">{html.escape(r["name"])}</tspan></text>']
    for i, line in enumerate(wrap(r.get("description"), 56, 3)):
        o.append(t(18, 80 + i * 17, line, "#c9d1d9", 12.5))
    if lang:
        o.append(f'<circle cx="24" cy="{ch - 17}" r="5" fill="{LANG_COLORS.get(lang, DIM)}"/>')
        o.append(t(35, ch - 13, lang, DIM, 12))
    o.append(t(cw - 18, ch - 13, f"★ {r['stargazers_count']}", DIM, 12, anchor="end"))
    o.append("</svg>")
    return "\n".join(o)

if __name__ == "__main__":
    d = contributions()
    p = profile()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(d, p))
    print(f"{OUT} : {len(d)} jours, {sum(n for _, _, n in d)} contributions")
    for name in PROJECTS:
        if name in p["by_name"]:
            path = os.path.join(os.path.dirname(OUT), f"repo-{name}.svg")
            with open(path, "w", encoding="utf-8") as f:
                f.write(repo_card(p["by_name"][name]))
            print("carte :", path)
