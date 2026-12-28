# ADS SPY · manual para Claude

App local (Flask + HTML sin framework) que descarga anuncios de la biblioteca de Meta con ScrapeCreators y los etiqueta con Laya, un modelo que corre en el Mac.

**Habla siempre en español**, claro y sencillo.

## Si te piden «instálame esto»

1. Lee [INSTALAR.md](INSTALAR.md) y comprueba que es un Mac con chip Apple.
2. Pide a la persona lo que solo puede hacer ella: instalar Homebrew y escribir su clave.
3. **La clave nunca se escribe en el chat.** Dale el comando `open -e ~/.config/last30days/.env` y que la pegue ella.
4. Ejecuta `bash mac/instalar.sh` y cuenta lo que imprime. Si falla, di en qué paso.
5. Termina con `bash mac/arrancar.sh`.

## Dónde está cada cosa

| Archivo | Qué hace |
|---|---|
| `app.py` | Servidor local. Lanza `fetch_ads.py` y `classify.py`, y guarda en el historial |
| `fetch_ads.py` | Descarga anuncios y escribe `data/ads_raw.json`. **Gasta créditos** |
| `classify.py` | Junta repetidos, etiqueta, puntúa y escribe `web/results.json` |
| `historial.py` | `data/historial/<id>.json` y sus miniaturas |
| `web/index.html` | Toda la pantalla |
| `web/matrix-intro.js` | La intro |

## Reglas

- **No gastes créditos sin permiso.** Cada página cuesta 1, y buscar una cuenta por nombre, otro.
- **Pide permiso antes de descargar el modelo de Whisper** (481 MB).
- **No subas** `data/`, `web/results.json` ni claves.
- `elegirTop()` de `web/index.html` y `elegir_top()` de `classify.py` siguen la misma regla: si cambias una, cambia la otra.
- El popup y las animaciones usan solo `transform` y `opacity`, para que vayan fluidas en un Mac de 8 GB.
- Cada cambio que llegue a los usuarios se apunta en [CHANGELOG.md](CHANGELOG.md).

## Probar

No usan red ni créditos:

```bash
.venv/bin/python test_app.py
```

```bash
.venv/bin/python test_classify.py
```
