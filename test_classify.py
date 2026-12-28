"""Prueba de las reglas fijas, con frases de anuncios reales. Uso: .venv/bin/python test_classify.py"""
import classify as c


def ad(id, texto, titulo="", pagina="A", inicio=0):
    return {"ad_archive_id": id, "page_id": pagina, "start_date": inicio, "snapshot": {"page_name": pagina, "title": titulo, "body": {"text": texto}}}


for t in ["¡Inscríbete hoy por solo $97 USD!", "Apenas 12x de R$149,41", "con un 83% de DESCUENTO", "50% Off", "Desde 20€ al mes", "Valor: $200. Hoy solo $97"]:
    assert c.dice_precio(t), t
for t in ["nichos que pagan hasta $12-$15 RPM", "Evita multas de $15,000", "De 300 a 1.000 USD por cliente", "100% online", "guía gratis, valorada en solo $97", "sus ventas crecieron 174%"]:
    assert not c.dice_precio(t), t
for t in ["Comenta la palabra “SEMINARIO” y", "Comenta 3M y accede", "comenta M3", "Déjame un comentario", 'Comment "AI"']:
    assert c.COMENTA.search(t), t
for t in ["comenta con tus amigos", "Lee los comentarios", "Muchos clientes comentan que"]:
    assert not c.COMENTA.search(t), t

base = {"oferta": {"choice": "material_gratis", "probabilities": {"material_gratis": 0.9}}, "llamada": {"choice": "comentar", "probabilities": {"comentar": 0.6, "clic_link": 0.3, "mensaje": 0.1}}}
r = c.aplicar_reglas(base, "Clase gratis, solo $97")
assert (r["oferta"]["choice"], r["llamada"]["choice"]) == ("precio_explicito", "clic_link")
assert base["oferta"]["choice"] == "material_gratis"

ia = c.patron_nicho("curso inteligencia artificial")


def rel(p, a):
    return c.relevante_por_palabra(p, a, c.state_of(a))


assert not rel(ia, ad("1", "Curso completo de inglês\n+ Inteligência Artificial"))
assert not rel(ia, ad("2", "Una forma inteligente de estudiar, con gente inteligente"))
assert rel(ia, ad("3", "Aprende rápido", "Domina la IA desde cero"))
assert rel(ia, ad("4", "Crea con IA. La inteligencia artificial te ayuda"))
assert rel(c.patron_nicho("vilma nuñez"), ad("5", "Método 3M", pagina="Vilma Nuñez"))
assert c.patron_nicho("cursos gratis online") is None
assert rel(c.patron_nicho("curso de IA"), ad("6", "Aprende rápido", "Domina la inteligencia artificial"))
assert rel(c.patron_nicho("clases de inglés"), ad("7", "Speak now", "Learn English"))
assert len(c.agrupar_repetidos([ad("8", "🔥🔥"), ad("9", "学习英语")])) == 2  # sin letras latinas no se pierden

g = c.agrupar_repetidos([ad("1", "Hola, IA 🤖", inicio=5), ad("2", "hola IA", inicio=1), ad("3", "hola IA", pagina="B"), ad("4", "")])
assert [[a["ad_archive_id"] for a in x] for x in g] == [["2", "1"], ["3"]]
g = c.agrupar_repetidos([{**ad(i, "hola"), "creativo": v} for i, v in [("1", "mp4-10"), ("2", "mp4-20"), ("3", "mp4-10")]])
assert [[a["ad_archive_id"] for a in x] for x in g] == [["1", "3"], ["2"]]  # mismo texto, otro video: no es repetido
mismos = [{"anunciante": "A", "score": s, "grupo": t} for s, t in [(9, 0), (8, 0), (7, 1)]]
assert [r["score"] for r in c.elegir_top(mismos, None)] == [9, 7]  # en el top, uno por texto

rows = [{"anunciante": n, "score": s} for n, s in [("A", 9), ("A", 8), ("A", 7), ("B", 1)]]
assert [r["score"] for r in c.elegir_top(rows, 2)] == [9, 8, 1]
assert len(c.elegir_top(rows, None)) == 4
assert len(c.elegir_top(rows[:3], 2)) == 3  # un solo anunciante: sin límite
cat = ad("6", "{{product.brand}}", "{{product.name}}")
cat["snapshot"]["cards"] = [{"title": "Curso de IA", "body": "Aprende IA"}]
assert (c.state_of(cat)["titulo"], c.state_of(cat)["texto"]) == ("Curso de IA", "Aprende IA")

carrusel = {"snapshot": {"videos": None, "images": [], "cards": [{"video_hd_url": "v", "video_preview_image_url": "p"}]}}
assert c.media_de(carrusel) == ("v", "mp4") and c.thumb_of(carrusel) == "p"
# Entre repetidos manda el que sigue activo, aunque haya otro más antiguo ya apagado.
apagado = {**ad("1", "Hola IA", inicio=1), "is_active": False}
assert [a["ad_archive_id"] for a in c.agrupar_repetidos([apagado, ad("2", "hola ia", inicio=5)])[0]] == ["2", "1"]

# El destino del botón se guarda; la descripción de plantilla se descarta.
s = {"cta_type": "SIGN_UP", "cta_text": "Sign up", "link_url": "https://a.com/x", "link_description": "{{product.description}}"}
assert c.cta_de({"snapshot": s}) == {"tipo": "SIGN_UP", "texto": "Sign up", "url": "https://a.com/x", "descripcion": None}

print("todo OK")
