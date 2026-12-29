# Crónica de Erathia

Aplicación de escritorio para convertir partidas guardadas de Heroes of Might and Magic III en una crónica editable.

Proyecto abierto bajo licencia GNU GPL v3.0. Las propuestas de cambios pueden enviarse mediante issues y pull requests en GitHub.

## Puesta en marcha

### Requisitos

- Python 3.11 o posterior.
- En Linux, paquetes del sistema de Qt/PySide6 y una sesión de escritorio activa. En Ubuntu/Debian, si Qt falla al arrancar, instala `libxcb-cursor0` y `libxkbcommon-x11-0`.
- `h3sed` para analizar guardados de Heroes III.
- Ollama local o una URL y clave de API de un servicio compatible con OpenAI para generar capítulos.

### Linux

Desde una terminal:

```bash
git clone https://github.com/mocxsie/erathia-cronicles.git
cd erathia-cronicles
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Para construir un ejecutable Linux autónomo (PyInstaller, archivo único), ejecuta desde la carpeta del proyecto:

```bash
chmod +x build_linux.sh
./build_linux.sh
```

El resultado queda en `dist/cronica-erathia`, junto a `dist/h3sed`, que la aplicación usa para analizar partidas. Mantén ambos archivos en la misma carpeta y arranca con `./dist/cronica-erathia`. Para añadirlo al menú, copia los dos binarios a una ubicación fija (por ejemplo `~/.local/bin/`) y copia `Crónica de Erathia.desktop` a `~/.local/share/applications/`; ajusta `Exec=` con la ruta absoluta a `cronica-erathia`. PyInstaller empaqueta Python y las dependencias, pero el ejecutable Linux todavía necesita bibliotecas gráficas del sistema compatibles con Qt.

En la misma terminal, instala el parser si no quedó instalado:

```bash
python -m pip install h3sed
```

### Windows

Abre PowerShell en la carpeta del proyecto y ejecuta:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install h3sed
python main.py
```

Si PowerShell bloquea la activación del entorno, ejecuta `Set-ExecutionPolicy -Scope Process Bypass` en esa ventana y vuelve a activar `.venv`.

### Preparar Ollama

Instala y arranca Ollama. Luego, en una terminal, descarga un modelo; por ejemplo:

```bash
ollama pull qwen2.5:7b
```

Deja Ollama en ejecución mientras usas la aplicación. En la columna central conserva la URL `http://localhost:11434/v1`, pulsa **Detectar modelos** y selecciona el modelo descargado. Si la detección falla, comprueba que Ollama está activo y que responde en `http://localhost:11434/api/tags`.

Para un proveedor compatible con OpenAI, introduce su URL base, el nombre del modelo y la clave de API. La clave se usa desde el campo de la ventana y no se guarda en un perfil persistente.

## Primer uso

1. Arranca la aplicación siguiendo los pasos de Linux o Windows.
2. Pulsa **Seleccionar carpeta de guardados** y elige una carpeta que contenga guardados `.GM1` o `.CGM`.
3. Marca los guardados que quieras incluir. La primera versión los ordena por fecha del archivo.
4. Elige estilo, detalle, enfoques y protagonista. Configura el modelo y pulsa **Generar crónica completa**.
5. Edita el texto en el panel derecho. Usa **Exportar Markdown** o **Exportar HTML** para guardarlo.

Si un guardado no se puede analizar, la aplicación mostrará un aviso y conservará los capítulos que ya haya generado. Puedes detener o pausar la generación desde la columna central.

## Qué incluye esta versión

Incluye escaneo, orden por fecha de archivo, comparación de snapshots JSON, generación con endpoint compatible con OpenAI y exportación Markdown/HTML. `h3sed` exporta los datos de héroes; la fecha interna y los datos de mapa, recursos y ciudades todavía deben validarse con guardados de muestra de Heroes III Complete/HD Mod. La generación recibe una solicitud por guardado y muestra capítulos al terminar cada respuesta; aún no transmite tokens en tiempo real.

## Estructura

- `parser/`: detección y extracción de partidas.
- `llm/`: cliente de generación y memoria narrativa.
- `core/`: snapshots, deltas, glosario y exportadores.
- `ui/`: aplicación PySide6.
- `data/glossary.json`: términos localizados configurables.

## Colaborar

Consulta [CONTRIBUTING.md](CONTRIBUTING.md) para preparar cambios y abrir una propuesta. El proyecto busca colaboración en la validación del parser con guardados de muestra, traducción del glosario y mejoras de interfaz y exportación.

## Licencia

Este proyecto se distribuye bajo [GNU GPL v3.0](LICENSE).
