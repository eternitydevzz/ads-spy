# Instalar ADS SPY

**Lo más fácil:** abre Claude Code en esta carpeta y dile *«instálame esto»*. Te dirá qué tienes que hacer tú.

## Antes de empezar

Esto lo haces tú, una sola vez:

1. **Un Mac con chip Apple** (M1 o posterior) y unos 2 GB libres, o 2,5 GB si vas a transcribir.
2. **Homebrew**, que te pedirá la contraseña del Mac: https://brew.sh
3. **Una clave de ScrapeCreators:** https://scrapecreators.com

## Instalar

```bash
git clone https://github.com/eternitydevzz/ads-spy.git
```

```bash
cd ads-spy
```

```bash
bash mac/instalar.sh
```

Se puede repetir: lo que ya está hecho se salta. Si te falta Python 3.12 o ffmpeg, los instala con Homebrew, que puede actualizar otras piezas suyas.

## Poner tu clave

**Escríbela tú en el archivo, nunca en el chat de Claude.** Ábrelo y pega la clave detrás del `=`:

```bash
open -e ~/.config/last30days/.env
```

Tiene que quedar una línea así: `SCRAPECREATORS_API_KEY=tu-clave`

## Abrir la app

```bash
bash mac/arrancar.sh
```

Se abre en http://localhost:8766. Se apaga con `Ctrl+C` en esa misma terminal.

La primera búsqueda tarda más, porque descarga el modelo de IA (unos 650 MB). La primera transcripción descarga otro de 481 MB.

## Actualizar

```bash
bash mac/actualizar.sh
```

## Dónde queda cada cosa

| Qué | Dónde |
|---|---|
| Búsquedas, miniaturas, videos y transcripciones | `data/` |
| Tu clave | `~/.config/last30days/.env` |
| Los modelos de IA | `~/.cache/huggingface/` |

Nada de esto se sube a GitHub.

## Problemas frecuentes

- **«falta SCRAPECREATORS_API_KEY»:** la clave no está puesta. Repite «Poner tu clave» y vuelve a buscar.
- **«el servicio respondió 401» o «402»:** revisa en ScrapeCreators que la clave sea correcta y que te queden créditos.
- **«no hay conexión con el servidor»:** la app está apagada. Vuelve a arrancarla.
- **El puerto 8766 está ocupado:** arráncala en otro con `PORT=9000 bash mac/arrancar.sh`.
- **Va muy lenta:** cierra otras aplicaciones. En un Mac de 8 GB la IA necesita memoria libre.
