# SPEC.md — Crónica de Erathia (Generador de Crónicas para Heroes of Might and Magic III)

## 1. Visión General del Proyecto
Aplicación de escritorio multiplataforma (Linux y Windows) que analiza un directorio de partidas guardadas de **Heroes of Might and Magic III: Complete (con HD Mod)**, extrae la evolución cronológica de una campaña o escenario y la transforma en una **crónica de caballería fantástica** mediante Inteligencia Artificial (soportando tanto APIs en la nube como modelos locales).

## 2. Stack Tecnológico Recomendado
* **Lenguaje:** Python 3.11+
* **Interfaz Gráfica (GUI):** `PySide6` (Qt6) o `CustomTkinter` (interfaz moderna, limpia, con soporte para modo oscuro y paneles divididos).
* **Lectura de guardados:** Integración con la librería `h3sed` (mediante importación de módulos o wrapper de su CLI/API interna) para descomprimir (gzip) y parsear los binarios de *Heroes III Complete* (`.GM1`, `.CGM`, `.TUT`).
* **Clientes LLM:**
  * **Nube (API):** SDKs oficiales de `anthropic` (Claude) y `openai` (compatible con OpenAI, OpenRouter, DeepSeek, etc.) + `google-genai`.
  * **Local:** Cliente HTTP (`httpx` / `requests`) compatible con **Ollama** (`http://localhost:11434/api/generate` o `/v1/chat/completions`) y servidores compatibles con OpenAI local (LM Studio / llama.cpp).
* **Persistencia local:** SQLite (`sqlite3`) o archivos JSON locales para guardar perfiles de configuración, caché de estados extraídos y memoria narrativa entre sesiones.
* **Empaquetado:** Configuración preparada para `PyInstaller` (generación de ejecutables autónomos para Linux y Windows).

---

## 3. Arquitectura y Flujo de Datos

### Fase A: Ingesta y Parser de Guardados (`parser/`)
1. **Selección de Directorio:** El usuario elige la carpeta `Games` de su instalación de *Heroes III* (compatibilidad con rutas estándar de Windows, Wine/Lutris/Heroic en Linux, y subcarpetas de autoguardado del *HD Mod*).
2. **Detección y Agrupación:**
   * Escanear archivos `.GM1` (escenario individual) y `.CGM` (campaña).
   * Agrupar automáticamente las partidas que pertenecen a una misma campaña/mapa (por nombre base del archivo, título del escenario interno y fecha de modificación).
   * Permitir al usuario seleccionar manualmente qué conjunto de archivos procesar y reordenarlos o excluir guardados corruptos/duplicados.
3. **Extracción de Estado (Snapshot JSON):**
   * Usar `h3sed` para extraer de cada archivo:
     * Fecha interna del juego (Mes, Semana, Día) y nombre del mapa.
     * Facción y color del jugador principal.
     * Lista de héroes activos: nombre, clase, nivel, experiencia, estadísticas primarias (Ataque, Defensa, Poder, Conocimiento), habilidades secundarias, hechizos aprendidos, artefactos equipados y composición detallada del ejército (criaturas y cantidades).
     * Recursos del reino (Oro, Madera, Mineral, Mercurio, Azufre, Cristal, Gemas) y ciudades/castillos bajo control.
4. **Cálculo de Diferencias (`Delta Engine`):**
   * Comparar el `Snapshot[N]` con el `Snapshot[N-1]`.
   * Generar un resumen estructurado de eventos ocurridos entre ambos guardados:
     * *Combates y bajas:* Pérdidas significativas de tropas en el ejército de un héroe (ej. `-12 Tiradores`, `-2 Ángeles`).
     * *Progresión:* Subidas de nivel, nuevas habilidades secundarias o hechizos adquiridos.
     * *Botín y equipo:* Nuevos artefactos equipados o intercambiados entre héroes.
     * *Expansión y economía:* Conquista o pérdida de castillos, cambios bruscos de oro/recursos, reclutamiento de nuevos héroes.
     * *Tiempo transcurrido:* Días/semanas pasados entre guardados.

### Fase B: Motor Narrativo e IA (`llm/`)
1. **Selector de Proveedor (Dual: API o Local):**
   * **Modo Local (Ollama / LM Studio):**
     * Campo de URL base (por defecto `http://localhost:11434`).
     * Botón *"Detectar modelos disponibles"* que consulte `/api/tags` y rellene un desplegable con los modelos instalados en la máquina del usuario.
   * **Modo Nube (API):**
     * Selector de proveedor (Anthropic, OpenAI, Google Gemini, Custom OpenAI-compatible).
     * Campo seguro para la API Key (almacenada localmente con cifrado básico o keyring del sistema) y selector de modelo.
2. **Gestión de Memoria Narrativa (Coherencia de Crónica):**
   * Para evitar que la IA pierda el hilo en partidas largas (20+ guardados), implementar una **ventana deslizante + resumen acumulado**:
     * Se envía al modelo: `[System Prompt con parámetros] + [Resumen acumulado de capítulos anteriores] + [Último párrafo generado] + [Delta JSON del guardado actual]`.
     * Tras generar cada capítulo, se pide al modelo (o se extrae en JSON estructurado) una actualización breve de 3-4 líneas del `Resumen acumulado` (personajes clave, estado actual de la campaña, tono).
3. **Glosario de Traducción / Ambientación:**
   * Incluir un diccionario configurable en JSON para mapear los nombres en inglés extraídos por `h3sed` a la terminología clásica en español de *Heroes III Complete* (ej. *Marksman* -> *Tiradores*, *Archangel* -> *Arcángeles*, *Town Portal* -> *Portal dimensional*, *Erathia*, etc.).

---

## 4. Interfaz de Usuario y Parámetros Ajustables (`ui/`)

La ventana principal estará dividida en tres zonas:

### Panel Izquierdo: Origen y Línea Temporal
* Botón **"Seleccionar carpeta de guardados"** y filtro por partida/campaña.
* Lista cronológica (checkable) de los guardados detectados mostrando: `Nombre del archivo | Mes X, Sem Y, Día Z | Héroe principal (Niv. X)`.
* Botón para inspeccionar el **JSON de cambios (Delta)** de cualquier guardado seleccionado antes de generar texto.

### Panel Central: Parámetros Ajustables de la Crónica
Controles interactivos que modifican dinámicamente el *System Prompt*:
1. **Estilo Literario (Desplegable):**
   * *Cantar de Gesta Épico:* Prosa solemne, arcaizante, centrada en el honor, la gloria y la caballería.
   * *Crónica de Cancillería / Escriba Real:* Tono histórico, objetivo y erudito, como los anales de un reino.
   * *Diario de Campaña del Héroe:* Primera persona, íntimo, reflejando el cansancio de las marchas y el peso del mando.
   * *Bardo Irónico / Crónica Cínica:* Tono mordaz que magnifica las pifias tácticas y las derrotas humillantes.
2. **Nivel de Detalle / Granularidad (Slider):**
   * `1 (Crónica Breve)`: 1 párrafo por guardado; solo hitos mayores.
   * `2 (Estándar)`: 2-3 párrafos por guardado; equilibra batallas, exploración y gestión.
   * `3 (Novela Detallada)`: Narración extensa con ambientación, descripción de tropas y tensión dramática.
3. **Enfoque Narrativo (Sliders o Checkboxes de peso):**
   * *Épica Bélica* (énfasis en bajas de tropas y enfrentamientos).
   * *Gestión y Feudo* (énfasis en construcción de castillos, oro y recursos).
   * *Arcano y Reliquias* (énfasis en magia, gremios de magos y artefactos).
4. **Protagonismo:**
   * Selección automática del héroe de mayor nivel o selección manual de un **Héroe Protagonista** alrededor del cual gira la historia.
5. **Nombre del Reino / Jugador y Título de la Crónica:** Campos de texto libre para personalizar el encabezado.

### Panel Derecho: Visor, Edición y Exportación
* **Visor en tiempo real (Streaming):** Muestra la crónica generándose capítulo a capítulo con formato enriquecido (títulos por Mes/Semana/Día).
* **Controles de flujo:** Botones de *Generar Crónica Completa*, *Pausar/Detener*, y *Regenerar solo este capítulo* (por si un fragmento no convence al usuario).
* **Edición manual:** El texto generado es editable directamente en el panel antes de exportar.
* **Exportación:**
  * Exportar a **Markdown (`.md`)** (con metadatos YAML opcionales en cabecera).
  * Exportar a **HTML** (con plantilla visual estilo pergamino/libro medieval).
  * Exportar a **PDF** (usando `reportlab` o `weasyprint`).

---

## 5. Manejo de Errores y Casos Borde
* **Compatibilidad HD Mod:** El *HD Mod* genera guardados rápidos y autoguardados por turno con sufijos específicos (`_autosave`, fechas en el nombre). El parser debe ordenarlos por fecha interna del mapa (`Mes/Semana/Día`) como criterio principal, usando el timestamp del archivo como desempate.
* **Archivos incompatibles o corruptos:** Si un guardado falla al ser leído por `h3sed`, marcarlo con un icono de advertencia en la lista y omitirlo sin bloquear el proceso.
* **Desconexión de IA:** Si falla la petición a la API o Ollama no está arrancado, mostrar un mensaje claro y guardar el progreso generado hasta ese capítulo para poder reanudar sin perder lo ya escrito.

---

## 6. Plan de Implementación Sugerido (Fases)
1. **Paso 1:** Crear estructura de directorios, entorno virtual (`requirements.txt`) y probar la extracción de un archivo `.GM1` de prueba con `h3sed`.
2. **Paso 2:** Implementar el `Delta Engine` (comparación entre dos guardados consecutivos) y el glosario español.
3. **Paso 3:** Implementar el módulo `llm/` con soporte dual (Ollama + API) y streaming de texto.
4. **Paso 4:** Construir la interfaz gráfica completa conectando los parámetros ajustables con el generador y añadir exportación a `.md` y `.pdf`.
