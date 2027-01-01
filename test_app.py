"""Prueba del servidor y la descarga, sin red ni créditos. Uso: .venv/bin/python test_app.py"""
import json
import tempfile
import types
from pathlib import Path

import requests

import app
import fetch_ads

tmp = Path(tempfile.mkdtemp())
app.DATA, app.DESC, app.TRANS = tmp, tmp / "descargas", tmp / "transcripciones.json"
app.AJUSTES, app.DESCARGAS = tmp / "ajustes.json", tmp / "Downloads"
app.DESCARGAS.mkdir()
app.historial.DIR, app.historial.MINIATURAS, app.historial.PEQUENAS = tmp / "historial", tmp / "historial" / "miniaturas", tmp / "historial" / "miniaturas" / "p"
ANUNCIOS = [{"ad_archive_id": i, "snapshot": {"page_name": "Vilma Nuñez", "videos": [{"video_hd_url": "http://x/v"}]}} for i in ("1", "2")]
(tmp / "ads_raw.json").write_text(json.dumps({"ads": ANUNCIOS}), encoding="utf-8")
app.app.logger.disabled = True
cl = app.app.test_client()


class Respuesta:
    status_code = 200

    def __init__(self, corta):
        self.corta = corta

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def iter_content(self, n):
        yield b"video"
        if self.corta:
            raise requests.ConnectionError("corte")


# Una descarga cortada no deja archivo; la siguiente funciona y luego se reutiliza.
app.requests.get = lambda *a, **k: Respuesta(True)
r = cl.post("/api/descargar/1")
assert r.status_code == 400 and "cortó" in r.get_json()["error"]
assert not [f for f in app.DESC.rglob("*") if f.is_file()]
app.requests.get = lambda *a, **k: Respuesta(False)
r = cl.post("/api/descargar/1").get_json()
assert (r["url"], r["archivo"]) == ("/descargas/vilma-nunez/1.mp4", f"Descargas{app.os.sep}vilma-nunez-1.mp4")
assert (app.DESCARGAS / "vilma-nunez-1.mp4").read_bytes() == b"video"
app.requests.get = None
assert cl.post("/api/descargar/1").get_json()["ok"]

# Abrir y elegir carpeta: cancelar no cambia nada, y una carpeta borrada se avisa.
abiertos, elegir_real = [], app.elegir_carpeta
app.abrir = abiertos.append
assert cl.post("/api/abrir/1").get_json()["ok"] and abiertos == [app.DESCARGAS / "vilma-nunez-1.mp4"]
assert cl.post("/api/abrir/2").status_code == cl.post("/api/abrir/*").status_code == 404
app.elegir_carpeta = lambda: None
assert cl.post("/api/carpeta").get_json() == {"carpeta": "Descargas", "cambiada": False}
otra = tmp / "Año nuevo"
app.elegir_carpeta = lambda: str(otra)
assert cl.post("/api/carpeta").get_json()["cambiada"] and cl.get("/api/carpeta").get_json()["carpeta"] == str(otra)
r = cl.post("/api/descargar/1")
assert r.status_code == 400 and "elige otra carpeta" in r.get_json()["error"]
otra.mkdir()
assert cl.post("/api/descargar/1").get_json()["ok"] and [f.name for f in otra.iterdir()] == ["vilma-nunez-1.mp4"]
app.AJUSTES.unlink()
app.elegir_carpeta = elegir_real

# Transcribir: el fallo llega como mensaje, y un acierto no borra las anteriores.
app.requests.get = lambda *a, **k: Respuesta(False)
app.TRANS.write_text('{"viejo": "hola"}')


def sin_audio(*a, **k):
    raise RuntimeError("Failed to load audio: no stream")


app.transcribir = sin_audio
r = cl.post("/api/transcribir/2")
assert r.status_code == 500 and "no stream" in r.get_json()["error"]
app.transcribir = lambda path: ("texto", "es")
assert cl.post("/api/transcribir/2").get_json()["texto"] == "texto"
assert app.transcripciones() == {"viejo": "hola", "2": "texto"}
assert cl.post("/api/transcribir/2").get_json()["cache"]

# Buscar: valida, bloquea otras webs y no lanza dos a la vez.
lanzadas, hilo_real = [], app.threading.Thread
app.threading.Thread = lambda **k: types.SimpleNamespace(start=lambda: lanzadas.append(k["args"]))
for malo in [{}, {"query": "x", "pages": "abc"}, {"query": "x", "country": "--pages"}, {"query": "x", "page_id": "a b"}, {"query": "x", "status": "--x"}, {"modo": "url", "url": "hola"}, {"query": "x", "url": "--x y"}, {"query": "x", "modo": "cuenta"}]:
    assert cl.post("/api/buscar", json=malo).status_code == 400, malo
assert cl.post("/api/buscar", json={"query": "x"}, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
assert cl.get("/api/cuentas?q=x", headers={"Host": "web-ajena.com"}).status_code == 403
assert cl.post("/api/buscar", data='{"query":"x"}', content_type="text/plain").status_code == 400
assert not lanzadas
assert cl.post("/api/buscar", json={"query": "ia", "country": "ALL", "status": "INACTIVE"}, headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200
assert lanzadas[0] == ("ia", "ALL", 1, None, "INACTIVE", "")
assert cl.post("/api/buscar", json={"query": "ia"}).status_code == 409 and len(lanzadas) == 1
assert cl.get("/api/estado").get_json()["query"] == "ia"

app.threading.Thread = hilo_real

# Si un paso falla, se dice cuál y por qué, y se puede volver a buscar.
app.HERE = tmp  # ahí no está fetch_ads.py: falla sin tocar la red
app.trabajo("x", "US", 1, None, "ACTIVE", "")
assert app.estado["fase"] == "error" and app.estado["mensaje"].startswith("falló la descarga: ") and len(app.estado["mensaje"]) > 25
app.HERE = Path(app.__file__).parent

# Historial: guarda la miniatura, sobrevive a un enlace caducado y permite descargar un anuncio antiguo.
def imagen(url, **k):
    ok = "viva" in url
    return types.SimpleNamespace(status_code=200 if ok else 403, headers={"content-type": "image/jpeg"}, content=b"jpg")


app.historial.requests = types.SimpleNamespace(get=imagen, RequestException=requests.RequestException)
fila = {"anunciante": "Ana", "video": "http://x/v"}
busqueda = {"query": "Inglés online", "modo": "nicho", "country": "MX", "fetched_at": 100, "analizados": 2, "relevantes": 2, "top10": ["8", "9"],
            "ads": [{**fila, "id": "8", "thumb": "http://viva"}, {**fila, "id": "9", "thumb": "http://caducada"}]}
assert cl.get("/api/historial").get_json() == {"busquedas": []}
assert [a["thumb"] for a in app.historial.guardar(busqueda)["ads"]] == ["/miniaturas/8.jpg", "http://caducada"]
app.historial.guardar({**busqueda, "query": "otra", "fetched_at": 200})
(app.historial.DIR / "300-rota.json").write_text("{")
lista = cl.get("/api/historial").get_json()["busquedas"]
assert [b["id"] for b in lista] == ["200-otra", "100-ingles-online"] and lista[0]["thumbs"] == ["/miniaturas/8.jpg"]
assert cl.get("/miniaturas/8.jpg").data == b"jpg"
assert cl.get("/api/historial/100-ingles-online").get_json()["query"] == "Inglés online"
assert cl.get("/api/historial/no-existe").status_code == 404
(tmp / "ads_raw.json").unlink()  # el historial sirve aunque no haya búsqueda reciente
assert cl.post("/api/descargar/9").get_json()["url"] == "/descargas/ana/9.mp4"

# URL: se limpia y solo casa con esa dirección o con páginas dentro de ella.
assert fetch_ads.limpia_url(" https://www.Pagina.com/Registro/?utm=1 ") == "pagina.com/registro"
assert [fetch_ads.limpia_url(u) for u in ("hola", "", "javascript:alert(1)", "http://[x")] == [""] * 4


def con(link, texto="", tarjeta=""):
    return {"snapshot": {"link_url": link, "body": {"text": texto}, "cards": [{"link_url": tarjeta}]}}


for a in [con("https://www.a.com/registro?x=1"), con("http://a.com/registro/ok"), con("", "entra en a.com/registro."), con("https://b.com", tarjeta="https://a.com/registro")]:
    assert fetch_ads.lleva_a(a, "a.com/registro"), a
for a in [con("https://a.com/"), con("https://a.com/registro-2"), con("https://otra-a.com/registro"), con(None)]:
    assert not fetch_ads.lleva_a(a, "a.com/registro"), a
assert not fetch_ads.lleva_a(con("https://a.com.br"), "a.com") and fetch_ads.lleva_a(con("https://app.a.com/x"), "a.com")

# Si la portada redirige a la página pedida, vale todo el dominio; si no responde, solo la página.
class Pagina(types.SimpleNamespace):
    def __enter__(self): return self
    def __exit__(self, *a): pass


real = fetch_ads.requests.get
fetch_ads.requests.get = lambda url, **k: Pagina(url="https://www.a.com/registro?x=1")
assert fetch_ads.destino("a.com/registro") == "a.com" and fetch_ads.destino("a.com/otra") == "a.com/otra"


def caida(url, **k):
    raise requests.ConnectionError


fetch_ads.requests.get = caida
assert fetch_ads.destino("a.com/registro") == "a.com/registro"
fetch_ads.requests.get = real

# Miniatura ligera: se sirve si existe; si no, la original.
app.historial.PEQUENAS.mkdir(parents=True, exist_ok=True)
(app.historial.MINIATURAS / "z.jpg").write_bytes(b"grande")
assert cl.get("/miniaturas/p/z.jpg").data == b"grande"
(app.historial.PEQUENAS / "z.jpg").write_bytes(b"mini")
assert cl.get("/miniaturas/p/z.jpg").data == b"mini" and cl.get("/miniaturas/z.jpg").data == b"grande"

# El creativo se reconoce por el tamaño; si no se puede saber, cuenta como distinto.
def cabecera(url, **k):
    if "caido" in url:
        raise requests.ConnectionError
    return types.SimpleNamespace(ok=True, headers={"content-length": "10"})


fetch_ads.requests.head, real = cabecera, fetch_ads.requests.head
anuncios = [{"ad_archive_id": str(i), "snapshot": {"videos": [{"video_sd_url": u}] if u else []}} for i, u in enumerate(["http://v1", "http://v2", "http://caido", None])]
assert [a["creativo"] for a in fetch_ads.marcar_creativos(anuncios)] == ["mp4-10", "mp4-10", "mp4-2", None]
fetch_ads.requests.head = real

# Si una página falla se conservan las ya pagadas; si falla la primera, se avisa.
fetch_ads.time.sleep = lambda s: None


def api_falla_en(n):
    paginas = iter(range(1, 99))

    def get(path, **k):
        p = next(paginas)
        if p == n:
            raise requests.HTTPError("500")
        return {"searchResults": [{"ad_archive_id": str(p)}], "cursor": "c"}
    return get


fetch_ads.get = api_falla_en(3)
assert len(fetch_ads.fetch("x", "US", 5)) == 2
fetch_ads.get = api_falla_en(1)
try:
    fetch_ads.fetch("x", "US", 5)
    raise SystemExit("debía avisar del fallo")
except requests.HTTPError:
    pass
print("todo OK")
