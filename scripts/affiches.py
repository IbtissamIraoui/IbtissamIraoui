"""Génère les images animées du README : bannière, affiches de projets et boutons.

Un README n'exécute pas de JavaScript : tout est en SVG + CSS, avec la police et les images intégrées.
Usage : python scripts/affiches.py        (pip install fonttools brotli)
"""
import base64
import html
import io
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources")
OUT = os.environ.get("AFFICHES_OUT", os.path.join(HERE, "..", "assets"))
FREEZE = os.environ.get("AFFICHES_T")          # fige l'animation à t secondes (contrôle visuel)

VERT, VERT_CLAIR, CREME = "#0E4D3C", "#17654F", "#F6EFE3"
ROSE, SAFRAN, NUIT, ENCRE = "#F2A7A0", "#F5B83D", "#1C2456", "#10231D"


def fonts(text):
    css = ""
    for w in (500, 800):
        f = TTFont(os.path.join(SRC, f"bricolage-{w}.woff2"))
        s = subset.Subsetter(subset.Options(layout_features=["kern"]))
        s.populate(text=text + " ")
        s.subset(f)
        f.flavor = "woff2"
        b = io.BytesIO()
        f.save(b)
        css += (f"@font-face{{font-family:B;font-weight:{w};src:url(data:font/woff2;base64,"
                f"{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}")
    return css


def svg(name, w, h, label, css, body, bg, text):
    freeze = f"*{{animation-delay:calc(var(--d,0s) - {FREEZE}s)!important;animation-play-state:paused!important}}" if FREEZE else ""
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
         f'aria-label="{html.escape(label)}"><style>{fonts(text)}text{{font-family:B,"Segoe UI",sans-serif;font-weight:500}}'
         f'.b{{font-weight:800}}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}{freeze}</style>'
         f'<defs><clipPath id="cadre"><rect width="{w}" height="{h}" rx="{min(28, h / 2)}"/></clipPath></defs>'
         f'<g clip-path="url(#cadre)"><rect width="{w}" height="{h}" fill="{bg}"/>{body}</g></svg>')
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    print(name, len(s) // 1024, "Ko")


def t(x, y, s, size, fill, bold=False, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"'
            f'{" class=" + chr(34) + "b" + chr(34) if bold else ""} {extra}>{html.escape(s)}</text>')


def frames(name, T, pts):
    """@keyframes à partir de [(seconde, déclarations)]."""
    return f"@keyframes {name}{{" + "".join(f"{p / T * 100:.2f}%{{{d}}}" for p, d in pts) + "}"


# ---------- bannière : elle suit le curseur du visiteur ----------
def banniere(name, W, H, perso, nom, sous, postes, pfe, arrets):
    T = 12
    px, py, pw = perso
    n, k = 18, pw / 411
    ph = 660 * k
    ease = lambda u: u * u * (3 - 2 * u)

    def souris(s):
        for (t0, a), (t1, b) in zip(arrets, arrets[1:]):
            if t0 <= s <= t1:
                u = ease((s - t0) / (t1 - t0))
                return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        return arrets[-1][1]

    def regard(s):
        if s < .5 or s > 9.5:                          # après le clic, elle regarde le visiteur
            return 17 if 10.7 < s < 10.85 else 7       # et cligne des yeux
        x = (souris(s)[0] - W / 2) / (W * .27)
        return round((max(-1, min(1, x)) + 1) / 2 * 15)

    pas = [i * .05 for i in range(int(T / .05) + 1)]
    mv = frames("souris", T, [(s, "transform:translate(%.1fpx,%.1fpx)" % souris(s)) for s in pas[::2]])
    tetes, prev = [], None
    for s in pas:
        f = regard(s)
        if f != prev:
            tetes.append((s, f"transform:translateX({-f * pw:.2f}px)"))
            prev = f
    css = (mv + frames("tete", T, tetes)
           + f".s{{animation:souris {T}s linear infinite;transform:translate({arrets[-1][1][0]}px,{arrets[-1][1][1]}px)}}"
           + f".r{{animation:tete {T}s step-end infinite;transform:translateX({-7 * pw:.2f}px)}}"
           + frames("clic", T, [(0, "transform:scale(1)"), (8.9, "transform:scale(1)"), (9.05, "transform:scale(.95)"),
                                (9.3, "transform:scale(1.03)"), (9.5, "transform:scale(1)"), (T, "transform:scale(1)")])
           + f".c{{animation:clic {T}s linear infinite;transform-box:fill-box;transform-origin:center}}"
           + frames("onde", T, [(0, "opacity:0;transform:scale(.2)"), (9, "opacity:0;transform:scale(.2)"),
                                (9.05, "opacity:.9;transform:scale(.2)"), (9.7, "opacity:0;transform:scale(1)"), (T, "opacity:0")])
           + f".o{{opacity:0;animation:onde {T}s ease-out infinite;transform-box:fill-box;transform-origin:center}}")
    img = base64.b64encode(open(os.path.join(SRC, "regard.webp"), "rb").read()).decode()
    o = [f'<circle cx="{px + pw / 2}" cy="{py + ph * .56:.0f}" r="{pw * .72:.0f}" fill="{VERT_CLAIR}"/>']
    o += [t(x, y, s, z, CREME, True, extra='letter-spacing="-3"') for x, y, s, z in nom]
    o += [t(x, y, s, z, CREME) for x, y, s, z in sous]
    o.append(f'<clipPath id="p"><rect x="{px}" y="{py}" width="{pw}" height="{ph:.1f}"/></clipPath><g clip-path="url(#p)">'
             f'<g transform="translate({px} {py})"><image class="r" width="{pw * n}" height="{ph:.1f}" preserveAspectRatio="none" '
             f'href="data:image/webp;base64,{img}"/></g></g>')
    for i, (x, y, titre, detail, z, anchor, larg, t0, t1) in enumerate(postes):
        o.append(t(x, y, titre, z, CREME, True, anchor))
        if detail:
            o.append(t(x, y + z * 1.04, detail, round(z * .62), "#CFE3DA", False, anchor))
        xx = x if anchor == "start" else x - larg
        css += (frames(f"u{i}", T, [(0, "stroke-dashoffset:1"), (t0, "stroke-dashoffset:1"), (t0 + .45, "stroke-dashoffset:0"),
                                    (t1, "stroke-dashoffset:0"), (t1 + .4, "stroke-dashoffset:-1"), (T, "stroke-dashoffset:-1")])
                + f".u{i}{{animation:u{i} {T}s ease-in-out infinite}}")
        o.append(f'<path class="u{i}" pathLength="1" stroke-dasharray="1 1" fill="none" stroke="{SAFRAN}" stroke-width="5" stroke-linecap="round" '
                 f'd="M{xx} {y + 11}q{larg * .3:.0f} -7 {larg * .55:.0f} -1t{larg * .45:.0f} -2"/>')
    x, y, w, h, z = pfe
    o.append(f'<g class="c"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h * .2:.0f}" fill="{SAFRAN}"/>'
             + t(x + w / 2, y + h * .46, "Stage PFE de 6 mois", z, ENCRE, True, "middle")
             + t(x + w / 2, y + h * .78, "à partir de février 2027", round(z * .78), ENCRE, False, "middle") + "</g>")
    fx, fy = arrets[-1][1]
    o.append(f'<circle class="o" cx="{fx}" cy="{fy}" r="60" fill="none" stroke="{CREME}" stroke-width="6"/>')
    o.append(f'<g class="s"><path d="M0 0l9 34 8-13 15-3z" fill="{ROSE}" stroke="{ENCRE}" stroke-width="2.5" stroke-linejoin="round"/>'
             f'<rect x="24" y="26" width="74" height="34" rx="10" fill="{ROSE}"/>' + t(61, 50, "vous", 23, ENCRE, True, "middle") + "</g>")
    texte = "".join(s[2] for s in nom + sous) + "".join(p[2] + p[3] for p in postes) + "Stage PFE de 6 mois à partir de février 2027 vous"
    svg(name, W, H, "Ibtissam Iraoui, future ingénieure à l'ENSA El Jadida : full stack, IA et automatisation. "
        "Elle suit du regard le curseur du visiteur jusqu'à « Stage PFE de 6 mois à partir de février 2027 ».", css, "".join(o), VERT, texte)


# ---------- affiches de projets ----------
AW, AH, SX = 1200, 420, 610


def affiche(name, titre, lignes, note, fond, encre, css, scene, label):
    o = [f'<clipPath id="sc"><rect x="{SX}" width="{AW - SX}" height="{AH}"/></clipPath><g clip-path="url(#sc)">{scene}</g>',
         t(52, 122, titre, 62, encre, True, extra='letter-spacing="-1.5"')]
    o += [t(54, 186 + i * 40, s, 30, encre) for i, s in enumerate(lignes)]
    o.append(t(54, AH - 48, note, 26, encre, True))
    svg(name, AW, AH, label, css, "".join(o), fond, titre + "".join(lignes) + note + "Décision Photo Devis Message vocal Revue humaine Terre Mars Nettoyants Sérums Crèmes Analyse IA")


def carrefour():
    T, route, cx, cy, r = 10, "#2B2E34", 905, 210, 62
    o = [f'<rect x="{SX}" width="600" height="{AH}" fill="#DE9C22"/>']
    for x, y, w, h in ((640, 24, 90, 100), (750, 24, 70, 100), (1000, 24, 160, 46), (1000, 86, 74, 38), (1092, 86, 68, 38),
                       (640, 300, 180, 40), (640, 356, 84, 50), (742, 356, 78, 50), (1000, 300, 70, 104), (1088, 300, 90, 104)):
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#F8CB6B"/>')
    o.append(f'<rect x="{SX}" y="{cy - r}" width="600" height="{2 * r}" fill="{route}"/><rect x="{cx - r}" width="{2 * r}" height="{AH}" fill="{route}"/>')
    dash = 'stroke="#F6EFE3" stroke-width="3" stroke-dasharray="16 14"'
    o.append(f'<path d="M{SX} {cy}H{cx - r - 26}M{cx + r + 26} {cy}H1200M{cx} 0V{cy - r - 26}M{cx} {cy + r + 26}V{AH}" {dash}/>')
    for i in range(6):                                 # passages piétons
        q = cy - r + 8 + i * 19
        o.append(f'<path d="M{cx - r - 20} {q}h14M{cx + r + 6} {q}h14M{cx - r + 8 + i * 19} {cy - r - 20}v14M{cx - r + 8 + i * 19} {cy + r + 6}v14" stroke="#F6EFE3" stroke-width="8"/>')
    css = ""
    # voitures : arrêt au feu rouge en file, départ au vert. phase = seconde où leur feu passe au vert
    autos = []
    for sens, phase in (("e", 0), ("o", 0), ("s", 5), ("n", 5)):
        for rang in range(2 if sens in "eo" else 1):
            autos.append((sens, phase, rang))
    couleurs = ["#E5533D", "#F6EFE3", "#4FA3D9", "#F2A7A0", "#6CC08B", "#F6EFE3"]
    for i, (sens, phase, rang) in enumerate(autos):
        stop = r + 52 + rang * 62
        loin = 380 if sens in "eo" else 270
        rot = {"e": 0, "s": 90, "o": 180, "n": 270}[sens]
        g = rang * .35
        css += (frames(f"a{i}", T, [(0, f"transform:translateX({-stop}px)"), (.2 + g, f"transform:translateX({-stop}px);animation-timing-function:ease-in"),
                                    (2.6 + g, f"transform:translateX({loin}px);animation-timing-function:step-end"),
                                    (5.2 + g, f"transform:translateX({-loin - 60}px);animation-timing-function:ease-out"),
                                    (7.6 + g, f"transform:translateX({-stop}px)"), (T, f"transform:translateX({-stop}px)")])
                + f".a{i}{{animation:a{i} {T}s linear var(--d) infinite;--d:{phase - T if phase else 0}s;transform:translateX({-stop}px)}}")
        o.append(f'<g transform="translate({cx} {cy}) rotate({rot}) translate(0 31)"><g class="a{i}"><rect x="-24" y="-14" width="48" height="28" rx="8" fill="{couleurs[i]}"/>'
                 f'<rect x="2" y="-10" width="11" height="20" rx="3" fill="#2B2E34"/><rect x="-17" y="-9" width="7" height="18" rx="2" fill="#2B2E34"/></g></g>')
    R, V = "#FF4B3E", "#3DDC84"
    css += (frames("fh", T, [(0, f"fill:{V}"), (4.2, f"fill:{R}"), (T, f"fill:{R}")]) + frames("fv", T, [(0, f"fill:{R}"), (5, f"fill:{V}"), (9.2, f"fill:{R}"), (T, f"fill:{R}")])
            + f".fh{{fill:{V};animation:fh {T}s step-end infinite}}.fv{{fill:{R};animation:fv {T}s step-end infinite}}")
    for x, y, c in ((-88, 84, "fh"), (88, -84, "fh"), (-84, -88, "fv"), (84, 88, "fv")):
        o.append(f'<circle cx="{cx + x}" cy="{cy + y}" r="17" fill="#17191D"/><circle class="{c}" cx="{cx + x}" cy="{cy + y}" r="10"/>')
    affiche("projet-carrefour.svg", "Carrefour intelligent", ["Un agent d'apprentissage pilote", "les feux d'un vrai carrefour", "d'El Jadida, via un ESP32."],
            "10 % d'attente en moins en simulation", SAFRAN, "#2A1B02", css, "".join(o),
            "Carrefour intelligent : vue du dessus d'un carrefour où les voitures attendent au rouge puis repartent au vert.")


def vericlaim():
    T, enc = 9, "#3B1019"
    css, o = "", []
    y0 = [38, 158, 278]
    noms = ["Photo", "Devis", "Message vocal"]
    for i, y in enumerate(y0):
        a = .5 + i * 1.6
        css += (frames(f"l{i}", T, [(0, "stroke-dashoffset:1"), (a + .6, "stroke-dashoffset:1"), (a + 1.4, "stroke-dashoffset:0"), (8.5, "stroke-dashoffset:0"), (T, "stroke-dashoffset:-1")])
                + frames(f"k{i}", T, [(0, "opacity:0"), (a + 1.3, "opacity:0"), (a + 1.6, "opacity:1"), (8.5, "opacity:1"), (T, "opacity:0")])
                + frames(f"n{i}", T, [(0, "transform:none"), (a, "transform:none"), (a + .3, "transform:scale(1.06)"), (a + 1, "transform:none"), (T, "transform:none")])
                + f".l{i}{{animation:l{i} {T}s ease-in-out infinite}}.k{i}{{animation:k{i} {T}s linear infinite}}"
                  f".n{i}{{animation:n{i} {T}s ease-in-out infinite;transform-box:fill-box;transform-origin:center}}")
        ty = 150 + i * 46
        o.append(f'<path class="l{i}" pathLength="1" stroke-dasharray="1 1" d="M806 {y + 52}C880 {y + 52} 880 {ty} 944 {ty}" fill="none" stroke="{enc}" stroke-width="5" stroke-linecap="round"/>')
        d = {0: '<path d="M20 58l9-20q3-7 11-7h32q7 0 11 6l12 18 15 4q6 2 6 8v11H12V66q0-6 8-8z" fill="#3B1019"/><path d="M36 39h17v14H30zM59 39h13l9 14H59z" fill="#F6EFE3"/>'
                '<circle cx="33" cy="78" r="9" fill="#3B1019" stroke="#F6EFE3" stroke-width="4"/><circle cx="96" cy="78" r="9" fill="#3B1019" stroke="#F6EFE3" stroke-width="4"/><path d="M107 52l-7 8 9 3-6 8" stroke="#E5533D" stroke-width="5" fill="none"/>',
             1: '<path d="M28 24h64M28 42h64M28 60h40M28 80h28M72 80h20" stroke="#3B1019" stroke-width="6" stroke-linecap="round"/>',
             2: "".join(f'<path d="M{20 + j * 12} {52 - q}v{2 * q}" stroke="#3B1019" stroke-width="6" stroke-linecap="round"/>' for j, q in enumerate([7, 18, 28, 12, 24, 32, 14, 6]))}[i]
        o.append(f'<g class="n{i}"><g transform="translate(680 {y})"><rect width="124" height="104" rx="{(4, 0, 52)[i]}" fill="{CREME}"/>{d}</g></g>')
    o.append(f'<rect x="944" y="52" width="206" height="316" fill="{CREME}"/><path d="M944 52h170l36 36v280H944z" fill="{CREME}"/><path d="M1114 52v36h36z" fill="{ROSE}"/>')
    o.append(t(966, 106, "Décision", 30, enc, True))
    for i in range(3):
        ty = 150 + i * 46
        o.append(f'<path d="M1002 {ty}h{(118, 92, 106)[i]}" stroke="#D9C9BB" stroke-width="9" stroke-linecap="round"/>'
                 f'<g class="k{i}"><circle cx="973" cy="{ty}" r="13" fill="#1B7A5A"/><path d="M967 {ty}l4 5 8-9" stroke="#fff" stroke-width="3.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')
    css += (frames("tp", T, [(0, "opacity:0;transform:scale(1.7)"), (6, "opacity:0;transform:scale(1.7);animation-timing-function:ease-in"), (6.25, "opacity:1;transform:scale(1)"), (8.5, "opacity:1;transform:scale(1)"), (T, "opacity:0;transform:scale(1)")])
            + f".tp{{animation:tp {T}s linear infinite;transform-box:fill-box;transform-origin:center}}")
    o.append(f'<g transform="rotate(-7 1047 320)"><g class="tp"><rect x="958" y="290" width="178" height="52" rx="8" fill="none" stroke="#C5352B" stroke-width="5"/>' + t(1047, 325, "Revue humaine", 23, "#C5352B", True, "middle") + "</g></g>")
    affiche("projet-vericlaim.svg", "VeriClaim AI", ["Des agents IA instruisent", "un sinistre auto. Chaque décision", "cite ses preuves."], "Hackathon AXA HackShield 2026",
            ROSE, enc, css, "".join(o), "VeriClaim AI : une photo, un devis et un message vocal sont reliés un par un à une décision, puis validés par une revue humaine.")


def hayat():
    T = 10
    o = []
    for i in range(46):                                # étoiles (positions fixes, pseudo-aléatoires)
        x, y = SX + (i * 397) % 590, (i * 173) % 400
        o.append(f'<circle cx="{x}" cy="{y}" r="{1.4 + i % 3 * .8}" fill="#F6EFE3" opacity="{.35 + i % 4 * .15:.2f}"/>')
    arc = "M724 96C860 20 1010 60 1082 214"
    css = (frames("aller", T, [(0, "stroke-dashoffset:0"), (4.6, "stroke-dashoffset:-.94;opacity:1"), (4.7, "stroke-dashoffset:-.94;opacity:0"), (5.3, "stroke-dashoffset:-.94;opacity:0"), (5.4, "stroke-dashoffset:-.94;opacity:1"), (T, "stroke-dashoffset:0;opacity:1")])
           + f".al{{animation:aller {T}s linear infinite}}"
           + frames("ecg", 5, [(0, "stroke-dashoffset:1"), (3.4, "stroke-dashoffset:0"), (4.2, "stroke-dashoffset:0"), (5, "stroke-dashoffset:-1")]) + ".ecg{animation:ecg 5s linear infinite}"
           + "@keyframes tourne{to{transform:translateX(-120px)}}.to{animation:tourne 20s linear infinite}")
    o.append('<g><clipPath id="te"><circle cx="690" cy="112" r="42"/></clipPath><circle cx="690" cy="112" r="42" fill="#4FA3D9"/><g clip-path="url(#te)"><g class="to">'
             + "".join(f'<path d="M{x} 82q22-12 34 4t-8 24-22 24-14-22zM{x + 52} 112q20-6 26 8t-14 22-20-14z" fill="#6CC08B"/>' for x in (640, 760)) + "</g></g></g>")
    o.append('<circle cx="1100" cy="380" r="170" fill="#D9613C"/><circle cx="1040" cy="300" r="20" fill="#BE4D2C"/><circle cx="1150" cy="290" r="32" fill="#BE4D2C"/><circle cx="1090" cy="368" r="15" fill="#BE4D2C"/>')
    o.append(f'<path d="{arc}" fill="none" stroke="#F6EFE3" stroke-opacity=".3" stroke-width="3" stroke-dasharray="3 11" stroke-linecap="round"/>'
             f'<path class="al" pathLength="1" d="{arc}" fill="none" stroke="{SAFRAN}" stroke-width="9" stroke-dasharray=".06 2" stroke-linecap="round"/>')
    o.append(t(690, 188, "Terre", 24, CREME, False, "middle") + t(1160, 196, "Mars", 24, CREME, False, "middle"))
    o.append(f'<path class="ecg" pathLength="1" stroke-dasharray="1 1" d="M640 316h60l12-14 12 14h20l10 12 16-86 18 118 12-44h34l14-18 14 18h48" fill="none" stroke="{ROSE}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>')
    affiche("projet-hayat.svg", "Hayat", ["La santé d'un équipage suivie", "en 3D pendant que la réponse", "de la Terre voyage."], "Plus de 20 minutes depuis Mars", NUIT, CREME, css, "".join(o),
            "Hayat : un signal voyage lentement entre la Terre et Mars pendant qu'un tracé cardiaque défile.")


def alya():
    """On avance dans l'allée du magasin 3D : chaque objet grandit en 1/z depuis le point de fuite."""
    T, cx, cy, loin, pres, prune = 14, 905, 178, 6, .55, "#6B4560"
    o = [f'<rect x="{SX}" width="600" height="{AH}" fill="#EFD9D3"/>',
         f'<path d="M{cx} {cy}L{cx - 960} {cy - 570}H{cx + 960}z" fill="#FBF1EE"/>',
         f'<path d="M{cx} {cy}L{cx - 960} {cy + 690}H{cx + 960}z" fill="#F5E3DE"/>',
         f'<path d="M{cx} {cy}L{cx - 270} {cy + 690}H{cx + 270}z" fill="#EDC9CB"/>']
    for y in (-40, 60, 160):                           # étagères
        for c in (-1, 1):
            o.append(f'<path d="M{cx} {cy}L{cx + c * 900} {cy + y * 3}V{cy + y * 3 + 36}z" fill="#C9AFAE"/>')
    o.append(f'<rect x="{cx - 54}" y="{cy - 32}" width="108" height="71" fill="#FBF1EE"/><rect x="{cx - 24}" y="{cy + 16}" width="48" height="23" fill="#4A1942"/>')
    pts = []
    for i in range(41):
        z = loin + (pres - loin) * i / 40
        pts.append((T * i / 40, f"transform:scale({1 / z:.3f});opacity:{min(1, i / 3):.2f}"))
    css = frames("av", T, pts) + f".av{{animation:av {T}s linear var(--d) infinite}}"
    teintes = ["#2E8C8A", "#E8A33D", "#8573AE", "#C4617A", "#F6EFE3", "#5B8E6B"]
    for i in range(9):
        b = ""
        for j, y in enumerate((-40, 60, 160)):
            for c in (-1, 1):
                k = teintes[(i * 2 + j + (c > 0)) % 6]
                x = c * 292
                b += (f'<rect x="{x - 17}" y="{y - 52}" width="34" height="52" rx="7" fill="{k}"/><rect x="{x - 8}" y="{y - 66}" width="16" height="16" rx="3" fill="#3A2433"/>'
                      f'<rect x="{x - 11}" y="{y - 34}" width="22" height="18" fill="#FFF8F5"/>')
        o.append(f'<g transform="translate({cx} {cy})"><g class="av" style="--d:{-T * i / 9:.2f}s">{b}</g></g>')
    for i, (nom, k) in enumerate((("Nettoyants", prune), ("Sérums", "#A8607A"), ("Crèmes", "#7B689F"), ("Analyse IA", prune))):
        o.append(f'<g transform="translate({cx} {cy})"><g class="av" style="--d:{-T * (3.5 - i) / 4:.2f}s"><path d="M-90 -240v70M90 -240v70" stroke="#A08A92" stroke-width="3"/>'
                 f'<rect x="-128" y="-172" width="256" height="62" rx="4" fill="{k}"/>' + t(0, -130, nom, 38, "#FFF8F5", True, "middle") + "</g></g>")
    css += "@keyframes pas{50%{transform:translateY(5px)}}.pas{animation:pas 1.4s ease-in-out infinite}"
    o.append('<g class="pas" fill="none" stroke="#5E565E" stroke-width="6" stroke-linejoin="round"><path d="M812 420L838 324H972L998 420M825 372H985"/>'
             '<path d="M865 324L850 420M892 324L886 420M918 324L924 420M945 324L960 420" stroke-width="3"/><path d="M786 412H1024" stroke="#4A1942" stroke-width="22" stroke-linecap="round"/></g>')
    affiche("projet-alya.svg", "Alya Skin", ["Un magasin Odoo à visiter en 3D,", "avec une analyse de peau par IA", "et un stock géré en temps réel."], "5 modules Odoo sur mesure", "#4A1942", CREME, css, "".join(o),
            "Alya Skin : on avance avec un chariot dans l'allée d'un magasin de soins en 3D, entre les rayons Nettoyants, Sérums et Crèmes.")


def boutons():
    for nom, texte, fond, enc in (("portfolio", "Portfolio", SAFRAN, ENCRE), ("cv", "CV en PDF", ROSE, "#3B1019"), ("linkedin", "LinkedIn", VERT, CREME), ("email", "E-mail", NUIT, CREME)):
        svg(f"bouton-{nom}.svg", 190, 54, texte, "", t(95, 35, texte, 23, enc, True, "middle"), fond, texte)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    banniere("banniere.svg", 1200, 560, (425, 0, 350),
             [(46, 188, "Ibtissam", 112), (702, 188, "Iraoui", 112)], [(52, 234, "Future ingénieure à l'ENSA El Jadida", 23)],
             [(52, 336, "Full stack", "Spring Boot, Angular, React", 38, "start", 178, .9, 2.9),
              (52, 448, "IA", "Agents, RAG, vision", 38, "start", 40, 3.3, 5.1),
              (800, 296, "Automatisation", "n8n, MQTT, webhooks", 38, "start", 268, 6.2, 8)],
             (800, 392, 352, 112, 33), [(0, (1085, 488)), (1.1, (238, 298)), (2.9, (238, 298)), (3.5, (120, 440)), (5, (120, 440)), (6.3, (1085, 292)), (7.9, (1085, 292)), (8.7, (1085, 488)), (12, (1085, 488))])
    banniere("banniere-mobile.svg", 640, 880, (105, 190, 430), [(30, 118, "Ibtissam", 122), (30, 226, "Iraoui", 122)], [(34, 274, "ENSA El Jadida", 34)],
             [(30, 390, "Full stack", "", 32, "start", 150, .9, 2.9), (30, 470, "IA", "", 32, "start", 34, 3.3, 5.1), (614, 390, "Automatisation", "", 30, "end", 212, 6.2, 8)],
             (110, 706, 420, 130, 41), [(0, (484, 812)), (1.1, (120, 400)), (2.9, (120, 400)), (3.5, (70, 474)), (5, (70, 474)), (6.3, (520, 400)), (7.9, (520, 400)), (8.7, (484, 812)), (12, (484, 812))])
    carrefour()
    vericlaim()
    hayat()
    alya()
    boutons()
