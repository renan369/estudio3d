"""Sin red: un servidor local hace de YouTube. python prueba_youtube.py"""
import functools
import http.server
import json
import tempfile
import threading
from pathlib import Path
from unittest import mock

import cv2
import numpy as np

import youtube as y

for bueno in ("https://www.youtube.com/watch?v=x", "https://youtu.be/x", "https://m.youtube.com/shorts/x"):
    y._comprobar(bueno)
for malo in ("https://malyoutube.com/x", "https://youtube.com.malo.es/x", "file:///etc/passwd", "ytsearch:x"):
    try:
        y._comprobar(malo)
    except ValueError:
        continue
    raise SystemExit(f"aceptó {malo}")

pista = lambda n: [{"ext": "vtt", "url": "no"}, {"ext": "json3", "url": n}]
assert y._pista({"subtitles": {"live_chat": pista("chat"), "en": pista("en"), "es": pista("es")}}) == ("es", "es", False)
assert y._pista({"language": "en", "automatic_captions": {"es": pista("traducido"), "en-orig": pista("orig")}}) == ("orig", "en-orig", True)
assert y._pista({"subtitles": {}, "automatic_captions": None}) is None
assert y._texto({"events": [{"tStartMs": 65000, "segs": [{"utf8": "hola\n"}, {"utf8": "mundo"}]}, {"segs": [{"utf8": "\n"}]}, {}]}) == "[01:05] hola mundo"

hoja = np.zeros((20, 40, 3), np.uint8)
hoja[10:, 20:] = 9  # la cuarta de 2 x 2
m = y._miniaturas([hoja, hoja], 2, 2, 5, 28)
assert [s for s, _ in m] == [0, 5, 10, 15, 20, 25] and m[3][1].min() == 9 and m[4][1].max() == 0

# el recorrido entero, con la descarga real de yt-dlp; después, sin formatos: la lámina sale de las miniaturas
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    v = cv2.VideoWriter(str(t / "v.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 10, (320, 240))
    for i in range(40):
        v.write(np.full((240, 320, 3), 6 * i, np.uint8))
    v.release()
    cv2.imwrite(str(t / "sb.png"), hoja)
    (t / "s.json").write_text(json.dumps({"events": [{"tStartMs": 1000, "segs": [{"utf8": "engranaje"}]}]}))
    manejador = type("Callado", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(manejador, directory=str(t)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    web = f"http://127.0.0.1:{s.server_port}/"
    video = {"format_id": "1", "url": web + "v.mp4", "ext": "mp4", "vcodec": "avc1", "acodec": "none", "height": 240, "width": 320}
    tira = {"format_id": "sb0", "format_note": "storyboard", "url": web + "sb.png", "ext": "mhtml", "protocol": "mhtml",
            "vcodec": "none", "acodec": "none", "width": 20, "height": 10, "fps": 1, "rows": 2, "columns": 2,
            "fragments": [{"url": web + "sb.png"}]}
    for formatos, cuantos in (([tira, video], 4), ([tira], 0)):
        info = {"id": "abc", "title": "Prueba", "duration": 4, "extractor": "youtube", "extractor_key": "Youtube",
                "webpage_url": "https://youtu.be/abc", "formats": formatos, "subtitles": {"es": pista(web + "s.json")}}
        with mock.patch.object(y.YoutubeDL, "extract_info", lambda *a, **k: info):
            r = y.ver("https://youtu.be/abc", t / "salida", 4)
        assert len(r["cuadros"]) == cuantos and cv2.imread(r["lamina"]) is not None, r
        assert Path(r["texto"]).read_text() == "[00:01] engranaje" and bool(r["avisos"]) == (not cuantos), r
        json.dumps(r)
    s.shutdown()
print("OK")
