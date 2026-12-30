"""Junta el motor completo y móvil del 3D Builds en un motor.json ligero para la página que lo enciende (pagina_6g72.html).

Uso: python enciende_6g72.py proyecto motor_viejo.json salida carpeta_stl...
proyecto: el del 3D Builds, con main.asm.txt; motor_viejo.json: el de pagina_6g72.py, de donde salen válvulas, muelles y balancines."""
import base64
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh

import exterior_6g72 as ext
from culata_6g72 import camino
from electrico_6g72 import flujo_gasolina
from fluidos_6g72 import circuito, recorrido
import engranes_6g72
from pagina_6g72 import malla
from realce_6g72 import realza

TOPE = dict(bloque=26000, culata=24000, multiple_inferior=12000, pleno=11000, tapa_valvulas=11000, tapa_valvulas_2=11000, escape=8000, escape_2=8000, ciguenal=14000,
            ciguenal_bruto=12000, gomas_motor=8000, postes_banco=5000, soportes_motor=5000, soporte_motor=6000, soporte_caja=5000, tope_delantero=4000, tope_trasero=6000, tornillos=6000, tornillos_exterior=8000, correa=9000, tapa_bomba_aceite=3300, filtro_aceite=5400, soporte_filtro=7000, placa_arranque=2500, volante=12000, volante_pulido=6000, tornillos_volante=9300, tornillos_bancada=7000, bobinas_inyector=12000, termostato=9300, arranque=6500, caja_arranque=5600, piston=6000, biela=6000, carter=9000, muelles_embrague=12000,
            panal_radiador=31000, bomba_agua=7000, caja_bomba_aceite=6000, caja_termostato=6000, tubos_escape=3500, mazo=5000)
TAPA = """bloque culata tapa_valvulas tapa_valvulas_2 bancada carter tapas_de_leva tapas_de_leva_2 multiple_inferior pleno tapa_pleno motor_admision protector protector_2 escape escape_2
rotulo_pleno letras_tapa emblema_tapa tornillos_exterior tornillos_cubiertas tirante_pleno tapones_agua junta esparragos tornillos rieles guia_varilla varilla tapon_aceite cojinetes cojinetes_bajos
tornillos_bancada capuchones junta_tapa junta_tapa_2 aros_junta juntas_admision junta_escape junta_escape_2 tapones_galeria guias_y_tapones retenes retenes_2
cuerpo_mariposa caja_ralenti motor_ralenti colador resonador tapon_carter soporte_sensor tornillos_soporte soporte_filtro casquillos_guia tubo_agua""".split()
PAREDES = "campana_caja caja_cambios tapa_caja_cambios tornillos_caja herrajes_caja soporte_caja brazo_caja".split()
BANCO = """manguera_alta manguera_baja manguera_reserva deposito_reserva radiador panal_radiador marco_ventilador ventilador caja_filtro filtro_aire patas_filtro deposito bomba_gasolina filtro_gasolina soporte_filtro_gasolina tuberias_gasolina bateria bornes_bateria computadora
conector_computadora conector_ecu_c trabas_ecu rotulo_ecu caja_reles fusibles toma_vacio tablero bombin llave tablero_banco postes_banco""".split()
TOPE.update(polea_admision_der=9000, polea_admision_izq=9000, polea_escape_der=9000, polea_escape_izq=9000, aceite=5000, aceite_presion=16000, anticongelante=14000)
# piezas a la vista: con menos triángulos las cabezas de los tornillos salen como puntas
TOPE.update(tornillos_banco=12400, tornillos_frente=7500, tornillos_exterior=16000, tornillos_cubiertas=9000, tornillos=10000, polea_exterior=9000, polea_compresor=8400, alternador=17000, rotor_alternador=7300,
            compresor_aire=8000, polea_tensora=5000, polea_loca=5000, polea_direccion=5000, polea_tensora_direccion=4000, bobina=6100, capuchones=7000, cables_bujia=6000, manguera_alta=5000, manguera_baja=5000,
            soporte_alternador=4400, soporte_direccion=4400, bomba_direccion=6000, tirante_pleno=3700, tapa_pleno=3600, valvula_alivio=2500, motor_admision=2300, cuello_agua=5000, tapa_termostato=5000, protector=5000, protector_2=5000, manguera_pcv=4000, cuerpo_mariposa=8000, caja_ralenti=6000, mariposa=3000, resorte_mariposa=4400, motor_ralenti=4000, aguja_ralenti=3300, tornillos_mariposa=3100, mangueras_mariposa=7000, abrazaderas_mariposa=3000, manguera_cruzada=3500, manguera_respiradero=3500, valvula_pcv=3000, rieles=9000, inyectores=9000, gomas_inyector=9000, nucleo_inyector=5000, bobinas_inyector=5000, enchufes_inyector=3300, cables_inyector=4500, tubos_gasolina=5000, regulador=4000,
            leva_admision_der=6000, leva_admision_izq=6000, leva_escape_der=6000, leva_escape_izq=6000, segmentos_piston=4000, brazo_tensor=5000, lineas_gasolina=4500, retorno_gasolina=4500, tuberias_gasolina=3500, abrazaderas_gasolina=5000, cable_positivo=4000, manguera_compresor=3500, tubos_compresor=6000, mangueras_direccion=4000, tubos_direccion=3700, guia_varilla=3000)
# la caja de cambios (caja_6g72.py) no está en el 3D Builds, que ya no admite más archivos: título y color van aquí
CAJA = dict(campana_caja=("Campana de la caja de cambios", "#aeadaa"), caja_cambios=("Cuerpo de la caja de cambios", "#a5a4a1"), tapa_caja_cambios=("Tapa de la quinta marcha", "#aeadaa"),
            herrajes_caja=("Palancas de cambio y cilindro del embrague", "#6f6c66"), tornillos_caja=("Tornillos de la caja de cambios", "#8d8a83"),
            brazo_caja=("Brazo del soporte de la caja", "#3c3f43"))
# la caja está solo en su página; de lo que sostiene el conjunto, su brazo se va con ella y su poste, su goma y sus tornillos sobran
SOSTIENE = "soportes_motor gomas_motor postes_banco tornillos_banco".split()
DE_LA_CAJA = lambda q: q[0][0] > 400 and q[0][1] > -200
TAPA += CAJA
DENTRO = {n: q[1:] for n, q in engranes_6g72.piezas().items()}      # lo de dentro de la caja: título, color, giro y marcha que lo mueve
CAJA |= {n: q[:2] for n, q in DENTRO.items()}
EJES = dict(e=engranes_6g72.E, i=engranes_6g72.I, s=engranes_6g72.S, d=engranes_6g72.D, l=engranes_6g72.L, **dict.fromkeys("12", engranes_6g72.I), **dict.fromkeys("345", engranes_6g72.E))
TOPE.update(campana_caja=12000, caja_cambios=14000, tapa_caja_cambios=6000, tornillos_caja=8000, **dict.fromkeys(DENTRO, 9000) | dict(corona=16000, eje_intermedio=14000, eje_salida=12000, eje_entrada=12000))
VALVULAS = ("valvula", "muelle", "balancin", "taque")


# qué hace cada pieza al acelerar: gira entera, se retuerce o se desenrolla de la leva
MARIPOSA = {"mariposa": "mariposa", "disco_mariposa": "mariposa", "resorte_mariposa": "torsion", "alma_acelerador": "cable"}


def main(proyecto, viejo, salida, *stl):
    M, datos = Path(proyecto), json.load(open(viejo))
    asm = (M / "main.asm.txt").read_text()
    usa = dict(re.findall(r'  use (\w+) = part\("(\w+)\.part"\)', asm))
    usa |= {n: n for n in CAJA}
    padre, giro = {}, {}
    for tipo, p, mp, h, mh, resto in re.findall(r"joint \w+ = (\w+)\((\w+)\.(\w+), (\w+)\.(\w+)(.*)\)", asm):
        padre[h] = (tipo, p, mp, mh, resto)
    marcos = {n: [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", o)[:3]] for n, o in re.findall(r"frame (ej\w*) = place\(origin: \[(.*?)\]", (M / "bloque.part.txt").read_text())}

    def mueve(n):
        """(eje, vueltas por vuelta de cigüeñal, pieza de la que cuelga) o None si está quieta."""
        while n in padre:
            tipo, p, mp, _, resto = padre[n]
            if tipo != "fixed":
                r = re.search(r"ratio: (-?[\d.]+)", resto)
                return marcos.get(mp, [0, 0, 0]), float(r[1]) if r else 1.0, n
            n = p
        return None

    c = datos["centro"]
    media = np.array([[-1, 0, 0, 2 * c], [0, -1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)      # media vuelta: la otra culata
    piezas, hechas = [p for p in datos["piezas"] if p["tipo"] in VALVULAS], {}
    total = 0
    for n, archivo in usa.items():
        if re.match(r"(valvulas|balancines|muelles$|muelles_2|taques)", n):
            continue
        base = re.sub(r"_\d$", "", n)
        local = base in ("piston", "segmentos_piston", "biela", "casquillos_biela")
        if archivo in hechas:
            if not local:
                hechas[archivo]["dos"] = True        # la misma pieza, girada media vuelta en la otra culata
                assert padre[n][3] == "giro", n
            continue
        stl_ = "soportes_motor" if archivo == "brazo_caja" else archivo
        m = trimesh.load(next(Path(s) / f"{stl_}.stl" for s in stl if (Path(s) / f"{stl_}.stl").exists()))
        if n in padre and padre[n][3] == "giro":        # las tapas y retenes de la culata izquierda, dibujados en ejes de la derecha
            m.apply_transform(media)
        if archivo in SOSTIENE:
            m = trimesh.util.concatenate([k for k in m.split(only_watertight=False) if not DE_LA_CAJA(k.bounds)])
        elif archivo == "brazo_caja":
            m = trimesh.util.concatenate([k for k in m.split(only_watertight=False) if DE_LA_CAJA(k.bounds)])
        v, f = malla(m, TOPE.get(archivo, 2600))
        if archivo in CAJA:
            titulo, color = CAJA[archivo]
        else:
            color = re.search(r'color "(#\w+)"', (M / f"{archivo}.part.txt").read_text())[1]
            titulo = re.search(r'part "(.*?)"', (M / f"{archivo}.part.txt").read_text())[1]
        a, e = v.min(0), np.ptp(v, 0) / 65535
        ancho = np.uint16 if len(v) < 65536 else np.uint32
        b64 = lambda x: base64.b64encode(x.tobytes()).decode()
        p = dict(tipo="fija", n=archivo, t=titulo, capa="tapa" if archivo in TAPA else "banco" if archivo in BANCO else "dentro", color=color, min=a.round(4).tolist(), paso=e.tolist(),
                 bits=ancho().itemsize * 8, v=b64(np.round((v - a) / e).astype(np.uint16)), f=b64(f.astype(ancho)))
        if local:
            p["tipo"] = "piston" if "piston" in base else "biela"
        elif q := mueve(n):
            p["tipo"], (p["eje"], p["razon"], clave) = "gira", q
            if clave in ("llave", "ventilador", "pinon_arranque"):
                p["tipo"] = clave
            if padre[n][1].startswith("leva_") or n.startswith("leva_"):      # las levas van en ejes propios
                p["local"] = n != "aspa_leva"
        if archivo in DENTRO:
            _, _, giro_, corre = DENTRO[archivo]
            p.update(tipo="caja", eje=[0, *map(float, EJES.get(giro_, (0, 0)))], giro=giro_, corre=corre)
        if archivo in MARIPOSA:
            p["tipo"], p["eje"] = MARIPOSA[archivo], [ext.EJE_MARIPOSA, *ext.MARIPOSA]
        hechas[archivo] = p
        piezas.append(p)
        total += len(f)
    # primero lo que se mueve, luego lo de dentro, las tapas y el banco: la página lo monta según llega
    piezas.sort(key=lambda p: (p["tipo"] in ("fija", "culata", "tapas", "taque"), ["dentro", "tapa", "banco"].index(p["capa"]) if p.get("capa") in ("tapa", "banco") else 0))
    datos.pop("piezas")
    realza(piezas, media)
    # eje de los conductos del cilindro que se ve en corte, desde el centro del cilindro y en los ejes de la culata
    datos["conductos"] = {str(l): np.round(np.array(camino(0, 1, l), float), 1).tolist() for l in (-1, 1)}
    datos.update(flujo=recorrido(), gasolina=flujo_gasolina(), agua=circuito())
    assert {"piston", "biela", "gira", "llave", "ventilador", "pinon_arranque"} <= {p["tipo"] for p in piezas}
    texto = lambda x: json.dumps(x, separators=(",", ":"), ensure_ascii=False)
    # dos archivos, porque la caja va en su propia página: el motor, sin nada de ella, y la caja con sus paredes
    # JSON normal, con una pieza por renglón para poder leerlo a trozos
    for archivo, L, mas in (("motor.json", [p for p in piezas if p["tipo"] != "caja" and p.get("n") not in PAREDES], {}), ("caja.json", [p for p in piezas if p["tipo"] == "caja" or p.get("n") in PAREDES], dict(solo="caja"))):
        Path(salida, archivo).write_text(texto({**datos, **mas, "cuantas": len(L)})[:-1] + ',"piezas":[\n' + ",\n".join(map(texto, L)) + "\n]}\n")
        print(archivo, len(L), "piezas", total, "triángulos en total", Path(salida, archivo).stat().st_size / 1e6, "MB")
    for p in piezas:
        if p["tipo"] == "gira":
            print(p["n"], p["eje"], p["razon"], p.get("local"))


if __name__ == "__main__":
    main(*sys.argv[1:])
