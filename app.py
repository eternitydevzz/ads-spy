"""Servidor local del analizador: sirve el panel y lanza búsquedas, descargas y transcripciones.

Uso: .venv/bin/python app.py   →  http://localhost:8766   (otro puerto: PORT=9000 .venv/bin/python app.py)
  GET  /api/cuentas?q=Platzi          anunciantes que coinciden (1 crédito)
  POST /api/buscar  {modo, query, page_id, country, pages, status, url}   (modo: nicho, cuenta o url)
  POST /api/recargar/<id>             pide a Meta un enlace nuevo para el video o la imagen (1 crédito)
  GET  /api/estado                    progreso del trabajo
  GET  /api/historial[/<id>]          búsquedas guardadas, o una entera (0 créditos)
  POST /api/descargar/<id>            guarda el video/imagen en tu carpeta (Descargas si no eliges otra)
  POST /api/abrir/<id>                abre el archivo ya guardado
  GET  /api/carpeta                   dónde se guardan; con POST abre la ventana para elegir otra
  POST /api/transcribir/<id>          descarga si hace falta y transcribe con Whisper local
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests
from flask import Flask, jsonify, request, send_from_directory

import historial
from classify import OUT, media_de, save, slug
from fetch_ads import buscar_cuentas, limpia_url, ver_anuncio

HERE = Path(__file__).parent
WEB = HERE / "web"
DATA = HERE / "data"
DESC = DATA / "descargas"
TRANS = DATA / "transcripciones.json"
AJUSTES = DATA / "ajustes.json"
DESCARGAS = Path.home() / "Downloads"  # en español se ve como «Descargas», pero en el disco se llama así
PY = sys.executable
app = Flask(__name__, static_folder=None)

OCUPADO = ("descargando anuncios", "clasificando", "guardando")
estado = {"fase": "inactivo", "mensaje": "", "inicio": None, "modo": None, "query": None, "country": None, "url": None, "pages": None}
lock = threading.Lock()
lock_descarga = threading.Lock()
lock_voz = threading.Lock()


@app.before_request
def solo_desde_el_panel():
    """Otra web abierta en el navegador no puede llamar a la API: gastaría créditos."""
    if request.path.startswith("/api/") and (
        request.host.split(":")[0] not in ("localhost", "127.0.0.1") or request.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site")
    ):
        return jsonify(error="petición de otra web, bloqueada"), 403


@app.errorhandler(500)
def error_interno(e):
    return jsonify(error=f"error interno: {e.original_exception or e}"), 500


def _run(cmd, fase):
    with lock:
        estado.update(fase=fase, mensaje="")
    p = subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
    for cruda in p.stdout:
        line = "".join(ch for ch in cruda.rstrip() if ch.isprintable())
        if line and "it/s" not in line and "warn" not in line.lower():
            with lock:
                estado["mensaje"] = line
    return p.wait()


def trabajo(query, country, pages, page_id, status, url, recarga=None):
    try:
        _trabajo(query, country, pages, page_id, status, url, recarga)
    except Exception as e:  # sin esto la fase se queda en "descargando" y bloquea las siguientes búsquedas
        with lock:
            estado.update(fase="error", mensaje=f"error inesperado: {e}")


def _trabajo(query, country, pages, page_id, status, url, recarga):
    fetch = [PY, "fetch_ads.py", "--country", country, "--pages", str(pages), "--status", status]
    if page_id:
        fetch += ["--page-id", page_id]
    if url:
        fetch += [f"--url={url}"]
    fetch += ["--", query]  # tras "--", un nicho que empiece por guion no se toma por opción
    for cmd, fase, paso in ((fetch, OCUPADO[0], "la descarga"), ([PY, "classify.py"], OCUPADO[1], "la clasificación")):
        if _run(cmd, fase) != 0:
            with lock:
                estado.update(fase="error", mensaje=f"falló {paso}: {estado['mensaje']}")
            return
    with lock:
        estado.update(fase=OCUPADO[2], mensaje="guardando en el historial")
    try:
        save(historial.guardar(json.loads(OUT.read_text(encoding="utf-8")), recarga))
        mensaje = "actualizada en el historial" if recarga else "guardada en el historial"
    except (OSError, ValueError, KeyError) as e:
        app.logger.exception("historial")
        mensaje = f"OJO: no se pudo guardar en el historial ({e})"
    with lock:
        estado.update(fase="listo", mensaje=mensaje)


# ---------- utilidades de anuncios ----------

def cargar_ads():
    path = DATA / "ads_raw.json"
    return {ad["ad_archive_id"]: ad for ad in json.loads(path.read_text(encoding="utf-8"))["ads"]} if path.exists() else {}


def descargar(ad_id):
    if ad := historial.buscar_anuncio(ad_id):  # primero el historial: ahí están los enlaces recargados
        anunciante = ad["anunciante"]
        url, ext = (ad["video"], "mp4") if ad.get("video") else (ad.get("imagen"), "jpg")
    elif ad := cargar_ads().get(ad_id):
        (url, ext), anunciante = media_de(ad), ad["snapshot"].get("page_name")
    else:
        return None, "anuncio no encontrado"
    if not url:
        return None, "este anuncio no tiene video ni imagen descargable"
    with lock_descarga:
        # Se busca en todas las carpetas: el anunciante puede haber cambiado de nombre.
        ya = next(DESC.glob(f"*/{ad_id}.{ext}"), None)
        if ya:
            return ya, None
        path = DESC / slug(anunciante) / f"{ad_id}.{ext}"
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".parte")
        try:
            with requests.get(url, timeout=120, stream=True) as r:
                if r.status_code != 200:
                    return None, f"Meta respondió {r.status_code}: el enlace pudo caducar, pulsa Recargar"
                with open(tmp, "wb") as f:
                    for chunk in r.iter_content(1 << 16):
                        f.write(chunk)
            tmp.replace(path)
        except requests.RequestException:
            return None, "se cortó la descarga: vuelve a intentarlo"
        finally:
            tmp.unlink(missing_ok=True)
    return path, None


def carpeta():
    try:
        return Path(json.loads(AJUSTES.read_text(encoding="utf-8"))["carpeta"])
    except (OSError, ValueError, KeyError):
        return DESCARGAS


def nombre_carpeta():
    return "Descargas" if carpeta() == DESCARGAS else str(carpeta())


def guardar_copia(path):
    """Copia a la carpeta elegida. La de data/ se queda: la usan el reproductor y la transcripción."""
    destino = carpeta() / f"{path.parent.name}-{path.name}"
    if not destino.exists():
        tmp = destino.with_name(destino.name + ".parte")
        try:
            shutil.copyfile(path, tmp)
            tmp.replace(destino)
        finally:
            tmp.unlink(missing_ok=True)
    return destino


def elegir_carpeta():
    """Ventana del sistema para elegir carpeta; None si se cancela."""
    actual = str(carpeta() if carpeta().is_dir() else Path.home())
    if sys.platform == "darwin":
        guion = ("on run argv", "activate", 'POSIX path of (choose folder with prompt "¿Dónde guardo los anuncios?" default location (POSIX file (item 1 of argv)))', "end run")
        cmd = ["osascript", *(x for linea in guion for x in ("-e", linea)), actual]
    else:
        cmd = ["powershell", "-NoProfile", "-STA", "-Command",
               "[Console]::OutputEncoding=[Text.Encoding]::UTF8; Add-Type -AssemblyName System.Windows.Forms; "
               "$d=New-Object System.Windows.Forms.FolderBrowserDialog; $d.SelectedPath=$env:CARPETA; "
               "$v=New-Object System.Windows.Forms.Form -Property @{TopMost=$true}; "
               "if($d.ShowDialog($v) -eq 'OK'){$d.SelectedPath}"]
    r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", env={**os.environ, "CARPETA": actual})
    if r.returncode and "-128" not in r.stderr:  # -128: el usuario pulsó Cancelar
        raise OSError(r.stderr.strip() or "no se abrió la ventana")
    return r.stdout.strip() or None


def abrir(path):
    if sys.platform == "win32":
        os.startfile(path)
    else:
        subprocess.run(["open", str(path)], check=True)


def transcripciones():
    return json.loads(TRANS.read_text(encoding="utf-8")) if TRANS.exists() else {}


def transcribir(path):
    """Texto e idioma del video, con Whisper en este ordenador. Se importa aquí porque tarda en cargar."""
    if sys.platform == "darwin":
        import mlx_whisper

        r = mlx_whisper.transcribe(str(path), path_or_hf_repo="mlx-community/whisper-small-mlx")
        return (r.get("text") or "").strip(), r.get("language")
    from faster_whisper import WhisperModel

    trozos, info = WhisperModel("small", device="cpu", compute_type="int8").transcribe(str(path))
    return "".join(t.text for t in trozos).strip(), info.language


# ---------- rutas ----------

@app.get("/")
def index():
    return send_from_directory(WEB, "index.html")


@app.get("/descargas/<path:name>")
def descargas(name):
    return send_from_directory(DESC, name)


@app.get("/miniaturas/p/<name>")
def miniatura_pequena(name):
    """La versión ligera; si no se pudo crear, la original."""
    return send_from_directory(historial.PEQUENAS if (historial.PEQUENAS / name).is_file() else historial.MINIATURAS, name)


@app.get("/miniaturas/<name>")
def miniatura(name):
    return send_from_directory(historial.MINIATURAS, name)


@app.get("/api/historial")
def api_historial():
    return jsonify(busquedas=historial.listar())


@app.get("/api/historial/<id_>")
def api_busqueda(id_):
    if not (historial.DIR / f"{id_}.json").is_file():
        return jsonify(error="esa búsqueda ya no está en el historial"), 404
    return send_from_directory(historial.DIR, f"{id_}.json")


@app.get("/<path:name>")
def static_file(name):
    return send_from_directory(WEB, name)


@app.get("/api/cuentas")
def api_cuentas():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify(error="falta el nombre"), 400
    try:
        return jsonify(cuentas=buscar_cuentas(q))
    except Exception as e:
        return jsonify(error=str(e)), 502


@app.post("/api/buscar")
def buscar():
    d = request.get_json(silent=True) or {}
    query = str(d.get("query") or "").strip()
    url = limpia_url(str(d.get("url") or ""))
    if (d.get("url") or d.get("modo") == "url") and not url:
        return jsonify(error="esa URL no es válida, ej: pagina.com/registro"), 400
    if d.get("modo") == "url":
        query = url
    if not query:
        return jsonify(error="falta el nicho o la cuenta"), 400
    country = str(d.get("country") or "US").upper()
    page_id = str(d.get("page_id") or "") or None
    try:
        pages = max(1, min(int(d.get("pages") or 1), 50))
    except (TypeError, ValueError):
        return jsonify(error="el número de páginas no es válido"), 400
    if country != "ALL" and not (len(country) == 2 and country.isalpha()):
        return jsonify(error="el país no es válido"), 400
    recarga = d.get("recarga") if isinstance(d.get("recarga"), int) else None  # fecha original de la búsqueda guardada que se actualiza
    status = str(d.get("status") or "ACTIVE").upper()
    if status not in ("ACTIVE", "INACTIVE", "ALL"):
        return jsonify(error="el estado no es válido"), 400
    if page_id and not page_id.isdigit():
        return jsonify(error="la cuenta no es válida"), 400
    ad_id = str(d.get("ad_id") or "")
    if d.get("modo") == "cuenta" and not page_id and ad_id.isdigit():
        # Búsquedas guardadas antes de apuntar la cuenta: se saca de uno de sus anuncios (1 crédito).
        with lock:
            if estado["fase"] in OCUPADO:
                return jsonify(error="ya hay una búsqueda en marcha"), 409
        try:
            page_id = str(ver_anuncio(ad_id).get("pageID") or "")
        except (requests.RequestException, RuntimeError, ValueError) as e:
            return jsonify(error=f"no se pudo recargar: {e}"), 502
        if not page_id.isdigit():
            return jsonify(error="Meta no dice de qué cuenta es: haz la búsqueda de nuevo"), 502
    if d.get("modo") == "cuenta" and not page_id:
        return jsonify(error="elige una cuenta de la lista"), 400
    # Comprobar y marcar dentro del candado: dos clics seguidos no pueden lanzar dos búsquedas.
    with lock:
        if estado["fase"] in OCUPADO:
            return jsonify(error="ya hay una búsqueda en marcha"), 409
        estado.update(fase=OCUPADO[0], mensaje="", inicio=time.time(), modo="cuenta" if page_id else "url" if url else "nicho",
                      query=query, country=country, url=url, pages=pages)
    threading.Thread(target=trabajo, args=(query, country, pages, page_id, status, url, recarga), daemon=True).start()
    return jsonify(ok=True)


@app.get("/api/estado")
def api_estado():
    with lock:
        return jsonify(estado)


@app.post("/api/recargar/<ad_id>")
def api_recargar(ad_id):
    if not ad_id.isdigit():
        return jsonify(error="anuncio no encontrado"), 404
    try:
        url, ext = media_de(ver_anuncio(ad_id))
    except (requests.RequestException, RuntimeError, ValueError) as e:
        return jsonify(error=f"no se pudo recargar: {e}"), 502
    if not url:
        return jsonify(error="Meta ya no muestra el video ni la imagen de este anuncio"), 404
    cambio = {"video" if ext == "mp4" else "imagen": url}
    with lock:  # dos recargas a la vez se pisarían el archivo
        historial.cambiar_anuncio(ad_id, cambio)
        if OUT.exists():
            save(historial.con_cambio(json.loads(OUT.read_text(encoding="utf-8")), ad_id, cambio))
    return jsonify(cambio)


@app.post("/api/descargar/<ad_id>")
def api_descargar(ad_id):
    path, err = descargar(ad_id)
    if err:
        return jsonify(error=err), 400
    try:
        destino = guardar_copia(path)
    except OSError as e:
        return jsonify(error=f"no se pudo guardar en {nombre_carpeta()} ({e.strerror or e}): elige otra carpeta"), 400
    return jsonify(ok=True, archivo=f"{nombre_carpeta()}{os.sep}{destino.name}", url=f"/descargas/{path.relative_to(DESC).as_posix()}")


@app.post("/api/abrir/<ad_id>")
def api_abrir(ad_id):
    path = next((p for ext in ("mp4", "jpg") for p in carpeta().glob(f"*-{ad_id}.{ext}")), None) if ad_id.isdigit() else None
    if not path:
        return jsonify(error="ese archivo ya no está en la carpeta: pulsa Descargar"), 404
    try:
        abrir(path)
    except (OSError, subprocess.CalledProcessError):
        return jsonify(error=f"no se pudo abrir {path.name}"), 500
    return jsonify(ok=True)


@app.get("/api/carpeta")
def api_carpeta():
    return jsonify(carpeta=nombre_carpeta())


@app.post("/api/carpeta")
def api_elegir_carpeta():
    try:
        nueva = elegir_carpeta()
    except OSError as e:
        return jsonify(error=f"no se pudo elegir la carpeta: {e}"), 500
    if nueva:
        AJUSTES.write_text(json.dumps({"carpeta": str(Path(nueva))}, ensure_ascii=False), encoding="utf-8")
    return jsonify(carpeta=nombre_carpeta(), cambiada=bool(nueva))


@app.get("/api/transcripciones")
def api_transcripciones():
    return jsonify(transcripciones())


@app.post("/api/transcribir/<ad_id>")
def api_transcribir(ad_id):
    if ad_id in (t := transcripciones()):
        return jsonify(ok=True, texto=t[ad_id], cache=True)
    path, err = descargar(ad_id)
    if err:
        return jsonify(error=err), 400
    if path.suffix != ".mp4":
        return jsonify(error="este anuncio es una imagen, no tiene audio"), 400
    with lock_voz:  # de una en una: dos a la vez se pisarían el archivo y la memoria
        if ad_id in (t := transcripciones()):  # la acabó otra petición mientras esta esperaba
            return jsonify(ok=True, texto=t[ad_id], cache=True)
        try:
            texto, idioma = transcribir(path)
        except Exception as e:  # sin audio, sin ffmpeg o sin modelo: que se vea en la ficha
            app.logger.exception("transcripción de %s", ad_id)
            motivo = str(e).strip().splitlines() or [type(e).__name__]
            return jsonify(error=f"no se pudo transcribir (¿el video tiene sonido?): {motivo[-1][:160]}"), 500
        tmp = TRANS.with_suffix(".tmp")
        tmp.write_text(json.dumps({**transcripciones(), ad_id: texto}, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(TRANS)
    return jsonify(ok=True, texto=texto, idioma=idioma)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8766")))
