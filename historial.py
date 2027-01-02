"""Historial de búsquedas: cada una en data/historial/<id>.json, con sus miniaturas y sin videos.

Los enlaces de Meta caducan a los 4 días; por eso las miniaturas se guardan aquí.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from PIL import Image

from classify import elegir_top, slug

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


def unir(nueva: dict, vieja: dict) -> dict:
    """La búsqueda recargada, más los anuncios de la anterior que Meta ya no ha devuelto."""
    def ids(a):
        return {a["id"], *(c["id"] for c in a.get("copias") or [])}

    def texto(a):
        return a["anunciante"], a.get("titulo"), a.get("texto")

    salen = {i for a in nueva["ads"] for i in ids(a)}
    grupos = {texto(a): a["grupo"] for a in nueva["ads"] if "grupo" in a}
    libre = max(grupos.values(), default=-1) + 1  # los números de grupo son de cada búsqueda: que no se mezclen
    quedan = [
        {**a, "no_salio": True, **({"grupo": grupos.get(texto(a), libre + a["grupo"])} if "grupo" in a else {})}
        for a in vieja["ads"] if not ids(a) & salen
    ]
    ads = [*nueva["ads"], *quedan]
    relevantes = [a for a in ads if a.get("relevante", 1) >= 0.5]
    return {
        **nueva,
        "ads": ads,
        "total_biblioteca": nueva["total_biblioteca"] + sum(len(ids(a)) for a in quedan),
        "unicos": nueva["unicos"] + len(quedan),
        "analizados": len(ads),
        "relevantes": len(relevantes),
        "top10": [a["id"] for a in elegir_top(relevantes, nueva["max_por_anunciante"])],
    }


def guardar(d: dict, recarga: int | None = None) -> dict:
    """Guarda la búsqueda y la devuelve con las miniaturas locales. Con `recarga` (la fecha original de una guardada), la actualiza."""
    vieja = next(((DIR / f"{id_}.json", v) for id_, v in _todas() if v.get("creada", v["fetched_at"]) == recarga and v["query"] == d["query"]), None) if recarga else None
    if vieja:
        d = {**unir(d, vieja[1]), "creada": recarga}  # no cambia al recargar: otra pestaña la sigue reconociendo
    MINIATURAS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as hilos:
        d = {**d, "ads": list(hilos.map(_miniatura, d["ads"]))}
    path = DIR / f'{d["fetched_at"]}-{slug(d["query"])}.json'
    _escribir(path, d)
    if vieja and vieja[0] != path:
        vieja[0].unlink()  # al final: si algo falla antes, la anterior sigue ahí
    return d


def _escribir(path: Path, d: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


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


def con_cambio(d: dict, ad_id: str, cambio: dict) -> dict:
    return {**d, "ads": [{**a, **cambio} if a["id"] == ad_id else a for a in d["ads"]]}


def cambiar_anuncio(ad_id: str, cambio: dict) -> None:
    """Aplica el cambio en todas las búsquedas donde sale ese anuncio."""
    for id_, d in _todas():
        if any(a["id"] == ad_id for a in d["ads"]):
            _escribir(DIR / f"{id_}.json", con_cambio(d, ad_id, cambio))


def buscar_anuncio(ad_id: str) -> dict | None:
    return next((a for _, d in _todas() for a in d["ads"] if a["id"] == ad_id), None)
