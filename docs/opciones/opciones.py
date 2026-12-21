"""Cinco conceptos de calendario con los mismos datos de ejemplo. SVG -> PNG."""
import glob
import sys
from functools import lru_cache
from html import escape
from pathlib import Path

import resvg_py
from PIL import ImageFont

AQUI = Path(__file__).parent
F = {"r": ("Rounded Mplus 1c", 800, "MPLUSRounded1c-ExtraBold"), "m": ("Rounded Mplus 1c", 500, "MPLUSRounded1c-Medium"),
     "d": ("Dela Gothic One", 400, "DelaGothicOne-Regular"), "y": ("Yusei Magic", 400, "YuseiMagic-Regular")}
G = {"maimai": ("maimai", "#ff7eb6"), "ddr": ("DDR", "#35c9ea"), "piu": ("PIU", "#ff7452"),
     "iidx": ("beatmania", "#aab6cc"), "sdvx": ("SDVX", "#a98bff"), "chu": ("CHUNITHM", "#ffd829")}
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
HT, AD = "Happy Time", "Arcade Dos"
# (día, desde, hasta, juego, arcade, [(persona, desde, hasta)])
S = [(0, 19, 21, "ddr", AD, [("Tomi", 19, 21), ("Fran", 19, 21)]),
     (1, 17, 19, "maimai", HT, [("Nico", 17, 19), ("Vale", 17, 19), ("Pau", 18, 19)]),
     (1, 20, 22, "sdvx", AD, [("Cami", 20, 22)]),
     (2, 18, 20, "chu", HT, [("Seba", 18, 20), ("Javi", 18, 20)]),
     (3, 15, 17, "iidx", AD, [("Pau", 15, 17)]),
     (5, 15, 18, "maimai", HT, [("Nico", 15, 18), ("Vale", 15, 18), ("Cami", 16, 18), ("Seba", 16, 18), ("Pau", 16, 17)]),
     (5, 16, 18, "ddr", AD, [("Tomi", 16, 18), ("Fran", 16, 18)]),
     (5, 19, 21, "sdvx", AD, [("Cami", 19, 21), ("Javi", 19, 21)]),
     (6, 16, 18, "chu", HT, [("Vale", 16, 18), ("Seba", 16, 18)]),
     (6, 18, 20, "piu", AD, [("Tomi", 18, 20), ("Fran", 18, 20), ("Nico", 18, 20)])]
GENTE = ["Nico", "Vale", "Cami", "Seba", "Tomi", "Fran", "Javi", "Pau"]
PIEL = ["#5fb8ff", "#ffa14a", "#c792ff", "#5ad1a0", "#ff8a8a", "#ffd34d", "#7fd8e8", "#f49ad0"]
H0, H1 = 15, 22


@lru_cache
def fnt(f, px):
    return ImageFont.truetype(str(AQUI / "f" / (F[f][2] + ".ttf")), px)


def largo(t, px, f="r"):
    return fnt(f, 100).getlength(t) * px / 100


def cabe(t, px, w, f="r"):
    return min(px, px * w / max(largo(t, px, f), 1))


def T(x, y, t, px, c, a="start", f="r", extra=""):
    fam, peso, _ = F[f]
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="&apos;{fam}&apos;" font-weight="{peso}" font-size="{px:.1f}" fill="{c}" '
            f'text-anchor="{a}" {extra}>{escape(t)}</text>')


def R(x, y, w, h, c, r=0, extra=""):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{c}" {extra}/>'


def g(t, *cosas):
    return f'<g transform="{t}">' + "".join(cosas) + "</g>"


def av(n, cx, cy, r, borde="#fff", b=3):
    """Avatar de ejemplo. En el bot aquí va la foto de Discord."""
    i = GENTE.index(n)
    k = r / 20
    ojos = "".join(f'<circle cx="{cx + s * 7 * k}" cy="{cy - 1 * k}" r="{2.6 * k}" fill="#241a2e"/>' for s in (-1, 1))
    boca = f'<path d="M{cx - 5 * k} {cy + 6 * k}q{5 * k} {(6 if i % 3 else 1) * k} {10 * k} 0" stroke="#241a2e" stroke-width="{2.2 * k}" fill="none" stroke-linecap="round"/>'
    pelo = [f'<path d="M{cx - 20 * k} {cy - 4 * k}a{20 * k} {20 * k} 0 0 1 {40 * k} 0q{-20 * k} {-14 * k} {-40 * k} 0" fill="#241a2e" opacity=".75"/>',
            f'<path d="M{cx - 16 * k} {cy - 12 * k}l{-3 * k} {-13 * k} {13 * k} {6 * k}zM{cx + 16 * k} {cy - 12 * k}l{3 * k} {-13 * k} {-13 * k} {6 * k}z" fill="{PIEL[i]}"/>'][i % 2]
    base = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{PIEL[i]}"/>'
    aro = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{borde}" stroke-width="{b}"/>' if b else ""
    return (pelo + aro + base + ojos + boca) if i % 2 else (aro + base + pelo + ojos + boca)


FL = "M0-46 46 0 28 18 13 3V46H-13V3L-28 18-46 0Z"


def flecha(x, y, giro, k, c, borde="#fff", b=5, extra=""):
    return f'<path d="{FL}" transform="translate({x:.1f} {y:.1f}) rotate({giro}) scale({k})" fill="{c}" stroke="{borde}" stroke-width="{b}" stroke-linejoin="round" {extra}/>'


def tiburon(x, y, k, giro=0):
    return g(f"translate({x} {y}) rotate({giro}) scale({k})",
             '<path d="M195 0C205-55 245-85 285-88 270-50 278-15 300 14Z" fill="#3f7fb5"/>',
             '<path d="M410 48C450 25 480-15 520-40 512 5 508 45 535 125 495 112 455 92 410 84Z" fill="#3f7fb5"/>',
             '<path d="M0 62C40 0 160-25 262 8 330 30 382 46 432 52V86C340 128 215 150 118 136 62 128 8 108 0 62Z" fill="#5a9fd4"/>',
             '<path d="M3 74C60 92 120 88 180 84 270 78 350 78 432 74V86C340 128 215 150 118 136 62 128 12 112 3 74Z" fill="#f7fbff"/>',
             '<path d="M22 92C55 104 92 102 122 88 104 124 52 126 22 92Z" fill="#ff8fae"/>',
             '<path d="M34 97l8 9 8-7 8 9 9-8 8 7 9-10 8 5 9-9" fill="none" stroke="#fff" stroke-width="5" stroke-linejoin="round"/>',
             '<path d="M175 104C200 140 192 185 160 208 142 178 138 142 140 112Z" fill="#3f7fb5"/>',
             '<circle cx="84" cy="48" r="9" fill="#1b2330"/><circle cx="87" cy="45" r="3" fill="#fff"/>',
             "".join(f'<path d="M{146 + i * 14} 42q-9 18 0 36" stroke="#3f7fb5" stroke-width="4" fill="none" stroke-linecap="round"/>' for i in range(3)))


def columnas(x, w):
    """Los días con planes simultáneos reciben más ancho; los libres, menos."""
    carriles = {}
    for d in range(7):
        fin = []
        for s in [s for s in S if s[0] == d]:
            n = next((i for i, f in enumerate(fin) if f <= s[1]), len(fin))
            fin[n:n + 1] = [s[2]]
            carriles[id(s)] = n
        carriles[d] = len(fin)
    peso = [(0.6, 1, 2.25)[min(carriles[d], 2)] * max(1, carriles[d] / 2) for d in range(7)]
    u, cols = w / sum(peso), []
    for p in peso:
        cols.append((x, p * u))
        x += p * u
    return cols, carriles


def svg(w, h, *cosas, defs=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>{defs}</defs>' + "".join(cosas) + "</svg>"


def horas_de(p, s):
    return "" if p[1:] == (s[1], s[2]) else f"{p[1]}–{p[2]}"


# 1. Semana clásica: bloques a escala
def semana():
    o, x0, y0, alto = [], 62, 196, 100
    H = y0 + alto * (H1 - H0) + 24
    cols, car = columnas(x0, 1200 - x0 - 20)
    o += [R(0, 0, 1200, H, "#fff"), T(28, 66, "21 al 27 de diciembre", 46, "#17121c")]
    o += [R(772, 22, 408, 62, "#17121c", 31), T(976, 62, "Mejor hora: sáb 16:00, van 5", 25, "#fff", "middle")]
    for d, (x, w) in enumerate(cols):
        hoy = d == 0
        if d >= 5:
            o.append(R(x, 100, w, H - 100, "#f6f2fa"))
        o.append(T(x + w / 2, 130, DIAS[d][:3], 24, "#e0246e" if hoy else "#6b6175", "middle"))
        if hoy:
            o.append(f'<circle cx="{x + w / 2}" cy="162" r="25" fill="#e0246e"/>')
        o.append(T(x + w / 2, 174, str(21 + d), 34, "#fff" if hoy else "#17121c", "middle"))
    for h in range(H0, H1 + 1):
        y = y0 + (h - H0) * alto
        o += [R(x0, y, 1200 - x0 - 20, 2, "#e4dcea"), T(x0 - 12, y + 9, str(h), 24, "#6b6175", "end")]
    for x, _ in cols[1:]:
        o.append(R(x - 1, 110, 2, H - 134, "#e4dcea"))
    o.append(T(cols[4][0] + cols[4][1] / 2, y0 + 350, "libre", 24, "#a79db0", "middle", "m"))
    for s in S:
        d, a, b, j, lugar, gente = s
        x, w = cols[d]
        n = car[d]
        w = w / n
        x += car[id(s)] * w + 4
        w -= 8
        y, h = y0 + (a - H0) * alto + 4, (b - a) * alto - 6
        o += [R(x, y, w, h, G[j][1], 14), T(x + 11, y + 31, G[j][0], cabe(G[j][0], 27, w - 20), "#17121c"),
              T(x + 11, y + 54, lugar, cabe(lugar, 19, w - 20, "m"), "#17121c", f="m")]
        for i, p in enumerate(gente):
            py = y + 82 + i * 36
            o += [av(p[0], x + 26, py, 14, b=2.5), T(x + 48, py + 8, p[0], cabe(p[0], 22, w - 58 - (largo(horas_de(p, s), 16, "m") + 6 if horas_de(p, s) else 0)), "#17121c")]
            if t := horas_de(p, s):
                o.append(T(x + w - 7, py + 7, t, 16, "#17121c", "end", "m"))
    y = y0 + 3.5 * alto
    o += [f'<circle cx="{x0}" cy="{y}" r="8" fill="#e0246e"/>', R(x0, y - 2, cols[0][1], 4, "#e0246e")]
    return svg(1200, H, *o)


# 2. Calendario de pared: mes completo, con la semana actual agrandada
def pared():
    o, alto_i = [], 372
    filas = [[(d, 11) for d in [30]] + [(d, 12) for d in range(1, 7)], [(d, 12) for d in range(7, 14)],
             [(d, 12) for d in range(14, 21)], [(d, 12) for d in range(21, 28)],
             [(28, 12), (29, 12), (30, 12), (31, 12), (1, 1), (2, 1), (3, 1)]]
    altos = [58, 58, 58, 480, 92]
    H = alto_i + 62 + sum(altos) + 20
    o += [R(0, 0, 1200, H, "#fff"), R(0, 0, 1200, alto_i, "url(#mar)")]
    for i in range(6):
        o.append(f'<path d="M{80 + i * 210} 0l{-90} {alto_i}h{70}l{70} {-alto_i}z" fill="#fff" opacity=".07"/>')
    for cx, cy, r in [(520, 120, 12), (548, 86, 7), (505, 66, 16), (1130, 300, 10), (1105, 268, 6), (470, 300, 8)]:
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#fff" stroke-width="3" opacity=".7"/>')
    for i, (gi, c) in enumerate([(-90, "#ff7eb6"), (180, "#35c9ea"), (0, "#35c9ea"), (90, "#ff7eb6")]):
        o.append(flecha(640 + i * 132, 318, gi, .9, c))
    o += [tiburon(690, 116, .84, -4), T(44, 176, "Diciembre", 84, "#fff", f="d"), T(48, 236, "Del 21 al 27 van 8 personas", 32, "#fff"),
          R(44, 268, 414, 58, "#ffd829", 29), T(251, 307, "Mejor hora: sáb 16:00, van 5", 25, "#17324a", "middle")]
    y, w = alto_i, 1200 / 7
    for i, d in enumerate(DIAS):
        o.append(T(i * w + w / 2, y + 42, d, 25, "#0d5c8c" if i < 5 else "#e0246e", "middle"))
    y += 62
    for f, dias in enumerate(filas):
        viva = f == 3
        for i, (d, mes) in enumerate(dias):
            x = i * w
            hoy = viva and i == 0
            if viva:
                o.append(R(x, y, w, altos[f], "#e6f6ff" if i < 5 else "#ffe9f2"))
            gris = "#b9c3cc" if (f < 3 or mes != 12) else "#17324a"
            if hoy:
                o.append(f'<circle cx="{x + 28}" cy="{y + 29}" r="23" fill="#e0246e"/>')
            o.append(T(x + (28 if viva else w / 2), y + 40, str(d), 32 if viva else 26, "#fff" if hoy else gris, "middle"))
            if not viva:
                continue
            py = y + 60
            for s in [s for s in S if s[0] == i]:
                _, a, b, j, lugar, gente = s
                o += [R(x + 6, py, w - 12, 32, G[j][1], 8), T(x + 13, py + 24, G[j][0], cabe(G[j][0], 21, w - 92), "#17121c"),
                      T(x + w - 13, py + 23, f"{a}–{b}", 20, "#17121c", "end")]
                paso = min(31, (w - 46) / max(len(gente) - 1, 1))
                for q, p in enumerate(gente):
                    o.append(av(p[0], x + 23 + q * paso, py + 52, 15, b=2.5))
                nombres, ren = [p[0] for p in gente], [""]
                for n in nombres:
                    prueba = (ren[-1] + ", " + n) if ren[-1] else n
                    if largo(prueba, 19) > w - 16:
                        ren.append(n)
                    else:
                        ren[-1] = prueba
                for q, t in enumerate(ren):
                    o.append(T(x + 9, py + 90 + q * 22, t, 19, "#17324a"))
                py += 76 + len(ren) * 22
                o.append(T(x + 9, py + 13, lugar, 17, "#4d6a80", f="m"))
                py += 32
        o.append(R(0, y - 1, 1200, 2, "#cfdde6"))
        y += altos[f]
    for i in range(1, 7):
        o.append(R(i * w - 1, alto_i + 62, 2, sum(altos), "#cfdde6"))
    for i in range(17):
        x = 40 + i * 70
        o.append(f'<circle cx="{x}" cy="18" r="8" fill="#0a3d5e"/><path d="M{x} 18V-6" stroke="#dfe7ec" stroke-width="7" stroke-linecap="round"/>')
    return svg(1200, H, *o, defs='<linearGradient id="mar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#27b3dd"/><stop offset="1" stop-color="#0d6ea6"/></linearGradient>')


# 3. Step chart: cada plan es una nota larga que cae por el carril de su día
def chart():
    o, x0, y0, alto = [], 66, 322, 114
    H = y0 + alto * (H1 - H0) + 46
    cols, car = columnas(x0, 1200 - x0 - 24)
    o += [R(0, 0, 1200, H, "#0b0712"), R(0, 0, 1200, 116, "#1d1230")]
    o += [T(28, 54, "21–27 DIC", 44, "#fff", f="d"), T(30, 94, "10 planes, 8 personas", 24, "#c9b8e6")]
    o += [R(372, 30, 490, 40, "#0b0712", 20, 'stroke="#fff" stroke-width="4"')]
    por_dia = [len({p[0] for s in S if s[0] == d for p in s[5]}) for d in range(7)]
    x = 378
    for d, c in enumerate(["#ff5c9e", "#ff7452", "#ffd829", "#7be36b", "#35c9ea", "#6f8bff", "#a98bff"]):
        w = 478 * por_dia[d] / sum(por_dia)
        if w:
            o.append(R(x + 1, 36, w - 3, 28, c, 6))
            if w > 30:
                o.append(T(x + w / 2, 58, DIAS[d][0].upper() if d != 2 else "X", 21, "#0b0712", "middle"))
        x += w
    o += [T(617, 98, "gente por día", 20, "#c9b8e6", "middle"), T(1172, 60, "5 COMBO", 38, "#ffd829", "end", "d"), T(1172, 96, "sábado, 16:00", 24, "#fff", "end")]
    for d, (x, w) in enumerate(cols):
        o.append(R(x + 2, 116, w - 4, H - 116, "#1a1128" if d < 5 else "#241636"))
    for h in range(H0, H1 + 1):
        y = y0 + (h - H0) * alto
        fuerte = (h - H0) % 3 == 0
        o += [R(x0, y - 1, 1200 - x0 - 24, 4 if fuerte else 2, "#6d5a8c" if fuerte else "#3a2b52"), T(x0 - 10, y + 9, str(h), 26, "#fff" if fuerte else "#a996c4", "end")]
    giros = [-90, 180, 0, 90, -90, 0, 90]
    for d, (x, w) in enumerate(cols):
        cx = x + w / 2
        o += [flecha(cx, 176, giros[d], .78, "#2d2142", "#ffd829" if d == 0 else "#cfc3e2", 7),
              T(cx, 258, "HOY" if d == 0 else DIAS[d][:3].upper(), 25, "#ffd829" if d == 0 else "#cfc3e2", "middle"), T(cx, 292, str(21 + d), 32, "#fff", "middle")]
    for s in S:
        d, a, b, j, lugar, gente = s
        x, w = cols[d]
        w /= car[d]
        cx = x + car[id(s)] * w + w / 2
        y, h, c = y0 + (a - H0) * alto, (b - a) * alto, G[j][1]
        an = w - 14
        o += [R(cx - an / 2, y + 6, an, h - 12, c, 16, 'opacity=".28"'), R(cx - an / 2 + 2, y + 8, an - 4, h - 16, "none", 15, f'stroke="{c}" stroke-width="4"'),
              flecha(cx, y + 34, giros[d], .74, c, "#fff", 6),
              T(cx, y + 91, G[j][0], cabe(G[j][0], 25, an - 14), "#fff", "middle"), T(cx, y + 112, lugar, cabe(lugar, 17, an - 14, "m"), "#fff", "middle", "m")]
        for i, p in enumerate(gente):
            py = y + 136 + i * 32
            t = horas_de(p, s)
            o += [av(p[0], cx - an / 2 + 24, py, 13, b=2), T(cx - an / 2 + 43, py + 8, p[0], cabe(p[0], 21, an - 51 - (largo(t, 15, "m") + 6 if t else 0)), "#fff")]
            if t:
                o.append(T(cx + an / 2 - 8, py + 7, t, 15, "#fff", "end", "m"))
    return svg(1200, H, *o)


# 4. Planilla: personas por días; las coincidencias se leen en vertical
def planilla():
    x0, y0, w = 214, 214, (1200 - 214 - 24) / 7
    tinta = "#17121c"
    altos = [92 if max(sum(1 for s in S if s[0] == d and any(p[0] == n for p in s[5])) for d in range(7)) < 2 else 132 for n in GENTE]
    H = y0 + sum(altos) + 122
    o = [R(0, 0, 1200, H, "#fff"), R(0, 0, 1200, 206, "#ffe14d"), T(28, 74, "¿Quién va esta semana?", 52, tinta, f="d"), T(1172, 70, "21 al 27 de diciembre", 30, tinta, "end"),
         T(28, 146, "HT Happy Time", 21, tinta), T(28, 176, "AD Arcade Dos", 21, tinta)]
    pico = {}
    for d in range(7):
        c = {}
        for s in [s for s in S if s[0] == d]:
            for h in range(s[1], s[2]):
                c[(h, s[4])] = sum(p[1] <= h < p[2] for p in s[5])
        if c:
            k = min(c, key=lambda k: (-c[k], k))
            pico[d] = (c[k], k[0])
    o.append(R(x0 + 5 * w + 3, 104, w - 6, H - 120, tinta, 18))
    for d in range(7):
        cx = x0 + d * w + w / 2
        col = "#ffe14d" if d == 5 else tinta
        o += [T(cx, 140, "hoy" if d == 0 else DIAS[d][:3], 26, col, "middle"), T(cx, 188, str(21 + d), 46, col, "middle", "d")]
    y = y0
    for n, a in zip(GENTE, altos):
        o += [R(24, y + 4, x0 - 34, a - 8, "#f1edf4", 16), av(n, 66, y + a / 2, 27, tinta, 3), T(104, y + a / 2 + 10, n, 28, tinta)]
        for d in range(7):
            x = x0 + d * w
            suyas = [(s, p) for s in S if s[0] == d for p in s[5] if p[0] == n]
            if d != 5:
                o.append(R(x + 3, y + 4, w - 6, a - 8, "#f1edf4", 14))
            if not suyas:
                o.append(f'<circle cx="{x + w / 2}" cy="{y + a / 2}" r="5" fill="{"#5c5466" if d == 5 else "#c4bacb"}"/>')
            hh = (a - 8) / max(len(suyas), 1)
            for i, (s, p) in enumerate(suyas):
                yy = y + 4 + i * hh
                o += [R(x + 8, yy + (2 if i else 0), w - 16, hh - (4 if len(suyas) > 1 else 0), G[s[3]][1], 14),
                      T(x + w / 2, yy + hh / 2 - 4, f"{p[1]}–{p[2]}", 27, tinta, "middle"),
                      T(x + w / 2, yy + hh / 2 + 20, t := G[s[3]][0] + (" HT" if s[4] == HT else " AD"), cabe(t, 20, w - 26), tinta, "middle")]
        y += a
    o += [T(28, y + 48, "Se juntan", 28, tinta), T(28, y + 78, "a la vez", 28, tinta)]
    for d in range(7):
        cx, col = x0 + d * w + w / 2, "#ffe14d" if d == 5 else tinta
        if d in pico:
            o += [T(cx, y + 58, str(pico[d][0]), 52 if d == 5 else 40, col, "middle", "d"), T(cx, y + 88, f"a las {pico[d][1]}", 21, col, "middle")]
        else:
            o.append(T(cx, y + 60, "libre", 24, col, "middle"))
    return svg(1200, H, *o)


# 5. Planner con stickers: el día con más planes ocupa el recuadro grande
def planner():
    m, w, h, y0 = 24, 282, 318, 168
    H = y0 + 3 * (h + 12) + 14
    tinta = "#3b2340"
    o = [R(0, 0, 1200, H, "#ffb3d1")]
    o += [R(i * 60, 0, 30, H, "#fff", 0, 'opacity=".28"') for i in range(20)] + [R(0, i * 60, 1200, 30, "#fff", 0, 'opacity=".28"') for i in range(H // 60 + 1)]
    o += [g("rotate(-1.5 330 90)", R(24, 26, 640, 116, "#fff", 10), T(344, 104, "Nuestra semana arcade", 54, "#d81b6a", "middle", "y")), T(1172, 100, "21 al 27 de diciembre", 34, tinta, "end", "y")]
    grande = max(range(7), key=lambda d: sum(len(s[5]) for s in S if s[0] == d))
    libres = [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)]
    for d in range(7):
        es = d == grande
        f, c = (0, 2) if es else libres.pop(0)
        x, y = m + c * (w + 8), y0 + f * (h + 12)
        W, HH = (w * 2 + 8, h * 2 + 12) if es else (w, h)
        o += [R(x + 5, y + 6, W, HH, "#d9759f", 14), R(x, y, W, HH, "#fffdf8", 14)]
        px = 66 if es else 46
        o += [T(x + 18, y + px, str(21 + d), px, "#d81b6a" if d >= 5 else tinta, f="y"),
              T(x + 24 + largo(str(21 + d), px, "y"), y + px - 2, "hoy, lunes" if d == 0 else DIAS[d], 40 if es else 29, tinta, f="y")]
        mios = [s for s in S if s[0] == d]
        if not mios:
            o += [T(x + W / 2, y + 180, "día libre", 32, "#b48aa6", "middle", "y"), flecha(x + W / 2, y + 240, 0, .6, "#ffe1ee", "#ffb3d1", 5)]
        py = y + (92 if es else 62)
        for n, s in enumerate(mios):
            _, a, b, j, lugar, gente = s
            chico = len(mios) > 1 and not es
            cinta = 42 if es else 46 if chico else 36
            giro = (-1.2, .9, -.6)[n % 3] * (.5 if es else 1)
            o.append(g(f"rotate({giro} {x + W / 2} {py})", R(x - 4, py, W + 8, cinta, G[j][1], 2, 'opacity=".92"'),
                       "".join(f'<circle cx="{x + 6 + q * 26}" cy="{py + cinta - 5}" r="2.5" fill="#fff" opacity=".7"/>' for q in range(int(W / 26))),
                       T(x + 14, py + (24 if chico else cinta * .73), G[j][0], cabe(G[j][0], 30 if es else 25, W - 120), "#241a2e"),
                       T(x + 14, py + 40, lugar, 15, "#241a2e", f="m") if chico else "", T(x + W - 12, py + cinta * .72, f"{a}–{b}", 28 if es else 23, "#241a2e", "end")))
            r = 27 if es else 21 if chico else 27
            if not chico:
                o.append(T(x + 16, py + cinta + (28 if es else 27), lugar, 22, "#7b5a78", f="m"))
            paso = (W - 28) / max(len(gente), 3)
            cy = py + cinta + (64 if es else 27 if chico else 72)
            for q, p in enumerate(gente):
                cx = x + 14 + paso * (q + .5)
                t = horas_de(p, s)
                o += [g(f"rotate({(-7, 5, -3, 8, -5)[q % 5]} {cx} {cy})", av(p[0], cx, cy, r, "#fff", 9), f'<circle cx="{cx}" cy="{cy}" r="{r + 5}" fill="none" stroke="#e8cfdc" stroke-width="1.5"/>'),
                      T(cx, cy + r + (28 if es else 22), p[0], 23 if es else 21, tinta, "middle", "y"),
                      T(cx, cy + r + 46, t, 18, "#7b5a78", "middle", "m") if t and es else ""]
            py = cy + r + ((56 if any(horas_de(p, s) for p in gente) else 40) if es else 32)
    x, y = m + 2 * (w + 8), y0 + 2 * (h + 12)
    o += [g(f"rotate(1 {x + w} {y + 150})", R(x + 6, y + 8, w * 2, h - 14, "#d9759f", 6), R(x, y, w * 2, h - 14, "#fff27a", 6),
            T(x + 28, y + 62, "La mejor hora:", 34, tinta, f="y"), T(x + 28, y + 122, "sábado 16:00", 54, "#d81b6a", f="y"),
            T(x + 28, y + 166, "Happy Time, van 5", 32, tinta, f="y")), tiburon(x + 270, y + 176, .56, -6)]
    return svg(1200, H, *o)


for nombre, f in (("semana", semana), ("pared", pared), ("chart", chart), ("planilla", planilla), ("planner", planner)):
    if len(sys.argv) < 2 or nombre in sys.argv:
        png = resvg_py.svg_to_bytes(svg_string=f(), skip_system_fonts=True, font_files=glob.glob(str(AQUI / "f" / "*.ttf")))
        (AQUI / f"{nombre}.png").write_bytes(bytes(png))
        print(nombre, len(png) // 1024, "KB")
