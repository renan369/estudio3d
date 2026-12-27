"""Plano técnico acotado de un sólido de build123d (mm): PDF A3 para leer y DXF 1:1 para el taller."""
import datetime
import math
from pathlib import Path

import build123d as cad
import ezdxf

HOJA, MARCO, CAJETIN = (420, 297), 10, 32  # A3 apaisado
ESCALAS = (50, 20, 10, 5, 2, 1, .5, .2, .1, .05, .02, .01, .005, .002, .001)
VISTAS = {  # nombre: (hacia el observador, arriba); disposición del tercer diedro
    "FRENTE": ((0, -1, 0), (0, 0, 1)), "ARRIBA": ((0, 0, 1), (0, 1, 0)), "DERECHA": ((1, 0, 0), (0, 0, 1)),
}
PASO, MAX_COTAS = 8, 6


def _num(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _planas(solido, hacia, arriba):
    """Aristas (visibles, ocultas) proyectadas, como listas de puntos 2D."""
    lejos = 100 * solido.bounding_box().diagonal
    salida = solido.drawing_view(tuple(lejos * c for c in hacia), arriba, (0, 0, 0))
    return [[[(q.X, q.Y) for q in (a.position_at(t / n) for t in range(n + 1))]
             for a in grupo for n in [1 if a.geom_type == cad.GeomType.LINE else 48]] for grupo in salida]


def _cilindros(solido):
    """([(centro, eje, radio, largo, es_agujero, pasante)], radios de los redondeos parciales)."""
    grupos, parciales = {}, set()
    for c in solido.faces().filter_by(cad.GeomType.CYLINDER):
        eje, d = c.axis_of_rotation, c.axis_of_rotation.direction
        if max(d.X, d.Y, d.Z) < 0.5:
            d = d * -1
        base = eje.position - d * eje.position.dot(d)
        q = c.position_at(.5, .5)
        hueco = c.normal_at(.5, .5).dot(q - (base + d * q.dot(d))) < 0
        clave = (*(round(x, 3) for x in (*base, *d, c.radius)), hueco)
        tramo = [v.center().dot(d) for v in c.vertices()]
        grupos.setdefault(clave, [base, d, c.radius, hueco, []])[4].append((min(tramo), max(tramo), c.area))
    salida = []
    for base, d, r, hueco, tramos in grupos.values():
        a, b = min(t[0] for t in tramos), max(t[1] for t in tramos)
        if sum(t[2] for t in tramos) < 0.6 * 2 * math.pi * r * (b - a):  # 0,6: tolera cruces con otros huecos
            parciales.add(round(r, 2))
            continue
        eps = max(1e-3, (b - a) * 1e-3)
        # se mira junto a la pared y no en el eje: el fondo de un agujero escalonado es un anillo
        u = d.cross(cad.Vector(1, 0, 0) if abs(d.X) < 0.9 else cad.Vector(0, 1, 0)).normalized()
        v = d.cross(u)
        pared = [(u * math.cos(t) + v * math.sin(t)) * r * 0.98 for t in (math.tau * i / 8 for i in range(8))]
        tapado = any(s.is_inside(base + d * z + q) for z in (a - eps, b + eps) for q in pared for s in solido.solids())
        salida.append((base + d * ((a + b) / 2), d, r, b - a, hueco, not tapado))
    return salida, sorted(parciales)


class _Lienzo:
    """Guarda líneas y textos en mm de papel y los escribe en PDF y DXF."""

    def __init__(self):
        self.lineas, self.textos, self.flechas = [], [], []

    def linea(self, puntos, capa):
        self.lineas.append((puntos, capa))

    def texto(self, x, y, s, alto=3.0, giro=0, centrado=True):
        if centrado:  # ancho medio de Helvetica
            ancho = len(s) * alto * 0.52 / 2
            x, y = (x - ancho, y) if not giro else (x, y - ancho)
        self.textos.append((x, y, s, alto, giro))

    def flecha(self, x, y, dx, dy):
        self.flechas.append([(x, y), (x - 2.5 * dx - .5 * dy, y - 2.5 * dy + .5 * dx), (x - 2.5 * dx + .5 * dy, y - 2.5 * dy - .5 * dx)])

    def cota(self, a, b, fijo, desde, vertical, valor):
        """Cota entre a y b situada en la coordenada `fijo`, con líneas auxiliares desde `desde`."""
        g = (lambda u, v: (v, u)) if vertical else (lambda u, v: (u, v))
        for u, d in ((a, desde[0]), (b, desde[1])):
            self.linea([g(u, d - 1), g(u, fijo - 1.5)], "COTA")
        self.linea([g(a, fijo), g(b, fijo)], "COTA")
        dentro = 1 if b - a > 7 else -1
        self.flecha(*g(a, fijo), *g(-dentro, 0))
        self.flecha(*g(b, fijo), *g(dentro, 0))
        s = _num(valor)
        if b - a > len(s) * 1.6 + 2:
            self.texto(*g((a + b) / 2, fijo - 1 if vertical else fijo + 1), s, giro=90 if vertical else 0)
        else:  # no cabe: al otro lado de la segunda flecha
            self.texto(*g(b + 3, fijo - 1 if vertical else fijo + 1), s, giro=90 if vertical else 0, centrado=False)

    def pdf(self, ruta):
        k = 72 / 25.4
        s = ["0 G 0 g 1 J 1 j"]
        grosor = {"VISIBLE": .5, "OCULTA": .25, "COTA": .18, "MARCO": .5}
        for puntos, capa in self.lineas:
            s.append(f"{grosor[capa] * k:.3f} w {'[4 2.5] 0 d' if capa == 'OCULTA' else '[] 0 d'}")
            s.append(" ".join(f"{x * k:.2f} {y * k:.2f} {'l' if i else 'm'}" for i, (x, y) in enumerate(puntos)) + " S")
        for t in self.flechas:
            s.append(" ".join(f"{x * k:.2f} {y * k:.2f} {'l' if i else 'm'}" for i, (x, y) in enumerate(t)) + " f")
        for x, y, texto, alto, giro in self.textos:
            c, n = math.cos(math.radians(giro)), math.sin(math.radians(giro))
            limpio = texto.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")
            s.append(f"BT /F1 {alto * k * 1.35:.2f} Tf {c:.4f} {n:.4f} {-n:.4f} {c:.4f} {x * k:.2f} {y * k:.2f} Tm ({limpio}) Tj ET")
        flujo = "\n".join(s).encode("cp1252", "replace")
        objetos = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
                   f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 {HOJA[0] * k:.2f} {HOJA[1] * k:.2f}]/Contents 4 0 R"
                   "/Resources<</Font<</F1 5 0 R>>>>>>".encode(),
                   b"<</Length %d>>stream\n%s\nendstream" % (len(flujo), flujo),
                   b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>"]
        datos, indice = b"%PDF-1.4\n", []
        for i, o in enumerate(objetos, 1):
            indice.append(len(datos))
            datos += b"%d 0 obj\n%s\nendobj\n" % (i, o)
        tabla = len(datos)
        datos += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % i for i in indice)
        Path(ruta).write_bytes(datos + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % tabla)

    def dxf(self, ruta, escala):
        """Dividido por la escala: lo que se mida o corte sobre el DXF está en mm reales."""
        f = 1 / escala
        doc = ezdxf.new(setup=True, units=ezdxf.units.MM)
        doc.header["$LTSCALE"] = f * 5
        for capa, tipo in (("VISIBLE", "CONTINUOUS"), ("OCULTA", "DASHED"), ("COTA", "CONTINUOUS"), ("MARCO", "CONTINUOUS")):
            doc.layers.add(capa, linetype=tipo)
        m = doc.modelspace()
        for puntos, capa in self.lineas:
            m.add_lwpolyline([(x * f, y * f) for x, y in puntos], dxfattribs={"layer": capa})
        for t in self.flechas:
            m.add_solid([(x * f, y * f) for x, y in t], dxfattribs={"layer": "COTA"})
        for x, y, s, alto, giro in self.textos:
            m.add_text(s, height=alto * f, rotation=giro, dxfattribs={"layer": "COTA", "insert": (x * f, y * f)})
        doc.saveas(ruta)


def plano(ruta, solido, titulo, material="", nota=""):
    """Escribe `ruta`.pdf y `ruta`.dxf: tres vistas, isométrica, medidas totales, y diámetro y posición de agujeros.

    También acota los escalones. Devuelve avisos, que salen además en la hoja, de lo que quedó sin medida ([] = nada).
    No pone tolerancias ni acabados; una persona del taller debe revisarlo antes de fabricar.
    """
    if not solido.is_valid or solido.volume <= 0:
        raise ValueError(f"{titulo}: sólido inválido")
    caja = solido.bounding_box()
    solido = cad.Pos(*(-c for c in caja.center())) * solido
    ancho, fondo, alto = caja.size
    avisos, (cilindros, redondeos), vistas = [], _cilindros(solido), {}
    caras = solido.faces()
    planas = [(c.center(), c.normal_at()) for c in caras.filter_by(cad.GeomType.PLANE)]
    acotados = 0
    for nombre, (hacia, arriba) in VISTAS.items():
        n, v = cad.Vector(*hacia), cad.Vector(*arriba)
        u = v.cross(n)
        tam = {"FRENTE": (ancho, alto), "ARRIBA": (ancho, fondo), "DERECHA": (fondo, alto)}[nombre]
        propios = [(c[0].dot(u), c[0].dot(v), *c[2:]) for c in cilindros if abs(c[1].dot(n)) > 0.9999]
        acotados += len(propios)
        cotas = []
        for eje in (0, 1):
            medidas = {}  # un hueco centrado en eje exterior también lleva posición
            for c in propios:
                medidas.setdefault(round(c[eje] + tam[eje] / 2, 2), c)
            # escalones: cada plano perpendicular a este eje; las alturas y anchos solo en FRENTE, el fondo en ARRIBA
            if nombre == "FRENTE" or (nombre == "ARRIBA" and eje == 1):
                for centro, normal in planas:
                    valor = round(centro.dot((u, v)[eje]) + tam[eje] / 2, 2)
                    if abs(normal.dot((u, v)[eje])) > 0.9999 and 0.01 < valor < tam[eje] - 0.01:
                        medidas.setdefault(valor, (-tam[0] / 2, -tam[1] / 2))
            orden = sorted(medidas.items())
            if len(orden) > MAX_COTAS:
                avisos.append(f"{nombre}: {len(orden) - MAX_COTAS} posiciones en {'XY'[eje]} sin acotar")
            cotas.append(orden[:MAX_COTAS])
        etiquetas = {}
        for c in propios:
            _, _, r, largo, hueco, pasante = c
            s = f"Ø{_num(2 * r)}" + ("" if not hueco else " PASANTE" if pasante else f" PROF. {_num(largo)}")
            etiquetas.setdefault(s, []).append(c)
        vistas[nombre] = (tam, _planas(solido, hacia, arriba), cotas, etiquetas)
    if acotados < len(cilindros):
        avisos.append(f"{len(cilindros) - acotados} cilindros inclinados sin acotar")
    if redondeos:
        avisos.append("Redondeos sin acotar: R" + ", R".join(_num(r) for r in redondeos))
    ejes = [cad.Vector(*q) for q in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
    raras = sum(max(abs(n.dot(q)) for q in ejes) < 0.9999 for _, n in planas) + len(caras) - len(planas) - len(
        caras.filter_by(cad.GeomType.CYLINDER))
    if raras:
        avisos.append(f"{raras} caras inclinadas o curvas sin acotar")

    margen = lambda n, eje: PASO * (len(vistas[n][2][eje]) + 1) + 8
    izq = max(margen("FRENTE", 1), margen("ARRIBA", 1))
    medio, der = 38 + margen("DERECHA", 1), 38
    abajo, entre = max(margen("FRENTE", 0), margen("DERECHA", 0)), margen("ARRIBA", 0) + 6
    libre_x = HOJA[0] - 2 * MARCO - izq - medio - der
    libre_y = HOJA[1] - 2 * MARCO - CAJETIN - abajo - entre - 8
    escala = next((k for k in ESCALAS if (ancho + fondo) * k <= libre_x and (fondo + alto) * k <= libre_y), None)
    if escala is None:
        raise ValueError("La pieza no cabe en A3 ni a 1:1000; ¿está en milímetros?")

    z = _Lienzo()
    x0, y0 = MARCO + izq, MARCO + CAJETIN + abajo
    x1, y1 = x0 + ancho * escala + medio, y0 + alto * escala + entre
    for nombre, (px, py) in {"FRENTE": (x0, y0), "ARRIBA": (x0, y1), "DERECHA": (x1, y0)}.items():
        tam, (visibles, ocultas), cotas, etiquetas = vistas[nombre]
        w, h = tam[0] * escala, tam[1] * escala
        cx, cy = px + w / 2, py + h / 2
        for grupo, capa in ((ocultas, "OCULTA"), (visibles, "VISIBLE")):
            for puntos in grupo:
                z.linea([(cx + a * escala, cy + b * escala) for a, b in puntos], capa)
        z.texto(cx, py + h + 3, nombre, 3.2)
        for i, (valor, c) in enumerate(cotas[0], 1):
            z.cota(px, px + valor * escala, py - i * PASO, (py, cy + c[1] * escala), False, valor)
        for i, (valor, c) in enumerate(cotas[1], 1):
            z.cota(py, py + valor * escala, px - i * PASO, (px, cx + c[0] * escala), True, valor)
        if nombre == "FRENTE":
            z.cota(px, px + w, py - PASO * (len(cotas[0]) + 1), (py, py), False, ancho)
            z.cota(py, py + h, px - PASO * (len(cotas[1]) + 1), (px, px), True, alto)
        if nombre == "ARRIBA":
            z.cota(py, py + h, px - PASO * (len(cotas[1]) + 1), (px, px), True, fondo)
        filas = sorted(etiquetas.items(), key=lambda t: -max(c[1] for c in t[1]))
        for i, (s, iguales) in enumerate(filas):
            c = max(iguales, key=lambda c: (c[1], c[0]))  # el más alto, y de ellos el más a la derecha
            qx, qy, r = cx + c[0] * escala, cy + c[1] * escala, c[2] * escala
            tx, ty = px + w + 5, py + h - 1 - i * 6
            largo = math.hypot(tx - qx, ty - qy)
            dx, dy = (tx - qx) / largo, (ty - qy) / largo
            z.linea([(qx + r * dx, qy + r * dy), (tx, ty), (tx + 2, ty)], "COTA")
            z.flecha(qx + r * dx, qy + r * dy, -dx, -dy)
            z.texto(tx + 3, ty - 1, (f"{len(iguales)}× " if len(iguales) > 1 else "") + s, 2.6, centrado=False)

    # isométrica en el hueco de arriba a la derecha
    visibles, _ = _planas(solido, (1, -1, 1), (0, 0, 1))
    xs, ys = zip(*(q for l in visibles for q in l))
    ix0, ix1, iy0, iy1 = x0 + ancho * escala + 42, HOJA[0] - MARCO - 6, y0 + alto * escala + 16, HOJA[1] - MARCO - 10
    k = min((ix1 - ix0) / (max(xs) - min(xs)), (iy1 - iy0) / (max(ys) - min(ys)), escala)
    mx, my = (ix0 + ix1) / 2 - k * (max(xs) + min(xs)) / 2, (iy0 + iy1) / 2 - k * (max(ys) + min(ys)) / 2
    for l in visibles:
        z.linea([(mx + a * k, my + b * k) for a, b in l], "VISIBLE")
    z.texto((ix0 + ix1) / 2, (iy0 + iy1) / 2 + k * (max(ys) - min(ys)) / 2 + 3, "ISOMÉTRICA (SIN ESCALA)", 3.2)

    # marco y cajetín
    a, b, c, d = MARCO, MARCO, HOJA[0] - MARCO, HOJA[1] - MARCO
    z.linea([(a, b), (c, b), (c, d), (a, d), (a, b)], "MARCO")
    z.linea([(a, b + CAJETIN), (c, b + CAJETIN)], "MARCO")
    z.linea([(c - 150, b), (c - 150, b + CAJETIN)], "MARCO")
    z.texto(a + 5, b + 20, titulo, 6, centrado=False)
    z.texto(a + 5, b + 11, f"Material: {material or 'sin definir'}", 3.2, centrado=False)
    z.texto(a + 5, b + 4, nota or "Sin tolerancias ni acabados: revisar antes de fabricar", 3.2, centrado=False)
    rotulo = f"{_num(escala)}:1" if escala >= 1 else f"1:{_num(1 / escala)}"
    for i, s in enumerate((f"Escala {rotulo} en A3", "Medidas en milímetros · tercer diedro",
                           f"Volumen {solido.volume / 1000:.1f} cm³", f"Fecha {datetime.date.today():%d/%m/%Y}")):
        z.texto(c - 145, b + 25 - i * 6.5, s, 3.2, centrado=False)
    for i, s in enumerate(avisos[:6]):
        z.texto(c - 72, b + 26 - i * 4.4, s, 2.2, centrado=False)

    ruta = Path(ruta).resolve().with_suffix("")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    z.pdf(ruta.with_suffix(".pdf"))
    z.dxf(ruta.with_suffix(".dxf"), escala)
    return avisos
