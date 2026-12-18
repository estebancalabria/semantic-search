# Plan 0006 — Búsqueda semántica

## Estado

**Implementado y validado técnicamente por Plan 0008.** El cierre definitivo del proyecto permanece pendiente de la prueba manual posterior y de la conformidad del usuario.

Prompt registrado: [prompt-0006-semantic-search.prompt.md](../.github/prompts/prompt-0006-semantic-search.prompt.md)

## 1. Objetivo

Implementar, después de una aprobación explícita, `SemanticSearch` como coordinador de búsquedas sobre el índice ya mantenido por `IndexSynchronizer`.

`SemanticSearch` deberá:

- validar la consulta y los parámetros de búsqueda;
- generar un embedding de consulta mediante `EmbeddingModel` con `input_type="query"`;
- identificar dentro del catálogo los documentos válidos para la ruta, profundidad y formatos solicitados;
- recuperar chunks mediante `VectorStore`;
- aplicar `min_score`;
- agrupar chunks por documento;
- ordenar documentos y sus fragmentos;
- aplicar `top` a documentos;
- devolver los metadatos necesarios para presentar ruta, puntaje y procedencia;
- no leer ni procesar los documentos originales;
- no sincronizar, reconstruir ni modificar el índice.

Esta etapa no incorpora CLI, formato de salida de terminal ni búsqueda híbrida.

## 2. Alcance y exclusiones

### Incluido

1. `semantic_search.py` con la clase `SemanticSearch`.
2. Interfaz pública compatible con:
   - `__init__(model)`;
   - `search(prompt, path, recursive, max_depth, extensions, min_score, top)`.
3. Inyección compatible `config: Config | None = None` para almacenamiento temporal, siguiendo el patrón de `VectorStore`, `FileCatalog` e `IndexSynchronizer`.
4. Validación de consulta, ruta, profundidad, extensiones, puntaje mínimo y `top`.
5. Embedding de consulta con el mismo modelo de índice.
6. Filtrado por ruta, profundidad y formatos.
7. Recuperación vectorial, conversión a resultados de dominio y agrupación por archivo.
8. Aplicación coherente de `min_score` y `top`.
9. Recuperación de metadatos `page`, `slide`, `section` y `chunk_index`.
10. Uso del bloqueo y del diario de sincronización existentes como frontera de consistencia de lectura.
11. Tratamiento explícito de índice vacío, ausencia de resultados, error de modelo, almacenamiento vectorial inconsistente y sincronización pendiente.
12. Extensiones mínimas justificadas de `FileSystem` o `VectorStore`, solo si las decisiones aprobadas las requieren.
13. Inclusión de `semantic_search` en `pyproject.toml`.
14. Pruebas unitarias con dobles deterministas y una prueba de integración real con `intfloat/multilingual-e5-small`.

### Exclusiones explícitas

- No se implementará CLI ni se modificarán `app.py` o `cli/`.
- No se implementarán flags, parsing de argumentos ni presentación en terminal.
- No se sincronizará ni reindexará desde `SemanticSearch`.
- No se implementará `--fast`, que deberá ser coordinado por una etapa posterior; `SemanticSearch` solo opera sobre el índice existente.
- No se procesarán PDF, DOCX, PPTX, Markdown o TXT.
- No se generarán embeddings documentales.
- No se accederá directamente a SQLite ni a ChromaDB.
- No se leerá ni comprobará el contenido físico de un documento durante la búsqueda.
- No se implementará búsqueda textual, híbrida, full-text, OCR, reranking, expansión de consulta ni filtros adicionales.
- No se añadirán modelos externos, servicios remotos ni abstracciones nuevas no aprobadas.
- No se modificarán la especificación, el README ni los planes anteriores.
- No se ejecutarán pruebas ni descargas durante esta planificación.

## 3. Referencias relevantes de la especificación

Las referencias corresponden a [spec/Semantic Search.md](../spec/Semantic%20Search.md).

| Área | Referencias |
|---|---|
| Búsqueda semántica | RF-02, RF-13, RF-14, RF-15, RF-16 |
| Directorio y formatos | RF-03, RF-04, RF-05 |
| Modelo y separación de índices | RF-06, RT-10 |
| Persistencia y catálogo compartido entre directorios | RF-11, RT-12, RT-13, RT-14 |
| Agrupación y resultados | Sección 4.3, Sección 8 |
| Orden y presentación | Criterios de aceptación 7 y 8 |
| Preparación de consultas | Especificación técnica de embeddings, secciones 1.2 y 4.2 |
| Similitud y puntajes | Especificación técnica, secciones 5.1 y 5.2 |
| Agrupación y `top` | Especificación técnica, sección 5.3 |
| Consistencia y concurrencia | RNF-07, RT-18, RT-19, RT-20 |
| Encapsulación | RNF-05, RNF-06, RT-26 |
| Contrato público | “Búsqueda semántica”, `SemanticSearch.search` |
| Pseudocódigo | “3. Buscar” y “4. Mostrar” |
| Prueba obligatoria | SEA-001 |
| Reglas de pruebas | “Especificación de pruebas automatizadas”, secciones 1 y 7 |

## 4. Contratos existentes contrastados con la especificación

### 4.1. `EmbeddingModel`

Contrato real:

```python
EmbeddingModel(model_name)
encode(text, input_type="query") -> list[float]
encode_batch(texts, input_type="passage") -> list[list[float]]
count_tokens(text, input_type="passage") -> int
get_dimension() -> int
get_max_tokens() -> int
```

Observaciones:

- ya aplica internamente los prefijos `query:` y `passage:`;
- rechaza texto vacío;
- rechaza consultas que exceden el límite del tokenizador;
- normaliza los embeddings;
- devuelve exclusivamente escalares finitos con la dimensión detectada;
- una falla de modelo o inferencia se expresa como excepción;
- `SemanticSearch` debe llamar `encode(prompt, input_type="query")`, aunque `query` sea el valor predeterminado.

No se requiere extender este componente.

### 4.2. `VectorStore`

Contrato real:

```python
VectorStore(model, config=None)
search(embedding, top, filters) -> list[tuple[ChunkModel, float]]
count_by_file(path) -> int
```

Filtros admitidos actuales:

- `file_path`: una ruta exacta;
- `format` o `extension`: un formato exacto;
- combinación mediante AND.

Observaciones:

- ChromaDB permanece encapsulado;
- la colección usa coseno;
- la distancia se convierte con `max(0, min(1, 1 - distancia))`;
- los resultados retornan puntajes finitos dentro de `[0, 1]`;
- `search` limita **chunks**, no documentos;
- no admite actualmente un prefijo de carpeta, profundidad ni una colección de rutas elegidas.

Por tanto, el filtrado de carpeta no puede resolverse mediante un simple filtro de ChromaDB ni mediante prefijo textual inseguro.

### 4.3. `ChunkModel`

Contrato real:

- identidad: `id`;
- origen: `file_path`;
- contenido: `text`;
- orden: `chunk_index`;
- procedencia: `page`, `slide`, `section`;
- embedding opcional en memoria, pero no devuelto por búsquedas.

`ChunkModel` no contiene `score`; el plan conserva esta separación y no modifica el modelo para incorporar puntajes.

### 4.4. `FileModel` y `FileCatalog`

Contrato real de `FileCatalog`:

```python
find_by_path(path)
list_all() -> list[FileModel]
```

`list_all()` permite:

- conocer únicamente los archivos catalogados;
- limitar la búsqueda a archivos `status == "ok"` y con `chunk_count > 0`;
- filtrar en `SemanticSearch` por raíz, profundidad y extensiones;
- evitar consultar SQLite fuera de `catalog/`.

No se requiere una consulta SQL nueva solo para iniciar esta etapa. Se considerará una extensión de catálogo únicamente si la carga de `list_all()` resultara incompatible con los límites de escala aprobados.

### 4.5. `IndexSynchronizer` y `FileSystem`

Contratos reales relevantes:

- `IndexSynchronizer` usa `FileSystem.model_write_lock(model)`;
- el diario es `sync-journal.json`;
- el diario existe durante sustituciones parciales y reconstrucciones;
- los métodos públicos de `FileSystem` permiten:
  - `model_write_lock(model)`;
  - `read_sync_journal(model)`;
  - `exists(path)`;
  - recorridos mediante `list_files`.

La búsqueda no debe ejecutar `list_files`, porque un fast search no recorre el sistema de archivos y no debe identificar cambios. Sí debe utilizar la información del catálogo ya persistida.

`FileSystem` conserva `_normalize_path` como método privado. `SemanticSearch` no debe invocar un método privado ni duplicar la política de rutas. Se propone una extensión pública mínima `normalize_path(path) -> Path`, con el mismo comportamiento que el método interno, reutilizado por `FileSystem`, `IndexSynchronizer` y `VectorStore` solo cuando la implementación lo haga posible sin cambios ajenos al plan.

## 5. Arquitectura propuesta

```text
SemanticSearch
   |
   +-- Config
   +-- FileSystem ---------> normalización, bloqueo y diario existentes
   +-- FileCatalog --------> archivos ok, rutas, formato, chunk_count
   +-- EmbeddingModel -----> embedding de consulta
   +-- VectorStore --------> chunks y puntajes
```

Responsabilidades:

- `SemanticSearch`:
  - valida parámetros;
  - normaliza el alcance mediante `FileSystem`;
  - elige los archivos admisibles desde `FileCatalog`;
  - codifica la consulta;
  - solicita chunks a `VectorStore`;
  - filtra, agrupa, ordena y limita;
  - construye resultados de dominio.
- `EmbeddingModel`:
  - prepara `query:`;
  - valida tokens;
  - genera y valida el vector.
- `VectorStore`:
  - ejecuta retrieval y devuelve `ChunkModel + score`;
  - conserva el control de ChromaDB y de la conversión de distancia;
  - admite `file_paths` para aplicar el alcance dentro de ChromaDB.
- `FileCatalog`:
  - conserva el control de SQLite y devuelve `FileModel`.
- `FileSystem`:
  - conserva la normalización de rutas y el bloqueo/diario.

No se creará un coordinador de sincronización, procesador documental o almacén alternativo.

## 6. Interfaz pública propuesta

Se preservará la firma funcional definida:

```python
class SemanticSearch:
    def __init__(self, model: str, config: Config | None = None)

    def search(
        self,
        prompt: str,
        path: str,
        recursive: bool,
        max_depth: int | None,
        extensions: Iterable[str] | str | None,
        min_score: float,
        top: int,
    ) -> list[SearchResult]
```

Los valores predeterminados exactos de la firma final se mantendrán compatibles con la CLI futura:

- modelo: recibido por el constructor, normalmente `Config.get_default_model()`;
- ruta: debe admitir rutas relativas y absolutas;
- profundidad: `max_depth` prevalece sobre `recursive`;
- formatos: `None` significa todos los formatos admitidos;
- `min_score`: `[0, 1]`;
- `top`: entero positivo;
- top predeterminado: `Config.get_default_top()` cuando la capa llamadora lo omita.

El retorno será `list[SearchResult]`. Las dataclasses `SearchResult` y `SearchFragment` se definirán en `semantic_search.py`, sin incorporar embeddings ni crear módulos adicionales.

```python
SearchResult:
    path: str
    score: float
    fragments: list[SearchFragment]

SearchFragment:
    text: str
    score: float
    chunk_index: int
    page: int | None
    slide: int | None
    section: str | None
```

## 7. Flujo de búsqueda

### 7.1. Validación previa

1. Rechazar `prompt` que no sea una cadena o quede vacío después de `strip()`.
2. Conservar el texto original relevante, sin agregar prefijos.
3. Validar:
   - `recursive` booleano;
   - `max_depth` entero no negativo o `None`;
   - extensiones admitidas;
   - `min_score` numérico, finito y dentro de `[0, 1]`;
   - `top` entero positivo.
4. Normalizar `path` mediante `FileSystem`.
5. Determinar la profundidad efectiva:
   - `max_depth`, si existe;
   - `0`, si no se usa `recursive`;
   - sin límite, si `recursive=True` y no hay `max_depth`.

### 7.2. Consistencia del índice

Antes de consultar ChromaDB:

1. Adquirir de forma breve el `model_write_lock` existente.
2. Si el bloqueo está ocupado, lanzar un error explícito de índice ocupado.
3. Una vez adquirido, leer `sync-journal.json`.
4. Si existe una operación pendiente, lanzar un error explícito de índice pendiente de recuperación.
5. Mantener el bloqueo durante la lectura del catálogo y la consulta vectorial para evitar que comience una sustitución entre ambas operaciones.
6. Liberar siempre el bloqueo en `finally`.

No se espera ni se coordina con un lector anterior. No se modifica el diario y no se intenta recuperarlo desde la búsqueda.

Esta decisión usa el mecanismo existente; no añade locks, PID, timeout, espera o estado global.

### 7.3. Selección de archivos

1. Abrir `FileCatalog` para el modelo y configuración recibidos.
2. Ejecutar `list_all()`.
3. Considerar únicamente:
   - `status == "ok"`;
   - `chunk_count > 0`.
4. Aplicar:
   - pertenencia a la ruta normalizada;
   - profundidad;
   - extensiones.
5. No llamar `FileSystem.exists()` sobre cada archivo: en modo rápido el índice puede ser deliberadamente anterior al sistema físico.
6. Si no hay archivos elegibles, devolver una colección vacía sin llamar a `VectorStore.search`.

La pertenencia por ruta se determinará por componentes, no por un `startswith` textual, evitando que `documentos` contenga `documentos-viejos`.

### 7.4. Embedding de consulta

1. Llamar `EmbeddingModel.encode(prompt, input_type="query")`.
2. No capturar, esconder ni reinterpretar errores de carga, tokenización o inferencia como “sin resultados”.
3. Propagar una excepción con contexto de la capa sin exponer trazas ni datos internos innecesarios al usuario final.

### 7.5. Recuperación

1. Calcular la cantidad total de chunks elegibles a partir de `FileModel.chunk_count` y pasarla como límite interno de recuperación.
2. Pasar a `VectorStore` el embedding, el conjunto completo de rutas elegibles mediante `file_paths` y el formato cuando corresponda.
3. Garantizar que `VectorStore` aplique los filtros en la consulta, no después de la recuperación.
4. Recuperar todos los chunks elegibles necesarios para garantizar el ranking exacto entre documentos.
5. No utilizar factores arbitrarios de sobreconsulta ni optimizaciones adicionales en esta etapa.
6. No recuperar embeddings completos cuando no sean necesarios.
7. No seleccionar documentos mediante búsqueda textual ni por coincidencia literal.
8. Conservar junto con cada chunk su puntaje ya convertido a `[0, 1]`.
9. Mantener los metadatos disponibles.

Esta recuperación exacta prioriza corrección sobre rendimiento. Su costo potencial crece con la cantidad total de chunks dentro del alcance: aumenta la transferencia de documentos/metadatos desde ChromaDB, el uso de memoria durante la agrupación y el trabajo de ordenamiento. No se aplicarán límites, muestreo ni heurísticas de rendimiento en esta primera implementación.

### 7.6. Filtro, agrupación y límite

1. Eliminar resultados con `score < min_score`; `score == min_score` se admite.
2. Agrupar por la ruta normalizada del chunk.
3. Para cada grupo:
   - definir el score documental como el máximo score de sus chunks relevantes;
   - conservar todos los chunks cuyo score cumpla `min_score`;
   - construir un `SearchFragment` por chunk, sin embedding;
   - ordenar fragmentos por score descendente y después por `chunk_index` ascendente.
4. Construir un `SearchResult` por documento con `path`, score máximo y todos sus fragmentos relevantes.
5. Ordenar documentos por score descendente y después por ruta normalizada ascendente.
6. Aplicar `top` al número final de documentos.
7. Garantizar un único resultado por archivo.

No se recalculará el puntaje coseno ni se transformará nuevamente el valor producido por `VectorStore`. Tampoco se calcularán promedios, ponderaciones, límites por documento ni ranking híbrido.

## 8. Ranking, agrupación y fragmentos

### Reglas respaldadas por la especificación

- `VectorStore` define el puntaje del chunk a partir de la distancia coseno;
- los documentos se ordenan por mayor similitud;
- `min_score` elimina valores inferiores;
- un documento aparece una sola vez;
- `top` cuenta documentos;
- cada resultado incluye ruta, similitud y al menos un fragmento;
- se muestran página, diapositiva o sección si están disponibles.

### Decisiones aprobadas

- **Recuperación:** se obtienen todos los chunks elegibles mediante filtros internos de ChromaDB; no se usa sobreconsulta arbitraria.
- **Score documental:** máximo score entre los chunks que cumplen `min_score`.
- **Fragmentos:** se conservan todos los chunks que cumplen `min_score`, sin límite por documento.
- **Orden documental:** score descendente y ruta normalizada ascendente.
- **Orden de fragmentos:** score descendente y `chunk_index` ascendente.
- **Resultado público:** dataclasses `SearchResult` y `SearchFragment` definidas en `semantic_search.py`.
- **Embeddings:** nunca se incluyen en resultados.
- **Separación de responsabilidades:** recuperación y agrupación no implican que la futura CLI muestre todos los fragmentos; la presentación queda fuera de esta etapa.

## 9. Filtros

### 9.1. Ruta y profundidad

- `path` se normaliza una vez.
- Un `FileModel` entra en el alcance si:
  - su ruta es exactamente el directorio solicitado mediante archivo hijo directo; o
  - cumple la profundidad permitida.
- `max_depth` prevalece aunque `recursive=False`.
- La raíz equivale a profundidad `0`.
- `recursive=True` sin `max_depth` no limita descendientes.
- Se usan componentes de ruta, no coincidencia de cadenas.

### 9.2. Formato

- Se aceptan `.txt`, `txt`, listas, repetición mediante iterables y combinaciones comma-separated según el contrato actual de `FileSystem`.
- Se normalizan minúsculas y punto inicial.
- Una extensión no admitida produce error de validación, no resultado vacío.
- `None` permite todos los formatos admitidos.
- La combinación de filtros es AND: ruta, profundidad y formato deben cumplirse simultáneamente.

### 9.3. Sin coincidencias

- Si no hay archivos `ok` en el alcance: `[]`.
- Si hay documentos elegibles pero `VectorStore.search` no recupera chunks: `[]`.
- Si todos los chunks quedan bajo `min_score`: `[]`.
- Ningún caso anterior se convierte en una excepción.

### 9.4. Extensión aprobada de `VectorStore`

Para evitar consultas ChromaDB por cada archivo, se ampliará de forma compatible:

- conservar `file_path` exacto;
- admitir además `file_paths` como secuencia no vacía de rutas normalizadas;
- traducir `file_paths` internamente a un filtro ChromaDB de pertenencia;
- mantener AND con el formato u otros filtros aprobados;
- rechazar filtros desconocidos;
- no exponer operadores ChromaDB.

No se ejecutarán consultas vectoriales individuales por archivo. Se combinarán `file_paths` y formato mediante AND dentro de la traducción interna a ChromaDB.

## 10. Consistencia con sincronización y reconstrucción

### 10.1. Durante una sincronización

- `IndexSynchronizer` mantiene el bloqueo del modelo durante todo el recorrido, embeddings y publicaciones.
- `SemanticSearch` intentará adquirir ese mismo bloqueo antes de leer catálogo/ChromaDB.
- Si no puede adquirirlo, fallará explícitamente con “índice ocupado”.
- No esperará indefinidamente, no interrumpirá la sincronización y no alterará sus archivos.

### 10.2. Diario pendiente sin escritor activo

- `SemanticSearch` leerá el diario después de adquirir el bloqueo.
- Si existe `file_update`, `file_delete` o `reindex`, no consultará resultados.
- Lanzará un error explícito que indique que el índice requiere recuperación mediante sincronización.
- No eliminará, ignorará, fusionará ni “reparará” el diario.
- Este comportamiento evita mostrar una versión de ChromaDB que SQLite aún no confirma, incluso cuando ambas versiones tienen igual cantidad de chunks.

### 10.3. Documentos modificados o eliminados

- Después de una sincronización completa:
  - documentos modificados apuntan a los chunks nuevos;
  - documentos eliminados ya no están catalogados ni vectorizados;
  - documentos `skipped/error` no son candidatos.
- En un modo `--fast` futuro:
  - una ausencia o modificación física no se detecta;
  - el resultado puede representar deliberadamente el último índice sincronizado;
  - `SemanticSearch` no consultará el sistema físico para corregirlo.

## 11. Manejo de errores

| Situación | Comportamiento previsto |
|---|---|
| Prompt vacío o no textual | `ValueError` |
| `min_score` fuera de `[0, 1]`, booleano, NaN o infinito | `ValueError` |
| `top <= 0`, no entero o booleano | `ValueError` |
| `max_depth` inválida | `ValueError` |
| Formato desconocido | `ValueError` |
| Ruta que no se puede normalizar | propagar error con contexto |
| Índice del modelo vacío | resultado vacío |
| No hay candidatos en el alcance | resultado vacío |
| No hay chunks sobre `min_score` | resultado vacío |
| Modelo no disponible o tokenización demasiado larga | error explícito de `EmbeddingModel` |
| `VectorStore` devuelve datos incompletos o inválidos | error de infraestructura, no “sin resultados” |
| Fallo de SQLite al leer catálogo | error explícito del catálogo |
| Fallo de ChromaDB al buscar | error explícito de búsqueda |
| Sincronización activa | `RuntimeError` de índice ocupado |
| Diario pendiente | `RuntimeError` de índice pendiente de recuperación |
| Inconsistencia `FileModel.status=ok`/conteo cero detectada por estrategia aprobada | error explícito, no fallback silencioso |

No se capturarán excepciones generales ni se devolverán listas vacías ante errores de infraestructura.

## 12. Archivos involucrados

### Se crearán durante una implementación aprobada

- `semantic_search.py`
  - clase `SemanticSearch`;
  - validación, selección de catálogo, embedding de consulta, agrupación, ranking y resultado;
  - sin SQLite, ChromaDB ni parseo directo.
- `tests/test_semantic_search.py`
  - pruebas unitarias deterministas de ranking, agrupación y filtros;
  - escenarios de errores, persistencia y consistencia;
  - prueba de aceptación SEA-001 con embeddings reales.

### Modificaciones mínimas aprobadas

- `vector_store.py`
  - soportar `file_paths` como conjunto de rutas elegibles;
  - aplicar esos filtros dentro de ChromaDB;
  - conservar `file_path`, `format`, `extension` y el tipo de retorno existente.
- `file_system.py`
  - exponer `normalize_path(path)` para no duplicar normalización;
  - no alterar recorridos, locking ni diario.
- `pyproject.toml`
  - añadir el módulo raíz `semantic_search`.
- `tests/test_vector_store.py`
  - solo las pruebas de la ampliación aprobada de filtro.
- `tests/test_file_system.py`
  - solo si se expone `normalize_path`.

### No se modificarán

- `config.py`;
- `embedding_model.py`;
- `index_synchronizer.py`;
- `models/chunk_model.py`;
- `models/file_model.py`;
- `catalog/tracked_files.py`, salvo una aprobación posterior justificada por escala;
- parsers y chunking;
- `app.py`;
- `cli/`;
- especificación, README, prompts y planes anteriores.

## 13. Secuencia de implementación propuesta

La secuencia solo se ejecuta después de autorizar explícitamente la implementación del plan aprobado.

### Paso 1: Aplicar decisiones aprobadas y contratos de resultado

1. Implementar recuperación exacta sin factores de sobreconsulta.
2. Usar el máximo score de los chunks relevantes como score documental.
3. Conservar todos los fragmentos relevantes.
4. Aplicar orden determinista por score/ruta e score/índice.
5. Definir `SearchResult` y `SearchFragment` en `semantic_search.py`.
6. Implementar filtrado mediante `file_paths` dentro de ChromaDB.

### Paso 2: Preparar extensiones mínimas

1. Exponer normalización pública en `FileSystem`.
2. Añadir filtro `file_paths` en `VectorStore`.
3. Añadir solo las pruebas de contrato necesarias.
4. Distribuir `semantic_search` mediante `pyproject.toml`.

### Paso 3: Implementar validación y alcance

1. Construir `SemanticSearch` con `model` y configuración compatible.
2. Implementar validaciones.
3. Seleccionar archivos del catálogo por estado, ruta, profundidad y formato.
4. Reutilizar el locking y el diario existentes.

### Paso 4: Implementar recuperación

1. Generar embedding de consulta con `input_type="query"`.
2. Aplicar filtros dentro de `VectorStore`.
3. Aplicar `min_score`.
4. Propagar errores de infraestructura.

### Paso 5: Implementar ranking de dominio

1. Agrupar por ruta.
2. Calcular puntaje documental.
3. Seleccionar fragmentos.
4. Ordenar fragmentos y documentos.
5. Aplicar `top` a documentos.
6. Crear la forma de resultado aprobada.

### Paso 6: Añadir pruebas

1. Dobles deterministas para lógica mecánica.
2. Casos de filtros, vacío, errores, consistencia y persistencia.
3. Prueba SEA-001 con el modelo predeterminado real.
4. Ejecutar regresión de búsqueda vectorial, catálogo, locking y sincronización.

### Paso 7: Verificar la etapa aprobada

La etapa se considerará completada solo si:

- todos los escenarios de la sección 14 pasan;
- no se modificaron las pruebas de aceptación existentes;
- los resultados por documento cumplen las decisiones D1–D6;
- no hay acceso directo a SQLite o ChromaDB;
- no hay procesamiento documental o generación de embeddings de chunks;
- no se añadió CLI;
- no se descargaron modelos durante la planificación.

## 14. Pruebas automatizadas planificadas

Todas las pruebas unitarias usarán `tmp_path`, `Config(storage_path=...)` y dobles inyectados mediante `monkeypatch` cuando no se necesiten embeddings reales. Ninguna prueba modificará almacenamiento persistente real.

### Convención de doble determinista

`DeterministicEmbeddingModel`:

- `encode(text, input_type)` solo admite `input_type="query"`;
- si `text == "consulta exacta"`, devuelve `[1.0, 0.0]`;
- si `text == "consulta secundaria"`, devuelve `[0.0, 1.0]`;
- registra una llamada y falla de manera controlable.

`DeterministicVectorStore`:

- devuelve una lista predefinida de `(ChunkModel, score)`;
- registra `top` y filtros;
- puede lanzar un error de almacenamiento configurado;
- no se usa para validar la métrica coseno, que ya está cubierta por `test_vector_store.py`.

### SEA-PLAN-001 — Consulta válida y documento relevante

- **Documento exacto:** `valido.txt` = `La autenticación multifactor protege las cuentas.`
- **Estado inicial:** `FileCatalog` contiene `valido.txt` como `ok`, `chunk_count=1`; el doble tiene un chunk con score `0.91`.
- **Consulta/parámetros:** `consulta exacta`, raíz temporal, no recursivo, sin filtro, `min_score=0.0`, `top=5`.
- **Resultado esperado:** un `SearchResult` para `valido.txt`, score `0.91` y un `SearchFragment`.
- **Aserciones:** se llama una vez al modelo con `input_type="query"`; se pasa un embedding normalizado; se consulta el modelo correcto; se devuelve una instancia `SearchResult` con `SearchFragment` y sin embeddings.

### SEA-PLAN-002 — Consulta vacía

- **Documentos:** `documento.txt` = `Contenido presente.` catalogado como `ok`.
- **Estado inicial:** índice con un chunk disponible.
- **Consulta/parámetros:** `prompt="   "`, demás parámetros válidos.
- **Resultado esperado:** `ValueError`.
- **Aserciones:** no se llama `EmbeddingModel`; no se consulta `VectorStore`; no se lee el catálogo más allá de lo necesario para validar; la excepción identifica `prompt`.

### SEA-PLAN-003 — Índice vacío

- **Documentos:** ninguno.
- **Estado inicial:** catálogo y ChromaDB vacíos.
- **Consulta/parámetros:** `consulta exacta`, `top=5`.
- **Resultado esperado:** lista vacía.
- **Aserciones:** no se llama a `VectorStore.search`; no se produce un resultado ficticio; no se accede al sistema de archivos de los documentos.

### SEA-PLAN-004 — Un documento con varios chunks irrelevantes

- **Documento:** `multiples.txt` = `Primer fragmento. Segundo fragmento.`
- **Estado inicial:** dos chunks, scores `0.42` y `0.81`.
- **Consulta/parámetros:** `consulta exacta`, `min_score=0.5`, `top=5`.
- **Resultado esperado:** un único documento con score `0.81` y únicamente el fragmento `0.81`, porque `0.42 < min_score`.
- **Aserciones:** no hay duplicación de archivo; el score del documento no depende del orden de llegada; `chunk_index` se conserva.

### SEA-PLAN-005 — Múltiples documentos

- **Documentos exactos:**
  - `a.txt` = `Contenido A.`;
  - `b.txt` = `Contenido B.`;
  - `c.txt` = `Contenido C.`
- **Estado inicial:** scores deterministas `0.95`, `0.88`, `0.88`.
- **Consulta/parámetros:** `consulta exacta`, `min_score=0.0`, `top=5`.
- **Resultado esperado:** orden `a.txt`, `b.txt`, `c.txt`.
- **Aserciones:** orden descendente; empate documental resuelto por ruta normalizada ascendente; una aparición por ruta; scores sin recálculo.

### SEA-PLAN-006 — Varios chunks del mismo documento frente a otros

- **Documentos exactos:**
  - `dominante.txt`: chunk 0 = `Coincidencia principal.`, chunk 1 = `Coincidencia secundaria.`;
  - `alternativo.txt`: `Documento alternativo.`
- **Estado inicial:** scores `0.98`, `0.96` para `dominante.txt` y `0.90` para `alternativo.txt`.
- **Consulta/parámetros:** `consulta exacta`, `top=2`.
- **Resultado esperado:** aparecen exactamente dos documentos; la cantidad de chunks recuperados por archivo no impide incluir `alternativo.txt`.
- **Aserciones:** el límite enviado al vector store equivale a los tres chunks elegibles, no a `top=2`; se recuperan los dos chunks de `dominante.txt` y el de `alternativo.txt`; `top` se aplica después de agrupar; no hay omisión causada por slots de chunks; el score documental es el máximo.

### SEA-PLAN-007 — Agrupación, fragmentos y orden

- **Documento:** `manual.pdf` con chunks:
  - chunk 2, página 3, score `0.84`, texto `Fragmento de la página tres.`;
  - chunk 0, página 1, score `0.92`, texto `Fragmento de la página uno.`;
  - chunk 1, página 2, score `0.92`, texto `Fragmento de la página dos.`
- **Estado inicial:** el doble devuelve los chunks en orden 2, 1, 0.
- **Consulta/parámetros:** `consulta exacta`, `min_score=0.0`, `top=1`.
- **Resultado esperado:** un `manual.pdf` con score `0.92`; fragmentos ordenados como chunk 0 (`0.92`), chunk 1 (`0.92`) y chunk 2 (`0.84`).
- **Aserciones:** se conservan `page`; fragmentos con score igual se ordenan por `chunk_index`; no se usa el orden de llegada del vector store como criterio tácito.

### SEA-PLAN-008 — Conversión y filtro de puntajes

- **Documentos:** `alto.txt` = `Alto.`, `limite.txt` = `Límite.`, `bajo.txt` = `Bajo.`
- **Estado inicial:** scores de `VectorStore` `0.90`, `0.60`, `0.59`.
- **Consulta/parámetros:** `min_score=0.60`.
- **Resultado esperado:** solo `alto.txt` y `limite.txt`.
- **Aserciones:** el límite es inclusivo; no se vuelve a convertir distancia; no se aceptan puntajes fuera de `[0, 1]` si llegan de un doble corrupto.

### SEA-PLAN-009 — `top` aplicado a documentos

- **Documentos:** A, B y C.
- **Estado inicial:** A produce dos chunks `0.95`/`0.94`, B uno `0.80`, C uno `0.75`.
- **Consulta/parámetros:** `top=2`.
- **Resultado esperado:** dos documentos, A y B; A tiene score `0.95` y conserva ambos fragmentos.
- **Aserciones:** los dos chunks de A no consumen los dos lugares; nunca hay más de dos documentos.

### SEA-PLAN-010 — Filtro por ruta y profundidad

- **Documentos exactos:**
  - `root/raiz.txt` = `Raíz.`;
  - `root/sub/hijo.txt` = `Hijo.`;
  - `root/sub/nivel2/nieto.txt` = `Nieto.`;
  - `root-viejo/fuera.txt` = `Fuera.`
- **Estado inicial:** los cuatro están `ok`.
- **Consultas/parámetros:**
  1. ruta `root`, `recursive=False`, `max_depth=None`;
  2. ruta `root`, `max_depth=1`, aunque `recursive=False`;
  3. ruta `root`, `recursive=True`, sin `max_depth`.
- **Resultado esperado:** (1) solo `raiz.txt`; (2) `raiz.txt` e `hijo.txt`; (3) los tres de `root`, nunca `root-viejo`.
- **Aserciones:** normalización absoluta; comparación por componentes; no se consulta físicamente el sistema de archivos.

### SEA-PLAN-011 — Filtro por formato

- **Documentos exactos:**
  - `notas.txt` = `Texto.`;
  - `guia.md` = `Markdown.`;
  - `documento.pdf` = `PDF.`
- **Estado inicial:** tres documentos `ok`.
- **Consulta/parámetros:** `extensions="TXT, md"`; formatos normalizados a `{.txt, .md}`.
- **Resultado esperado:** solo `notas.txt` y `guia.md`.
- **Aserciones:** mayúsculas, punto opcional y combinación de extensiones; una extensión `csv` produce `ValueError`, no lista vacía.

### SEA-PLAN-012 — Filtros combinados

- **Documentos:** `root/a.txt`, `root/sub/b.md`, `root/sub/c.txt`, `otro/d.txt`.
- **Estado inicial:** los cuatro `ok`.
- **Consulta/parámetros:** ruta `root`, `max_depth=1`, extensiones `["txt"]`.
- **Resultado esperado:** solo `a.txt` y `c.txt`.
- **Aserciones:** la aplicación es AND; `b.md` queda excluido por formato; `otro/d.txt` por ruta; `file_paths` contiene `a.txt` y `c.txt` y se pasa a ChromaDB junto con el formato antes de la recuperación exacta.

### SEA-PLAN-013 — Ausencia de coincidencias

- **Documentos:** `irrelevante.txt` = `Contenido sin similitud suficiente.`
- **Estado inicial:** un chunk con score `0.2`.
- **Consulta/parámetros:** `min_score=0.8`.
- **Resultado esperado:** lista vacía.
- **Aserciones:** no se devuelve un documento vacío; no se baja el umbral; `top` no altera el criterio.

### SEA-PLAN-014 — Documento eliminado

- **Documentos exactos:** `persistente.txt` = `Permanece.` y `eliminado.txt` = `Fue eliminado.`
- **Estado inicial común:** ambos habían sido indexados.
- **Escenario A:** sincronización completada después de eliminar físicamente `eliminado.txt`; el catálogo solo contiene `persistente.txt`.
- **Escenario B:** catálogo anterior sin sincronizar, modo rápido conceptual.
- **Consulta/parámetros:** búsqueda sobre la raíz.
- **Resultado esperado:** A no puede recuperar `eliminado.txt`; B conserva deliberadamente el resultado del índice viejo.
- **Aserciones:** `SemanticSearch` no llama a `exists` para eliminar resultados; no modifica el catálogo ni el vector store.

### SEA-PLAN-015 — Documento modificado

- **Documento inicial:** `modificado.txt` = `Versión anterior de la cuenta.`
- **Documento final exacto:** `modificado.txt` = `Versión nueva sobre redes informáticas.`
- **Estado inicial:** catálogo/ChromaDB representan solo la versión final después de sincronizar.
- **Consulta/parámetros:** `consulta secundaria`.
- **Resultado esperado:** solo fragmentos de la versión nueva.
- **Aserciones:** no aparece `Versión anterior`; no se procesa el archivo; se usa el contenido recuperado de ChromaDB.

### SEA-PLAN-016 — Persistencia entre instancias

- **Documento:** `persistente.txt` = `Las bases de datos vectoriales recuperan documentos.`
- **Estado inicial:** un chunk escrito en `VectorStore` temporal.
- **Operación:** crear una instancia A de `SemanticSearch`, buscar; destruirla; crear B con el mismo modelo y `Config`; repetir.
- **Resultado esperado:** ambas recuperan la misma ruta y contenido.
- **Aserciones:** no hay base en la carpeta del documento; `score` se mantiene ordenado y finito; B no reconvierte embeddings ni modifica el índice.

### SEA-PLAN-017 — Búsqueda durante una sincronización

- **Documento:** `ocupado.txt` = `Contenido en publicación.`
- **Estado inicial:** el modelo tiene un bloqueo de escritura adquirido por un doble de sincronización.
- **Consulta/parámetros:** búsqueda válida.
- **Resultado esperado:** error explícito de índice ocupado.
- **Aserciones:** no se llama a `EmbeddingModel`; no se consulta `VectorStore`; el bloqueo no se libera por `SemanticSearch`; no se espera indefinidamente.

### SEA-PLAN-018 — Reconstrucción interrumpida y diario pendiente

- **Documentos:** `a.txt` = `Versión A.` y `b.txt` = `Versión B.`
- **Estado inicial:** catálogo con ambas rutas, ChromaDB potencialmente incompleto, bloqueo liberado y `sync-journal.json` de tipo `reindex`.
- **Consulta/parámetros:** búsqueda válida.
- **Resultado esperado:** error explícito de recuperación pendiente.
- **Aserciones:** no se devuelven resultados parciales; no se elimina el diario; no se llama a `VectorStore.search`; tampoco se ejecuta una reconstrucción implícita.

### SEA-PLAN-019 — Error de embeddings

- **Documento:** `valido.txt` = `Contenido indexado.`
- **Estado inicial:** candidato `ok`.
- **Fallo simulado:** `EmbeddingModel.encode` lanza `RuntimeError("simulated embedding failure")`.
- **Resultado esperado:** el error se propaga con contexto.
- **Aserciones:** no se consulta ChromaDB; no se devuelve lista vacía; no se modifica el índice.

### SEA-PLAN-020 — Error de almacenamiento vectorial

- **Documento:** `valido.txt` = `Contenido indexado.`
- **Estado inicial:** embedding de consulta válido y candidato `ok`.
- **Fallo simulado:** `VectorStore.search` lanza `RuntimeError("simulated storage failure")`.
- **Resultado esperado:** error explícito.
- **Aserciones:** no se convierte en “sin resultados”; no se consulta un fallback textual; no se modifica el catálogo.

### SEA-PLAN-021 — Integración SEA-001 con modelo real

- **Modelo:** exclusivamente `intfloat/multilingual-e5-small`.
- **Documentos exactos:**
  1. `ia.txt`:  
     `El aprendizaje automático permite identificar patrones en conjuntos de datos. Los algoritmos analizan ejemplos para construir modelos capaces de realizar predicciones.`
  2. `seguridad.txt`:  
     `La autenticación multifactor agrega una capa adicional de protección a las cuentas. Para ingresar, el usuario debe proporcionar más de una forma de verificación de identidad.`
  3. `redes.txt`:  
     `Los routers permiten conectar redes informáticas diferentes. Estos dispositivos encaminan paquetes de datos entre redes utilizando información de direccionamiento.`
- **Estado inicial:** documentos procesados, embebidos e indexados en SQLite/ChromaDB temporales mediante componentes reales.
- **Consultas exactas:**
  1. `¿Cómo se puede impedir que una persona ingrese a una cuenta sin demostrar su identidad?` → `seguridad.txt`.
  2. `¿Cómo aprenden los sistemas informáticos a realizar predicciones utilizando ejemplos?` → `ia.txt`.
  3. `¿Qué dispositivos permiten enviar información entre distintas redes de computadoras?` → `redes.txt`.
- **Resultado esperado:** el documento indicado ocupa la primera posición en cada consulta.
- **Aserciones:** cada archivo aparece una vez; resultados ordenados por score descendente; ruta y al menos un fragmento presentes; scores finitos en `[0, 1]`; se usa únicamente el modelo predeterminado.
- **Restricción:** esta prueba no sustituye ni modifica SEA-001 existente; valida la coordinación completa de `SemanticSearch`.

## 15. Criterios de aceptación

El plan se considerará implementado cuando:

1. una consulta no vacía genera exactamente un embedding de tipo `query`;
2. la recuperación usa solo `VectorStore`;
3. la selección de archivos usa solo `FileCatalog` y metadatos de índice;
4. ruta, profundidad y formato se combinan correctamente;
5. `min_score` se aplica inclusivamente sobre el puntaje de chunk;
6. múltiples chunks del mismo archivo se agrupan una sola vez;
7. el resultado final aplica las decisiones D1–D6;
8. `top` limita documentos después de la recuperación exacta y agrupación;
9. cada documento es un `SearchResult` con ruta, score máximo y todos los `SearchFragment` relevantes, sin embeddings;
10. índice vacío o sin resultados devuelve una colección vacía;
11. una sincronización activa o un diario pendiente produce un error explícito;
12. los errores de modelo o almacenamiento no se ocultan como ausencia;
13. los resultados persisten entre instancias;
14. SEA-PLAN-021 pasa con el modelo real;
15. las pruebas existentes continúan pasando sin cambiar expectativas;
16. no se creó ni modificó código fuera de los archivos aprobados.

## 16. Dependencias entre pasos

```text
Decisiones D1–D6
      |
      v
Extensiones mínimas aprobadas
      |
      v
Validación + selección de catálogo
      |
      v
Embedding de consulta + VectorStore
      |
      v
Agrupación + ranking + resultados
      |
      v
Errores, consistencia y pruebas
```

Las decisiones D1–D6 están aprobadas. El ranking final depende de la implementación conjunta de `VectorStore.file_paths`, la agrupación y las dataclasses. SEA-PLAN-021 depende del modelo real, la indexación previa y la persistencia temporal.

## 17. Riesgos técnicos e inconsistencias

1. **Costo de recuperación exacta.** Recuperar todos los chunks elegibles puede transferir grandes cantidades de texto/metadatos, consumir memoria durante la agrupación y aumentar el costo de ordenamiento. Se acepta deliberadamente para priorizar exactitud; no se añaden optimizaciones en esta etapa.
2. **Tamaño del filtro `file_paths`.** Un índice con muchos documentos puede producir un filtro ChromaDB de gran tamaño. La implementación debe respetar los límites reales de la librería y fallar explícitamente si el motor no puede procesarlo; no deberá dividirlo en consultas vectoriales individuales.
3. **Consistencia de los conteos.** El límite de recuperación exacta se deriva de la suma de `FileModel.chunk_count`. Un desajuste entre catálogo y ChromaDB debe producir un error explícito, no una recuperación incompleta que cambie el ranking.
4. **Representación aprobada.** La agregación usa score máximo, todos los fragmentos relevantes y orden determinista. Esas reglas deben aplicarse uniformemente para evitar rankings diferentes entre dobles, ChromaDB y modelos reales.
5. **Contrato temporal.** La futura CLI podrá decidir cómo presentar los fragmentos, pero recibirá todos los fragmentos relevantes en las dataclasses.
6. **Compatibilidad del filtro.** `VectorStore` debe conservar `file_path`, `format` y `extension` mientras añade `file_paths`; una traducción incorrecta podría ampliar el alcance o convertir el filtro conjunto en OR.
7. **Carga de todos los `FileModel`.** `list_all()` es simple y ya existe, pero en índices grandes puede consumir memoria. Se puede evaluar después y no se amplía el catálogo sin evidencia.
8. **Consulta durante escritura.** Aunque ChromaDB pueda permitir lecturas concurrentes, no existe una lectura atómica entre catálogo y colección. Adquirir el lock existente y comprobar el diario evita publicar un estado entre capas.
9. **Índice rápido obsoleto.** `--fast` puede devolver contenido eliminado o anterior deliberadamente. No se “corrige” consultando archivos durante `SemanticSearch`.
10. **Normalización duplicada.** La ruta se normaliza hoy por separado en `VectorStore`, `IndexSynchronizer` y `FileSystem`; `SemanticSearch` no debe incorporar una cuarta variante privada.
11. **Modelo cargado para índice vacío.** El constructor actual del componente previsto probablemente cargará `EmbeddingModel`. Si la consulta sobre índice vacío debe evitar esa carga, se requerirá inicialización diferida, que no está especificada. El plan propone no añadir lazy loading sin necesidad.
12. **Modelos distintos.** `SemanticSearch` debe usar el mismo nombre de modelo en `EmbeddingModel`, `VectorStore` y `FileCatalog`; una mezcla produciría dimensiones o índices incompatibles.

## 18. Decisiones arquitectónicas aprobadas

### D1 — Recuperación exacta

Se recuperarán todos los chunks elegibles necesarios para producir un ranking exacto entre documentos. La cantidad se derivará del `chunk_count` total de los archivos elegibles. Los filtros se aplicarán dentro de ChromaDB antes de recuperar resultados, no se cargarán embeddings completos y no se usarán factores de sobreconsulta ni optimizaciones adicionales.

### D2 — Puntaje documental máximo

El score de un documento será el mayor score de sus chunks que cumplan `min_score`. No se calcularán promedios, sumas ni ponderaciones.

### D3 — Todos los fragmentos relevantes

Se conservarán todos los chunks cuyo score cumpla `min_score`, sin un límite arbitrario por documento. La futura CLI decidirá cómo presentarlos.

### D4 — Orden determinista

- Documentos: score descendente y ruta normalizada ascendente.
- Fragmentos: score descendente y `chunk_index` ascendente.

Las comparaciones de ruta serán consistentes con el sistema operativo sin modificar la ruta presentada.

### D5 — Dataclasses en `semantic_search.py`

La API devolverá `list[SearchResult]`:

- `SearchResult`: `path`, `score`, `fragments`.
- `SearchFragment`: `text`, `score`, `chunk_index`, `page`, `slide`, `section`.

No incluirán embeddings ni se crearán módulos o modelos adicionales.

### D6 — Filtro por `file_paths`

`SemanticSearch` obtiene los documentos elegibles mediante `FileCatalog`. `VectorStore.search` aceptará `file_paths` de forma compatible y lo combinará con los filtros existentes `file_path`, `format` y `extension`. La consulta vectorial será única para el conjunto de rutas elegibles, sin SQL en `SemanticSearch` ni búsquedas individuales por archivo.

## 19. Condición de aprobación

Las decisiones D1–D6, el uso exclusivo del modelo real predeterminado en la prueba de integración y la política de bloqueo/diario están aprobados.

Para iniciar la implementación solo falta la autorización explícita del Plan 0006 revisado.

Hasta entonces:

- no se creará código Python;
- no se modificarán componentes;
- no se modificarán pruebas;
- no se instalarán dependencias;
- no se descargarán modelos;
- no se ejecutarán pruebas;
- no se avanzará al Plan 0007.
