"""Clasifica cada anuncio con Laya, un modelo local y gratis, y agrega los resultados.

Uso: .venv/bin/python classify.py
Lee data/ads_raw.json y escribe web/results.json (lo que consume el panel).
"""
import json
import re
import time
import unicodedata
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
RAW = HERE / "data" / "ads_raw.json"
OUT = HERE / "web" / "results.json"
MAX_POR_ANUNCIANTE = 2  # en el top 10 de un nicho; en modo cuenta no aplica

QUESTIONS = {
    "gancho": {
        "type": "choice",
        "instructions": "What kind of hook does the ad use in its headline `titulo` or the first sentence of `texto`?",
        "criteria": {
            "promesa": "Promises a concrete result or benefit",
            "pregunta": "Opens with a question to the reader",
            "dolor_directo": "Names a pain, fear or frustration of the reader",
            "afirmacion_osada": "A bold, provocative or counterintuitive statement",
            "curiosidad": "Hints at something without revealing it",
            "demostracion": "Shows the product or the AI working, or a live example",
        },
    },
    "formato": {
        "type": "choice",
        "instructions": "What is the creative format of the ad, judging from `formato_meta`, `texto` and `titulo`?",
        "criteria": {
            "guion_corto": "Short video script or short copy that goes straight to the point",
            "tutorial": "Step-by-step teaching or explaining how something works",
            "cara_a_camara": "A person talking directly to the camera",
            "testimonio": "A customer or student telling their result",
            "pantalla": "Screen recording or product interface being shown",
        },
    },
    "oferta": {
        "type": "choice",
        "instructions": "What does the ad offer?",
        "criteria": {
            "sin_oferta": "Nothing concrete is offered for free and no price is mentioned",
            "material_gratis": "Something is given away for free: a guide, a free class, a free trial, a template",
            "precio_explicito": "A price or a discount is mentioned",
        },
    },
    "llamada": {
        "type": "choice",
        "instructions": "What is the ad's call to action, judging from `cta` and the end of `texto`?",
        "criteria": {
            "clic_link": "Click the link, learn more, see details, install",
            "comentar": "Comment a word or reply to receive something",
            "mensaje": "Send a message on WhatsApp or Messenger",
            "registrarse": "Sign up, book a call, register for a class",
        },
    },
    "consciencia": {
        "type": "choice",
        "instructions": "What level of awareness does the ad assume in the reader?",
        "criteria": {
            "del_problema": "The reader knows they have a problem but not the solutions",
            "de_la_solucion": "The reader knows solutions of this kind exist",
            "del_producto": "The reader already knows this product or brand",
        },
    },
    "gancho_fuerza": {
        "type": "score",
        "instructions": "How strong is the hook at stopping the scroll?",
        "criteria": ["Weak, generic opening", "Clear but common opening", "Specific opening with a number, a demo or a strong contrast"],
    },
    "muestra_resultado": {
        "type": "noul",
        "instructions": "Does the ad show a concrete result, such as a number, a before/after, or a specific case?",
        "criteria": {"true": "A concrete, specific result is shown", "false": "Only promises, no specific result"},
    },
    "prueba_real": {
        "type": "noul",
        "instructions": "Does the ad include verifiable proof such as a named testimonial, a user count, an award, or a screenshot?",
        "criteria": {"true": "Contains a concrete, checkable proof element", "false": "Only claims and promises, no proof"},
    },
}

LABELS = {k: list(q["criteria"]) for k, q in QUESTIONS.items() if q["type"] == "choice"}


def _real(t: str | None) -> str | None:
    """Los anuncios de catálogo traen "{{product.name}}" en vez de texto: el de verdad está en las tarjetas."""
    return t if t and "{{" not in t else None


def state_of(ad: dict) -> dict:
    s = ad.get("snapshot", {})
    cards = s.get("cards") or []
    texto = _real((s.get("body") or {}).get("text")) or " ".join(filter(None, (_real(c.get("body")) for c in cards)))
    return {
        "anunciante": s.get("page_name"),
        "titulo": _real(s.get("title")) or next(filter(None, (_real(c.get("title")) for c in cards)), None),
        "texto": texto[:1500],
        "cta": s.get("cta_text"),
        "formato_meta": s.get("display_format"),
    }


def texto_completo(ad: dict) -> str:
    """Todo el texto sin recortar (título, cuerpo y tarjetas): lo usan las reglas fijas."""
    s = ad.get("snapshot", {})
    trozos = [s.get("title"), (s.get("body") or {}).get("text")]
    for c in s.get("cards") or []:
        trozos += [c.get("title"), c.get("body")]
    return "\n".join(dict.fromkeys(t for t in trozos if _real(t)))


def thumb_of(ad: dict) -> str | None:
    s = ad.get("snapshot", {})
    for x in [*(s.get("videos") or []), *(s.get("images") or []), *(s.get("cards") or [])]:
        u = x.get("video_preview_image_url") or x.get("resized_image_url") or x.get("original_image_url")
        if u:
            return u
    return None


def media_de(ad: dict) -> tuple[str | None, str | None]:
    """Primer video o imagen descargable del anuncio, con su extensión."""
    s = ad.get("snapshot", {})
    for x in [*(s.get("videos") or []), *(s.get("images") or []), *(s.get("cards") or [])]:
        if u := x.get("video_hd_url") or x.get("video_sd_url"):
            return u, "mp4"
        if u := x.get("original_image_url") or x.get("resized_image_url"):
            return u, "jpg"
    return None, None


def cta_de(ad: dict) -> dict:
    """A dónde lleva el botón del anuncio."""
    s = ad.get("snapshot", {})
    return {"tipo": s.get("cta_type"), "texto": s.get("cta_text"), "url": s.get("link_url"), "descripcion": _real(s.get("link_description"))}


def make_predict(questions: dict):
    from laya import Router

    # Solo el modelo multilingüe: el inglés pesa 1,7 GB y no cabe en un Mac de 8 GB.
    router = Router()
    router.predict({"warmup": "hola"}, {"q": {"type": "noul", "instructions": "Is this a greeting?"}}, model="multilingual")

    def predict(state):
        return router.predict(state, questions, model="multilingual")["answers"]

    return predict


# Sin acentos: se comparan con el texto ya normalizado.
GENERICAS = {"curso", "cursos", "clase", "clases", "online", "programa", "aprende", "aprender", "gratis", "mejor", "mejores", "para", "con", "sin", "por", "del", "las", "los", "una", "uno", "que", "como", "the", "and", "for", "free", "best", "course", "courses", "class", "classes", "taller", "talleres", "servicio", "servicios", "venta", "comprar", "tienda", "formacion", "capacitacion", "escuela", "academia"}
_IA = ["inteligencia artificial", "artificial intelligence", "ia", "ai", "chatgpt", "gpt"]
SINONIMOS = {"inteligencia artificial": _IA, "ia": _IA, "ai": _IA, "ingles": ["ingles", "english"], "marketing": ["marketing", "mkt"]}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)


def slug(s: str) -> str:
    return "-".join(_norm(s).split())[:40].strip("-") or "sin-nombre"


def patron_nicho(query: str) -> re.Pattern | None:
    """Patrón de las palabras del nicho que de verdad discriminan; None si no hay ninguna."""
    resto, partes = f" {_norm(query)} ", set()
    for k, syns in SINONIMOS.items():
        if f" {k} " in resto:
            # Una expresión como "inteligencia artificial" cuenta entera: "inteligente" suelto no es del nicho.
            partes.update(x.replace(" ", r"\s*") for x in syns)
            resto = resto.replace(f" {k} ", " ")
    partes.update(rf"{w[:5]}\w*" for w in resto.split() if len(w) >= 3 and w not in GENERICAS)
    if not partes:
        return None
    una = "(?:" + "|".join(sorted(partes, key=len, reverse=True)) + ")"
    # Palabras seguidas ("marketing digital") son una sola mención.
    return re.compile(rf"\b{una}\b(?:\s+{una}\b)*")


def relevante_por_palabra(patron: re.Pattern, ad: dict, st: dict) -> bool:
    """Es del nicho si lo dice el título o el anunciante, o si el texto lo menciona al menos 2 veces."""
    if patron.search(_norm(f'{st["anunciante"] or ""} | {st["titulo"] or ""}')):
        return True
    return len(patron.findall(_norm(texto_completo(ad)))) >= 2


# ---------- repetidos ----------

def clave_texto(ad: dict) -> tuple | None:
    completo = texto_completo(ad)
    texto = " ".join(_norm(completo).split()) or completo.strip()  # solo emojis u otro alfabeto: tal cual
    return (ad.get("page_id") or ad.get("snapshot", {}).get("page_name"), texto) if texto else None


def agrupar_repetidos(ads: list[dict]) -> list[list[dict]]:
    """Junta los anuncios del mismo anunciante con el mismo texto y creativo: primero los activos y, entre ellos, el más antiguo."""
    grupos: dict[tuple, list[dict]] = {}
    for ad in ads:
        if clave := clave_texto(ad):
            grupos.setdefault((clave, ad.get("creativo")), []).append(ad)
    return [sorted(g, key=lambda a: (a.get("is_active") is False, a.get("start_date") or 0)) for g in grupos.values()]


def elegir_top(rows: list[dict], maximo: int | None) -> list[dict]:
    if len({r["anunciante"] for r in rows}) == 1:
        maximo = None  # se buscó a una persona o marca: limitarla dejaría el top casi vacío
    top, vistos, textos = [], Counter(), set()
    for r in sorted(rows, key=lambda r: r["score"], reverse=True):
        if maximo and vistos[r["anunciante"]] >= maximo:
            continue
        if r.get("grupo") in textos:
            continue  # mismo texto con otro video: en el top basta uno
        if "grupo" in r:
            textos.add(r["grupo"])
        vistos[r["anunciante"]] += 1
        top.append(r)
    return top[:10]


# ---------- reglas fijas: mandan sobre el modelo en precio y «comenta» ----------

IMPORTE = r"(?:(?:US\$|R\$|\$|€)\s?[1-9][\d.,]*|[1-9][\d.,]*\s?(?:€|(?:USD|d[oó]lares|euros|pesos|MXN|COP)\b))"
PRECIO = re.compile(rf"\b(?:por|s[oó]lo|apenas|precio(?: es)?(?: de)?|desde|cuesta|inversi[oó]n(?: de)?|only|just|\d+\s?x(?: de)?)\s*:?\s*{IMPORTE}", re.I)
# Cifras que no son el precio de venta: ganancias, multas o el valor de algo que se regala.
NO_PRECIO = re.compile(r"\b(?:gan[aoeéá]|factur|ingres|gener|pag[au]n|cobr|ahorr|multa|valor|earn|worth)\w*[^\w$€.!?\n]+(?:\w+[^\w$€.!?\n]+){0,3}$", re.I)
DESCUENTO = re.compile(r"(?<!\d)[1-9]\d?\s?%\s*(?:de\s+)?(?:descuento|desconto|dto|dcto|off|discount)\b", re.I)
COMENTA = re.compile(
    r"(?i:\b(?:com[eé]nta(?:me|nos)?|coment[áe]|comment))[:\s]+(?:(?i:(?:con\s+)?(?:la palabra|a palavra|the word))\b|[\"“«'‘]\s?\w|[A-Z0-9]{2,}\b)"
    r"|(?i:\b(?:deja|d[eé]ja(?:me|nos|lo)|escribe|escr[ií]be(?:me|lo)|pon|leave|drop)\b[^.!?\n]{0,40}\b(?:comentarios?|comments?)\b)"
)


def dice_precio(texto: str) -> bool:
    if DESCUENTO.search(texto):
        return True
    return any(not NO_PRECIO.search(texto[max(0, m.start() - 40):m.start()]) for m in PRECIO.finditer(texto))


def aplicar_reglas(answers: dict, texto: str) -> dict:
    out = dict(answers)
    if dice_precio(texto):
        out["oferta"] = {"choice": "precio_explicito", "probabilities": {"precio_explicito": 1.0}}
    if COMENTA.search(texto):
        out["llamada"] = {"choice": "comentar", "probabilities": {"comentar": 1.0}}
    elif answers["llamada"]["choice"] == "comentar":
        # El modelo dice «comentar» pero el texto no lo pide: vale su segunda opción.
        resto = {k: v for k, v in answers["llamada"]["probabilities"].items() if k != "comentar"}
        out["llamada"] = {"choice": max(resto, key=resto.get), "probabilities": resto}
    return out


def composite(a: dict) -> float:
    """Score compuesto 0..1, pesos decididos en código (no en el modelo)."""
    gf = a["gancho_fuerza"]["score"] / 2  # 0..2 -> 0..1
    res = a["muestra_resultado"]["noul"]
    prueba = a["prueba_real"]["noul"]
    oferta = 1.0 if a["oferta"]["choice"] != "sin_oferta" else 0.4
    return round(0.4 * gf + 0.25 * res + 0.2 * prueba + 0.15 * oferta, 3)


def build_output(raw, unicos, all_rows, dt, n_preguntas):
    # Porcentaje y top 10 solo sobre los anuncios relevantes al nicho.
    rows = [r for r in all_rows if r["relevante"] >= 0.5]
    maximo = MAX_POR_ANUNCIANTE if raw["modo"] == "nicho" else None
    return {
        "modo": raw["modo"],
        "query": raw["query"],
        "url": raw.get("url", ""),
        "country": raw["country"],
        "estado": raw.get("estado", "ACTIVE"),
        "fetched_at": raw["fetched_at"],
        "page_id": raw.get("page_id"),  # con pages, para poder recargar la misma búsqueda
        "pages": raw.get("pages"),
        "total_biblioteca": len(raw["ads"]),
        "unicos": unicos,
        "analizados": len(all_rows),
        "relevantes": len(rows),
        "max_por_anunciante": maximo,
        "segundos": round(dt, 1),
        "juicios_total": len(all_rows) * n_preguntas,
        "labels": LABELS,
        "top10": [r["id"] for r in elegir_top(rows, maximo)],
        "ads": all_rows,
    }


def save(out):
    OUT.parent.mkdir(exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    tmp.replace(OUT)


def main():
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    grupos = agrupar_repetidos(raw["ads"])
    print(f"{len(raw['ads'])} anuncios, {len(grupos)} distintos por texto y video", flush=True)
    patron = patron_nicho(raw["query"]) if raw["modo"] == "nicho" else None
    questions = QUESTIONS
    if raw["modo"] == "nicho" and not patron:
        # Nicho sin palabras que discriminen ("cursos gratis online"): decide el modelo.
        questions = {**QUESTIONS, "relevante": {
            "type": "noul",
            "instructions": {
                "nicho": raw["query"],
                "question": "Is this ad selling or promoting something that belongs to the niche `nicho`? Judge from `titulo`, `texto` and `anunciante`.",
            },
            "criteria": {"true": "The product or service advertised clearly belongs to that niche", "false": "It is about something else, even if it shares a word"},
        }}
    if raw["modo"] == "nicho":
        print(f"palabras clave del nicho: {patron.pattern if patron else 'ninguna'}", flush=True)
    predict = make_predict(questions)
    rows, t0, fallidos, hechos, textos = [], time.time(), 0, {}, {}
    for i, (ad, *copias) in enumerate(grupos, 1):
        try:
            st = state_of(ad)
            t1 = time.time()
            clave = json.dumps([st, texto_completo(ad)])
            if clave not in hechos:  # mismo texto con otro video: Laya respondería lo mismo
                hechos[clave] = aplicar_reglas(predict(st), texto_completo(ad))
            row = {**fila(ad, st, hechos[clave], t1, patron, copias), "grupo": textos.setdefault(clave_texto(ad), len(textos))}
        except Exception as e:  # un anuncio raro no debe tumbar toda la búsqueda
            fallidos += 1
            print(f"{i:>4}/{len(grupos)} saltado {ad.get('ad_archive_id')}: {type(e).__name__}: {e}", flush=True)
            continue
        rows.append(row)
        print(f'{i:>4}/{len(grupos)} {row["ms"]:>5} ms  score {row["score"]:.2f}  {row["labels"]["gancho"]:<17} {row["labels"]["oferta"]:<16} {str(st["anunciante"])[:30]}', flush=True)

    if not rows:
        raise SystemExit("ningún anuncio se pudo analizar (se conserva el resultado anterior)")
    dt = time.time() - t0
    save(build_output(raw, len(grupos), rows, dt, len(questions)))
    if fallidos:
        print(f"{fallidos} anuncios saltados por error", flush=True)
    print(f"{len(rows)} anuncios · {dt:.1f} s · {len(rows) * len(questions) / max(dt, 0.1):.0f} juicios/s")


def fila(ad, st, answers, t1, patron, copias):
    if patron:
        relevante = float(relevante_por_palabra(patron, ad, st))
    else:
        relevante = round(answers["relevante"]["noul"], 3) if "relevante" in answers else 1.0
    media, ext = media_de(ad)
    return {
        "id": ad["ad_archive_id"],
        "anunciante": st["anunciante"],
        "titulo": st["titulo"],
        "texto": st["texto"],
        "formato_meta": st["formato_meta"],
        "thumb": thumb_of(ad),
        "video": media if ext == "mp4" else None,
        "imagen": media if ext == "jpg" else None,
        "url": ad.get("url"),
        "cta": cta_de(ad),
        "inicio": ad.get("start_date_string"),
        "activo": ad.get("is_active") is not False,
        "fin": ad.get("end_date_string"),  # en los activos es solo el último día visto
        "variantes": ad.get("collation_count") or 1,
        "ms": round((time.time() - t1) * 1000),
        "labels": {k: answers[k]["choice"] for k in LABELS},
        "conf": {k: round(max(answers[k]["probabilities"].values()), 3) for k in LABELS},
        "gancho_fuerza": round(answers["gancho_fuerza"]["score"], 2),
        "muestra_resultado": round(answers["muestra_resultado"]["noul"], 3),
        "prueba_real": round(answers["prueba_real"]["noul"], 3),
        "copias": [{"id": c["ad_archive_id"], "url": c.get("url")} for c in copias],
        "relevante": relevante,
        "score": composite(answers),
    }


if __name__ == "__main__":
    main()
