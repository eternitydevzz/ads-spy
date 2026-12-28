<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="web/logo-dark.png">
  <img src="web/logo-light.png" alt="Logo de Maestria" width="84">
</picture>

# ADS SPY

**Descubre qué anuncios funcionan en tu nicho y por qué, en un par de minutos.**

![Mac](https://img.shields.io/badge/Mac-chip%20Apple-000000?logo=apple&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-1f6bff?logo=python&logoColor=white)
![IA local](https://img.shields.io/badge/IA-local%20%C2%B7%20%240-1f6bff)
[![Licencia MIT](https://img.shields.io/badge/licencia-MIT-04194b)](LICENSE)

Busca en la biblioteca de anuncios de Meta, separa los videos distintos y etiqueta cada anuncio
con una IA que corre en tu Mac: gancho, formato, oferta, llamada a la acción y nivel de consciencia.

<img src="docs/img/biblioteca.jpg" alt="Biblioteca de 72 anuncios del nicho «curso ia», con el desmonte de uno de ellos y los patrones de gancho, formato y oferta" width="100%">

<sub>Búsqueda real: «curso ia» en España, 28 de diciembre de 2026.</sub>

</div>

---

## Qué hace

- 🔎 **Busca de tres formas:** por nicho, por cuenta o por la URL a la que llevan los anuncios.
- 🧠 **Desmonta cada anuncio:** gancho, formato, oferta, llamada, consciencia, fuerza del gancho y si aporta prueba.
- 🏆 **Saca el top 10** y resume qué tienen en común, con tres prompts para tus creativos.
- 🎯 **Enseña a dónde lleva cada anuncio** con el botón «Ver CTA».
- ⏱️ **Filtra** por activos o inactivos y por tiempo en marcha: más de 1, 3 o 6 meses.
- 🗂️ **Guarda cada búsqueda** en un historial que se vuelve a abrir sin gastar créditos.
- ⬇️ **Descarga** el video o la imagen, y puede transcribir la voz en tu Mac.

## Cómo se ve

<table>
  <tr>
    <th>🏆 Top 10 y patrones</th>
    <th>🎯 Ficha y destino del anuncio</th>
  </tr>
  <tr>
    <td><img src="docs/img/top10.jpg" alt="Tabla con los 10 mejores anuncios y, al lado, sus patrones y prompts" width="100%"></td>
    <td><img src="docs/img/ficha.jpg" alt="Ficha de un anuncio con su texto, sus etiquetas y la página a la que lleva" width="100%"></td>
  </tr>
  <tr>
    <th>🗂️ Historial</th>
    <th>🌗 Modo claro</th>
  </tr>
  <tr>
    <td><img src="docs/img/historial.jpg" alt="Historial con ocho búsquedas guardadas y sus miniaturas" width="100%"></td>
    <td><img src="docs/img/biblioteca-light.jpg" alt="La biblioteca de anuncios en modo claro" width="100%"></td>
  </tr>
</table>

## Empezar

Necesitas un Mac con chip Apple, [Homebrew](https://brew.sh) y una clave de [ScrapeCreators](https://scrapecreators.com).

```bash
git clone https://github.com/eternitydevzz/ads-spy.git
```

```bash
cd ads-spy
```

```bash
bash mac/instalar.sh
```

```bash
bash mac/arrancar.sh
```

**Lo más fácil:** abre Claude Code en la carpeta y dile *«instálame esto»*. La guía completa está en [INSTALAR.md](INSTALAR.md).

<img src="docs/img/bienvenida.jpg" alt="Pantalla de bienvenida para buscar un nicho, una cuenta o una URL" width="100%">

## Cómo funciona

```mermaid
flowchart LR
  A["🔎 Tu búsqueda"] --> B["⬇️ ScrapeCreators<br/>baja los anuncios"]
  B --> C["🧹 Junta los repetidos<br/>mismo texto y video"]
  C --> D["🧠 Laya, IA local<br/>etiqueta cada uno"]
  D --> E["🏆 Biblioteca<br/>y top 10"]
  E --> F["🗂️ Historial"]
```

El precio y el «comenta la palabra…» los deciden reglas fijas, no la IA. La puntuación se calcula así:
**40 % gancho + 25 % resultado + 20 % prueba + 15 % oferta**.

## Cuánto cuesta

Solo se paga la descarga de anuncios, **1 crédito de ScrapeCreators por página**. Analizar es gratis.

| Créditos | Anuncios, aproximados |
|---:|---:|
| **1** (por defecto) | 30, los más vistos |
| 5 | 70 |
| 10 | 120 |
| 20 | 230 |
| 40 | 420 |

Buscar una cuenta por su nombre cuesta 1 crédito más. Abrir el historial no cuesta nada.

**Tiempo medido** en un Mac M2 de 8 GB: 115 anuncios analizados en 47 segundos, más la descarga y unos 30 segundos para preparar la IA.

## Tus datos

Las búsquedas, miniaturas, videos y transcripciones se quedan en `data/`, y tu clave en `~/.config/last30days/.env`.
Nada de eso se sube a GitHub. Cada persona usa su propia clave.

## Estructura

```
app.py          servidor local y sus rutas
fetch_ads.py    descarga los anuncios (gasta créditos)
classify.py     junta los repetidos, etiqueta y puntúa
historial.py    guarda las búsquedas y sus miniaturas
web/            la pantalla
mac/            instalar, arrancar y actualizar
test_*.py       pruebas sin red ni créditos
data/           lo tuyo (fuera de GitHub)
```

[CLAUDE.md](CLAUDE.md) es el manual del proyecto para Claude y [CHANGELOG.md](CHANGELOG.md) lista los cambios.

## Lo que no hace

- No funciona en Windows ni en un Mac con Intel.
- No dice cuánto gasta o vende un anuncio: Meta no publica ese dato. El tiempo activo es solo una pista.
- La IA se equivoca a veces. Las etiquetas «prueba real» y «material gratis» salen más de la cuenta.
- Los videos no se guardan solos y sus enlaces caducan a los pocos días: descarga los que quieras conservar.

## Actualizar

```bash
bash mac/actualizar.sh
```

## Versiones probadas

Mac M2 con macOS 26.6, Python 3.12.14, Flask 3.1.3 y Laya 0.3.22. La transcripción (mlx-whisper 0.4.3) no se ha probado todavía con un video real.

## Licencia

[MIT](LICENSE) para el código. El logo de Maestria y los anuncios que salen en las capturas son de sus dueños y no entran en la licencia.

---

<div align="center"><sub>Código MaestrIA</sub></div>
