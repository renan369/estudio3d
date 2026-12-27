"""Une los renders de motor_6g72.py en la lámina final con título, números y leyenda. Uso: lamina.py CARPETA SALIDA.png"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FUENTE = "/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf"
LEYENDA = [
    ("Bloque V6 a 60°", "Fundición de hierro; pieza de referencia"),
    ("Cigüeñal, cojinetes y tapas de bancada", "4 apoyos, 6 muñequillas"),
    ("Pistones, anillos y bielas", "6 pistones, 18 anillos, 6 bielas"),
    ("Cárter de aceite y empaque", ""),
    ("Empaques de culata", "2, uno por bancada"),
    ("Culatas", "2, con 12 válvulas cada una"),
    ("Válvulas y resortes", "24 válvulas, 24 resortes"),
    ("Árboles de levas (DOHC)", "4, dos por culata"),
    ("Tapas de válvulas y empaques", ""),
    ("Distribución", "Correa, 4 poleas de levas, polea del cigüeñal,\nbomba de agua, polea loca y tensores"),
    ("Múltiple inferior, riel e inyectores", "6 inyectores"),
    ("Múltiple superior de admisión", "Aluminio fundido, con cuerpo de mariposa"),
]
W, H = 3600, 2400
TINTA, GRIS, LINEA = "#20262d", "#5d6873", "#aab3bb"


def f(tam, peso="Regular"):
    return ImageFont.truetype(FUENTE % peso, tam)


def numero(d, x, y, n, r=27):
    d.ellipse((x - r, y - r, x + r, y + r), fill="white", outline=TINTA, width=4)
    d.text((x, y), n, font=f(30, "Bold"), fill=TINTA, anchor="mm")


def main():
    carpeta, salida = Path(sys.argv[1]), Path(sys.argv[2])
    fondo = Image.linear_gradient("L").resize((W, H)).point(lambda v: 252 - v * 14 // 255)
    lam = Image.merge("RGB", (fondo, fondo, fondo.point(lambda v: v + 1))).convert("RGBA")
    ab = Image.open(carpeta / "abierto.png").convert("RGBA")
    ax, ay, aw, ah = 40, 20, 2180, round(2180 * ab.height / ab.width)
    lam.alpha_composite(ab.resize((aw, ah), Image.LANCZOS), (ax, ay))
    ar = Image.open(carpeta / "armado.png").convert("RGBA").resize((1050, 1050), Image.LANCZOS)
    rx, ry = 2390, 1295
    caja = ar.getbbox()
    sombra = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sombra).ellipse((rx + 230, ry + caja[3] - 190, rx + 960, ry + caja[3] + 14), fill=95)
    lam.paste((40, 46, 54, 255), (0, 0), sombra.filter(ImageFilter.GaussianBlur(38)))
    lam.alpha_composite(ar, (rx, ry))
    d = ImageDraw.Draw(lam)
    x = 2400
    d.text((x, 90), "Mitsubishi 6G72", font=f(92, "Bold"), fill=TINTA)
    d.text((x, 200), "3.0 V6 DOHC 24 válvulas, atmosférico · 3000GT SL 1994", font=f(37), fill=GRIS)
    d.text((x, 250), "2972 cc · 91,1 × 76 mm · 222 hp", font=f(37), fill=GRIS)
    y = 330
    for i, (t, s) in enumerate(LEYENDA, 1):
        numero(d, x + 27, y + 20, str(i), 24)
        d.text((x + 74, y), t, font=f(33, "Bold"), fill=TINTA)
        if s:
            d.multiline_text((x + 74, y + 37), s, font=f(27), fill=GRIS, spacing=5)
        y += 73 + 32 * s.count("\n") if s else 52
    d.line((x, 1236, W - 100, 1236), fill=LINEA, width=2)
    d.text((x, 1254), "Motor armado", font=f(40, "Bold"), fill=TINTA)
    d.text((W - 100, 1262), "Sin cubiertas de distribución", font=f(27), fill=GRIS, anchor="ra")
    for n, (u, v) in json.loads((carpeta / "anclas.json").read_text()).items():
        numero(d, ax + u * aw, ay + (1 - v) * ah, n)
    d.text((100, H - 100), "Armar del 1 al 12; desarmar del 12 al 1.", font=f(33, "Bold"), fill=TINTA)
    d.text((100, H - 56), "Modelo didáctico con cotas aproximadas. No sustituye al manual de taller.", font=f(27), fill=GRIS)
    salida.parent.mkdir(parents=True, exist_ok=True)
    lam.convert("RGB").save(salida, dpi=(300, 300))


main()
