"""Motor 6G72 DOHC completo: junta todas las piezas y saca los renders.

Uso: python completo_6g72.py [carpeta] [muestras] [vista ...]
Con `VISTAS[n] = (dirección, piezas que encuadra, piezas ocultas)`; los nombres valen por su principio.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cola_6g72
import cubiertas_6g72
import culata_6g72 as cu
import exterior_6g72
import frente_6g72
import motor_6g72_fundido as b
import poleas_6g72
import remates_6g72
import tren_6g72

TAPAS = ("tapa_correa", "sello_correa", "chapa_correa", "tornillos_tapas_correa")      # el usuario pidió verlo sin las tapas de plástico
VISTAS = {"delante": ((-1.0, -0.62, 0.42), (), ()), "detras": ((1.0, 0.72, 0.5), (), ()), "correa": ((-1.0, 0.3, 0.32), (), ()), "arriba": ((-0.35, 0.55, 1.0), (), ()), "izquierda": ((-0.25, -1.0, 0.32), (), ()),
          "derecha": ((0.2, 1.0, 0.35), (), ()), "admision": ((-0.55, 0.5, 0.75), ("multiple_inferior", "inyectores"), ("pleno", "rotulo", "tapa_pleno", "tirante", "tornillos_exterior", "cables", "cuerpo_mar", "mariposa", "resorte", "sensor_mar", "junta_mar")),
          "mariposa": ((1.0, 0.45, 0.45), ("cuerpo_mariposa", "caja_ralenti", "motor_ralenti", "sensor_mariposa", "tapon_agua", "bobina"), ()), "termostato": ((1.0, 0.1, 0.25), ("caja_termostato", "tapa_termostato", "cuello_agua"), ()),
          "escape": ((-0.35, 1.0, 0.32), ("escape", "varilla"), ("protector", "escape_2")), "embrague": ((1.0, -0.35, 0.2), ("tapa_embrague", "volante"), ()),
          "rotulo": ((-0.1, 0.9, 1.0), ("rotulo_pleno",), ())}


def piezas(paso=1.3):
    p, propio = dict(b.piezas(paso)), {n: ("mate", "#4a4541", 0.6) for n in ("bloque*", "bancada*", "soporte_sensor*")}
    propio.update({n: ("acero", "#a19d95", 0.4) for n in ("bloque", "bancada", "soporte_sensor")})
    for l in (-1, 1):
        for n, (m, crudos) in cu.piezas(paso, -l).items():
            p[f"{n}_b{l}"] = (cu.montar(m, l), crudos)
            propio.update({f"{n}_b{l}{k}": cu.MATERIAL[n + k] for k in ("", "*") if n + k in cu.MATERIAL})
        propio.update({f"culata_b{l}": ("acero", "#b4b2ad", 0.4), f"culata_b{l}*": ("mate", "#a9a9a6", 0.5)})
    for m in (tren_6g72, cola_6g72, poleas_6g72, frente_6g72, cubiertas_6g72, exterior_6g72, remates_6g72):
        nuevas = m.piezas()
        assert not set(nuevas) & set(p), (m.__name__, set(nuevas) & set(p))
        p.update(nuevas)
        propio.update(m.MATERIAL)
    return p, propio


def main(carpeta="salida/completo_6g72", muestras=128, *vistas):
    import estudio3d as e
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    p, propio = piezas()
    print(len(p), "piezas,", sum(m.num_tri() for m, _ in p.values()), "triángulos", flush=True)
    o = b.escena(p, propio=propio)
    e.estudio(fondo="#8d9096", tema="metal", intensidad=1.9)
    for n in vistas or VISTAS:
        hacia, encuadre, fuera = VISTAS[n]
        for k, x in o.items():
            x.hide_render = k.startswith(TAPAS + fuera)
        foco = [x for k, x in o.items() if not x.hide_render and (not encuadre or k.startswith(encuadre))]
        e.camara(hacia, foco, lente=75, aire=0.93 if encuadre else 0.74, tam=(2000, 1500) if int(muestras) > 20 else (1000, 750))
        print(n, e.revisar(e.render(carpeta / f"{n}.png", int(muestras))), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
