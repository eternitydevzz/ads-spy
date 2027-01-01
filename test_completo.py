"""Prueba de punta a punta con la IA de verdad y anuncios inventados: 0 créditos, pero descarga los modelos.

Trabaja en una copia temporal, así que no toca tus datos. Con un audio de voz prueba también la transcripción.
Uso: python test_completo.py [voz.wav]
"""
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from PIL import Image

AQUI = Path(__file__).resolve().parent
VOZ = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else b""
copia = Path(tempfile.mkdtemp()) / "Prueba con eñe"
copia.mkdir()
for f in ("app.py", "classify.py", "fetch_ads.py", "historial.py"):
    shutil.copy(AQUI / f, copia)
shutil.copytree(AQUI / "web", copia / "web", ignore=shutil.ignore_patterns("results.json"))
sys.path.insert(0, str(copia))
import app  # noqa: E402

foto = io.BytesIO()
Image.new("RGB", (1080, 1920), "navy").save(foto, "JPEG")


class Meta(BaseHTTPRequestHandler):
    """Hace de servidor de Meta: una foto y un video."""

    def do_GET(self):
        es_foto = self.path == "/foto"
        cuerpo = foto.getvalue() if es_foto else VOZ
        self.send_response(200)
        self.send_header("content-type", "image/jpeg" if es_foto else "video/mp4")
        self.send_header("content-length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *a):
        pass


meta = HTTPServer(("127.0.0.1", 0), Meta)
threading.Thread(target=meta.serve_forever, daemon=True).start()
WEB = f"http://127.0.0.1:{meta.server_port}"
TEXTOS = [("Academia Ñandú", "Curso de IA: aprende inteligencia artificial 🚀. Comenta la palabra “CURSO”"),
          ("Escuela Niño", "Domina la IA desde cero. ¡Inscríbete hoy por solo $97 USD!")]
ads = [{"ad_archive_id": str(i), "page_id": str(i), "is_active": True, "start_date_string": "2026-01-01", "creativo": f"mp4-{i}",
        "snapshot": {"page_name": n, "title": "Curso de IA", "body": {"text": t}, "display_format": "VIDEO",
                     "videos": [{"video_hd_url": f"{WEB}/video", "video_preview_image_url": f"{WEB}/foto"}]}} for i, (n, t) in enumerate(TEXTOS, 1)]

# Sin clave, el fallo llega con sus tildes a la pantalla.
os.environ["SCRAPECREATORS_API_KEY"] = ""
app.trabajo("diseño", "ES", 1, None, "ACTIVE", "")
assert app.estado["mensaje"].startswith("falló la descarga: ScrapeCreators: falta SCRAPECREATORS_API_KEY"), app.estado

# Con la descarga ya hecha, clasifica la IA real y se guarda en el historial.
correr = app._run


def sin_descargar(cmd, fase):
    if "fetch_ads.py" not in cmd:
        return correr(cmd, fase)
    (copia / "data").mkdir(exist_ok=True)
    (copia / "data" / "ads_raw.json").write_text(json.dumps(
        {"query": "curso ia", "country": "ES", "estado": "ACTIVE", "url": "", "modo": "nicho", "fetched_at": int(time.time()), "ads": ads},
        ensure_ascii=False), encoding="utf-8")
    return 0


app._run = sin_descargar
app.trabajo("curso ia", "ES", 1, None, "ACTIVE", "")
assert app.estado["fase"] == "listo" and app.estado["mensaje"] == "guardada en el historial", app.estado
cl = app.app.test_client()
b = cl.get("/api/historial").get_json()["busquedas"][0]
d = cl.get(f"/api/historial/{b['id']}").get_json()
assert [a["anunciante"] for a in d["ads"]] == [n for n, _ in TEXTOS] and "🚀" in d["ads"][0]["texto"]
assert d["ads"][0]["labels"]["llamada"] == "comentar" and d["ads"][1]["labels"]["oferta"] == "precio_explicito"
assert cl.get("/miniaturas/1.jpg").data == foto.getvalue()
assert Image.open(io.BytesIO(cl.get("/miniaturas/p/1.jpg").data)).width == 400
app.DESCARGAS = app.DATA  # para no dejar nada en la carpeta Descargas de verdad
r = cl.post("/api/descargar/1").get_json()
assert r.get("url") == "/descargas/academia-nandu/1.mp4" and cl.get(r["url"]).data == VOZ, r
if VOZ:
    r = cl.post("/api/transcribir/1").get_json()
    print("transcripción:", r)
    assert r.get("texto"), r
print(f"todo OK: IA en {d['segundos']} s")
