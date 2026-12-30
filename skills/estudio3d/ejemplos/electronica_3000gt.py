"""El 3000GT SL 1994 con electrónica actual, menos cable y las mismas luces. Computadora Haltech Nexus S3 con acelerador electrónico y una bobina por cilindro; cuatro módulos de corriente
PD16 en vez de fusibles, relés y ETACS; dos módulos de puente H en cada puerta y otro para las compuertas del aire; pantalla uC-10, teclado CAN, radio con pantalla, dos cámaras, arranque
con botón, llantas y GPS sin tablero de por medio, y batería de litio. Las lámparas, los motores y los sensores que quedan siguen donde estaban y con su enchufe de fábrica.

De ficha oficial: medidas y patas del PD16 (guía rápida HT-198000 y plano HT-188000 rev. 1.4), patas y colores de la Nexus S3 (guía HT-182200), medidas de la uC-10, del radio Sony XAV-AX4000,
del puente H de ECUMaster (manual rev. 1.2: 94 × 62,6 × 30,7 mm, 24 patas), del receptor de llantas Haltech TMS-4 (103,8 × 80,7 × 36,8 mm) y del cuerpo Bosch de 74 mm (hoja HT-011802: tornillos a 70 × 70 mm).
De tienda: teclado, batería Antigravity AG-35 y amplificador Alpine KTA-450. Haltech admite hasta cuatro PD16 por red. Estimados: el sitio de cada aparato, el recorrido de los cables nuevos,
el tamaño del arranque sin llave, de las centrales CAN, de las cajas de fusibles, del GPS, de las cámaras, del pedal y de las bobinas; los enchufes del radio, el arranque y el amplificador, y las corrientes marcadas `est`.
Por confirmar con las marcas: que los puentes H de ECUMaster y la red de Haltech se entiendan (los dos admiten mensajes CAN a medida) y la brida del cuerpo Bosch en el pleno del 6G72.
Se quitan: suspensión electrónica (van coilovers), crucero de vacío (pasa al acelerador electrónico), panel y computadora del aire (pasan al teclado: ya no es automático), antena con motor, llave de contacto,
medidor de aire, transistor y bobinas de fábrica y los relojes. Siguen de fábrica: frenos ABS, bolsas de aire, asiento y cinturones.

    ~/.venv3d/bin/python electronica_3000gt.py SALIDA [muestras] [vista ...]     # vistas: general, atras, vano, tablero, maletero y f0, f1... (una por función); con 0 muestras, solo comprueba
    ~/.venv3d/bin/python electronica_3000gt.py SALIDA 3d                         # diseño de 3D Builds en SALIDA/project
"""
import funciones_3000gt as f  # carga bpy antes que nada
import build123d as cad

m = f.m
MOTOR = "Motor, inyección y encendido"      # nombre que `funciones_3000gt` espera

# salida de cada PD16: (qué alimenta, amperes, de dónde sale el dato, enchufes). Lámparas: 9006, 9005, H3, 3496, 2057, 1156 y 168, su consumo nominal; «fusible»: el de fábrica de ese circuito
SALIDAS = {
    "P1": {"8A1": ("Luz baja izquierda", 4.3, "lámpara", "A-41"), "8A2": ("Luz baja derecha", 4.3, "lámpara", "A-61"), "8A3": ("Luz alta izquierda", 5.1, "lámpara", "A-76"), "8A4": ("Luz alta derecha", 5.1, "lámpara", "A-77"),
           "8A5": ("Posición delantera", 1.2, "lámpara", "A-39 A-62"), "8A6": ("Direccional delantera izquierda", 2.3, "lámpara", "A-39"), "8A7": ("Direccional delantera derecha", 2.3, "lámpara", "A-62"),
           "8A8": ("Bocina 1", 5, "fusible 10 A entre dos", "A-47 A-48"), "8A9": ("Bocina 2", 5, "fusible 10 A entre dos", "A-49 A-50"), "8A10": ("Embrague del compresor", 4, "est", "B-20"),
           "HB1": ("Lavaparabrisas", 4, "est", "A-19"), "HB2": ("Luz del capó", .6, "est", "A-73"),
           "25A1": ("Ventilador del radiador", 20, "est", "A-55"), "25A2": ("Ventilador del condensador", 20, "fusible", "A-45 A-46"), "25A3": ("Antinieblas", 9.2, "lámpara", "A-43 A-58"), "25A4": ("Solenoide del arranque", 15, "est", "B-24")},
    "P2": {"8A1": ("Computadora Nexus S3", 5, "est", "S3-A"), "8A2": ("Sensores de 12 V", 2, "est", "B-34 B-40 B-41"), "8A3": ("Módulo de las compuertas del aire", 4, "est", "CL"), "8A4": ("Purga de vapores", 1, "est", "A-20"), "8A5": ("Mando del soplador", 1, "est", "C-23"),
           "HB1": ("Compuerta de entrada de aire", 3, "est", "C-28"), "HB2": ("La vuelta de la misma corriente", 0, "est", "C-28"),
           "25A1": ("Inyectores y bobinas", 18, "est", "B-07 BO1 BO2 BO3 BO4 BO5 BO6"), "25A2": ("Limpiaparabrisas, lento", 15, "fusible", "A-15"), "25A3": ("Puerta derecha", 20, "est", "PD1 PD2"), "25A4": ("Limpiaparabrisas, rápido", 15, "fusible", "A-15")},
    "P3": {"8A1": ("Techo y pies", 3, "est", "E-05 E-02 E-07 C-35 C-67"), "8A2": ("Carga inalámbrica", 3, "est", "QI"), "8A3": ("Radio", 6, "est", "RAD"), "8A7": ("Solenoides de los cinturones", 5, "est", "E-14 E-20"),
           "8A8": ("Luces del tablero", 1, "est", "D-11 D-17 D-20"), "8A9": ("Arranque sin llave", 5, "est", "AL1"),
           "25A1": ("Puerta izquierda", 20, "est", "PI1 PI2"), "25A2": ("Asiento eléctrico", 20, "est", "E-27"), "25A3": ("Encendedor y toma", 15, "fusible", "D-18 D-30"), "25A4": ("Amplificador", 20, "fusible", "AMP")},
    "P4": {"8A1": ("Posición trasera y matrícula", 2.6, "lámpara", "F-10 F-30 F-17 F-21"), "8A2": ("Freno izquierdo", 4.2, "lámpara", "F-30"), "8A3": ("Freno derecho", 4.2, "lámpara", "F-10"), "8A4": ("Tercera luz de freno", 2.1, "lámpara", "F-04"),
           "8A5": ("Direccional trasera izquierda", 2.1, "lámpara", "F-30"), "8A6": ("Direccional trasera derecha", 2.1, "lámpara", "F-10"), "8A7": ("Marcha atrás", 4.2, "lámpara", "F-11 F-25"), "8A8": ("Luz del maletero", .8, "est", "F-08"),
           "8A9": ("Limpialuneta", 5, "est", "F-03"), "8A10": ("Cerradura del portón", 8, "est", "F-23"), "HB1": ("Lavaluneta", 4, "est", "F-15"),
           "25A1": ("Bomba de gasolina", 10, "est", "F-16")},
}
ENTRADAS = {    # lo que cada módulo lee, hasta ocho; van en este orden: SPI 1 a 4 y AVI 1 a 4
    "P1": "A-66", "P2": "C-11 C-11 C-11 C-11 B-25 A-35 E-21 E-15", "P3": "C-10 C-10 C-10 C-10 C-10 VO3 C-61 C-64", "P4": "F-24 - - - F-16",      # el nivel del tanque, en AVI 1: la única con la resistencia que pide el flotador
}
PATA = dict(zip("HB1 HB2 8A1 8A2 8A3 8A4 8A5 8A6 8A7 8A8 8A9 8A10".split(), "1:BR-Y 2:BR-L 3:.85P-R 4:.85P-BR 5:.85P-B 6:.85P-O 7:.85P-Y 8:.85P-G 9:.85P-V 10:.85P-L 17:.85P-GR 18:.85P-W".split())) | \
    dict(zip(("25A1", "25A2", "25A3", "25A4"), "1:5R-L 2:5R-Y 3:5R-O 4:5R-G".split()))
LEE = "14:.3GR-BR 15:.3GR-R 16:.3GR-O 19:.3GR-Y 20:.3W 21:.3W-Y 27:.3W-GR 28:.3W-V".split()
CAN4 = "2/2 1:P 2:B 3:W 4:L"

# los de fábrica que ya no hacen falta: uniones entre arneses, bloque de conexiones, relés, ETACS, relojes y pruebas
UNIONES = "A-67 B-30 C-01 C-02 C-14 C-15 C-29 C-30 C-31 C-32 C-33 C-34 C-36 C-89 D-06 D-15 D-16 D-22 D-41 D-42 D-43 D-44 D-45 F-19 F-20"
FUERA = "C-68 C-69 C-70 C-71 C-76 C-77 C-78 C-80 C-81 C-82 C-83 A-16 A-17 A-18 A-36 A-37 C-12 C-40 C-44 C-52 C-53 C-54 C-56 C-66 C-72 C-73 C-74 C-79 D-01 D-03 D-04 D-05 D-08 D-09 D-36 D-37 D-40 D-47 E-17 E-18 E-30 E-31 E-37 E-38 F-40 DIN"
# lo que se quita para llevar menos cable: suspensión, crucero, alarma y llave, mandos del volante y antena, panel del aire, encendido y mariposa de fábrica, avisos del cinturón y mando de los espejos
FUERA += " A-13 A-25 C-60 E-28 F-07 F-13 F-32 F-12 C-37 A-28 C-63 C-84 D-32 VO2 A-26 A-27 C-58 C-59 VO1 F-31 C-49 C-50 C-51 C-16 C-17 C-27 C-43 F-01 B-14 B-15 B-21 B-22 B-05 B-35 B-37 B-01 C-08 C-09 D-33 D-39 ANT"
MOTOR_FUERA = ("cables_bujia", "capuchones", "bobina", "soporte_bobina", "transistor", "pletina_transistor", "cuerpo_mariposa", "mariposa", "disco_mariposa", "resorte_mariposa", "sensor_mariposa", "tornillos_mariposa",
               "caja_ralenti", "junta_ralenti", "motor_ralenti", "mangueras_mariposa", "cable_acelerador", "alma_acelerador", "soporte_acelerador")
CAMBIA = {"B-29": ("IAT", "Temperatura del aire de admisión", 2), "B-36": ("B-36", "Presión de aceite, a la computadora", 3), "E-27": ("E-27", "Asiento eléctrico, un solo cable", 2),
          "E-32": ("E-32", "Puerta izquierda, seis cables", 6), "E-01": ("E-01", "Puerta derecha, seis cables", 6), "C-55": ("LSU", "Sonda Bosch LSU 4.9 de banda ancha", 6), "C-65": ("AL1", "Arranque sin llave", 12), "E-39": ("AMP", "Amplificador", 16)}
NUEVOS = f"""
S3-A 9/8/8/9 1:.85L 2:.85L-B 3:.85L-BR 4:.85L-R 5:.85L-O 6:.85L-Y 9:V-B 10:1.25B 11:1.25B 12:V-BR 13:P 14:V-R 15:V-O 18:1.25R 19:1.25BR-B 20:1.25BR-R 21:BR-G 22:BR-P 23:W 24:L 25:1.25R 26:B-R 27:Y-B 28:Y-R 29:Y-O 30:Y-G 31:Y-BR 32:Y-L
S3-C 9/8/8/9 1:Y 2:G 3:Y 4:G 5:GR-BR 6:GR-R 7:GR-O 10:W 11:W-Y 12:W-GR 13:W-V 14:W-G 15:W-O 16:W-B 17:W-BR 23:W 25:O 26:B-W 29:GR 30:Y 31:R 32:B 33:W 34:G
LSU 3/3 1:GR 2:Y 3:R 4:B 5:W 6:G
UC 9/8/8/9 1:P 2:B 5:.3W 6:.3W-Y 7:.3W-GR 8:.3W-V 9:.3W-G 10:.3W-O 11:.3W-B 14:O 15:B-W 20:Y 21:B
CAM 4 1:Y 2:B 3:R 4:B
RAD 8/8 1:Y 2:R 3:B 4:L 5:W 6:W-B 7:GR 8:GR-B 9:G 10:G-B 11:V 12:V-B 13:BR 14:P
AMP 8/8 1:3R 2:3B 3:L 5:W 6:W-B 7:GR 8:GR-B 9:.85G 10:.85G-B 11:.85V 12:.85V-B 13:.85W 14:.85W-B 15:.85GR 16:.85GR-B
AL1 6/6 1:1.25R 2:B 3:BR 4:G 5:L 6:G-W 7:P 8:V 9:GR 10:Y
BOT 3 1:R 2:G 3:B
IAT 2 1:W-O 2:B-W
B-36 3 1:O 2:W-B 3:B-W
MAR 3/3 1:1.25BR-B 2:B-W 3:O 4:1.25BR-R 5:W 6:W-Y
PED 3/3 1:O 2:B-W 3:W-GR 4:O 5:B-W 6:W-V
GPS 4 1:R 2:B 3:GR-O
CAD 4 1:Y 2:B 3:R 4:B
QI 2 1:R 2:B
SWC 3 1:R 2:B 3:BR
E-27 2 1:3R 2:3B
E-32 3/3 1:3R-L 2:3B 3:W 4:L 5:GR 6:GR-B
E-01 3/3 1:3R-O 2:3B 3:W 4:L 5:W 6:W-B
CL 8/8/8 1:B 2:.3W 3:.3W-G 4:L-W 5:R-G 6:L-W 7:R-Y 8:1.25R 9:1.25B 10:.3W-L 11:.3Y-R 18:.3B-W 19:.3O 22:.5L 23:.5W
FU1 2/2 1:5R 2:3R-B 3:3L 4:B
FU2 2/2 1:5R 2:3R-Y 3:B 4:R
FU3 2 1:R 2:B
""" + "\n".join(f"N{i} {CAN4}" for i in range(9)) + "\n" + "\n".join(
    f"BO{i} 3 1:1.25R 2:{t} 3:1.25B" for i, t in enumerate("Y-B Y-R Y-O Y-G Y-BR Y-L".split(), 1)) + "\n" + "\n".join(
    f"{p}1 8/8/8 1:B 2:.3W 3:.3W-G 4:2G 5:2G-W 6:1.25L 7:1.25L-W 8:2R 9:2B 10:.3W-L 11:.3W-R 19:.3O 22:.5L 23:.5W\n{p}2 8/8/8 1:B 2:.3W-B 3:.3W-Y 4:G 5:G-B 6:G-Y 7:Y 8:1.25R 9:1.25B 10:.3GR 11:.3GR-B 19:.3O 22:.5L 23:.5W" for p in ("PI", "PD")) + "\n" + "\n".join(
    f"{p}-A 9/8/8/9 " + " ".join([PATA[k] for k in s if k[:2] != "25"] + [x for x, c in zip(LEE, ENTRADAS[p].split()) if c != "-"] + "11:B-W 12:O 13:P 22:B 23:W 24:L 25:P 26:R 31:B 32:B 33:B 34:B".split())
    + f"\n{p}-B 2/2 " + " ".join(PATA[k] for k in s if k[:2] == "25") for p, s in SALIDAS.items())

f.FUNCION = {
    "Corriente principal": ("#ff2b2b", "+", "− 2 3 +1 +2 +3 +4 B-17 B-18 B-23"),
    "Red CAN": ("#00e5ff", "N0", "N1 N2 N3 N4 N5 N6 N7 N8"),
    MOTOR: ("#2f7bff", "S3-A", "S3-C MAP LSU IAT MAR PED BO1 BO2 BO3 BO4 BO5 BO6 A-20 B-02 B-08 B-09 B-10 B-36 B-38 B-40 B-41 B-34"),
    "Luces de delante": ("#ffd21f", "P1-A", "A-39 A-40 A-41 A-43 A-58 A-61 A-62 A-73 A-76 A-77"),
    "Luces de atrás": ("#ff8c1a", "P4-A", "F-04 F-08 F-10 F-11 F-17 F-21 F-22 F-25 F-30"),
    "Luces de dentro": ("#fff3b0", "P3-A", "C-35 C-67 D-11 D-14 D-17 D-20 E-02 E-05 E-07"),
    "Ventiladores, bocina y arranque": ("#9ad0ff", "P1-A", "P1-B A-35 A-45 A-46 A-47 A-48 A-49 A-50 A-55 B-20 B-24"),
    "Mandos y pedales": ("#b8ff5c", "P3-A", "B-25 C-10 C-11 C-61 C-62 E-15 E-21"),
    "Vidrio, seguro y espejo izq.": ("#35d05a", "P3-B", "PI1 PI2 E-22 E-23 E-25 E-33 E-34 E-35"),
    "Vidrio, seguro y espejo der.": ("#9be38a", "P2-B", "PD1 PD2 E-03 E-06 E-08 E-09 E-10 E-11"),
    "Tomas, carga y bocina": ("#ff9d8a", "P3-A", "D-18 D-19 D-30 D-31 QI VO3"),
    "Limpiaparabrisas": ("#2fe0c8", "P2-A", "A-15 A-19 F-03 F-15"),
    "Gasolina": ("#d9b38c", "P4-A", "P4-B F-16"),
    "Pantalla, avisos, cámaras y GPS": ("#ff4fa3", "UC", "A-14 A-24 A-56 CAD CAM GPS D-28"),
    "Radio y audio": ("#6a5cff", "RAD", "AMP ANT SWC D-02 D-13 E-04 E-29 F-06 F-33"),
    "Arranque sin llave y portón": ("#c4c94a", "AL1", "BOT A-66 C-64 F-23 F-24"),
    "Luneta y soplador": ("#e0563b", "FU1", "C-23 C-38 C-39 F-02 F-05"),
    "Aire acondicionado": ("#7f9cc9", "CL", "C-21 C-22 C-28 C-42 D-12"),
    "Frenos ABS, de fábrica": ("#c25a10", "E-12", "FU2 ABS A-12 A-29 A-64 A-65 A-68 E-16 E-19 F-09"),
    "Bolsas de aire, de fábrica": ("#f4f4f0", "D-23", "FU3 A-38 A-63 C-57 C-86 D-24 D-26 VO4"),
    "Asiento y cinturones": ("#e8a0d8", "E-27", "AS1 AS2 AS3 AS4 AS5 AS6 AS7 AS8 AS9 D-21 E-14 E-20 E-24 E-26"),
    "Masas": ("#8a6a4a", None, "1 4 5 6 7 8 9 10 11"),
}
f.COMUN = "Módulos y uniones"
f.QUITA = set(UNIONES.split())
f.UNEN = {*UNIONES.split(), *"B-06 B-07 E-01 E-32 F-14 F-18 F-34 F-35".split()}
f.COMUNES = f.UNEN | {"P1-A", "P2-A", "P2-B", "P3-A", "P3-B", "P4-A"}
f.DE = {c: n for n, (_, h, cs) in f.FUNCION.items() for c in [*cs.split(), h] if c} | dict.fromkeys(f.COMUNES, f.COMUN)

CAJAS_FUERA = ("Caja de relés del vano", "Relés del aire", "Computadora", "Fusibles de enlace", "Bloque de conexiones", "Relés del tablero", "ETACS", "Radio", "Cambiador", "Amplificador", "Batería", "Módulo de la suspensión", "Módulo del aire", "Medidor de aire")
# producto: (centro, eje x del aparato, hacia dónde miran los enchufes); la tapa queda del lado de su producto vectorial
SITIO = {"P1": ((-708, 508, 592), (-1, 0, 0), (0, 1, 0)), "P2": ((262, 400, 560), (0, 1, 0), (0, 0, -1)), "P3": ((210, -580, 425), (0, 0, -1), (1, 0, 0)), "P4": ((2640, -592, 616), (-1, 0, 0), (0, 0, -1)),
         "S3": ((315, 0, 369.75), (0, -1, 0), (0, 0, 1)), "UC": ((478, -370, 748), (0, 1, 0), (0, 0, -1)), "TEC": ((492, 0, 700), (0, 1, 0), (0, 0, -1)), "RAD": ((470, 0, 395), (0, 1, 0), (0, 0, -1)),
         "BAT": ((-238, 346, 548), (1, 0, 0), (0, -1, 0)), "CL": ((400, -10, 480), (0, 1, 0), (-1, 0, 0)),
         "PI1": ((600, -755, 390), (-1, 0, 0), (0, 0, 1)), "PI2": ((720, -755, 390), (-1, 0, 0), (0, 0, 1)), "PD1": ((600, 755, 390), (1, 0, 0), (0, 0, 1)), "PD2": ((720, 755, 390), (1, 0, 0), (0, 0, 1)),
         "TMS": ((300, 240, 452), (0, 1, 0), (0, 0, 1)), "MAR": ((-210, 88, 672), (0, 0, 1), (-1, 0, 0)), "PED": ((-2, -290, 330), (0, -1, 0), (0, 0, 1)), "BOT": ((470, -170, 660), (0, 1, 0), (0, 0, -1)),
         "GPS": ((425, 250, 808), (0, 1, 0), (-1, 0, 0)), "QI": ((625, 0, 232), (0, 1, 0), (-1, 0, 0)), "MV1": ((652, -442, 722), (0, 1, 0), (0, 0, -1)), "MV2": ((652, -278, 722), (0, 1, 0), (0, 0, -1))}
# bobinas: donde el modelo del motor tiene la bujía; cada fila, inclinada 30° como su culata
BOBINAS = {f"BO{i}": (x, y, s) for i, (x, y, s) in enumerate([(-598, y, -1) for y in (-229, -121, -13)] + [(-322, y, 1) for y in (-189, -81, 27)], 1)}


def en(s, x, y, z=0):
    """Punto del coche a partir de los ejes del aparato: x a lo ancho, y hacia los enchufes con signo menos, z hacia la tapa."""
    o, a, e = map(cad.Vector, SITIO[s])
    return tuple(o + a * x - e * y + a.cross(-e) * z)


def caja(x, y, z, a, b, h, r=1.0, donde=None):
    """Caja de a × b × h centrada en x, y y apoyada en z, con los cantos de arriba y los verticales redondeados."""
    s = cad.Pos(x, y, z + h / 2) * cad.Box(a, b, h)
    v = s.edges().filter_by(cad.Axis.Z)
    s = cad.fillet(v, donde or r) if r else s
    return cad.fillet(s.edges().group_by(cad.Axis.Z)[-1], min(r, h / 3)) if r else s


def boca(x, y, z, a, h, fondo=7):
    """Marco de un enchufe en la cara de abajo del aparato (y), hueco por dentro."""
    q = cad.Pos(x, y - fondo / 2 + .5, z) * cad.Box(a, fondo + 1, h)
    q = cad.fillet(q.edges().filter_by(cad.Axis.Y), 3)
    return q - cad.Pos(x, y - fondo / 2 - 1, z) * cad.Box(a - 4, fondo, h - 4)


def letras(t, alto, x, y, z, g=.6):
    return cad.Pos(x, y, z) * cad.extrude(cad.Text(t, alto, font_style=cad.FontStyle.BOLD, align=(cad.Align.CENTER, cad.Align.CENTER)), g)


def pd16(n):
    """160 × 93,5 × 42 mm sin enchufes; agujeros de 5 a 141 mm; enchufe A de 34 vías, B de 4 y borne SurLok, donde los pone la plantilla oficial."""
    c = caja(0, 0, -21, 160, 93.5, 42, 5, 9) - cad.Pos(0, -40, 27) * cad.Box(170, 60, 16).rotate(cad.Axis.X, -14)
    for s in (-1, 1):
        c -= cad.Pos(s * 70.5, 37.5, 0) * cad.Cylinder(2.5, 60)
        c -= cad.Pos(s * 74, 12, 21) * cad.Box(14, 22, 5)
    codo = cad.Pos(0, 25, 20) * cad.Cylinder(10, 26, align=(cad.Align.CENTER, cad.Align.CENTER, cad.Align.MIN)) + cad.Pos(0, 25, 36) * cad.Rot(-90, 0, 0) * cad.Cylinder(8, 24, align=(cad.Align.CENTER, cad.Align.CENTER, cad.Align.MIN))
    leds = cad.Compound(children=[cad.Pos(-34 + 4 * i, 5, 21.6) * cad.Box(1.8, 1.8, .6) for i in range(18)])
    return [("caja", "#1d1f22", c), ("etiqueta", "#101113", caja(0, 16, 20.8, 80, 38, .8, 0)), ("enchufe A", "#26282c", boca(-16.6, -46.75, 0, 40, 27)), ("enchufe B", "#26282c", boca(36.3, -46.75, 0, 27, 27, 17)),
            ("borne SurLok", "#c4161c", codo), ("luces", "#f2b01e", leds), ("rótulo", "#f2b01e", letras(f"PD16  {n}", 9, 24, 28, 21.5))]


def nexus():
    """Medidas de `ecu_6g72`, tomadas del modelo oficial: 196 × 129,5 × 39,6 mm, agujeros de 6,8 a 174 × 62 y escalón hacia los enchufes."""
    c = caja(0, 0, -19.8, 196, 129.5, 39.6, 3, 9) - cad.Pos(0, 30, 14.5) * cad.Box(200, 80, 10.6)
    for x in (-87, 87):
        for y in (-31, 31):
            c -= cad.Pos(x, y, 0) * cad.Cylinder(3.4, 60)
    aletas = cad.Compound(children=[cad.Pos(-60 + 10 * i, 28, 10.2) * cad.Box(3, 58, 3) for i in range(13)])
    espiga = cad.Pos(-33.5, -72, 3) * cad.Rot(90, 0, 0) * (cad.Cylinder(5, 16) + cad.Pos(0, 0, 8) * cad.Cylinder(3, 12))
    return [("caja", "#25272b", c), ("aletas", "#34373c", aletas), ("enchufe A", "#1a1b1e", boca(37.85, -64.75, 2, 38, 25)), ("enchufe C", "#1a1b1e", boca(-.65, -64.75, 2, 38, 25)), ("toma de vacío", "#c9a24a", espiga), ("rótulo", "#f2b01e", letras("NEXUS S3", 11, 0, -40, 19.7))]


def pantalla():
    """291,2 × 126 × 26 mm sin enchufes; lo que se ve encendido es un dibujo nuestro, no el de la marca."""
    c, v = caja(0, 0, -13, 291.2, 126, 26, 3, 12), caja(0, 0, 12.6, 240, 90, .8, 0)
    arco = cad.Compound(children=[cad.Rot(0, 0, 210 - 12 * i) * cad.Pos(38, 0, 13.6) * cad.Box(7, 4.4, .6) for i in range(21)])
    corte = cad.Compound(children=list(arco.children)[16:])
    barras = cad.Compound(children=[cad.Pos(s * 88 + dx, 12 - 17 * j, 13.7) * cad.Box(a, 5, .6) for s, j, a, dx in ((-1, 0, 44, 0), (-1, 1, 30, -7), (-1, 2, 36, -4), (1, 0, 38, -3), (1, 1, 44, 0), (1, 2, 26, -9))])
    txt = cad.Compound(children=[letras("0", 26, 0, 2, 13.4), letras("km/h", 7, 0, -18, 13.4), *[letras(t, 5, x, y + 5.8, 13.4) for x, l in ((-88, "AGUA ACEITE VOLTIOS"), (88, "GASOLINA MEZCLA AIRE")) for t, y in zip(l.split(), (12, -5, -22))]])
    return [("caja", "#16171a", c), ("vidrio", "#05070c", v), ("vueltas", "#19c3ff", cad.Compound(children=list(arco.children)[:16])), ("zona roja", "#ff2b2b", corte), ("barras", "#35d05a", barras), ("textos", "#f4f4f2", txt), ("enchufe", "#26282c", cad.Pos(0, 0, -16) * cad.Box(40, 27, 7))]


def teclado():
    """130,3 × 91 × 15,7 mm y 15 teclas."""
    c = caja(0, 0, -7.9, 130.3, 91, 13, 2, 9)
    q = [(x, y) for y in (27, 0, -27) for x in (-48, -24, 0, 24, 48)]
    teclas = cad.Compound(children=[caja(x, y, 5, 19, 20, 2.8, 1, 4) for x, y in q])
    luces = cad.Compound(children=[cad.Pos(x, y + 7.2, 7.9) * cad.Box(9, 1.4, .5) for x, y in q])
    signo = cad.Compound(children=[letras(t, 3.6, x, y - 1, 7.7, .4) for t, (x, y) in zip("LUZ NIEBLA EMERG LUNETA A/C LIMPIA LAVA TECHO MALETA RADIO MODO CRUCERO VENT NOCHE ESPEJO".split(), q)])
    return [("caja", "#17181b", c), ("teclas", "#2b2d32", teclas), ("luces", "#19c3ff", luces), ("rótulos", "#f4f4f2", signo), ("rosca", "#9a9da2", cad.Pos(0, 0, -20) * cad.Cylinder(3, 25))]


def radio():
    """Sony XAV-AX4000: 178 × 100 × 132 mm y pantalla de 6,95 pulgadas."""
    c = cad.Pos(0, 0, -4) * cad.Box(178, 100, 124)
    return [("caja", "#9ea1a6", c), ("frente", "#111214", caja(0, 0, 58, 178, 100, 8, 2, 4)), ("pantalla", "#0d2a4a", caja(0, 5, 65.7, 154, 80, .7, 0)),
            ("iconos", "#f4f4f2", cad.Compound(children=[caja(x, y, 66.2, 17, 17, .5, 0) for y in (22, -12) for x in (-54, -18, 18, 54)])), ("botones", "#33363b", caja(0, -43, 65.5, 120, 5, 1, 0))]


def bateria():
    """Antigravity AG-35, litio, grupo 35: 229 × 174 × 218 mm."""
    c = caja(0, 0, -109, 229, 174, 196, 2, 5)
    return [("caja", "#1b1d20", c), ("tapa", "#2f7bff", caja(0, 0, 87, 229, 174, 22, 3, 6))]


def puente():
    """Puente H doble de ECUMaster: 94 × 62,6 × 30,7 mm, dos agujeros de 7 a 84 mm y enchufe de 24 patas que asoma 18,5 mm."""
    c = caja(0, 0, -15.35, 94, 62.6, 30.7, 2, 6)
    for x in (-42, 42):
        c -= cad.Pos(x, 0, 0) * cad.Cylinder(3.5, 60)
        c -= cad.Pos(x + (4 if x > 0 else -4), 0, 10) * cad.Box(16, 70, 14)
    return [("caja", "#23262b", c), ("enchufe", "#111214", boca(0, -31.3, -2, 42, 24, 18.5)), ("rótulo", "#f4f4f2", letras("CAN H-BRIDGE", 7, 0, 0, 15.3))]


def llantas():
    """Receptor Haltech TMS-4: 103,8 × 80,7 × 36,8 mm. Los sensores van dentro de cada llanta, sin cable."""
    return [("caja", "#1d1f22", caja(0, 0, -18.4, 103.8, 80.7, 36.8, 3, 8)), ("enchufe", "#111214", boca(0, -40.35, 0, 26, 18, 10)), ("rótulo", "#f2b01e", letras("TMS-4", 11, 0, 0, 18.3))]


def mariposa():
    """Cuerpo Bosch de 74 mm: tornillos a 70 × 70 mm; el resto de la forma y la placa de unión al pleno, estimados."""
    hueco = cad.Cylinder(37, 200)
    c = caja(0, 0, 10, 88, 88, 46, 3, 10) + cad.Pos(0, 0, 56) * cad.Cylinder(41, 14)
    c += cad.Pos(0, 52, 33) * cad.Rot(0, 90, 0) * cad.Cylinder(20, 84) - hueco
    c -= hueco
    for x in (-35, 35):
        for y in (-35, 35):
            c -= cad.Pos(x, y, 30) * cad.Cylinder(3.75, 80)
    disco = cad.Pos(0, 0, 34) * cad.Rot(12, 0, 0) * cad.Cylinder(36.4, 2.4) + cad.Pos(0, 0, 34) * cad.Rot(0, 90, 0) * cad.Cylinder(4, 76)
    return [("cuerpo", "#b9bcc0", c), ("placa", "#8f9398", caja(0, 0, 0, 96, 96, 9.8, 1, 8) - hueco), ("disco", "#d8b45a", disco), ("tapa", "#1a1b1e", caja(49, 0, 14, 14, 78, 38, 2, 4)), ("enchufe", "#111214", cad.Pos(62, 0, 33) * cad.Box(14, 34, 22))]


def pedal():
    """Pedal con sensor doble; forma y sitio estimados."""
    brazo = cad.Pos(0, 72, 40) * cad.Rot(-38, 0, 0) * cad.Box(14, 130, 10)
    return [("caja", "#1d1f22", caja(0, 0, -22, 58, 96, 44, 3, 8)), ("brazo", "#3a3d43", brazo), ("apoyo", "#121315", cad.Pos(0, 122, 80) * cad.Rot(-38, 0, 0) * caja(0, 0, -5, 48, 92, 11, 2, 6))]


def bobina():
    """Bobina de lápiz: baja por el pozo de la bujía. Forma genérica, estimada."""
    return [("cabeza", "#1a1b1e", caja(0, 0, 97, 44, 27, 20, 2, 5) + cad.Pos(0, 0, 48) * cad.Cylinder(10, 98) - cad.Pos(0, 0, 5) * cad.Cylinder(5.8, 30)), ("enchufe", "#3a3d43", cad.Pos(29, 0, 107) * cad.Box(15, 19, 14)), ("tornillo", "#c9c8c4", cad.Pos(-17, 0, 118) * cad.Cylinder(4, 3))]


def boton():
    """Botón de arranque de 22 mm de rosca."""
    aro = cad.Pos(0, 0, 3) * (cad.Cylinder(19, 6) - cad.Cylinder(15.5, 8))
    return [("botón", "#b3161c", cad.Pos(0, 0, 2) * cad.Cylinder(15, 6)), ("aro", "#d5d7da", aro), ("cuerpo", "#1a1b1e", cad.Pos(0, 0, -20) * cad.Cylinder(11, 40)), ("rótulo", "#f4f4f2", letras("START", 6.5, 0, 0, 4.9))]


def suelto(a, b, h, tono, t="", alto=8):
    """Aparato pequeño: caja y rótulo."""
    return lambda: [("caja", tono, caja(0, 0, -h / 2, a, b, h, 2, min(a, b) / 5))] + ([("rótulo", "#f4f4f2", letras(t, alto, 0, 0, h / 2 - .1))] if t else [])


APARATO = {     # sitio: (nombre, cómo se hace)
    "S3": ("Haltech Nexus S3", nexus), "UC": ("Pantalla Haltech uC-10", pantalla), "TEC": ("Teclado CAN Haltech", teclado), "RAD": ("Radio Sony XAV-AX4000", radio), "BAT": ("Bateria Antigravity AG-35 de litio", bateria),
    "CL": ("Puente H del aire", puente), "PI1": ("Puente H 1 de la puerta izquierda", puente), "PI2": ("Puente H 2 de la puerta izquierda", puente), "PD1": ("Puente H 1 de la puerta derecha", puente),
    "PD2": ("Puente H 2 de la puerta derecha", puente), "TMS": ("Receptor de llantas TMS-4", llantas), "MAR": ("Acelerador electronico Bosch 74", mariposa), "PED": ("Pedal electronico", pedal), "BOT": ("Boton de arranque", boton),
    "GPS": ("Antena GPS", suelto(48, 40, 14, "#1d1f22", "GPS", 12)), "QI": ("Carga inalambrica", suelto(82, 120, 11, "#121315", "Qi", 26)),
    "MV1": ("Mandos del volante sin cable izquierdos", suelto(26, 58, 13, "#1d1f22", "+ −", 9)), "MV2": ("Mandos del volante sin cable derechos", suelto(26, 58, 13, "#1d1f22", "< >", 9)),
} | {f"P{i}": (f"Haltech PD16 numero {i}", lambda i=i: pd16(str(i))) for i in range(1, 5)}


def nuevo():
    """Encima de lo de fábrica: quita cajas, cambia enchufes y tiende los cables de los aparatos nuevos."""
    for n in [n for n in m.APARATOS if n.startswith(CAJAS_FUERA) or "X" in n[:6]]:
        del m.APARATOS[n]
    assert not set(CAMBIA) - {r[3] for r in m.RAMAS}
    m.RAMAS[:] = [(*r[:3], *CAMBIA[r[3]], r[6]) if r[3] in CAMBIA else r for r in m.RAMAS if r[3] not in FUERA.split() and r[0] != "Portón, antena"]
    for n, (o, x, e) in SITIO.items():
        nombre, hace = APARATO[n]
        lugar = cad.Plane(o, x_dir=x, z_dir=tuple(cad.Vector(x).cross(-cad.Vector(e))))
        m.PRODUCTOS[nombre] = [(p, t, lugar * s) for p, t, s in hace()]
    for n, (x, y, s) in BOBINAS.items():
        lugar = cad.Plane((x, y, 514), x_dir=(0, 1, 0), z_dir=(s * .5, 0, .866))
        m.PRODUCTOS[f"Bobina {n[2]}"] = [(p, t, lugar * q) for p, t, q in bobina()]
    piso, solidos = [(x, y + 24, z + 6) for x, y, z in m.estribo(-1)], {}      # antes de sumar los aparatos: se apoya en la chapa
    for n, partes in m.PRODUCTOS.items():
        v, t = partes[0][2].tessellate(.5)
        solidos[n] = [tuple(q) for q in v], t
    m.SOLIDOS = m.Solidos(m.SOLIDOS.piezas | solidos)      # los cables también rodean lo nuevo
    m.aparato("Fusibles principales", (-418, 372, 625), (50, 120, 45))
    m.aparato("Arranque sin llave PBS-II", (300, -575, 520), (30, 110, 80))
    m.aparato("Tubo de aire con sensor", (-545, 385, 640), (95, 90, 80))
    m.aparato("Receptor de los mandos del volante", (395, 118, 420), (46, 34, 16))
    m.aparato("Cámara de delante", (-1222, 0, 420), (22, 26, 24))
    m.aparato("Centrales CAN", (285, 105, 452), (54, 90, 28))
    m.aparato("Amplificador Alpine KTA-450", (920, 465, m.sobre(920, 465, 24)[2]), (90, 178, 35))
    m.aparato("Cámara de reversa", (3068, 0, 500), (22, 26, 24))

    def enchufe(arnes, r, *pts, c, n, pat, s, x, y, z=0, sale=70):
        """Rama que acaba de frente en el enchufe del aparato s."""
        m.rama(arnes, r, *pts, en(s, x, y - sale, z), en(s, x, y - sale / 2, z), en(s, x, y, z), c=c, n=n, pat=pat)

    D, CM, B, I, T, C = "Delantero", "Control del motor", "Batería", "Carrocería izquierdo", "Tablero", "Consola"
    A, Bx, ya, yb = -16.6, 36.3, -46.75 - 25, -46.75 - 35
    enchufe(D, 7, (-775, 640, 545), (-735, 640, 575), c="P1-A", n="PD16 del vano, salidas de 8 A y entradas", pat=34, s="P1", x=A, y=ya, sale=45)
    enchufe(D, 6, (-775, 640, 545), (-765, 640, 575), c="P1-B", n="PD16 del vano, salidas de 25 A", pat=4, s="P1", x=Bx, y=yb, sale=40)
    enchufe(I, 7, (318, 300, 650), (335, 330, 560), (312, 368, 460), c="P2-A", n="PD16 derecho, salidas de 8 A y entradas", pat=34, s="P2", x=A, y=ya, sale=45)
    enchufe(I, 6, (320, 520, 638), (335, 490, 560), (312, 450, 455), c="P2-B", n="PD16 derecho, salidas de 25 A", pat=4, s="P2", x=Bx, y=yb, sale=40)
    enchufe(I, 7, (300, -600, 592), (330, -585, 540), c="P3-A", n="PD16 izquierdo, salidas de 8 A y entradas", pat=34, s="P3", x=A, y=ya, sale=45)
    enchufe(I, 6, (300, -600, 592), (338, -600, 578), (346, -575, 510), c="P3-B", n="PD16 izquierdo, salidas de 25 A", pat=4, s="P3", x=Bx, y=yb, sale=40)
    enchufe(I, 7, (2650, -550, 580), (2665, -545, 530), c="P4-A", n="PD16 del maletero, salidas de 8 A y entradas", pat=34, s="P4", x=A, y=ya, sale=40)
    enchufe(I, 6, (2650, -550, 580), (2600, -535, 540), c="P4-B", n="PD16 del maletero, salidas de 25 A", pat=4, s="P4", x=Bx, y=yb, sale=30)
    E0 = (250, -95, 330)
    enchufe(CM, 7, E0, (255, -100, 440), (290, -75, 520), c="S3-A", n="Computadora Nexus S3, enchufe A", pat=34, s="S3", x=37.85, y=-64.75 - 25, z=2, sale=45)
    enchufe(CM, 7, E0, (250, -90, 445), (290, -30, 535), c="S3-C", n="Computadora Nexus S3, enchufe C", pat=34, s="S3", x=-.65, y=-64.75 - 25, z=2, sale=45)
    enchufe(T, 5, (440, -470, 788), (418, -440, 775), (412, -385, 750), c="UC", n="Pantalla uC-10", pat=34, s="UC", x=0, y=0, z=-40, sale=0)
    m.rama(C, 4, (350, -128, 250), (362, -118, 335), (358, -60, 392), (368, 0, 395), (386, 0, 395), c="RAD", n="Radio", pat=16)
    # corriente: cable de 25 mm² (4 AWG) de los fusibles a cada módulo
    def cambia(c, *pts):
        i = next(i for i, r in enumerate(m.RAMAS) if r[3] == c and r[0] == B)
        m.RAMAS[i] = (*m.RAMAS[i][:2], [tuple(map(float, p)) for p in pts], *m.RAMAS[i][3:])

    # la batería nueva es más larga: estos cables la rodean
    F0, V = (-418, 395, 600), [(-400, 455, 575), (-330, 472, 565), (-200, 474, 570), (-60, 478, 545), (-5, 500, 520), (35, 520, 490)]
    cambia("+", (-292, 335, 660), (-330, 345, 678), (-385, 368, 668), (-405, 380, 652))
    cambia("B-30", F0, (-450, 400, 560), (-600, 425, 552), (-690, 470, 556))
    cambia("B-23", F0, (-410, 330, 540), (-430, 268, 500), *[p for r in m.RAMAS if r[3] == "B-23" for p in r[2][4:]])
    cambia("−", (-118, 335, 660), (-112, 300, 676), (-108, 252, 655), (-108, 246, 560), *[p for r in m.RAMAS if r[3] == "−" for p in r[2][4:]])
    X = [(120, 560, 560), (300, 520, 668), (300, 300, 676), (300, 0, 676), (300, -270, 676), (300, -520, 668)]
    m.rama(B, 4.5, F0, (-420, 400, 585), (-560, 425, 575), (-650, 432, 600), (-706, 438, 628), en("P1", 0, 49, 36), c="+1", n="Corriente del PD16 del vano", clase="masa")
    m.rama(B, 4.5, F0, *V, (120, 540, 580), (240, 470, 668), (290, 410, 664), en("P2", 0, 49, 36), c="+2", n="Corriente del PD16 derecho", clase="masa")
    m.rama(B, 4.5, F0, *V, *X, (260, -625, 625), (170, -650, 580), (160, -600, 500), en("P3", 0, 49, 36), c="+3", n="Corriente del PD16 izquierdo", clase="masa")
    m.rama(B, 4.5, F0, *V, *X, (260, -625, 625), (150, -650, 580), (105, -660, 440), (100, -655, 300), (140, -650, 175), *piso, (1480, -624, 354), (1580, -535, 372), (1700, -430, 430), (1850, -424, 568), (2020, -362, 698), (2150, -349, 722),
           (2300, -374, 712), (2450, -440, 690), (2600, -520, 690), en("P4", 0, 49, 36), c="+4", n="Corriente del PD16 del maletero", clase="masa")
    for k, (c, n, p) in enumerate((("FU1", "Fusibles de la luneta y el soplador", 4), ("FU2", "Fusible del ABS", 4), ("FU3", "Fusible de las bolsas de aire", 2))):
        m.rama(B, 4, (-450, 400, 560), (-438, 440, 570), (-434 + 18 * k, 495, 603), (-434 + 18 * k, 485, 625), (-434 + 18 * k, 465, 625), c=c, n=n, pat=p)
    # red CAN: un cable de cuatro hilos de las centrales a cada aparato
    H = (240, 90, 465)
    m.rama(I, 4, (285, 145, 560), (250, 130, 520), (225, 100, 470), H, c="N0", n="Centrales CAN", pat=4)
    m.rama(CM, 3, E0, (262, -80, 420), (285, 40, 510), (300, 68, 495), (302, 70, 470), c="N1", n="Red CAN, computadora", pat=4)
    m.rama(D, 3, (-775, 640, 545), (-800, 625, 590), (-806, 600, 612), (-806, 575, 616), c="N2", n="Red CAN, PD16 del vano", pat=4)
    m.rama(I, 3, (318, 300, 650), (332, 285, 615), (328, 282, 580), (318, 280, 555), c="N3", n="Red CAN, PD16 derecho", pat=4)
    m.rama(I, 3, (300, -600, 592), (340, -620, 560), (330, -545, 480), (300, -535, 440), c="N4", n="Red CAN, PD16 izquierdo", pat=4)
    m.rama(I, 3, (2650, -550, 580), (2715, -530, 600), (2722, -530, 640), (2718, -530, 675), c="N5", n="Red CAN, PD16 del maletero", pat=4)
    m.rama(T, 3, (440, -470, 788), (425, -490, 770), (430, -480, 745), (440, -470, 735), c="N6", n="Red CAN, pantalla", pat=4)
    m.rama(T, 3, (425, 0, 780), (418, 5, 745), (430, 20, 712), (445, 20, 706), c="N7", n="Red CAN, teclado", pat=4)
    m.rama(I, 3, H, (262, 170, 480), (285, 215, 520), en("TMS", 0, -70), en("TMS", 0, -52), c="N8", n="Red CAN, receptor de llantas", pat=4)
    # puertas: dos puentes H colgados del mazo que ya entra por la bisagra
    for s, l, L in ((-1, "PI", "izquierda"), (1, "PD", "derecha")):
        for k, x in ((1, 600), (2, 720)):
            enchufe("Puertas", 5, (x - 20, s * 795, 503), (x - 5, s * 778, 495), c=f"{l}{k}", n=f"Puente H {k} de la puerta {L}", pat=24, s=f"{l}{k}", x=0, y=-31.3 - 24, sale=32)
    enchufe(C, 5, (290, -138, 330), (285, -90, 440), (300, -40, 485), c="CL", n="Puente H de las compuertas del aire", pat=24, s="CL", x=0, y=-31.3 - 24, sale=30)
    # motor: bobinas, acelerador electrónico y su pedal
    T1, P = m.m(305, 40, 330), m.m(292, -90, 402)
    delante, detras = [(-662, y, 626) for y in (150, 35, -73, -181)], [(-252, y, 596) for y in (95, 75, -33, -141)]
    m.rama(CM, 5, T1, (-560, 180, 640), (-625, 165, 640), *delante)
    m.rama(CM, 5, P, (-300, 170, 655), (-262, 150, 610), *detras)
    for n, (x, y, s) in BOBINAS.items():
        q = lambda h, d=0: (x + s * .5 * h, y + 36 + d, 514 + .866 * h)
        m.rama(CM, 2.5, min(delante if s < 0 else detras, key=lambda a: abs(a[1] - y - 50)), q(122, 22), q(107, 18), q(107), c=n, n=f"Bobina {n[2]}", pat=3)
    m.rama(CM, 4, P, (-330, 175, 720), (-250, 150, 765), (-215, 122, 768), (-212, 121, 744), c="MAR", n="Acelerador electrónico", pat=6)
    m.rama(CM, 4, E0, (170, -150, 400), (60, -240, 450), (-5, -285, 430), (-18, -290, 388), c="PED", n="Pedal electrónico", pat=6)
    m.rama(I, 5, (300, -600, 592), (235, -655, 560), (180, -690, 520), pat=0)      # atajo del módulo izquierdo al mazo que baja al estribo
    # radio, tablero y consola
    m.rama(C, 2.5, (358, -60, 392), (350, 40, 380), (362, 100, 400), (374, 118, 418), c="SWC", n="Receptor de los mandos del volante", pat=3)
    m.rama(C, 2.2, (386, 60, 395), (352, 95, 420), (338, 105, 520), (338, 120, 660), (375, 140, 775), (430, 155, 802), (500, 180, 835), c="ANT", n="Antena de parabrisas", clase="antena")
    m.RAMAS[-1] = (*m.RAMAS[-1][:5], 1, m.RAMAS[-1][6])
    m.rama(T, 2.5, (415, 200, 778), (396, 215, 790), (392, 240, 806), (402, 250, 808), c="GPS", n="Antena GPS", pat=4)
    m.rama(T, 2.5, (440, -190, 785), (425, -178, 730), (415, -170, 680), (425, -170, 660), c="BOT", n="Botón de arranque", pat=3)
    m.rama(C, 2.5, m.sobre(565, -90, 11, 400), (545, -50, 232), (547, -5, 236), (558, 0, 234), c="QI", n="Carga inalámbrica", pat=2)
    m.rama(D, 2.5, (-1180, 40, 405), (-1172, 20, 420), (-1190, 0, 440), (-1210, 0, 424), c="CAD", n="Cámara de delante", pat=4)
    m.rama("Tanque y matrícula", 2.5, (3056, -60, 482), (3058, -40, 488), (3050, -20, 498), (3040, 0, 500), c="CAM", n="Cámara de reversa", pat=4)
    m.rama(CM, 2.5, m.m(-120, -330, 380), (-120, -200, 690), (-90, 100, 690), (-85, 380, 640), (-62, 455, 560), (-5, 485, 540), (35, 505, 520), (150, 460, 600), (285, 200, 625), (325, 60, 560), en("S3", -33.5, -105, 3), en("S3", -33.5, -84, 3), c="MAP", n="Manguera de vacío a la computadora", clase="antena")
    m.RAMAS[-1] = (*m.RAMAS[-1][:5], 1, m.RAMAS[-1][6])


def comprueba():
    """Cada salida dentro de lo que aguanta, cada carga en un solo sitio y ninguna luz de fábrica olvidada."""
    hay = {r[3] for r in m.RAMAS}
    for p, s in SALIDAS.items():
        for k, (n, a, _, cs) in s.items():
            assert a <= (25 if k[:2] == "25" else 8), (p, k, n, a)
            assert not set(cs.split()) - hay - f.QUITA and not set(cs.split()) & f.QUITA, (p, k, cs)
        assert len(ENTRADAS[p].split()) <= 8 and not {c for c in ENTRADAS[p].split() if c != "-"} - hay, p
        libres = [k for k in PATA if k not in s]
        print(f"PD16 {p[1]}: {len(s)} salidas, {sum(x[1] for x in s.values()):.0f} A si todo va a la vez; libres: {', '.join(libres) or 'ninguna'}")
        assert sum(x[1] for x in s.values()) <= 120, p
    dadas = {c for s in SALIDAS.values() for *_, cs in s.values() for c in cs.split()}
    luces = {c for n in ("Luces de delante", "Luces de atrás", "Luces de dentro") for c in f.FUNCION[n][2].split()} - {"A-40", "D-14", "F-22"}      # estos tres son interruptores
    assert not luces - dadas, luces - dadas
    assert not hay - set(f.DE) - {None} - {"C-29b", "C-36b"}, hay - set(f.DE)
    assert not {c for c, n in f.DE.items() if n and c not in f.QUITA} - hay, {c for c, n in f.DE.items() if n and c not in f.QUITA} - hay


def prepara():
    antes, separa, vistas = m.define, f.prepara, dict(m.VISTAS)

    def define():
        antes()
        m.CONECTORES |= m.conectores(NUEVOS)
        nuevo()
        comprueba()

    def funciones():
        separa()
        m.VISTAS |= {k: (*vistas[k][:7], tuple(c for c, n in f.DE.items() if n and n != "Masas" and c not in f.QUITA and c.startswith(ini))) for k, ini in
                     (("vano", ("A-", "B-", "BO", "MAR", "IAT", "CAD", "P1", "N2", "+1", "FU")), ("tablero", ("C-", "D-", "P2", "P3", "S3", "N", "UC", "RAD", "AL", "VO", "BOT", "CL", "GPS", "QI", "SWC", "PED")), ("maletero", ("F-", "P4", "N5", "+4", "CAM")))}

    m.define, f.prepara = define, funciones
    m.FUERA += MOTOR_FUERA
    m.TITULO, m.SUBTITULO = "Electronica nueva 3000GT SL 1994", "Electrónica actual, menos cable, mismas luces"


if __name__ == "__main__":
    prepara()
    f.corre()
