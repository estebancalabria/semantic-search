# Plan 0009 — Mejoras de experiencia de usuario de la CLI de Semantic Search

## Estado

**Decisiones D1–D7 aprobadas; implementación pendiente de autorización.**

Este documento describe cómo mejorar la presentación, la información y el seguimiento de operaciones de la CLI. No autoriza modificar código, actualizar dependencias, añadir o modificar pruebas, instalar paquetes, ejecutar pruebas, descargar modelos, publicar en PyPI, ni realizar operaciones Git de escritura.

Prompt registrado: [prompt-0009-cli-ux.prompt.md](../.github/prompts/prompt-0009-cli-ux.prompt.md)

## 1. Objetivo y alcance

### Objetivo

Mejorar la experiencia de uso del comando `semantic-search` antes de continuar las pruebas manuales y preparar una futura publicación, sin modificar:

- la búsqueda semántica;
- el ranking;
- el chunking;
- la generación de embeddings;
- la sincronización incremental;
- la persistencia;
- las estructuras de catálogo o índice;
- los contratos públicos de los componentes de negocio, salvo las extensiones expresamente aprobadas en este plan.

Las mejoras cubren:

1. `--version`, con información real de aplicación, SQLite, ChromaDB y almacenamiento.
2. Progreso visible durante la sincronización.
3. Resultados compactos por defecto.
4. `--verbose` para diagnóstico y tiempos.
5. `--show-chunks` para recuperar la visualización detallada.
6. Presentación coherente de encabezados, resultados, progreso, advertencias, errores y resúmenes.
7. Reducción de ruido de librerías externas sin ocultar errores reales.

### Alcance incluido

- Cambios de interfaz y presentación concentrados en `cli/`.
- Instrumentación observacional interna de la sincronización, sin alterar su resultado ni duplicar operaciones.
- Obtención de versión y rutas mediante metadatos/configuración efectivos.
- Declaración explícita de Rich como dependencia directa.
- Pruebas unitarias de formato y orquestación.
- Pruebas de regresión de las opciones actuales y del flujo de sincronización/búsqueda.
- Pruebas de la condición de salida temprana de `--version`.
- Verificación de compatibilidad con `--fast`, `--reindex`, `--type`, `--path`, `--model`, `--min-score`, `--top`, profundidad y recursividad.
- Casos planificados para salida en terminales interactivas y captura no interactiva.

### Fuera de alcance

- Cambiar el modelo predeterminado o la estrategia de embeddings.
- Cambiar ranking, scores, agrupación semántica o cantidad de chunks recuperados.
- Cambiar extracción, limpieza, chunking, persistencia o recuperación del índice.
- Añadir JSON, salida para máquinas, paginación, colores configurables o un modo silencioso.
- Añadir nuevos formatos o funcionalidad de búsqueda.
- Publicar en PyPI.
- Modificar la especificación.
- Implementar OCR, GUI, chatbot, LLM, búsqueda híbrida o servicios externos.
- Ejecutar commits o pushes.
- Instalar dependencias o ejecutar pruebas durante esta etapa de planificación.

## 2. Estado actual de la implementación

### 2.1. CLI

[cli/commands.py](../cli/commands.py) implementa una única invocación Typer con:

- la consulta posicional obligatoria;
- `--path`, `--recursive`, `--max-depth`, `--model`, `--type`;
- `--fast`, `--min-score`, `--top`, `--reindex`;
- validación previa de la ruta;
- sincronización seguida de búsqueda;
- omisión del sincronizador en `--fast`;
- códigos 0, 1, 2 y 130;
- advertencia agregada si `files_failed > 0`.

[cli/output.py](../cli/output.py) usa texto plano y muestra todos los fragmentos por defecto. No contiene:

- banner o versión;
- progreso;
- modo verbose;
- modo de chunks opcional;
- tablas, paneles o estilos Rich;
- resumen detallado de sincronización.

### 2.2. Configuración, versión y almacenamiento

[pyproject.toml](../pyproject.toml) declara actualmente la versión `0.1.0`, mientras que el pedido exige mostrar `1.0.0.0`. Mostrar un literal no alineado con los metadatos del paquete sería inventar la versión. La fuente aprobada debe ser la versión del paquete instalado.

[config.py](../config.py) centraliza el directorio persistente y devuelve:

- el directorio base mediante `get_storage_base_path()`;
- el directorio específico de un modelo mediante `get_storage_path(model)`.

Los componentes construyen después estas rutas:

- SQLite: `<get_storage_path(model)>/catalog.sqlite3`, definido por `DatabaseConnection.DATABASE_NAME`;
- ChromaDB: `<get_storage_path(model)>/chroma`, definido actualmente dentro de [vector_store.py](../vector_store.py).

No existe hoy una API pública de `Config` que devuelva ambas rutas exactas sin abrir persistencia ni duplicar nombres internos.

### 2.3. Sincronización

[index_synchronizer.py](../index_synchronizer.py):

- realiza un único recorrido real mediante `FileSystem.list_files()`;
- conoce el total disponible en `scan.files`;
- procesa cada archivo de forma secuencial;
- distingue internamente archivo nuevo, archivo sin cambios, contenido igual, omitido, fallido e indexado;
- ejecuta las etapas de procesamiento, generación de chunks, embeddings y actualización del índice;
- devuelve al final únicamente:
  - `files_scanned`;
  - `files_indexed`;
  - `files_deleted`;
  - `files_failed`.

Los contadores públicos no permiten reconstruir al final cuántos fueron nuevos, modificados o sin cambios. Calcular esas categorías en la CLI supondría reexaminar archivos o consultar persistencia fuera de sus capas. Por ello, el progreso real debe originarse dentro de `IndexSynchronizer`.

El constructor de `IndexSynchronizer` carga `EmbeddingModel` y `VectorStore`. En consecuencia:

- el progreso de sincronización puede comenzar al entrar a `synchronize()` o `reindex()`;
- no debe afirmar que la indexación comenzó antes de que la construcción de estos componentes haya finalizado;
- la carga de modelo debe medirse desde la CLI como una etapa separada cuando `--verbose` esté activo.

### 2.4. Búsqueda y resultados

[semantic_search.py](../semantic_search.py) ya entrega la información que necesita la presentación:

- resultados agrupados por archivo;
- orden final por relevancia;
- score de documento;
- lista de fragmentos;
- score y `chunk_index` por fragmento;
- `page`, `slide` y `section`.

La CLI no necesita modificar ranking, agrupación ni recuperar chunks nuevamente. Solo decide qué campos presenta.

### 2.5. Rich y ruido de librerías

Typer 0.24.1 instalado en el entorno declara Rich como dependencia y Rich 13.9.4 está disponible. Sin embargo, [pyproject.toml](../pyproject.toml) solo declara Typer. Si el proyecto importa directamente `rich.console`, `rich.progress`, `rich.table` o `rich.panel`, Rich debe declararse como dependencia directa, en lugar de depender accidentalmente de una dependencia transitiva.

[embedding_model.py](../embedding_model.py) ya desactiva la barra de `SentenceTransformer.encode` con `show_progress_bar=False`. Pueden persistir:

- mensajes de descarga/carga del modelo;
- logs de telemetría o ChromaDB;
- avisos de terceros durante la primera inicialización.

La supresión debe limitarse a categorías y logger identificados, no usar una desactivación global que oculte errores operativos.

### 2.6. Pruebas existentes

Hay pruebas para:

- parsing y orquestación CLI;
- salida exacta con fragmentos;
- advertencias;
- `--fast` sin inspección ni sincronización;
- `--reindex`;
- integración con modelo real;
- persistencia y búsqueda rápida;
- ejecución del comando instalado;
- sincronización incremental;
- fallos combinados;
- validación integral de los cinco formatos.

Las pruebas actuales asumen que la salida normal incluye fragmentos. La implementación del Plan 0009 deberá actualizar esas expectativas aprobadas y añadir únicamente las pruebas de UX nuevas.

No se ejecutó ninguna prueba durante la planificación.

## 3. Diseño propuesto

## 3.1. `--version`

### Salida

La salida debe contener un banner ASCII o de bloques, compatible con terminales Windows, con el nombre:

```text
SEMANTIC SEARCH
```

Dentro de un panel Rich se mostrará:

| Campo | Fuente |
|---|---|
| Aplicación | `Semantic Search` |
| Versión | metadatos instalados del paquete `semantic-search` |
| SQLite | `sqlite3.sqlite_version` |
| ChromaDB | `importlib.metadata.version("chromadb")` |
| SQLite path | ruta efectiva calculada por `Config` |
| ChromaDB path | ruta efectiva calculada por `Config` |

### Comportamiento

`--version` será una opción de salida temprana:

1. no requerirá `CONSULTA`;
2. no creará `IndexSynchronizer`;
3. no creará `SemanticSearch`;
4. no construirá `EmbeddingModel`;
5. no validará ni recorrerá `--path`;
6. no abrirá SQLite;
7. no abrirá ChromaDB;
8. no descargará ni cargará modelos;
9. no ejecutará indexación ni búsqueda;
10. terminará con código 0.

Para conservar intacto el comportamiento actual, la consulta seguirá siendo obligatoria para todas las búsquedas que no sean `--help` o `--version`.

### Fuente de la versión

La versión `1.0.0.0` se obtendrá desde los metadatos instalados de `semantic-search`. Para que sea real, [pyproject.toml](../pyproject.toml) deberá cambiar de `0.1.0` a `1.0.0.0` durante la implementación aprobada. No se creará un segundo constante de versión manual ni un fallback silencioso a otro valor.

### Rutas efectivas

Las rutas deben incluir el identificador sanitizado del modelo efectivo y distinguir:

- el archivo `catalog.sqlite3`;
- el directorio `chroma`.

Abrir una base para descubrir la ruta queda descartado: alteraría almacenamiento durante un comando informativo.

Por D4, `Config` incorporará accesores públicos de solo lectura para ambas rutas efectivas. Consultarlos no creará directorios ni abrirá conexiones. `DatabaseConnection` y `VectorStore` reutilizarán esos accesores para evitar duplicar las convenciones de nombres.

## 3.2. Progreso visible de indexación

### Principio arquitectónico

El CLI no recorrerá archivos ni consultará SQLite/ChromaDB para calcular progreso. `IndexSynchronizer` ya conoce el recorrido y cada resultado; será el único origen de eventos.

Los eventos son observacionales:

- no controlan el flujo;
- no recuperan documentos;
- no cambian contadores persistidos;
- no generan reescaneos;
- no recalculan hashes;
- no crean embeddings;
- no reemplazan el retorno actual de `synchronize()` o `reindex()`.

### Eventos mínimos

Se propone esta secuencia normal:

1. `synchronization_started`, modo `sync` o `reindex`;
2. `files_discovered`, total de archivos detectados;
3. para cada archivo:
   - `file_started`, ruta y posición;
   - en modo verbose, `stage_started`/`stage_finished` para extracción, chunks, embeddings e índice;
   - `file_finished`, resultado y tiempo;
4. si corresponde, eventos de eliminación por archivos ausentes;
5. `synchronization_finished`, resumen y tiempo total.

El resultado por archivo debe distinguir:

- `new`;
- `modified`;
- `unchanged`;
- `skipped`;
- `failed`;

La separación se tomará del estado real ya conocido en `IndexSynchronizer`:

- ausencia previa + indexación correcta: nuevo;
- presencia previa + cambio de contenido indexado: modificado;
- atributos y vector coherentes o hash igual: sin cambios;
- status `skipped`: omitido;
- status `error`: fallido.

### Presentación Rich

`cli/output.py` consumirá los eventos mediante un renderizador de progreso:

- encabezado de sincronización;
- total detectado;
- nombre de archivo actual; la ruta completa permanecerá disponible en verbose;
- barra con archivos procesados respecto del total;
- porcentaje y contador `N/T`;
- resumen final con categorías;
- duración total.

El progreso se escribirá a stderr para que stdout continúe reservado para los resultados. La captura no interactiva debe producir texto estable y no secuencias de animación innecesarias.

### Transporte aprobado

Usar el logging estándar de Python, con logger propio del proyecto, para transportar eventos estructurados mediante `LogRecord.extra`. `IndexSynchronizer` registra eventos; el CLI instala un `Handler` temporal durante la sincronización.

Ventajas:

- no se modifica la firma pública de `IndexSynchronizer.__init__`, `synchronize()` ni `reindex()`;
- no se crea una dependencia inversa desde negocio hacia Rich o Typer;
- los eventos también pueden probarse mediante `caplog`;
- si no hay handler CLI, los registros no imprimen nada;
- el trabajo de sincronización permanece idéntico.

La implementación aprobada no modifica las firmas públicas de `IndexSynchronizer.__init__`, `synchronize()` ni `reindex()`.

Garantías obligatorias del logger:

1. Los nombres de eventos y sus campos estarán centralizados y serán consistentes.
2. El logger propio no propaga accidentalmente a otros handlers ni duplica mensajes.
3. `IndexSynchronizer` funciona normalmente cuando no existe un consumidor de progreso.
4. Los errores del renderizador o handler se aíslan mediante la política de eventos observacionales y no interrumpen ni alteran la indexación.
5. No se agregan recorridos, consultas a persistencia, hashing ni procesamiento adicional para calcular eventos o contadores.
6. El logger solo transporta eventos del namespace propio; no convierte mensajes de librerías externas en progreso.

### Alternativas descartadas

**A. Callback en `IndexSynchronizer`**

Se descarta por D3 porque extendería los contratos públicos de `IndexSynchronizer`.

**B. Polling desde la CLI**

Consultar archivos, diario, catálogo o ChromaDB mientras se ejecuta la sincronización.

- Contra: puede observar estado intermedio, mezclar concurrencia, duplicar I/O y romper la encapsulación.
- No recomendado.

**C. Ejecutar la sincronización en otro hilo**

El hilo principal mostraría una barra basada en tiempo y la sincronización correría en segundo plano.

- Contra: la barra no representaría progreso real y complicaría locking, `Ctrl+C`, captura y excepciones.
- No recomendado.

**D. Recorrer previamente los archivos desde la CLI**

- Contra: duplica el recorrido, puede reportar un total distinto y viola la separación de responsabilidades.
- No recomendado.

### Reindexación

La reindexación actual puede procesar inventario conocido fuera de la carpeta solicitada. Para no engañar al usuario se requiere decidir cómo expresar:

- archivos detectados dentro del alcance;
- archivos de inventario reprocesados;
- archivos ausentes eliminados.

Por D6:

- mantener “Detectados: N” para `scan.files`;
- usar `T` como total de operaciones reales de la reconstrucción;
- incluir `reindexed` en el detalle interno;
- resumir “Reconstruidos”, separado de nuevos/modificados.

Esta presentación no cambia el comportamiento aprobado de `--reindex`.

## 3.3. Resultados simplificados

La salida predeterminada pasará de bloques completos de fragmentos a una tabla o lista compacta.

### Datos obligatorios

Para cada `SearchResult`:

1. número de resultado;
2. nombre del archivo, obtenido únicamente del `path` público;
3. ruta completa, tal como la entrega `SemanticSearch`;
4. score del documento.

No se mostrará por defecto:

- texto de fragmento;
- página, diapositiva o sección;
- score de fragmento;
- `chunk_index`;
- embeddings.

No se volverá a ordenar, filtrar ni limitar en `cli/output.py`.

### Presentación propuesta

Una tabla Rich con columnas:

```text
#  Archivo        Ruta completa                    Similitud
1  manual.pdf     C:\documentos\manual.pdf             0.891
2  guia.md        C:\documentos\guia.md                0.834
```

Si el ancho de la terminal es insuficiente, Rich adaptará la tabla y permitirá que la ruta completa ocupe varias líneas. No se utilizarán elipsis ni truncamiento que oculten partes de la ruta. En pruebas con captura, la presencia completa de los cuatro datos será verificable sin depender de colores.

Cuando no haya resultados se conservará:

```text
No se encontraron resultados.
```

## 3.4. `--verbose`

`--verbose` activará información en stderr, sin modificar stdout ni el comportamiento de búsqueda.

### Contenido

- versión de modelo seleccionada por nombre;
- inicio y final de inicialización de los componentes;
- alcance efectivo: ruta, recursividad, profundidad, formatos y modelo;
- inicio y tiempo de sincronización;
- extracción del archivo actual;
- generación de chunks y cantidad;
- generación de embeddings y cantidad;
- actualización/reemplazo del índice;
- tiempos parciales y total;
- contadores por categoría;
- inicio, fin y tiempo de la búsqueda semántica.

La información técnica será útil pero acotada. No se imprimirán:

- embeddings;
- SQL;
- consultas internas de ChromaDB;
- trazas Python;
- objetos de biblioteca;
- contenido completo de modelos o chunks;
- secretos o variables de entorno.

### Medición de tiempos

- La medición de cada etapa usará `time.perf_counter()`.
- No cambiará órdenes, lotes ni llamadas.
- Los tiempos se obtendrán inmediatamente alrededor de las operaciones existentes.
- El CLI medirá construcción e invocación; `IndexSynchronizer` medirá las fases internas que solo él puede observar.

### Registros de terceros

El logger de progreso aceptará exclusivamente eventos propios. Se podrán fijar niveles específicos para loggers conocidos como:

- ChromaDB y telemetría;
- Hugging Face/transformers;
- Sentence Transformers.

Los niveles se restaurarán al finalizar la invocación. No se deshabilitará el logging raíz ni se ocultarán excepciones capturadas como error operativo. La reducción de ruido solo afectará mensajes identificados como progreso o avisos no accionables; los errores reales conservarán su visibilidad.

## 3.5. `--show-chunks`

Esta opción controla solo la presentación:

```text
semantic-search "consulta" --show-chunks
```

La tabla compacta se mostrará siempre. Después de ella, `--show-chunks` añadirá un bloque por documento:

- encabezado con número y nombre/ruta;
- fragmentos en el orden entregado;
- score individual;
- página cuando exista;
- diapositiva cuando exista;
- sección cuando exista;
- texto completo.

La agrupación por documento y el orden de relevancia se conservan. La opción no ejecuta una segunda búsqueda ni pide más datos a ChromaDB.

Combinaciones:

- sin flags: tabla compacta;
- `--verbose`: tabla + diagnóstico;
- `--show-chunks`: tabla + fragmentos;
- ambos: tabla + diagnóstico + fragmentos.

Las opciones son booleanas e independientes. No existe prioridad entre ellas.

## 3.6. Presentación profesional de consola

### Componentes Rich propuestos

| Elemento | Componente |
|---|---|
| Banner de `--version` | `Panel` + `Text` y banner ASCII estable |
| Tabla de versión | `Table` sin bordes pesados |
| Progreso | `Progress` con barra, porcentaje y contador |
| Resultados | `Table` adaptable |
| Fragmentos | `Panel` o bloques indentados por documento |
| Advertencias | `Text` amarillo y etiqueta |
| Errores | `Text` rojo y etiqueta |
| Resúmenes | tabla compacta o líneas con totales |

Los colores serán accesibles y acompañados de texto; el significado no dependerá solo del color. Rich detectará la terminal y permitirá captura sin estilos.

Las tablas y paneles adaptarán sus columnas al ancho disponible. Cuando una ruta no quepa en una sola línea, Rich deberá envolverla en líneas sucesivas sin eliminar componentes del nombre ni segmentos del path. El contenido debe seguir siendo legible tanto en terminales interactivas como en stdout/stderr capturados.

### Canales

- stdout:
  - tabla de resultados;
  - fragmentos cuando `--show-chunks`;
  - salida de `--version`;
- stderr:
  - progreso;
  - verbose;
  - advertencias;
  - errores.

### Errores

Los errores reales conservarán el mensaje comprensible actual y el código de salida. El cambio visual no debe:

- convertir excepciones en resultados vacíos;
- eliminar el motivo de un fallo;
- degradar un error global a advertencia;
- mostrar trazas por defecto;
- ocultar fallos individuales ya resumidos.

## 4. Archivos y componentes involucrados

### Modificación prevista

| Archivo | Responsabilidad |
|---|---|
| `pyproject.toml` | Versión `1.0.0.0` y declaración directa de Rich. |
| `cli/commands.py` | Nuevas opciones, salida temprana, orquestación verbose/progreso y tiempos de alto nivel. |
| `cli/output.py` | Rich, banner, tabla, progreso, eventos, chunks opcionales, advertencias y errores. |
| `index_synchronizer.py` | Emisión observacional de eventos y tiempos internos; sin cambiar orden ni semántica. |
| `config.py` | Accesores de solo lectura para las rutas exactas de SQLite y ChromaDB. |
| `catalog/_database_connection.py` | Reutilizar el accesor de ruta de catálogo de `Config`. |
| `vector_store.py` | Reutilizar el accesor de ruta vectorial de `Config`. |
| `tests/test_cli_commands.py` | Opciones, salida temprana, combinaciones y no carga de componentes. |
| `tests/test_cli_output.py` | Banner, tabla, chunks opcionales, estilos/captura y errores. |
| `tests/test_index_synchronizer.py` | Eventos reales, conteos y ausencia de trabajo adicional. |
| `tests/test_packaging.py` | Versión del paquete y `--version` del ejecutable instalado. |
| `tests/test_config.py` | Accesores de rutas sin creación de almacenamiento. |
| `tests/test_cli_integration.py` | Flujo real con progreso/verbose/chunks. |

### No se modificarán

- `semantic_search.py`;
- `embedding_model.py`, salvo una necesidad material que se detenga y reconsidere;
- `document_processing/`;
- modelos;
- esquema SQLite;
- historial de sincronizaciones;
- `file_system.py`;
- ranking, chunking, scores o filtros;
- la especificación;
- los prompts y planes anteriores.

## 5. Estrategia de implementación

La implementación solo comenzará después de autorizar explícitamente el Plan 0009. Las decisiones D1–D7 ya están aprobadas.

### Paso 1: Aplicar las decisiones aprobadas

1. Actualizar la versión del paquete a `1.0.0.0`.
2. Obtenerla exclusivamente desde los metadatos instalados.
3. Hacer que `--version` respete `--model` o use el modelo predeterminado.
4. Usar logging estructurado propio para progreso.
5. Añadir los accesores de rutas aprobados.
6. Declarar Rich como dependencia directa.
7. Separar reconstruidos/reindexados de modificados.
8. Mantener siempre la tabla compacta y añadir chunks solo con `--show-chunks`.

### Paso 2: Consolidar las rutas efectivas

1. Añadir en `Config` los accesores aprobados.
2. Hacer que catálogo y vector store los reutilicen.
3. Mantener exactamente los nombres y ubicaciones actuales.
4. Confirmar que calcular una ruta no crea directorios ni abre conexiones.

### Paso 3: Instrumentar la sincronización

1. Definir los nombres y payloads de eventos propios.
2. Emitir inicio, descubrimiento, archivo actual, etapas verbose, resultado, eliminaciones y fin.
3. Mantener sin cambios:
   - el orden de archivos;
   - el número de recorridos;
   - los hashes;
   - la estrategia incremental;
   - los lotes;
   - el diario;
   - los contadores persistidos;
   - el diccionario público de retorno.
4. Derivar categorías sin nuevas consultas ni procesamiento.
5. Configurar el logger para no propagar accidentalmente a otros handlers.
6. Aislar fallos del handler/renderizador para que nunca alteren la sincronización.
7. Verificar que la ausencia de consumidor no modifica el flujo ni su salida.

### Paso 4: Implementar el renderizador CLI

1. Crear una consola Rich para stderr y otra política para stdout.
2. Implementar banner y datos de versión.
3. Implementar handler de progreso con fallback estable.
4. Implementar tabla compacta de resultados.
5. Implementar presentación opcional de chunks.
6. Implementar estilos consistentes para warnings y errores.
7. Restaurar cualquier nivel de logger temporal.
8. Permitir el ajuste multilínea de rutas completas, sin elipsis ni truncamiento.

### Paso 5: Integrar opciones

1. Registrar `--version`, `--verbose` y `--show-chunks`.
2. Implementar salida temprana de versión antes de validar ruta o construir coordinadores.
3. Mantener incompatibilidad `--fast --reindex`.
4. Medir búsqueda en la capa CLI.
5. Hacer que `--verbose` y `--show-chunks` sean independientes.
6. Conservar el mismo modelo y `Config` en los componentes de una invocación.

### Paso 6: Suavizar salida de librerías

1. Identificar logger de telemetría de ChromaDB, Transformers y Sentence Transformers por nombre.
2. Filtrar únicamente progreso o avisos no accionables en modo normal.
3. No filtrar excepciones o errores reales.
4. Verificar que verbose no revele trazas ni detalles internos innecesarios.

### Paso 7: Añadir pruebas y regresión

1. Actualizar formato existente solo donde el nuevo contrato lo exige.
2. Añadir pruebas focalizadas de UX.
3. Verificar que las pruebas de sincronización siguen demostrando no reprocesamiento.
4. Ejecutar luego regresiones CLI, sincronización, packaging e integración.
5. No afirmar verificación hasta observar resultados reales.

## 6. Escenarios de prueba y regresión

### UX-001 — Versión desde la CLI instalada

- Invocar `semantic-search --version` desde un CWD externo.
- Comprobar que:
  - el nombre mostrado es `Semantic Search`;
  - la versión es exactamente `1.0.0.0`;
  - se muestran las versiones reales de SQLite y ChromaDB;
  - se muestran las rutas efectivas completas de SQLite y ChromaDB.
- Comprobar código 0.
- Asegurar que no se construyen `IndexSynchronizer`, `SemanticSearch`, `EmbeddingModel` o conexiones de persistencia.
- La invocación debe usar el ejecutable instalado, no `CliRunner` ni una importación directa del repositorio.

### UX-002 — Versión sin efectos

- Usar una ruta de almacenamiento temporal inexistente.
- Invocar `--version`.
- Verificar que no crea `catalog.sqlite3`, `chroma`, locks ni diarios.
- Confirmar que calcular las rutas tampoco crea el directorio base ni el directorio del modelo.

### UX-003 — Consulta continúa obligatoria

- Invocar sin consulta y sin `--version/--help`.
- Mantener código 2.
- No construir coordinadores.

### UX-004 — Progreso inicial con varios archivos

- Sincronizar una carpeta con tres documentos.
- Capturar eventos y salida:
  - inicio;
  - detectados = 3;
  - tres archivos actuales;
  - avance 1/3, 2/3, 3/3;
  - resumen;
  - inicio de búsqueda.
- Confirmar que `FileSystem.list_files` se ejecuta una sola vez en el sincronizador.
- Confirmar un solo embedding por documento previsto.
- Comprobar que las actualizaciones aparecen durante las etapas, no como una impresión única posterior a la sincronización.
- Repetir con captura no interactiva y confirmar salida estable y legible.

### UX-005 — Categorías incrementales

Preparar:

1. un archivo nuevo;
2. uno modificado;
3. uno sin cambios;
4. uno omitido;
5. uno fallido.

Verificar los cinco totales y que la suma de archivos terminales coincide con lo procesado, considerando eliminaciones por separado.

### UX-006 — Atributos modificados, contenido igual

- Cambiar solo `mtime`.
- Verificar que el resultado aparece como `unchanged`.
- Verificar cero embeddings nuevos.
- Verificar progreso sin clasificarlo incorrectamente como modificado.

### UX-007 — `--reindex`

- Ejecutar reindexación.
- Verificar que el progreso total corresponde al trabajo real.
- Verificar resumen de reconstruidos y eliminados sin clasificaciones engañosas.
- Verificar que no se ejecuta adicionalmente `synchronize()`.

### UX-008 — Resultados compactos

- Devolver dos `SearchResult` mediante doble.
- Verificar número, nombre, ruta y score.
- Verificar ausencia de `Fragmento`, página, diapositiva, sección y score de fragmento.
- Verificar orden entregado sin reordenar.
- Usar una ruta más larga que el ancho de la captura y verificar que aparece completa en varias líneas, sin truncamiento ni elipsis.

### UX-009 — `--show-chunks`

- Reutilizar los mismos resultados.
- Verificar fragmentos, origen y score individual.
- Verificar agrupación por documento y orden.
- Verificar que se ejecuta una sola búsqueda.

### UX-010 — `--verbose` sin chunks

- Ejecutar `--verbose`.
- Verificar extracción, chunks, embeddings, índice y tiempos.
- Verificar que los fragmentos siguen ocultos.

### UX-011 — Combinación de flags

- Ejecutar `--verbose --show-chunks`.
- Verificar que ambos efectos aparecen.
- Verificar ausencia de segundo recorrido, segundo procesamiento o segunda búsqueda.

### UX-012 — `--fast`

- Invocar `--fast`.
- Verificar ausencia de progreso de sincronización.
- `--verbose` puede mostrar solo preparación y búsqueda.
- Verificar que no se construyen `FileSystem` ni `IndexSynchronizer` para sincronizar.

### UX-013 — Errores y progreso

- Provocar un error global después de iniciar.
- Verificar que stderr conserva error y progreso útil.
- Verificar stdout vacío.
- Verificar código 1.
- Provocar una falla controlada del handler/renderizador y verificar que la sincronización conserva sus resultados y excepciones reales.
- Verificar que una advertencia de una librería externa no reemplaza ni oculta el progreso o el error propio.

### UX-014 — Interrupción

- Simular `KeyboardInterrupt` durante sincronización.
- Verificar limpieza del progreso.
- Verificar código 130.
- No imprimir un resumen falso de finalización.

### UX-015 — Advertencia individual

- Terminar sincronización con fallos individuales.
- Verificar que el resumen y advertencia coexistan.
- Verificar continuación de búsqueda y código 0.

### UX-016 — Ayuda

- Verificar `--version`, `--verbose` y `--show-chunks` en ayuda.
- La ayuda debe terminar sin construir coordinadores ni cargar modelo.

### UX-017 — Progreso sin consumidor

- Instanciar y ejecutar `IndexSynchronizer` sin handler de progreso.
- Verificar exactamente los mismos resultados, contadores y efectos que sin instrumentación.
- Verificar que el logger no produce salida inesperada ni propaga duplicados a handlers ajenos.

### Regresiones obligatorias

- pruebas existentes de CLI;
- opciones y validaciones del Plan 0007;
- sincronización incremental del Plan 0005;
- persistencia y búsqueda del Plan 0006;
- pruebas integradas y de validación del Plan 0008;
- ejecución del console script desde CWD externo;
- el modelo real predeterminado para los casos de integración que ya lo exigen.

## 7. Compatibilidad con opciones existentes

| Opción | Compatibilidad prevista |
|---|---|
| `CONSULTA` | Obligatoria salvo `--help` y `--version`. |
| `--path` | Sin cambios de resolución ni alcance. |
| `--recursive` | Sin cambios. |
| `--max-depth` | Sin cambios y conserva precedencia. |
| `--model` | Mismo modelo en sincronización/búsqueda; tratamiento con `--version` en D2. |
| `--type` | Repetición y CSV sin cambios. |
| `--fast` | Sin sincronización ni progreso de indexación. |
| `--min-score` | Pasa sin cambios a `SemanticSearch`. |
| `--top` | Pasa sin cambios; limita documentos. |
| `--reindex` | Conserva semántica; añade información de trabajo real. |
| `--help` | Sin componentes ni carga de modelo. |
| `--version` | Salida temprana. |
| `--verbose` | Independiente, afecta presentación. |
| `--show-chunks` | Independiente, afecta presentación. |

La combinación `--fast --reindex` continuará siendo inválida con código 2. Ningún flag de presentación puede convertirla en válida.

## 8. Riesgos y limitaciones

| Riesgo | Impacto | Tratamiento |
|---|---|---|
| Versión literal desalineada con `pyproject.toml` | `--version` reportaría un valor ficticio | Obtenerla desde metadatos y actualizar el proyecto a `1.0.0.0`. |
| Rich usado solo como dependencia transitiva | Una instalación válida de Typer futuro podría romper el import | D5 exige declararlo como dependencia directa. |
| Extensión de `Config` para rutas | Cambia un contrato público | D4 limita la extensión a accesores de solo lectura sin I/O. |
| Progreso agregado fuera del sincronizador | Duplicación, carrera o datos incorrectos | Usar eventos emitidos desde `IndexSynchronizer`. |
| Logging estructurado no tipado | Errores de nombres o campos | Centralizar constantes/payload validado y probarlo. |
| Propagación accidental del logger | Mensajes duplicados o interferencia con otros consumidores | Configurar propagación/handlers propios y probar su aislamiento. |
| Error del renderizador | La presentación podría interrumpir una indexación válida | El handler debe aislar fallos de renderizado del flujo de sincronización. |
| `reindex` incluye inventario global | “Detectados” y barra pueden no coincidir | Diferenciar alcance detectado, operaciones reales y eliminados. |
| Carga del modelo antes de sincronizar | “Inicio” puede parecer tardío | Medir carga separada en verbose y no emitir progreso antes. |
| Rich en salida capturada | Códigos de color o refresh contaminan stdout | Progreso a stderr, detección de terminal y pruebas no ANSI. |
| Suprimir logs de terceros | Ocultar fallos reales | Solo niveles/logger específicos; las excepciones siguen por el canal de error. |
| Dos instancias cargan modelo | Verbose puede mostrar dos cargas costosas | Medirlas; compartir instancias queda fuera de alcance. |
| Tabla comprime rutas largas | Pérdida de información por truncamiento | Envolver rutas en múltiples líneas; prohibir elipsis y verificar contenido completo. |
| Banner ocupa demasiado | Terminales pequeños | Preferir panel ASCII simple, sin banner externo ni nueva fuente. |
| Añadir tiempos puede medir parcialmente | Interpretación incorrecta | Medir límites conocidos y etiquetar cada fase; no afirmar métricas globales. |
| `--version --model` | Rutas podrían no corresponder al modelo solicitado | D2 exige respetar `--model` sin cargarlo ni abrir persistencia. |

## 9. Decisiones aprobadas

### D1 — Fuente y cambio de versión

**Decisión aprobada: opción A.**

Durante la implementación se actualizará [pyproject.toml](../pyproject.toml) a `1.0.0.0` y se obtendrá la versión mediante metadatos del paquete instalado. No se mantendrá una constante duplicada.

### D2 — Modelo usado por `--version`

**Decisión aprobada: opción B.**

`--version` respetará `--model` cuando se proporcione y utilizará el modelo predeterminado de `Config` si no se indica. Solo se usarán los datos de nombre/ruta; no se cargará el modelo ni se abrirán conexiones.

### D3 — Transporte de eventos de progreso

**Decisión aprobada: opción A.**

Se utilizará logging estructurado propio, sin modificar firmas públicas. Los eventos serán observacionales. Se deben definir nombres/campos consistentes, evitar propagación accidental, funcionar sin consumidor, aislar errores del renderizador y no agregar recorridos, consultas ni procesamiento.

### D4 — Contrato para rutas exactas

**Decisión aprobada: opción A.**

Se añadirán accesores públicos de solo lectura:

  - `Config.get_catalog_path(model=None) -> Path`;
  - `Config.get_vector_store_path(model=None) -> Path`.

`DatabaseConnection` y `VectorStore` reutilizarán esos métodos. Consultarlos no creará directorios ni abrirá conexiones. Es la única extensión pública aprobada para un componente de negocio.

### D5 — Rich como dependencia directa

**Decisión aprobada: opción A.**

Rich se declarará directamente en [pyproject.toml](../pyproject.toml), usando un rango compatible. No se incorporarán otras dependencias.

### D6 — Semántica de resumen en `--reindex`

**Decisión aprobada: opción A.**

El resumen diferenciará reconstruidos/reindexados, modificados y eliminados, de acuerdo con las operaciones reales.

### D7 — Salida de chunks

**Decisión aprobada: opción A.**

La tabla compacta se mostrará siempre. `--show-chunks` añadirá bloques de fragmentos; `--verbose` permanecerá independiente.

## 10. Criterios de aceptación

El Plan 0009 podrá considerarse implementado cuando:

1. `semantic-search --version` no requiere consulta.
2. `--version` termina con código 0.
3. `--version` muestra nombre, versión instalada, SQLite, ChromaDB y rutas efectivas reales.
4. Los datos de `--version` coinciden con metadatos, `Config` y el entorno.
5. `--version` no inicia indexación, búsqueda, carga de modelo, SQLite o ChromaDB.
6. El ejecutable instalado, invocado fuera del repositorio, muestra exactamente la versión `1.0.0.0`, ambas versiones de persistencia y ambas rutas efectivas.
7. La sincronización muestra inicio, detectados, archivo actual, barra, `N/T`, categorías y finalización.
8. El progreso se actualiza durante la operación, no solo al final.
9. La sincronización funciona igual sin un consumidor de progreso.
10. No se añade un segundo recorrido, consulta, hash ni trabajo documental para obtener progreso.
11. Un fallo del handler o renderizador de progreso no interrumpe ni altera la indexación.
12. Los archivos nuevos, modificados, sin cambios, omitidos y fallidos se distinguen correctamente.
13. Los reconstruidos/reindexados se distinguen de los modificados.
14. La salida normal muestra solo número, nombre, ruta completa y score de documento.
15. Las rutas completas pueden ocupar varias líneas y no se truncan ni se reemplazan por elipsis.
16. La salida sigue el orden exacto de `SemanticSearch`.
17. `--show-chunks` añade fragmentos y procedencia sin repetir la búsqueda, eliminar la tabla ni reagrupar resultados.
18. `--verbose` muestra etapas y tiempos, sin chunks salvo que también se use `--show-chunks`.
19. `--verbose` y `--show-chunks` funcionan separados y combinados.
20. Los errores y advertencias conservan stderr y sus códigos de salida.
21. Los errores reales permanecen visibles; las advertencias de terceros no ocultan información importante.
22. La salida es legible tanto en terminales interactivas como en capturas de consola.
23. El progreso usa stderr y la salida de resultados permanece utilizable en stdout.
24. `--fast` no muestra progreso de sincronización ni construye sincronizador.
25. `--fast --reindex` continúa siendo código 2.
26. Ayuda, validaciones y todas las opciones del Plan 0007 siguen compatibles.
27. `app.py` permanece como entrada mínima.
28. No cambia ranking, chunking, persistencia, sincronización incremental ni modelo.
29. No se exponen conexiones SQL o ChromaDB desde la CLI.
30. Rich es dependencia directa y la versión del paquete es coherente con `--version`.
31. Las pruebas nuevas y de regresión pasan, sin cambiar expectativas para ocultar defectos.
32. No se publica el paquete.
33. No hay desviaciones del plan sin nueva aprobación.

## 11. Exclusiones y condiciones de aprobación

Este plan no autoriza:

- escribir o modificar código de aplicación;
- modificar pruebas durante la sesión de planificación;
- instalar o actualizar dependencias;
- ejecutar pruebas, benchmarks o la CLI;
- descargar o cargar el modelo;
- cambiar la especificación;
- alterar ranking, chunking, embedding o persistencia;
- publicar en PyPI;
- crear archivos de planificación o seguimiento adicionales;
- realizar commits o pushes.

La implementación podrá comenzar únicamente cuando el usuario:

1. revise este plan;
2. autorice explícitamente iniciar el Plan 0009.

Las decisiones D1–D7 ya están aprobadas y no queda una decisión de diseño pendiente. Hasta recibir la autorización explícita de implementación, el alcance queda limitado a la planificación registrada.
