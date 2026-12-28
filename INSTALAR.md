# Instalar ADS SPY

**Lo más fácil:** abre Claude Code en esta carpeta y dile *«instálame esto»*. Te dirá qué tienes que hacer tú.

## Antes de empezar

Esto lo haces tú, una sola vez:

1. **El ordenador:** un Mac con chip Apple (M1 o posterior) o un Windows 10 u 11 de 64 bits con Intel o AMD. Deja unos 3 GB libres.
2. **La herramienta base:**
   - Mac: Homebrew, que te pedirá la contraseña: https://brew.sh
   - Windows: Git for Windows: https://git-scm.com/downloads/win
3. **Una clave de ScrapeCreators:** https://scrapecreators.com

## Instalar

```bash
git clone https://github.com/eternitydevzz/ads-spy.git
```

Entra en la carpeta `ads-spy` y ejecuta el instalador de tu sistema.

**Mac**, en la terminal:

```bash
bash mac/instalar.sh
```

Si te falta Python 3.12 o ffmpeg, los instala con Homebrew, que puede actualizar otras piezas suyas.

**Windows**, con doble clic en `windows\instalar.cmd` o en una terminal:

```powershell
windows\instalar.cmd
```

Si te falta Python 3.12 o Visual C++, los instala con winget. Windows puede pedirte permiso.

En los dos se puede repetir: lo que ya está hecho se salta.

## Poner tu clave

**Escríbela tú en el archivo, nunca en el chat de Claude.** Ábrelo, pega la clave detrás del `=` y guarda.

Mac:

```bash
open -e ~/.config/last30days/.env
```

Windows, en PowerShell:

```powershell
notepad "$env:USERPROFILE\.config\last30days\.env"
```

Tiene que quedar una línea así: `SCRAPECREATORS_API_KEY=tu-clave`

## Abrir la app

- **Mac:** `bash mac/arrancar.sh`
- **Windows:** doble clic en `windows\arrancar.cmd`

Se abre en http://localhost:8766. Se apaga con `Ctrl+C` en esa misma ventana.

La primera búsqueda tarda más, porque descarga el modelo de IA (unos 650 MB). La primera transcripción descarga otro de casi 490 MB.

## Actualizar

- **Mac:** `bash mac/actualizar.sh`
- **Windows:** doble clic en `windows\actualizar.cmd`

## Dónde queda cada cosa

| Qué | Dónde |
|---|---|
| Búsquedas, miniaturas, videos y transcripciones | `data/` |
| Tu clave | `.config/last30days/.env`, en tu carpeta de usuario |
| Los modelos de IA | `.cache/huggingface/`, en tu carpeta de usuario |

Nada de esto se sube a GitHub.

## Problemas frecuentes

- **«falta SCRAPECREATORS_API_KEY»:** la clave no está puesta. Repite «Poner tu clave» y vuelve a buscar.
- **«el servicio respondió 401» o «402»:** revisa en ScrapeCreators que la clave sea correcta y que te queden créditos.
- **«no hay conexión con el servidor»:** la app está apagada. Vuelve a arrancarla.
- **El puerto 8766 está ocupado:** arráncala en otro. Mac: `PORT=9000 bash mac/arrancar.sh`. Windows, en PowerShell: `$env:PORT=9000; windows\arrancar.cmd`.
- **Va muy lenta:** cierra otras aplicaciones. Con 8 GB, la IA necesita memoria libre.
