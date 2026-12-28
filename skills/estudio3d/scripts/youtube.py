"""Buscar y mirar videos de YouTube: datos, lo que se dice (subtítulos) y una lámina de cuadros.

    python youtube.py --buscar "motor 6G72 desarme"
    python youtube.py https://youtu.be/ID --cuadros 20 --salida salida

No guarda el video: lo baja sin sonido y a 720p como mucho, saca los cuadros y lo borra. No entra en cuentas ni salta
bloqueos: los videos privados o con límite de edad no se pueden ver. Respetar las condiciones de YouTube y al autor.
"""
import argparse
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

import cv2
import numpy as np
from yt_dlp import YoutubeDL
from yt_dlp.utils import YoutubeDLError

import foto

SITIOS = ("youtube.com", "youtu.be")
OPCIONES = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True, "retries": 2, "extractor_retries": 1,
            "socket_timeout": 20, "js_runtimes": {"deno": {}, "node": {}}}


def _comprobar(url):
    partes = urlsplit(url)
    sitio = partes.hostname or ""
    if partes.scheme not in ("http", "https") or not any(sitio == s or sitio.endswith("." + s) for s in SITIOS):
        raise ValueError(f"No es un enlace de YouTube: {url}")
    return url


def buscar(palabras, cuantos=5):
    """[{titulo, canal, segundos, enlace}]"""
    with YoutubeDL(OPCIONES | {"extract_flat": True}) as y:
        r = y.extract_info(f"ytsearch{int(cuantos)}:{palabras}", download=False)
    return [{"titulo": v.get("title"), "canal": v.get("channel"), "segundos": v.get("duration"), "enlace": v["url"]}
            for v in r["entries"]]


def _pista(info):
    """Subtítulos en json3 y si son automáticos: antes los escritos por una persona, y en español si hay."""
    propio = info.get("language") or ""
    for clave, automaticos in (("subtitles", False), ("automatic_captions", True)):
        pistas = {k: v for k, v in (info.get(clave) or {}).items() if k != "live_chat"}
        # los automáticos solo en el idioma del video: traducidos por máquina, YouTube suele rechazarlos
        orden = [k for k in pistas if k.endswith("-orig")] + [propio] if automaticos else ["es", "es-419", propio, "en", *pistas]
        for k in orden:
            for p in pistas.get(k, ()):
                if p.get("ext") == "json3":
                    return p["url"], k, automaticos
    return None


def _texto(datos):
    lineas = []
    for e in datos.get("events", ()):
        t = " ".join("".join(s.get("utf8", "") for s in e.get("segs", ())).split())
        if t:
            s = e.get("tStartMs", 0) // 1000
            lineas.append(f"[{s // 60:02}:{s % 60:02}] {t}")
    return "\n".join(lineas)


def _miniaturas(hojas, filas, columnas, cada, duracion):
    """[(segundo, imagen)] de las hojas de miniaturas que YouTube muestra al pasar por la barra del video."""
    salida = []
    for hoja in hojas:
        h, w = hoja.shape[0] // filas, hoja.shape[1] // columnas
        for n in range(filas * columnas):
            s = len(salida) * cada
            if s < duracion:
                f, c = divmod(n, columnas)
                salida.append((s, hoja[f * h:(f + 1) * h, c * w:(c + 1) * w]))
    return salida


def _de_miniaturas(y, info, carpeta, cuantos):
    tiras = [f for f in info.get("formats", ()) if f.get("format_note") == "storyboard" and f.get("fragments")]
    if not tiras:
        raise ValueError("YouTube no dio ni el video ni sus miniaturas")
    t = max(tiras, key=lambda f: f["width"])
    hojas = [cv2.imdecode(np.frombuffer(y.urlopen(f["url"]).read(), np.uint8), cv2.IMREAD_COLOR) for f in t["fragments"]]
    todas = _miniaturas(hojas, t["rows"], t["columns"], 1 / t["fps"], info["duration"])
    elegidas = [todas[i] for i in np.unique(np.linspace(0, len(todas) - 1, cuantos).round().astype(int))]
    return foto.lamina(elegidas, carpeta / f"{info['id']}_lamina.png")


def ver(url, carpeta, cuantos=12):
    """Datos del video, `texto` (ruta de los subtítulos con su minuto), `lamina`, `cuadros` y `avisos`."""
    carpeta, avisos, hechos = Path(carpeta), [], []
    carpeta.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        formato = "bv[height<=720][vcodec^=avc1]/bv[height<=720]/b[height<=720]"
        with YoutubeDL(OPCIONES | {"format": formato, "outtmpl": f"{t}/%(id)s.%(ext)s", "max_filesize": 300 * 2**20}) as y:
            info = y.extract_info(_comprobar(url), download=False, process=False)  # sin elegir formato todavía
            if info.get("_type", "video") != "video" or info.get("is_live") or not info.get("duration"):
                raise ValueError("Es una lista, un canal o una emisión en directo: dar el enlace de un video")
            ruta_texto, pista = None, _pista(info)
            if pista:
                try:
                    ruta_texto = carpeta / f"{info['id']}_texto.txt"
                    ruta_texto.write_text(_texto(json.loads(y.urlopen(pista[0]).read())), encoding="utf-8")
                    if pista[2]:
                        avisos.append("Subtítulos automáticos: pueden tener palabras mal oídas")
                except Exception as x:  # sin subtítulos el resto sigue sirviendo
                    ruta_texto = None
                    avisos.append(f"No se pudieron traer los subtítulos: {x}")
            else:
                avisos.append("El video no tiene subtítulos: no se sabe qué se dice")
            try:
                y.process_ie_result(dict(info), download=True)
                video = next(Path(t).glob(f"{info['id']}.*"), None)
                if video is None:
                    raise ValueError("pasa de 300 MB o no tiene un formato utilizable")
                hechos, lamina = foto.cuadros(video, carpeta, cuantos)
            except (YoutubeDLError, ValueError) as x:
                avisos.append(f"No se pudo bajar el video ({x}): la lámina sale de sus miniaturas, pequeñas; no sirven para medir")
                lamina = _de_miniaturas(y, info, carpeta, cuantos)
    return {"titulo": info.get("title"), "canal": info.get("channel"), "segundos": info["duration"],
            "enlace": info.get("webpage_url"), "capitulos": [(c["start_time"], c["title"]) for c in info.get("chapters") or ()],
            "descripcion": (info.get("description") or "")[:1500], "texto": ruta_texto and str(ruta_texto),
            "lamina": str(lamina), "cuadros": [(s, str(r)) for s, r in hechos], "avisos": avisos}


def main():
    a = argparse.ArgumentParser(description="Busca o mira videos de YouTube")
    a.add_argument("enlace", nargs="?")
    a.add_argument("--buscar", metavar="PALABRAS")
    a.add_argument("--cuadros", type=int, default=12)
    a.add_argument("--salida", default="salida")
    a = a.parse_args()
    if bool(a.enlace) == bool(a.buscar) or a.cuadros < 1:
        raise SystemExit("Dar un enlace, o --buscar PALABRAS; --cuadros debe ser 1 o más")
    try:
        r = buscar(a.buscar) if a.buscar else ver(a.enlace, a.salida, a.cuadros)
    except (YoutubeDLError, ValueError) as x:
        if "not a bot" in str(x):
            raise SystemExit("YouTube no deja ver videos desde esta conexión (pasa en servidores de la nube). Usarlo en la "
                             "computadora de la persona, o pedirle el archivo o capturas. No insistir ni usar su cuenta.")
        raise SystemExit(f"YouTube: {x}")
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
