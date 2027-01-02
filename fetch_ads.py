"""Descarga anuncios de la biblioteca de Meta con ScrapeCreators.

Por nicho:   .venv/bin/python fetch_ads.py "curso inteligencia artificial" --country US --pages 1
Por cuenta:  .venv/bin/python fetch_ads.py "Platzi" --page-id 199183900150149 --country US --pages 1
Por URL:     .venv/bin/python fetch_ads.py --url pagina.com/registro --country ALL   (con --page-id, solo los de esa cuenta)
Guarda data/ads_raw.json. Cada página cuesta 1 crédito: 30 anuncios la primera, 10 las siguientes.
"""
import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

import requests

from classify import media_de, texto_completo

ENV = Path.home() / ".config/last30days/.env"
if ENV.exists():
    for line in ENV.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"'))

KEY = os.environ.get("SCRAPECREATORS_API_KEY")

BASE = "https://api.scrapecreators.com/v1/facebook/adLibrary"
OUT = Path(__file__).parent / "data" / "ads_raw.json"


def get(path: str, **params) -> dict:
    if not KEY:
        raise RuntimeError(f"falta SCRAPECREATORS_API_KEY en {ENV}")
    r = requests.get(f"{BASE}/{path}", headers={"x-api-key": KEY}, params=params, timeout=60)
    if not r.ok:
        raise requests.HTTPError(f"el servicio respondió {r.status_code} {r.reason}")  # sin la URL: el mensaje sale en pantalla
    return r.json()


def limpia_url(u: str) -> str:
    """"https://www.Pagina.com/registro/?x=1" -> "pagina.com/registro"; vacío si no es una dirección web."""
    u = u.strip().lower()
    try:
        p = urlsplit(u if "://" in u else "//" + u)
        host = (p.hostname or "").removeprefix("www.")
    except ValueError:
        return ""
    return host + p.path.rstrip("/") if re.fullmatch(r"[\w-]+(\.[\w-]+)+", host) else ""


def lleva_a(ad: dict, url: str) -> bool:
    """El botón, una tarjeta o el texto del anuncio llevan a esa dirección, o a una página dentro de ella."""
    s = ad.get("snapshot", {})
    donde = "\n".join([s.get("link_url") or "", *(c.get("link_url") or "" for c in s.get("cards") or []), texto_completo(ad)])
    return bool(re.search(rf"(?<![\w-]){re.escape(url)}(?![\w-]|\.\w)", donde.lower()))


def destino(url: str) -> str:
    """Si la portada redirige a esa página, vale cualquier anuncio del dominio."""
    host = url.split("/")[0]
    try:
        with requests.get(f"https://{host}", timeout=10, stream=True) as r:
            return host if limpia_url(r.url) == url else url
    except requests.RequestException:
        return url


def creativo(ad: dict) -> str | None:
    """Identifica el video o la imagen por su tamaño en bytes, sin descargarlo.

    shortcut: el mismo video recodificado cuenta como otro; comparar fotogramas si llega a molestar.
    """
    url, ext = media_de(ad)
    if not url:
        return None
    try:
        r = requests.head(url, timeout=15)
        tam = r.headers.get("content-length") if r.ok else None
    except requests.RequestException:
        tam = None
    return f"{ext}-{tam or ad['ad_archive_id']}"  # sin tamaño se trata como distinto: mejor repetir que ocultar


def marcar_creativos(ads: list[dict]) -> list[dict]:
    with ThreadPoolExecutor(8) as hilos:
        return [{**ad, "creativo": c} for ad, c in zip(ads, hilos.map(creativo, ads), strict=True)]


def buscar_cuentas(query: str) -> list[dict]:
    """Anunciantes que coinciden con un nombre (1 crédito)."""
    d = get("search/companies", query=query)
    return [
        {k: c.get(k) for k in ("page_id", "name", "page_alias", "category", "likes", "verification", "country", "ig_username", "ig_followers", "image_uri")}
        for c in d.get("searchResults") or []
    ]


def ver_anuncio(ad_id: str) -> dict:
    """Un solo anuncio, con enlaces recién sacados de Meta (1 crédito)."""
    return get("ad", id=ad_id)


def fetch(query: str, country: str, pages: int, page_id: str | None = None, status: str = "ACTIVE") -> list[dict]:
    seen: dict[str, dict] = {}
    cursor = None
    for page in range(1, pages + 1):
        if page_id:
            params = {"pageId": page_id, "country": country, "status": status}
        else:
            params = {"query": query, "country": country, "status": status}
        if cursor:
            params["cursor"] = cursor
        try:
            d = get("company/ads" if page_id else "search/ads", **params)
        except requests.RequestException as e:
            if not seen:
                raise
            # Las páginas anteriores ya se pagaron: se analizan aunque falle una.
            print(f"página {page} falló ({e}): sigo con los {len(seen)} anuncios ya descargados", flush=True)
            break
        ads = d.get("results") if page_id else d.get("searchResults")
        ads = ads or []
        for ad in ads:
            seen.setdefault(ad["ad_archive_id"], ad)
        cursor = d.get("cursor")
        print(f"página {page}: {len(ads)} anuncios · únicos {len(seen)} · créditos restantes {d.get('credits_remaining')}", flush=True)
        if not ads or not cursor:
            break
        time.sleep(0.4)
    return list(seen.values())


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("query", nargs="?")
    p.add_argument("--url", default="", type=limpia_url)
    p.add_argument("--country", default="US")
    p.add_argument("--pages", type=int, default=1)
    p.add_argument("--page-id", default=None)
    p.add_argument("--status", default="ACTIVE", choices=["ACTIVE", "INACTIVE", "ALL"])
    a = p.parse_args()
    if not a.query and not a.url:
        p.error("falta el nicho, la cuenta o --url")
    a.query = a.query or a.url
    # Meta encuentra por dominio, no por la URL entera: se busca el dominio y se filtra aquí.
    buscado = a.query if a.page_id or not a.url else a.url.split("/")[0]
    try:
        ads = fetch(buscado, a.country, a.pages, a.page_id, a.status)
    except (requests.RequestException, RuntimeError) as e:
        sys.exit(f"ScrapeCreators: {e}")
    if not ads:
        sys.exit("Meta no devuelve anuncios para esa búsqueda (se conserva la anterior)")
    if a.url:
        filtro = destino(a.url)
        descargados, ads = len(ads), [ad for ad in ads if lleva_a(ad, filtro)]
        if not ads:
            sys.exit(f"ninguno de los {descargados} anuncios descargados lleva a {a.url} (se conserva la búsqueda anterior)")
        print(f"{len(ads)} de {descargados} anuncios llevan a {a.url}", flush=True)
    OUT.parent.mkdir(exist_ok=True)
    modo = "cuenta" if a.page_id else "url" if a.url else "nicho"
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(
        {"query": a.query, "country": a.country, "estado": a.status, "url": a.url, "modo": modo, "page_id": a.page_id, "pages": a.pages, "fetched_at": int(time.time()), "ads": marcar_creativos(ads)},
        ensure_ascii=False,
    ), encoding="utf-8")
    tmp.replace(OUT)
    print(f"{len(ads)} anuncios guardados")
