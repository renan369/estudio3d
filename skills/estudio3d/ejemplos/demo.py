"""Una muestra por área: producto, animación, videojuego y pieza CAD."""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import bpy
import build123d as cad
import estudio3d as e

OUT = Path.cwd() / "salida"


def producto():
    """Producto: perfume"""
    e.nueva()
    ambar = e.material("vidrio", "#ffb56b")
    e.torno("frasco", [(0, 0), (.44, 0), (.5, .05), (.5, .8), (.46, .92), (.2, 1.02), (.17, 1.06), (.17, 1.18),
                       (.13, 1.18), (.13, 1.04), (.42, .88), (.45, .78), (.45, .1), (.4, .07), (0, .07)], ambar)
    oro = e.material("metal_cepillado", "#d9a441")
    e.cilindro("cuello", .2, .1, oro, (0, 0, 1.2), bisel=.01)
    e.cilindro("tapa", .24, .42, e.material("plastico", "#151518"), (0, 0, 1.46), bisel=.03)
    e.texto("marca", "AURA", .24, .03, oro, (0, -.515, .42))
    e.esfera("perla1", .16, e.material("pintura_auto", "#b3202a"), (.8, -.25, .16))
    e.esfera("perla2", .1, oro, (.62, -.62, .1))
    e.estudio("#c9a58c", contraluz="#ffd9b0")
    e.camara((-.25, -1, .22), desenfoque=4, tam=(1280, 960))
    e.render(OUT / "producto.png", 192)


def pieza():
    """Pieza CAD: soporte en L para tornillos M5, en mm"""
    s = cad.Box(60, 40, 6) + cad.Pos(-27, 0, 22) * cad.Box(6, 40, 50)
    s = cad.fillet(s.edges().filter_by(cad.Axis.Y).group_by(lambda k: round((k.center() - cad.Vector(-24, 0, 3)).length, 3))[0], 8)
    for x, y in ((-2, 11), (-2, -11), (19, 11), (19, -11)):
        s -= cad.Pos(x, y, 0) * cad.Cylinder(2.75, 20)
    s -= cad.Pos(-27, 0, 32) * cad.Rot(0, 90, 0) * cad.Cylinder(8, 20)
    e.nueva()
    p = e.pieza("soporte_m5", s, e.material("metal", "#aeb6bf"), carpeta=OUT)
    e.estudio("#39424e")
    e.camara((.8, -1, .7), tam=(1280, 960))
    e.render(OUT / "pieza.png", 96)


def juego():
    """Videojuego: cofre de pocos polígonos"""
    e.nueva()
    madera, hierro = e.material("mate", "#8a5a33"), e.material("metal", "#6f7680", Roughness=.45)
    cofre = [e.caja("base", (1.2, .8, .6), madera, (0, 0, .3)),
             e.cilindro("tapa", .4, 1.23, madera, (0, 0, .6), (0, 90, 0), lados=12)]
    cofre += [e.cilindro(f"aro{i}", .425, .1, hierro, (x, 0, .6), (0, 90, 0), lados=12, bisel=.01)
              for i, x in enumerate((-.45, .45))]
    cofre += [e.caja(f"banda{i}", (.1, .85, .6), hierro, (x, 0, .305), bisel=.01) for i, x in enumerate((-.45, .45))]
    cofre += [e.caja("cerradura", (.2, .08, .26), e.material("metal", "#e0b040"), (0, -.42, .58))]
    print("triángulos GLB:", e.exportar_juego(OUT / "cofre.glb", cofre, 2500))
    e.estudio("#5b7f8c")
    e.camara(tam=(1280, 960))
    e.render(OUT / "juego.png", 96)


def animacion():
    """Animación con física: bolas que caen sobre una pirámide de cajas"""
    e.nueva()
    tonos = ["#e4572e", "#f3a712", "#2e86ab", "#6ab187"]
    piezas = [e.caja(f"c{f}{i}", (.38, .38, .38), e.material("plastico", tonos[f]), ((i - (3 - f) / 2) * .4, 0, .191 + f * .382))
              for f in range(4) for i in range(4 - f)]
    bola = e.esfera("bola", .35, e.material("metal", "#dddddd"), (-.5, -2.2, 1.4))
    e.estudio("#e9e4da")
    e.camara((-.7, -1, .5), aire=.95, tam=(960, 540))
    e.fisica(bpy.data.objects["Fondo"], activo=False)
    for o in piezas:
        e.fisica(o, masa=.2)
    e.fisica(bola, masa=6)
    bola.rigid_body.kinematic = True  # animada hasta el cuadro 14; después la mueve la física
    e.animar(bola, "location", {1: (-.5, -2.2, 1.4), 14: (-.1, -.7, .8)}, "LINEAR")
    bola.rigid_body.keyframe_insert("kinematic", frame=13)
    bola.rigid_body.kinematic = False
    bola.rigid_body.keyframe_insert("kinematic", frame=14)
    e.video(OUT / "animacion.mp4", 72, muestras=16)


for nombre in sys.argv[1:] or ["producto", "pieza", "juego", "animacion"]:
    globals()[nombre]()
