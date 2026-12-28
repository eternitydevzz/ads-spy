"""Historial de búsquedas: cada una en data/historial/<id>.json, con sus miniaturas y sin videos.

Los enlaces de Meta caducan a los 4 días; por eso las miniaturas se guardan aquí.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image

from classify import slug

DIR = Path(__file__).parent / "data" / "historial"
MINIATURAS = DIR / "miniaturas"
PEQUENAS = MINIATURAS / "p"  # Meta las da a 1080x1920: 96 a la vez son 700 MB de memoria en el navegador


def reducir(path: Path) -> None:
    """Crea la versión ligera. Si falla, la app usa la original."""
    destino = PEQUENAS / path.name
    if destino.exists():
        return
    PEQUENAS.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_suffix(".tmp")
    try:
        with Image.open(path) as im:
            ligera = im.convert("RGB")
        ligera.thumbnail((400, 4000))
        ligera.save(tmp, "JPEG", quality=80)
        tmp.replace(destino)
    except (OSError, Image.DecompressionBombError):
        tmp.unlink(missing_ok=True)


def _miniatura(ad: dict) -> dict:
    """El anuncio con su miniatura guardada en el Mac; si no se puede bajar, se queda como está."""
    url, path = ad.get("thumb") or "", MINIATURAS / f'{ad["id"]}.jpg'
    if not path.exists():
        if not url.startswith("http"):
            return ad
        try:
            r = requests.get(url, timeout=20)
        except requests.RequestException:
            return ad
        if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
            return ad
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(r.content)
        tmp.replace(path)
    reducir(path)
    return {**ad, "thumb": f"/miniaturas/{path.name}"}


def guardar(d: dict) -> dict:
    """Guarda la búsqueda y la devuelve con las miniaturas locales."""
    MINIATURAS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as hilos:
        d = {**d, "ads": list(hilos.map(_miniatura, d["ads"]))}
    path = DIR / f'{d["fetched_at"]}-{slug(d["query"])}.json'
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    return d


def _todas():
    # El id empieza por la fecha en segundos: ordenar por nombre es ordenar por fecha.
    for path in sorted(DIR.glob("*.json"), reverse=True):
        try:
            yield path.stem, json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            continue  # un archivo dañado no debe esconder el resto


def listar() -> list[dict]:
    salida = []
    for id_, d in _todas():
        por_id = {a["id"]: a for a in d["ads"]}
        top = [por_id[i] for i in d["top10"] if i in por_id]
        salida.append({
            "id": id_,
            **{k: d[k] for k in ("query", "modo", "country", "fetched_at", "analizados", "relevantes")},
            "url": d.get("url", ""),
            "estado": d.get("estado", "ACTIVE"),
            "thumbs": [a["thumb"] for a in top if (a.get("thumb") or "").startswith("/")][:5],
        })
    return salida


def buscar_anuncio(ad_id: str) -> dict | None:
    return next((a for _, d in _todas() for a in d["ads"] if a["id"] == ad_id), None)
