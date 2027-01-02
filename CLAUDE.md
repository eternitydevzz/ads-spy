# ADS SPY · manual para Claude

App local (Flask + HTML sin framework) que descarga anuncios de la biblioteca de Meta con ScrapeCreators y los etiqueta con Laya, un modelo que corre en el ordenador. Funciona en Mac con chip Apple y en Windows de 64 bits.

**Habla siempre en español**, claro y sencillo.

## Si te piden «instálame esto»

1. Lee [INSTALAR.md](INSTALAR.md) y comprueba si es un Mac con chip Apple o un Windows de 64 bits.
2. Pide a la persona lo que solo puede hacer ella: instalar Homebrew (Mac) o Git for Windows, y escribir su clave.
3. **La clave nunca se escribe en el chat.** Dale el comando de INSTALAR.md que abre el archivo y que la pegue ella.
4. Ejecuta `bash mac/instalar.sh` o `windows\instalar.cmd` y cuenta lo que imprime. Si falla, di en qué paso.
5. Termina con `bash mac/arrancar.sh` o `windows\arrancar.cmd`.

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

- **No gastes créditos sin permiso.** Cada página cuesta 1; buscar una cuenta por nombre o recargar un anuncio, otro.
- **Pide permiso antes de descargar el modelo de Whisper** (casi 490 MB).
- **Un solo código para Mac y Windows:** `encoding="utf-8"` al leer o escribir texto, y nada que exista en un solo sistema sin su alternativa. Whisper es el único caso: `transcribir()` de `app.py`.
- **No subas** `data/`, `web/results.json` ni claves.
- `elegirTop()` de `web/index.html` y `elegir_top()` de `classify.py` siguen la misma regla: si cambias una, cambia la otra.
- El popup y las animaciones usan solo `transform` y `opacity`, para que vayan fluidas en un Mac de 8 GB.
- Cada cambio que llegue a los usuarios se apunta en [CHANGELOG.md](CHANGELOG.md).

## Probar

No usan red ni créditos. En Windows, cambia `.venv/bin/python` por `.venv\Scripts\python.exe`:

```bash
.venv/bin/python test_app.py
```

```bash
.venv/bin/python test_classify.py
```

`test_completo.py` usa la IA de verdad con anuncios inventados: 0 créditos, pero descarga los modelos. GitHub ejecuta las tres en Windows con cada cambio; en Mac, pásalas tú (`.github/workflows/pruebas.yml`).
