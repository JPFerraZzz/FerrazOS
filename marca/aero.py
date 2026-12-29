#!/usr/bin/env python3
"""FerrazOS, identidade "metal líquido": fluido cromado (cobalto, gelo, branco, laranja), Syne 800 em maiúsculas
e o cursor de píxeis branco com sombra laranja. Os fundos vêm de marca/liquido/*.png (gerados por marca/liquido.py
com o mesmo campo do protetor e da intro). Tudo desenhado em código, sem imagens de terceiros.

Uso: aero.py <pasta-marca> <raiz>      (corre no contentor construtor: rsvg-convert, ImageMagick, fontTools, grub-mkfont)
"""
import math
import random
import subprocess
import sys
from pathlib import Path

W, H = 1920, 1080
# nomes antigos mantidos para o resto do ficheiro: MENTA = gelo, AQUA = azul, OURO = laranja
MENTA, AQUA, CEU, TINTA = "#bee6ff", "#2878eb", "#78b4ff", "#ffffff"
OURO, OURO_CLARO, OURO_ESC = "#ff6a1f", "#ffaa6e", "#a03c0a"
NOITE = "#040a24"
TAGLINE = "REDES  ·  SEGURANÇA  ·  DESENVOLVIMENTO"

marca, raiz = Path(sys.argv[1]), Path(sys.argv[2])
tmp = Path("/tmp/marca-aero")
tmp.mkdir(exist_ok=True)


# ---------------------------------------------------------------- geometria
def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return tuple(u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d for a, b, c, d in zip(p0, p1, p2, p3))


def fita(p, largura, passos=60):
    """Polígono de uma fita que se estreita nas pontas, ao longo de uma bézier cúbica."""
    topo, base = [], []
    for i in range(passos + 1):
        t = i / passos
        x, y = bez(*p, t)
        x2, y2 = bez(*p, min(1, t + 0.01))
        x1, y1 = bez(*p, max(0, t - 0.01))
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        w = largura * math.sin(math.pi * t) ** 0.9
        topo.append((x + nx * w, y + ny * w))
        base.append((x - nx * w, y - ny * w))
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in topo + base[::-1]) + " Z"


def caminho(p):
    return f"M{p[0][0]} {p[0][1]} C{p[1][0]} {p[1][1]} {p[2][0]} {p[2][1]} {p[3][0]} {p[3][1]}"


FITAS = [  # (bézier, largura, cor A, cor B, opacidade)
    (((-200, 900), (400, 560), (1000, 980), (2100, 300)), 150, MENTA, AQUA, .50),
    (((-200, 1010), (500, 700), (1100, 1000), (2100, 520)), 110, AQUA, CEU, .42),
    (((-200, 780), (500, 380), (1200, 820), (2100, 120)), 70, "#ffffff", MENTA, .26),
]
Y_HORIZONTE = 735


# ---------------------------------------------------------------- peças SVG
def defs():
    return f"""<defs>
<linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#03070a"/><stop offset=".55" stop-color="#06141a"/><stop offset="1" stop-color="#0a2f35"/></linearGradient>
<radialGradient id="sol" cx=".62" cy=".78" r=".75">
 <stop offset="0" stop-color="#1fb5ad" stop-opacity=".55"/><stop offset=".45" stop-color="#0d6f78" stop-opacity=".22"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<radialGradient id="sol2" cx=".12" cy=".18" r=".55">
 <stop offset="0" stop-color="#2a7fb0" stop-opacity=".30"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>
<linearGradient id="agua" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#7ff7d0" stop-opacity=".42"/><stop offset=".08" stop-color="#1b8f93" stop-opacity=".30"/>
 <stop offset="1" stop-color="#03151a" stop-opacity=".1"/></linearGradient>
<linearGradient id="fadeagua" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="mAgua"><rect width="{W}" height="{H}" fill="url(#fadeagua)"/></mask>
<radialGradient id="vinheta" cx=".5" cy=".5" r=".78"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".62"/></radialGradient>
<filter id="b8" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="8"/></filter>
<filter id="b24" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="24"/></filter>
<filter id="b60" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="60"/></filter>
<filter id="b1"><feGaussianBlur stdDeviation="1.1"/></filter>
</defs>"""


def fitas_svg(espelho=False):
    out = []
    for i, (p, w, a, b, op) in enumerate(FITAS):
        g = f"fg{i}{'e' if espelho else ''}"
        out.append(f'<linearGradient id="{g}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{a}" stop-opacity="0"/>'
                   f'<stop offset=".35" stop-color="{a}"/><stop offset=".7" stop-color="{b}"/><stop offset="1" stop-color="{b}" stop-opacity="0"/></linearGradient>')
        out.append(f'<path d="{fita(p, w)}" fill="url(#{g})" opacity="{op}" filter="url(#b24)"/>')
        if not espelho:  # aresta de brilho nítida, o "vidro" da fita
            out.append(f'<path d="{caminho(p)}" fill="none" stroke="url(#{g})" stroke-width="2.2" opacity="{min(1, op * 1.6):.2f}" filter="url(#b1)"/>')
            out.append(f'<path d="{caminho(p)}" fill="none" stroke="#fff" stroke-width=".8" opacity="{op * .5:.2f}"/>')
    return "".join(out)


def particulas(r, n=2300):
    """A nuvem de pontos do portfólio, concentrada ao longo das fitas."""
    pts = []
    for _ in range(n):
        p, w, a, b, _op = FITAS[r.choices(range(len(FITAS)), weights=(5, 4, 3))[0]]
        t = r.random()
        x, y = bez(*p, t)
        s = w * (.25 + .9 * math.sin(math.pi * t)) * 1.25
        x += r.gauss(0, s)
        y += r.gauss(0, s)
        if not (-20 < x < W + 20 and -20 < y < H + 20):
            continue
        tam = r.choice((.7, .8, .9, 1.1, 1.4, 1.9)) * (1.4 if r.random() < .03 else 1)
        cor = r.choice((MENTA, MENTA, "#fff", AQUA, CEU))
        pts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{tam:.1f}" fill="{cor}" opacity="{r.uniform(.2, .95):.2f}"/>')
    return "".join(pts)


def bolha(x, y, raio, r, nitida=True):
    """Esfera de vidro: rebordo de luz, centro quase transparente, reflexo especular."""
    op = r.uniform(.55, .9) if nitida else r.uniform(.18, .38)
    f = "" if nitida else ' filter="url(#b8)"'
    tint = r.choice((MENTA, AQUA, CEU))
    i = f"bg{int(x)}{int(y)}"
    return f"""<g transform="translate({x} {y})" opacity="{op:.2f}"{f}>
<defs><radialGradient id="{i}" cx=".5" cy=".5" r=".5">
 <stop offset=".62" stop-color="{tint}" stop-opacity=".02"/><stop offset=".9" stop-color="{tint}" stop-opacity=".30"/><stop offset="1" stop-color="#fff" stop-opacity=".7"/></radialGradient></defs>
<circle r="{raio}" fill="url(#{i})"/>
<circle r="{raio - .6}" fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="1.2"/>
<ellipse cx="{-raio * .32:.1f}" cy="{-raio * .5:.1f}" rx="{raio * .34:.1f}" ry="{raio * .15:.1f}" fill="#fff" opacity=".75" transform="rotate(-32 {-raio * .32:.1f} {-raio * .5:.1f})"/>
<path d="M{-raio * .55:.1f} {raio * .55:.1f} A{raio * .78:.1f} {raio * .78:.1f} 0 0 0 {raio * .55:.1f} {raio * .55:.1f}" fill="none" stroke="{tint}" stroke-opacity=".5" stroke-width="{max(1, raio * .05):.1f}"/>
</g>"""


BOLHAS = [(1480, 250, 62, True), (1565, 365, 22, True), (1390, 140, 14, True), (330, 300, 38, True), (255, 410, 15, True),
          (1700, 700, 46, True), (1610, 780, 18, True), (860, 190, 11, True),
          (150, 760, 120, False), (1050, 90, 90, False), (1800, 140, 150, False), (640, 860, 70, False), (1250, 640, 56, False)]


def horizonte():
    """Plano de vidro/água no terço inferior, com a luz do horizonte e o reflexo das fitas."""
    y0 = Y_HORIZONTE
    return f"""<g>
<rect x="0" y="{y0}" width="{W}" height="{H - y0}" fill="url(#agua)"/>
<rect x="0" y="{y0 - 1}" width="{W}" height="2" fill="#bffbe6" opacity=".5" filter="url(#b1)"/>
<ellipse cx="1190" cy="{y0}" rx="820" ry="34" fill="#8ff8d6" opacity=".26" filter="url(#b24)"/>
<g mask="url(#mAgua)" opacity=".5" transform="translate(0 {2 * y0}) scale(1 -1)">{fitas_svg(True)}</g>
</g>"""


def liquido(r=None, fase="a"):
    """Fundo de metal líquido (imagem gerada por marca/liquido.py), embebido no SVG."""
    import base64
    dados = base64.b64encode((marca / "liquido" / f"{fase}.png").read_bytes()).decode()
    return f'<image x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" href="data:image/png;base64,{dados}"/>'


def fundo_base(r=None, bolhas_on=False, fase="a", escuro=0.0):
    return f"""{liquido(r, fase)}<rect width="{W}" height="{H}" fill="{NOITE}" opacity="{escuro}"/>"""


def raios(cx, cy, n=24, comp=1700, op=.065):
    return ""


def cantos(m=46, c=70, op=.75):
    return ""


def golpe(x, y, comp=520, ang=-24, esp=3, op=.7):
    return ""


def anel_ouro(r, ticks=48):
    return ""


CURSOR = ["1...........", "11..........", "121.........", "1221........", "12221.......", "122221......", "1222221.....", "12222221....", "122222221...", "1222222221..", "12222222221.", "122222211111", "1221221.....", "121.1221....", "11..1221....", "1....1221...", ".....1221...", "......11...."]


def cursor_svg(x, y, u):
    """O cursor de píxeis da intro: contorno azul-noite, branco, sombra laranja dura."""
    o = []
    for j, lin in enumerate(CURSOR):
        for i, q in enumerate(lin):
            if q != ".":
                o.append(f'<rect x="{x + (i + 1) * u:.2f}" y="{y + (j + 1) * u:.2f}" width="{u:.2f}" height="{u:.2f}" fill="{OURO}"/>')
    for j, lin in enumerate(CURSOR):
        primeiro = True
        for i, q in enumerate(lin):
            if q == ".":
                continue
            cor = "#050a1e"
            if q == "2":
                cor = "#c3cde6" if primeiro else "#ffffff"
            primeiro = False
            o.append(f'<rect x="{x + i * u:.2f}" y="{y + j * u:.2f}" width="{u:.2f}" height="{u:.2f}" fill="{cor}"/>')
    return "".join(o)


def orbe(cx, cy, raio, id="o", brilho=True, ouro=True):
    """O símbolo: só o cursor de píxeis da intro (branco, contorno azul-noite, sombra laranja dura), centrado."""
    f = raio
    u = f * .1
    px, py = -6 * u, -9 * u            # a grelha tem 12 x 18 píxeis
    return f"""<g transform="translate({cx} {cy})" shape-rendering="crispEdges">{cursor_svg(px, py, u)}</g>"""


def nome(x, y, tam, ancora="middle"):
    t = tam * .86
    return (f'<text x="{x}" y="{y}" text-anchor="{ancora}" font-family="Syne Medio" font-weight="400" font-size="{t:.0f}" '
            f'letter-spacing="{t * .1:.1f}" fill="{TINTA}">FERRAZ<tspan fill="{OURO}">OS</tspan></text>')


def legenda(x, y, tam=24, ancora="middle", op=.85):
    return ""   # sem as três palavras por baixo do nome


def svg(corpo, w=W, h=H, vb=None):
    vb = vb or f"0 0 {W} {H}"
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb}">{corpo}</svg>'


def render(s, destino, largura=None, altura=None):
    destino.parent.mkdir(parents=True, exist_ok=True)
    fonte = tmp / (destino.stem + ".svg")
    fonte.write_text(s, encoding="utf-8")
    cmd = ["rsvg-convert", "-o", str(destino)]
    if largura:
        cmd += ["-w", str(largura)]
    if altura:
        cmd += ["-h", str(altura)]
    subprocess.run(cmd + [str(fonte)], check=True)


# ---------------------------------------------------------------- fontes
def fontes():
    """Bricolage Grotesque (títulos) e Hanken Grotesk (interface): as do portfólio. Fixa os pesos."""
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    dest_sistema = raiz / "usr/share/fonts/truetype/ferrazos"
    dest_sistema.mkdir(parents=True, exist_ok=True)
    dest_local = Path.home() / ".fonts"
    dest_local.mkdir(exist_ok=True)

    def instancia(ficheiro, familia, estilo, peso, eixos):
        f = TTFont(marca / "fontes-aero" / ficheiro)
        if "fvar" in f:
            tem = {a.axisTag for a in f["fvar"].axes}
            f = instancer.instantiateVariableFont(f, {k: v for k, v in eixos.items() if k in tem})
        f.flavor = None
        t = f["name"]
        t.names = [n for n in t.names if n.nameID not in (1, 2, 4, 6, 16, 17)]
        for i, v in ((1, familia), (2, estilo), (4, f"{familia} {estilo}"), (6, f"{familia}-{estilo}".replace(" ", ""))):
            t.setName(v, i, 3, 1, 0x409)
        f["OS/2"].usWeightClass = peso
        nome_f = f"{familia}-{estilo}".replace(" ", "") + ".ttf"
        for d in (dest_sistema, dest_local):
            f.save(d / nome_f)
        return dest_sistema / nome_f

    instancia("bricolage.woff2", "Bricolage Grotesque", "Regular", 800, {"wght": 800, "wdth": 100, "opsz": 48})
    ui = instancia("hanken.woff2", "Hanken Grotesk", "Regular", 400, {"wght": 400})
    instancia("hanken.woff2", "Hanken Grotesk", "Bold", 700, {"wght": 700})
    instancia("cinzel.woff2", "Cinzel", "Bold", 700, {"wght": 700})
    instancia("syne.ttf", "Syne", "Regular", 800, {"wght": 800})   # intro: maiúsculas rebeldes
    instancia("syne.ttf", "Syne Medio", "Regular", 400, {"wght": 500})  # par leve da marca nos protetores
    subprocess.run(["fc-cache", "-f"], check=True)
    return ui


# ---------------------------------------------------------------- ficheiros finais
def fundos():
    pasta = raiz / "usr/share/backgrounds/ferrazos"
    # Ambiente de trabalho: limpo, sem marca (profissional, serve em qualquer sítio).
    render(svg(fundo_base(fase="c", escuro=.15)), pasta / "fundo.png")
    # Entrada (login): marca ao centro, num sítio livre do desenho.
    r = random.Random(11)
    c = fundo_base(fase="b", escuro=.35) + orbe(960, 300, 95, id="e") + nome(960, 540, 112) + legenda(960, 560)
    render(svg(c), pasta / "entrada.png")
    # GRUB: marca à direita, o menu fica livre à esquerda.
    c = fundo_base(fase="d", escuro=.5) + orbe(1500, 310, 85, id="g") + nome(1500, 540, 92) + legenda(1500, 575, 20)
    render(svg(c), pasta / "grub.png", 1920)


def marca_solta():
    ico = svg(orbe(0, 0, 100, id="i", brilho=False, ouro=False), 256, 256, "-110 -110 220 220")
    d = raiz / "usr/share/icons/hicolor/scalable/apps"
    d.mkdir(parents=True, exist_ok=True)
    (d / "ferrazos.svg").write_text(ico, encoding="utf-8")
    (raiz / "usr/share/ferrazos").mkdir(parents=True, exist_ok=True)
    render(ico, raiz / "usr/share/ferrazos/logo.png", 256)
    cal = raiz / "etc/calamares/branding/ferrazos"
    render(ico, cal / "logo.png", 256)
    # Imagem de boas-vindas do instalador: o fundo com a marca.
    c = fundo_base(fase="b", escuro=.4) + orbe(960, 380, 120, id="b") + nome(960, 660, 170) + legenda(960, 710, 28)
    render(svg(c), cal / "bemvindo.png", 600)
    # Slide do instalador
    render(svg(fundo_base(fase="a", escuro=.45)), cal / "slide.png", 900)


def plymouth():
    d = raiz / "usr/share/plymouth/themes/ferrazos"
    d.mkdir(parents=True, exist_ok=True)
    render(svg(orbe(0, 0, 100, id="p"), 440, 440, "-220 -220 440 440"), d / "orb.png", 440)
    render(svg(nome(400, 92, 96), 800, 130, "0 0 800 130"), d / "nome.png", 800)
    render(svg(legenda(400, 30, 15, op=.55), 800, 44, "0 0 800 44"), d / "legenda.png", 800)
    render(svg(f'<text x="300" y="34" text-anchor="middle" font-family="Hanken Grotesk" font-size="26" fill="{TINTA}" opacity=".85">Introduz a frase-chave</text>', 600, 50, "0 0 600 50"), d / "frase.png", 600)
    for n, r in (("dot1", 5), ("dot2", 9)):
        s = (f'<radialGradient id="g"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="{MENTA}"/><stop offset="1" stop-color="{MENTA}" stop-opacity="0"/></radialGradient>'
             f'<circle cx="{r * 2}" cy="{r * 2}" r="{r * 2}" fill="url(#g)"/>')
        render(svg(s, r * 4, r * 4, f"0 0 {r * 4} {r * 4}"), d / f"{n}.png", r * 4)
    render(svg('<rect width="480" height="4" rx="0" fill="#fff" opacity=".14"/>', 480, 4, "0 0 480 4"), d / "trilho.png", 480)
    render(svg(f'<defs><linearGradient id="g"><stop offset="0" stop-color="{OURO}"/><stop offset="1" stop-color="{OURO}"/></linearGradient></defs>'
               '<rect width="480" height="4" fill="url(#g)"/>', 480, 4, "0 0 480 4"), d / "preench.png", 480)


def grub(ttf_ui):
    d = raiz / "usr/share/grub/themes/ferrazos"
    d.mkdir(parents=True, exist_ok=True)
    render(svg(fundo_base(fase="d", escuro=.5) + orbe(1500, 310, 85, id="g") + nome(1500, 540, 92) + legenda(1500, 575, 20)),
           d / "fundo.png", 1920)
    for fam, tam in (("FerrazUI", 18), ("FerrazUI", 22), ("FerrazUI", 34)):
        subprocess.run(["grub-mkfont", "-s", str(tam), "-n", fam, "-o", str(d / f"{fam}-{tam}.pf2"), str(ttf_ui)], check=True)
    # Barra de seleção em vidro menta (fatiada em esquerda / centro / direita, como o GRUB pede).
    # PNG24: o GRUB não desenha PNG de paleta com 2 bits, que é o que sai por omissão numa barra de duas cores.
    pill = '<rect x="0" y="0" width="400" height="48" fill="#ff6a1f"/><rect x="0" y="0" width="400" height="3" fill="#ffaa6e"/>'
    render(svg(pill, 400, 48, "0 0 400 48"), tmp / "pill.png", 400)
    for nome_f, geo in (("select_w.png", "16x48+0+0"), ("select_c.png", "4x48+198+0"), ("select_e.png", "16x48+384+0")):
        subprocess.run(["convert", str(tmp / "pill.png"), "-crop", geo, "+repage", "-depth", "8", "PNG24:" + str(d / nome_f)], check=True)


if __name__ == "__main__":
    ttf = fontes()
    fundos()
    marca_solta()
    plymouth()
    grub(ttf)
    print("marca gerada")
