"""Génère assets/skyline.svg : les contributions de l'année en « ville » 3D animée.

Version README du composant React « ContributionSkyline » : un README GitHub n'exécute pas de JavaScript,
donc la carte est une image SVG animée en CSS (grille -> skyline en vague, de la plus ancienne semaine
à aujourd'hui, puis retour), sans interaction. Mêmes données publiques que terminal_card.py.
"""
import html
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from terminal_card import contributions, streaks  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "skyline.svg")
W, H = 980, 492
PALETTE = ["#ebedf0", "#b7e4c4", "#6fcf8c", "#2fb35a", "#16803c"]
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
JOURS = ["dim.", "lun.", "mar.", "mer.", "jeu.", "ven.", "sam."]
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Inter,'Helvetica Neue',system-ui,sans-serif"
ICON = {   # icônes du composant d'origine (viewBox 256)
    "grid": "M120 56v48a16 16 0 0 1-16 16H56a16 16 0 0 1-16-16V56a16 16 0 0 1 16-16h48a16 16 0 0 1 16 16m80-16h-48a16 16 0 0 0-16 16v48a16 16 0 0 0 16 16h48a16 16 0 0 0 16-16V56a16 16 0 0 0-16-16m-96 96H56a16 16 0 0 0-16 16v48a16 16 0 0 0 16 16h48a16 16 0 0 0 16-16v-48a16 16 0 0 0-16-16m96 0h-48a16 16 0 0 0-16 16v48a16 16 0 0 0 16 16h48a16 16 0 0 0 16-16v-48a16 16 0 0 0-16-16",
    "city": "M239.73 208H224V96a16 16 0 0 0-16-16h-44a4 4 0 0 0-4 4v124h-16V32.41a16.43 16.43 0 0 0-6.16-13a16 16 0 0 0-18.72-.69L39.12 72A16 16 0 0 0 32 85.34V208H16.27A8.18 8.18 0 0 0 8 215.47a8 8 0 0 0 8 8.53h224a8 8 0 0 0 8-8.53a8.18 8.18 0 0 0-8.27-7.47",
    "flame": "M173.79 51.48a221.3 221.3 0 0 0-41.67-34.34a8 8 0 0 0-8.24 0a221.3 221.3 0 0 0-41.67 34.34C54.59 80.48 40 112.47 40 144a88 88 0 0 0 176 0c0-31.53-14.59-63.52-42.21-92.52M96 184c0-27.67 22.53-47.28 32-54.3c9.48 7 32 26.63 32 54.3a32 32 0 0 1-64 0",
    "trophy": "M232 64h-24V48a8 8 0 0 0-8-8H56a8 8 0 0 0-8 8v16H24A16 16 0 0 0 8 80v16a40 40 0 0 0 40 40h3.65A80.13 80.13 0 0 0 120 191.61V216H96a8 8 0 0 0 0 16h64a8 8 0 0 0 0-16h-24v-24.42c31.94-3.23 58.44-25.64 68.08-55.58H208a40 40 0 0 0 40-40V80a16 16 0 0 0-16-16M48 120a24 24 0 0 1-24-24V80h24v32q0 4 .39 8Zm184-24a24 24 0 0 1-24 24h-.5a82 82 0 0 0 .5-8.9V80h24Z",
    "star": "M240 128a15.79 15.79 0 0 1-10.5 15l-63.44 23.07L143 229.5a16 16 0 0 1-30 0l-23.06-63.44L26.5 143a16 16 0 0 1 0-30l63.44-23.06L113 26.5a16 16 0 0 1 30 0l23.07 63.44L229.5 113a15.79 15.79 0 0 1 10.5 15",
}

def shade(hex_, k):
    n = int(hex_[1:], 16)
    f = lambda c: max(0, min(255, round(c + (255 - c) * (k - 1) if k >= 1 else c * k)))
    return "#%02x%02x%02x" % (f(n >> 16 & 255), f(n >> 8 & 255), f(n & 255))

def txt(x, y, s, fill="#1d1d1f", size=13, weight=400, anchor="start"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" font-size="{size}" font-weight="{weight}" '
            f'text-anchor="{anchor}" font-family="{SANS}">{html.escape(s)}</text>')

def icon(name, x, y, size, color):
    k = size / 256
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({k:.4f})" d="{ICON[name]}" fill="{color}"/>'

def render(days):
    vals = [n for _, _, n in days]
    weeks = (len(days) + 6) // 7
    total = sum(vals)
    cur, best = streaks(days)
    top = max(range(len(days)), key=lambda i: days[i][2])
    mx = max(1, max(vals))
    nz = sorted(v for v in vals if v > 0) or [1]
    q = lambda f: nz[min(len(nz) - 1, int(len(nz) * f))]
    cut = [q(.25), q(.5), q(.75)]
    lvl = lambda v: 0 if v <= 0 else 1 if v <= cut[0] else 2 if v <= cut[1] else 3 if v <= cut[2] else 4

    # caméra du composant : rotation de -14°, inclinaison de 52°
    a, b = math.radians(-14), math.radians(52)
    ca, sa, cb, sb = math.cos(a), math.sin(a), math.cos(b), math.sin(b)
    gx, gy = weeks / 2, 3.5
    proj = lambda x, y, z: ((x - gx) * ca - (y - gy) * sa, ((x - gx) * sa + (y - gy) * ca) * cb - z * sb)
    pts = [proj(x, y, z) for x in (0, weeks) for y in (0, 7) for z in (0, 4.9)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    bx, by, bw, bh = 56, 92, W - 56 - 28, 300                        # zone du graphique
    S = min(bw / (x1 - x0), bh / (y1 - y0))
    ox = bx + (bw - (x1 - x0) * S) / 2 - x0 * S
    oy = by + (bh - (y1 - y0) * S) / 2 - y0 * S
    scr = lambda x, y, z: (ox + proj(x, y, z)[0] * S, oy + proj(x, y, z)[1] * S)
    P = lambda p: f"{p[0]:.1f},{p[1]:.1f}"

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="Contributions en 3D : {total} contributions sur les 12 derniers mois">',
         "<style>"
         ".f{transform-box:fill-box;transform-origin:50% 100%;animation:rise 11s cubic-bezier(.33,0,.2,1) infinite both}"
         ".t{animation:lift 11s cubic-bezier(.33,0,.2,1) infinite both}"
         ".pill{animation:pill 11s ease-in-out infinite both}"
         "@keyframes rise{0%,12%{transform:scaleY(0)}36%,78%{transform:scaleY(1)}92%,100%{transform:scaleY(0)}}"
         "@keyframes lift{0%,12%{transform:translateY(var(--h))}36%,78%{transform:translateY(0)}92%,100%{transform:translateY(var(--h))}}"
         "@keyframes pill{0%,10%{transform:translateX(0)}14%,78%{transform:translateX(var(--dx))}82%,100%{transform:translateX(0)}}"
         "@media (prefers-reduced-motion:reduce){.f,.t,.pill{animation:none}}"
         "</style>",
         '<defs><filter id="sh" x="-5%" y="-5%" width="110%" height="120%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-color="#000" flood-opacity=".16"/></filter></defs>',
         f'<rect x="10" y="6" width="{W - 20}" height="{H - 28}" rx="28" fill="#fff" stroke="#000" stroke-opacity=".06" filter="url(#sh)"/>']

    # en-tête : titre, total, sélecteur Grille / Skyline
    o.append(txt(38, 50, "Contributions", size=22, weight=600))
    o.append(f'<text x="38" y="72" font-size="13" fill="#6e6e73" font-family="{SANS}"><tspan font-weight="700" fill="#1d1d1f">{total}</tspan> contributions sur les 12 derniers mois</text>')
    sx, sy, s1, s2 = W - 38 - 196, 32, 92, 100
    o.append(f'<rect x="{sx}" y="{sy}" width="{s1 + s2 + 6}" height="34" rx="17" fill="#f2f2f4"/>')
    o.append(f'<rect class="pill" style="--dx:{s1}px" x="{sx + 3}" y="{sy + 3}" width="{s1}" height="28" rx="14" fill="#fff" stroke="#000" stroke-opacity=".08"/>')
    o.append(icon("grid", sx + 20, sy + 11, 13, "#6e6e73"))
    o.append(txt(sx + 38, sy + 22, "Grille", "#6e6e73", 13, 500))
    o.append(icon("city", sx + s1 + 20, sy + 11, 13, "#1d1d1f"))
    o.append(txt(sx + s1 + 38, sy + 22, "Skyline", "#1d1d1f", 13, 500))

    # ombre du sol
    g = [scr(-.4, -.4, 0), scr(weeks + .4, -.4, 0), scr(weeks + .4, 7.4, 0), scr(-.4, 7.4, 0)]
    o.append(f'<polygon points="{" ".join(P(p) for p in g)}" fill="#f2f3f5"/>')

    # les barres, de la plus lointaine à la plus proche ; faces visibles : gauche (-x) et avant (+y)
    depth = lambda i: (i // 7 + .5 - gx) * sa + (i % 7 + .5 - gy) * ca
    gap = .2
    for i in sorted(range(len(days)), key=depth):
        wk, d = i // 7, i % 7
        v = vals[i]
        base = PALETTE[lvl(v)]
        h = .3 + v / mx * 4.6 if v > 0 else .06
        hs = h * S * sb                                                   # hauteur à l'écran
        delay = f"animation-delay:{wk * .028:.3f}s"
        xa, xb, ya, yb = wk + gap / 2, wk + 1 - gap / 2, d + gap / 2, d + 1 - gap / 2
        if v > 0:
            for p0, p1, k in ((scr(xa, yb, 0), scr(xa, ya, 0), .9), (scr(xa, yb, 0), scr(xb, yb, 0), .62)):
                o.append(f'<g transform="matrix({p1[0] - p0[0]:.2f} {p1[1] - p0[1]:.2f} 0 1 {p0[0]:.1f} {p0[1]:.1f})">'
                         f'<rect class="f" style="{delay}" x="0" y="{-hs:.1f}" width="1" height="{hs:.1f}" fill="{shade(base, k)}"/></g>')
        topf = [scr(xa, ya, h), scr(xb, ya, h), scr(xb, yb, h), scr(xa, yb, h)]
        o.append(f'<polygon class="t" style="--h:{hs:.1f}px;{delay}" points="{" ".join(P(p) for p in topf)}" '
                 f'fill="{shade(base, 1.08 if v > 0 else 1)}" stroke="{shade(base, 1.08 if v > 0 else 1)}" stroke-width="1.2" stroke-linejoin="round"/>')

    # mois au sol, jours de la semaine à gauche
    last = None
    for wk in range(weeks):
        dte = days[wk * 7][0]
        if dte.month != last and dte.day <= 7 and wk < weeks - 1:
            x, y = scr(wk + .1, 8.1, 0)
            o.append(txt(x, y, MOIS[dte.month - 1], "#86868b", 11))
        last = dte.month
    for d in (1, 3, 5):
        x, y = scr(-.35, d + .5, 0)
        o.append(txt(x - 2, y + 4, JOURS[d], "#a1a1a6", 10.5, anchor="end"))

    # pastilles : série actuelle, plus longue série, jour record ; légende
    td = days[top][0]
    chips = [("flame", "#ff9f0a", "Série actuelle", f"{cur} jour{'s' if cur > 1 else ''}"),
             ("trophy", "#ffcc00", "Plus longue série", f"{best} jours"),
             ("star", "#30d158", "Jour record", f"{vals[top]} le {td.day} {MOIS[td.month - 1]}")]
    x, cy = 38, H - 66
    for name, col, label, value in chips:
        wdt = 34 + len(label) * 6.6 + len(value) * 7.2 + 14
        o.append(f'<rect x="{x}" y="{cy}" width="{wdt:.0f}" height="30" rx="15" fill="#f5f5f7"/>')
        o.append(f'<circle cx="{x + 17}" cy="{cy + 15}" r="10" fill="#fff"/>')
        o.append(icon(name, x + 11.5, cy + 9.5, 11, col))
        o.append(txt(x + 33, cy + 19.5, label, "#6e6e73", 12.5))
        o.append(txt(x + 33 + len(label) * 6.6 + 6, cy + 19.5, value, "#1d1d1f", 12.5, 700))
        x += wdt + 8
    lx = W - 38
    o.append(txt(lx, cy + 19.5, "Plus", "#86868b", 11.5, anchor="end"))
    for i, c in enumerate(reversed(PALETTE)):
        o.append(f'<rect x="{lx - 34 - i * 15}" y="{cy + 9.5}" width="11" height="11" rx="3" fill="{c}"/>')
    o.append(txt(lx - 34 - 5 * 15 + 9, cy + 19.5, "Moins", "#86868b", 11.5, anchor="end"))
    o.append("</svg>")
    return "\n".join(o)

if __name__ == "__main__":
    d = contributions()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(d))
    print(f"{OUT} : {len(d)} jours")
