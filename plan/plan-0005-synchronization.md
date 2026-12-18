# Plan 0005 — Sincronización incremental

## Estado

**Implementado y validado técnicamente por Plan 0008.** El cierre definitivo del proyecto permanece pendiente de la prueba manual posterior y de la conformidad del usuario.

Prompt registrado: [prompt-0005-synchronization.prompt.md](../.github/prompts/prompt-0005-synchronization.prompt.md)

## 1. Objetivo

Planificar `IndexSynchronizer` como coordinador único entre:

- el recorrido de documentos mediante `FileSystem`;
- el procesamiento y chunking mediante `DocumentProcessor` y `TextChunker`;
- la generación de embeddings mediante `EmbeddingModel`;
- el almacenamiento vectorial mediante `VectorStore`;
- el catálogo, los metadatos, el registro de recorrido y el historial mediante `catalog/`.

La implementación aprobada deberá detectar archivos nuevos, modificados, sin cambios y eliminados sin perder documentos indexados en otras carpetas, sin regenerar embeddings innecesariamente y con una estrategia recuperable ante fallos parciales.

## 2. Alcance

### Incluido

1. Implementación futura de `index_synchronizer.py` y `IndexSynchronizer`.
2. Métodos:
   - `__init__(model, chunk_size, chunk_overlap)`;
   - `synchronize(path, recursive, max_depth, extensions)`;
   - `reindex(path, recursive, max_depth, extensions)`.
3. Sincronización incremental con tamaño, `mtime` y hash SHA-256.
4. Uso de `FileScanResult.is_complete` y de `FileScanResult.errors`.
5. Registro de corridas y metadatos.
6. Validación token-aware y generación por lotes.
7. Actualización ordenada de SQLite y ChromaDB.
8. Detección segura de eliminados dentro del alcance.
9. Recuperación de documentos parcialmente escritos.
10. Reconstrucción automática al cambiar chunk size u overlap.
11. Reconstrucción explícita mediante `reindex()`.
12. Estados `ok`, `skipped` y `error` con los motivos definidos.
13. Bloqueo de escritura por modelo, sin dependencia adicional.
14. Pruebas unitarias y de integración con almacenamiento temporal.
15. Integridad en escenarios con múltiples directorios y recorridos superpuestos.

### No incluido

- `SemanticSearch`, ranking, agrupación final o presentación de resultados.
- Implementación funcional de CLI, `--fast`, `--reindex` o nuevos flags.
- Embeddings de consultas o búsqueda semántica.
- Modificación de parsers o de la estrategia general de extracción.
- OCR, servicios externos, monitoreo en segundo plano o formatos adicionales.
- Migraciones generales del esquema SQLite.
- Nuevos modelos de dominio, factories, servicios o carpetas.
- Modificación de la especificación o del README.
- Descarga de modelos o ejecución de pruebas durante esta planificación.

## 3. Situación inicial y resultados de los Planes 0001 a 0004

Los componentes requeridos ya existen:

| Componente | Contrato real disponible |
|---|---|
| `Config` | modelo, chunk size/overlap, límite de archivo, formatos y almacenamiento temporal o real por modelo |
| `FileSystem` | rutas normalizadas, `FileScanResult`, metadatos, SHA-256, filtros, profundidad y exclusión del almacenamiento |
| `FileModel` | estados, motivos, comparación de atributos y política `needs_retry()` |
| `ChunkModel` | chunks antes de embedir, metadatos de origen y vector opcional |
| `MetadataModel` | detección de cambios de modelo, chunk size y overlap |
| `FileCatalog` | consultas por ruta, guardados por estado, actualización de atributos y borrado |
| `ScanRegistry` | `seen` temporal y detección de eliminados limitada por ruta, profundidad y extensión |
| `IndexMetadata` | claves permitidas de configuración e inicio de corrida |
| `SyncHistory` | inicio y finalización de corridas con cuatro contadores |
| `DatabaseConnection` | SQLite encapsulado, WAL, transacciones y tabla temporal `seen` |
| `DocumentProcessor` | extracción, limpieza y chunks en caracteres |
| `TextChunker` | chunking por caracteres y extensión token-aware compatible |
| `EmbeddingModel` | prefijos, límite real de tokens e inferencia individual o por lotes |
| `VectorStore` | ChromaDB encapsulado, upsert idempotente, conteo y borrado por ruta |

El plan 0005 consumirá estos componentes sin abrir SQLite, utilizar ChromaDB ni importar librerías documentales desde `IndexSynchronizer`.

## 4. Referencias relevantes de la especificación

Las referencias corresponden a [spec/Semantic Search.md](../spec/Semantic%20Search.md).

| Área | Referencias |
|---|---|
| Indexación y cambios incrementales | RF-08, RF-09, RF-10, RF-11 |
| Reconstrucción | RF-12 y RT-27 |
| Fallos y documentos sin texto | RF-17, RF-18, RT-21 |
| Eliminados y alcance | RF-19, RT-15, RT-16, RT-17 |
| Historial | RF-20 y RT-28 |
| Persistencia y catálogo compartido | RT-08 a RT-14 |
| Consistencia y recuperación | RF-11, RNF-02, RNF-07, RT-18, RT-19 |
| Concurrencia | RT-20 |
| Eficiencia y memoria | RNF-03, RNF-04 |
| Modularidad y encapsulación | RNF-05, RNF-06, RT-26 |
| Valores y chunking | RT-25 y especificación técnica, secciones 1 a 6 |
| Contrato público | “Sincronización”, `IndexSynchronizer` |
| Modelo y catálogo | “Model”, “Catalog” y DDL de `files`, `meta`, `runs` y `seen` |
| Pruebas | `SYN-001` y reglas generales de pytest |

## 5. Archivos y componentes involucrados

### Se crearán durante una implementación aprobada

- `index_synchronizer.py`
  - `IndexSynchronizer`;
  - coordinación incremental, diario de operación, recuperación, reconstrucción y clasificación;
  - sin SQL, ChromaDB ni parsers directos.
- `tests/test_index_synchronizer.py`
  - suite SYN planificada en la sección 14.
- `tests/conftest.py`, solamente para fixtures compartidas de configuración temporal y un doble controlado para pruebas mecánicas.
- `pyproject.toml`
  - inclusión de `index_synchronizer` entre los módulos raíz.

### Extensiones mínimas compatibles propuestas para componentes existentes

Estas no se modificarán sin aprobación expresa del plan:

1. `catalog/tracked_files.py`
   - `FileCatalog.list_all()` o equivalente semántico para obtener todos los `FileModel` del modelo;
   - necesario para reconstruir el índice completo sin perder directorios previamente sincronizados;
   - no devuelve conexiones ni filas SQL.
2. `file_system.py`
   - operaciones encapsuladas para un bloqueo exclusivo del archivo de un modelo y para un diario atómico de sincronización;
   - `IndexSynchronizer` no abrirá ni bloqueará archivos directamente.
3. `index_synchronizer.py`
   - constructor compatible `__init__(model, chunk_size, chunk_overlap, config=None)`;
   - mantiene los tres argumentos documentados y añade la configuración temporal usada por el patrón existente del catálogo y `VectorStore`.
4. `tests/test_file_catalog.py` y `tests/test_file_system.py`
   - únicamente para verificar las dos extensiones anteriores.

### No se modificarán

- especificación;
- README;
- `app.py` y `cli/`;
- modelos de datos y DDL, salvo que una extensión aprobada demuestre una incompatibilidad material;
- `DocumentProcessor`;
- `EmbeddingModel`;
- `VectorStore`;
- `TextChunker`;
- pruebas de aceptación de etapas anteriores.

## 6. Contratos e incompatibilidades detectadas

### 6.1. Tabla `seen` pertenece a una conexión

`ScanRegistry` conserva correctamente `seen` solo dentro de su propia `DatabaseConnection`.

**Implicación:** el mismo objeto `ScanRegistry` debe vivir durante todo `start_scan()`, `mark_as_scanned()` y `find_deleted_files()`. No puede reconstruirse entre llamadas.

No se expondrán ni compartirán conexiones SQLite fuera de `catalog/`.

### 6.2. `FileCatalog` no puede enumerar el índice

Una reconstrucción total de ChromaDB necesita conocer los documentos de todas las carpetas previamente indexadas. El contrato actual solo busca por una ruta.

**Propuesta mínima:** añadir `list_all() -> list[FileModel]`, ordenado por ruta normalizada. No se añade SQL a `IndexSynchronizer` ni se cambia la tabla.

### 6.3. `SyncHistory` limita los contadores

`files_indexed + files_failed <= files_scanned`.

En `reindex()`, los documentos ya conocidos y fuera de la carpeta solicitada también se examinan. Por tanto, `files_scanned` representará el conjunto único de documentos revisados —no solo los devueltos por el recorrido actual—. Así se mantiene el DDL.

### 6.4. `FileSystem` no ofrece bloqueo ni diario recuperable

SQLite y ChromaDB no comparten una transacción. El bloqueo debe abarcar ambas escrituras, pero ninguna capa existente lo ofrece.

**Propuesta aprobada:** encapsular en `FileSystem` un contexto de bloqueo OS por modelo y operaciones atómicas para leer, escribir y eliminar un único `sync-journal.json`. El archivo está bajo el almacenamiento central del modelo, no dentro de la carpeta examinada. Cada escritura usa un archivo temporal seguido de reemplazo atómico.

El diario contiene como máximo una operación, porque el bloqueo serializa las escrituras del modelo y cada documento se publica secuencialmente. No se crea una cola ni una tabla de trabajo. Sus tipos serán:

- `file_update`: una sustitución pendiente de una ruta;
- `file_delete`: un borrado pendiente de una ruta;
- `reindex`: una reconstrucción total pendiente, con inventario congelado, alcance y, opcionalmente, el estado `current_file` de la publicación en curso.

La reconstrucción no sustituye este diario por entradas `file_update`: actualiza atómicamente el mismo documento conservando su inventario. `current_file` replica los datos mínimos de una publicación para saber qué ruta estaba entre ChromaDB y SQLite. La presencia del diario, no el conteo vectorial, es la prueba persistente de que una operación puede haber quedado entre capas.

### 6.5. Política de reintentos existente

`FileModel.needs_retry()` devuelve verdadero únicamente para `error/locked`. `skipped` y `error/encrypted`, `corrupt`, `unexpected` no se reintentan si los atributos físicos permanecen iguales.

El plan respeta esta política. Los fallos parciales de persistencia son distintos: no se convierten silenciosamente en `unexpected`; conservan el registro anterior y quedan detectados por el diario pendiente, aunque `needs_retry()` sea falso.

### 6.6. `reindex()` tiene textos contradictorios

- El flag describe “Reconstruye todo el índice”.
- El pseudocódigo vacía el índice del modelo.
- La firma concreta y la descripción de componente dicen “para el alcance indicado” y “registros y vectores correspondientes”.

La decisión propuesta en la sección 10 es reconstruir **toda la colección del modelo**, incluyendo documentos de otras carpetas conocidas, y usar `path/recursive/max_depth/extensions` para incorporar además los documentos encontrados en el alcance solicitado. Reglas explícitas y sus implicaciones requieren aprobación.

## 7. Arquitectura de coordinación

`IndexSynchronizer` tendrá esta estructura interna:

1. Resolver `Config` y crear los componentes con una única identidad de modelo.
2. Adquirir el bloqueo exclusivo de escritura del modelo.
3. Leer el diario y recuperar cualquier operación pendiente; después, detectar una reconstrucción pendiente o un cambio de configuración.
4. Iniciar `SyncHistory.start()`.
5. Registrar `last_run_started_at` mediante `IndexMetadata`.
6. Ejecutar sincronización o reconstrucción.
7. Actualizar metadatos de índice solo después del éxito de la operación global.
8. Finalizar `SyncHistory` con contadores consistentes.
9. Liberar siempre el bloqueo y cerrar los componentes del catálogo en `finally`.

No se compartirá una conexión SQLite entre `IndexSynchronizer` y `catalog/`; cada componente conserva su encapsulación.

## 8. Estrategia de sincronización incremental

### 8.1. Preparación del alcance

1. Validar `recursive`, `max_depth` y `extensions` mediante los contratos existentes.
2. Invocar `FileSystem.list_files(...)`.
3. La lista devuelta será la única fuente de archivos admitidos.
4. No reinterpretar rutas, profundidad ni extensiones dentro de `IndexSynchronizer`.
5. Si el resultado es incompleto:
   - conservar y procesar los archivos encontrados cuando sea seguro;
   - registrar diagnósticos del recorrido;
   - **no** ejecutar la detección ni el borrado por `ScanRegistry`;
   - finalizar la corrida con los contadores obtenidos si no hubo un fallo global.
6. Marcar en `ScanRegistry` únicamente las rutas devueltas por el recorrido completo o parcial. Esto evita una falsa eliminación solo si el paso de eliminación está condicionado a `is_complete`.

### 8.2. Clasificación de cada archivo

Para cada ruta:

1. Obtener `FileInfo` mediante `FileSystem.get_file_info`.
2. Consultar `FileCatalog.find_by_path`.
3. Si no existe: calcular hash, procesar y publicar.
4. Si existe y `needs_retry()`:
   - volver a intentar;
   - obtener información y hash actuales;
   - no confiar en el estado `error` anterior.
5. Si tamaño **y** `mtime` coinciden:
   - contar chunks reales con `VectorStore.count_by_file`;
   - si el diario no contiene una actualización pendiente, `status = ok` y el conteo coincide con `chunk_count`, no procesar;
   - si el conteo difiere, tratarlo como posible recuperación parcial y forzar el reprocesamiento;
   - no confiar en la igualdad de conteos para descartar una operación pendiente;
   - si `status != ok` y no requiere reintento, conservar el registro.
6. Si tamaño o `mtime` difieren:
   - calcular SHA-256;
   - si coincide con el hash registrado, llamar únicamente `update_modification_data`;
   - si no coincide, procesar como versión nueva.
7. Un cambio de `mtime` sin cambio de hash nunca generará embeddings ni reemplazará chunks.

El archivo se vuelve a consultar al final del procesamiento para detectar si cambió mientras se extraía o embebía. Si cambia tamaño/mtime/hash, la publicación no se realiza y se reintenta en la siguiente sincronización; el índice anterior se conserva hasta poder publicar una versión estable.

### 8.3. Procesamiento de una versión

Para un archivo nuevo o modificado:

1. Si supera `Config.get_max_file_size()`: `skipped/too_large`, `chunk_count = 0`.
2. Calcular hash estable.
3. Ejecutar `DocumentProcessor.process(path)`.
4. Si no hay chunks:
   - archivo físico vacío: `skipped/empty`;
   - extracción sin texto útil: `skipped/no_text`.
5. Aplicar token-aware a cada chunk producido:
   - reutilizar `TextChunker.split`;
   - utilizar `EmbeddingModel.count_tokens`;
   - utilizar `EmbeddingModel.get_max_tokens()`;
   - preservar `file_path`, página, diapositiva, sección y orden;
   - reenumerar la secuencia global.
6. Rechazar una unidad mínima que no pueda encajar; no truncarla.
7. Generar embeddings por lotes internos de hasta 32 textos, respetando `EmbeddingModel.encode_batch(..., input_type="passage")`.
8. No comenzar cambios en ChromaDB hasta disponer de embeddings válidos para toda la versión.
9. Publicar con la secuencia de la sección 9.

No se almacena un prefijo en el texto. El vector y el `chunk_count` final corresponden exclusivamente a la secuencia token-aware final.

### 8.4. Archivos eliminados

Solo si `FileScanResult.is_complete`:

1. `ScanRegistry.find_deleted_files(root, effective_max_depth, extensions)`.
2. Para cada candidato:
   - `VectorStore.delete_by_file(path)`;
   - verificar conteo cero;
   - `FileCatalog.delete_by_path(path)`.
3. Si falla el borrado vectorial o el borrado SQLite, abortar la publicación de esa ruta y dejarla recuperable; las demás rutas pueden continuar solo si el error es local y las capas siguen operativas.

La comparación se apoya en `Path.relative_to` dentro del componente existente, por lo que `/documentos` no incluye `/documentos-viejos`. La profundidad efectiva:

- `max_depth` cuando está informado;
- `0` cuando no es recursivo y no hay `max_depth`;
- sin límite cuando es recursivo y no hay `max_depth`.

Archivos de otras carpetas o extensiones excluidas no son candidatos.

## 9. Consistencia y recuperación entre SQLite y ChromaDB

### 9.1. Invariante

`FileModel(status="ok", chunk_count=N)` solo se guarda al final, después de verificar que ChromaDB contiene los chunks previstos:

```text
VectorStore.count_by_file(path) == N
diario de publicación eliminado después del guardado SQLite
```

Los registros `skipped` y `error` deben tener `chunk_count = 0` y ningún chunk visible en ChromaDB.

El conteo es una verificación necesaria, pero no suficiente. Dos versiones pueden producir exactamente `N` chunks. SQLite y ChromaDB no comparten una transacción, por lo que se utiliza un diario persistente que permanece presente desde antes de la primera operación destructiva hasta después de guardar SQLite.

El diario mínimo de `file_update` contendrá:

- `operation_id`;
- `kind`;
- `model`;
- `path`;
- `previous_hash`, tomado de SQLite cuando exista;
- `target_hash`;
- `target_chunk_count`;
- estado objetivo (`ok`, `skipped` o `error`) y, cuando corresponda, motivo;
- `started_at`.

No contiene embeddings ni texto. Su presencia identifica una versión pendiente incluso si:

- la versión anterior y la nueva tienen igual cantidad de chunks;
- ChromaDB quedó con la versión nueva completa antes de actualizar SQLite;
- el proceso terminó sin lanzar una excepción capturable.

### 9.2. Sustitución de una versión

El orden de publicación será:

1. terminar extracción, validación token-aware y embeddings;
2. validar que todos los chunks pertenecen a la misma ruta y calcular el hash objetivo;
3. escribir atómicamente el diario `file_update`;
4. `VectorStore.delete_by_file(path)`;
5. insertar los chunks nuevos por lotes de como máximo 32 mediante upsert;
6. verificar el conteo real;
7. guardar el `FileModel` completo mediante `save_indexed`;
8. eliminar el diario solo después de que SQLite y el conteo estén confirmados.

**Motivo:** una caída durante la inferencia ocurre antes de crear el diario y conserva la versión anterior. Cualquier caída después del paso 3 deja una marca recuperable. El borrado previo impide que una versión nueva y otra anterior compartan la misma ruta, aunque sus IDs posicionales o conteos coincidan. El upsert conserva idempotencia ante reintentos.

### 9.3. Recuperación al reiniciar

Antes de recorrer archivos o iniciar otro cambio:

1. adquirir el bloqueo del modelo;
2. leer y validar `sync-journal.json`;
3. si existe `file_update`, no usar el conteo para decidir si terminó:
   - volver a procesar el archivo actual;
   - si conserva `target_hash`, volver a generar y publicar esa versión;
   - si el contenido cambió de nuevo, regenerar la versión física actual y sustituir el diario;
   - si está temporalmente inaccesible, conservar el diario y abortar la recuperación sin marcar el archivo como eliminado;
4. borrar primero todos los chunks de la ruta;
5. reinsertar la versión completa;
6. guardar SQLite;
7. eliminar el diario.

La regeneración puede repetir embeddings de una escritura que ya había terminado en ChromaDB. Es una decisión deliberada: el objetivo es una recuperación sencilla y verificable; no se introduce un almacén auxiliar de chunks o una transacción distribuida.

Para `file_delete`:

1. si la ruta reaparece, se procesa como archivo actual;
2. si su ausencia está confirmada, se repite el borrado vectorial;
3. se repite el borrado SQLite;
4. el diario se elimina al final.

### 9.4. Ventanas de fallo

| Interrupción o fallo | Estado posible | Recuperación |
|---|---|---|
| Durante extracción/tokenización/embeddings | SQLite y ChromaDB siguen con la versión anterior; no existe diario | Reejecutar normalmente en la siguiente sincronización |
| Después de crear el diario, antes de borrar ChromaDB | ambas capas conservan la versión anterior; diario pendiente | Al iniciar, reprocesar y reemplazar idempotentemente |
| Después de borrar ChromaDB, antes del primer lote | SQLite conserva la versión anterior; cero chunks | El diario fuerza reprocesar; no depende del conteo |
| Entre lotes de ChromaDB | SQLite conserva la versión anterior; ChromaDB contiene una versión parcial | Borrar la ruta, escribir la secuencia completa y guardar SQLite |
| Después del último lote, antes de SQLite | conteos iguales o distintos; ChromaDB ya puede contener la versión nueva completa | El diario prevalece sobre el conteo y fuerza reescritura completa |
| SQLite falla al guardar `ok` | ChromaDB puede contener la versión nueva parcial o completa | El diario permanece; la siguiente ejecución no confunde igualdad de conteos con éxito |
| Durante `delete_by_file` de un eliminado | vector ausente o parcial; SQLite conserva el archivo; diario `file_delete` | Al iniciar se confirma la ausencia y se repite el borrado |
| Después de borrar vector de eliminado, antes de borrar SQLite | cero chunks, registro todavía presente | El diario `file_delete` repite ambas operaciones |
| Al guardar `skipped` o `error` | ChromaDB ya fue vaciado para la ruta; SQLite puede conservar estado anterior | La operación usa diario como cualquier sustitución; se completa el guardado o se reintenta |

Los fallos de ChromaDB o SQLite que afectan la capacidad de almacenamiento son fallos globales de infraestructura de la corrida: no se convierten en `error/unexpected` del documento, se propaga un error de sincronización y `finished_at` puede quedar vacío. Esto conserva una señal inequívoca de interrupción.

Los fallos de un documento —parser, permisos, corrupción, cifrado o contenido— se registran y no impiden procesar otros archivos, siempre que no exista una publicación parcial para esa ruta.

### 9.5. Publicación de estados no indexados

Antes de guardar `skipped` o `error`:

1. crear una entrada `file_update` con estado objetivo no indexado;
2. borrar todos los chunks de esa ruta;
3. verificar conteo cero;
4. guardar el `FileModel` con hash disponible cuando se haya calculado, `chunk_count=0`, motivo, detalle e `indexed_at`;
5. eliminar la entrada.

Si el borrado vectorial falla, no se guarda un estado que declare incorrectamente que no existen chunks. El diario conserva la operación.

### 9.6. Identificadores y mezcla de versiones

Los IDs de `ChunkModel` dependen de ruta y `chunk_index`, y `VectorStore` realiza upsert. No se confía únicamente en ello: se eliminan primero todos los chunks de la ruta. Así:

- una versión con menos chunks no deja índices residuales;
- una versión con texto distinto no convive con contenido anterior;
- un reintento no crea duplicados;
- una renombración produce una ruta e identidad nuevas, mientras el paso de eliminados retira la ruta antigua.

## 10. Política de reconstrucción

### 10.1. Semántica propuesta

`reindex(path, recursive, max_depth, extensions)` reconstruye **toda la colección perteneciente al modelo**.

El alcance solicitado se usa para:

1. descubrir documentos nuevos o modificados que aún no están en el catálogo;
2. aplicar la detección de eliminados a las carpetas recursivamente examinadas;
3. mantener la operación compatible con la firma documentada.

Antes de vaciar ChromaDB se obtiene mediante `FileCatalog.list_all()` una instantánea de todos los documentos conocidos. Esa instantánea se persiste en el diario `reindex`; no se mantiene solo en memoria. La reconstrucción procesa:

```text
documentos_conocidos ∪ archivos_descubiertos_en_el_alcance
```

por ruta absoluta normalizada.

Esto conserva documentos de carpetas A, B y cualquier otra carpeta previamente indexada.

### 10.2. Uso de `clear()` y `delete_all()`

No se llamará `FileCatalog.delete_all()` al principio ni durante la reconstrucción. El catálogo se conserva como inventario persistente. El diario también congela la lista de rutas iniciales, de modo que una interrupción no pierde el conjunto aunque otros pasos modifiquen o actualicen registros.

Secuencia:

1. adquirir el bloqueo del modelo;
2. obtener `FileCatalog.list_all()`;
3. obtener y validar el recorrido del alcance solicitado;
4. persistir atómicamente el diario `reindex` con:
   - modelo;
   - chunk size y overlap objetivos;
   - esquema;
   - parámetros del alcance;
   - fecha;
   - lista ordenada de rutas del inventario;
   - `current_file = null`;
5. comprobar por separado cada ruta conocida antes de vaciar:
   - accesible: candidato de reconstrucción;
   - confirmada ausente: candidata a eliminación;
   - temporalmente inaccesible: abortar antes del `clear()`, conservar catálogo y diario;
6. si el recorrido solicitado es incompleto, abortar antes del `clear()`, conservar catálogo, ChromaDB y diario;
7. `VectorStore.clear()`;
8. procesar cada ruta accesible del conjunto congelado y las nuevas rutas del alcance;
   - antes de cada borrado vectorial, guardar dentro del diario `current_file`;
   - después de confirmar SQLite, volver a `current_file = null` sin quitar el diario `reindex`;
9. conservar en el catálogo una ruta temporalmente inaccesible que aparezca después del `clear()`, actualizarla como `error/locked` solo si no quedan chunks que contradigan ese estado, y mantener el diario para reintentar;
10. eliminar del catálogo únicamente rutas cuya ausencia fue confirmada sin error de acceso y que pertenecen al alcance cuando la eliminación depende de un recorrido;
11. verificar los registros `ok` publicados;
12. escribir los nuevos valores `model`, `schema_version`, `chunk_size` y `chunk_overlap`;
13. eliminar el diario solo al completar todas las rutas previstas.

`FileCatalog.delete_all()` no es necesario y queda expresamente excluido. Podría usarse en el futuro solo si existiera un catálogo sustituto o una transacción de intercambio equivalente, que no forman parte de este alcance.

### 10.3. Distinción de condiciones durante una reconstrucción

La reconstrucción distinguirá cuatro situaciones:

| Condición | Criterio | Efecto |
|---|---|---|
| Archivo eliminado | `FileSystem` confirma ausencia de una ruta conocida y el padre o recorrido relevante no tiene error | Puede retirarse de SQLite y ChromaDB; su eliminación se publica con diario |
| Archivo temporalmente inaccesible | `get_file_info` o apertura falla por permisos/bloqueo | No se elimina. Si ocurre antes de `clear()`, se conserva todo el índice y se aborta; si ocurre después, se conserva el registro y el diario hasta el reintento |
| Error de recorrido | el alcance solicitado devuelve `is_complete=False` | No se vacía una colección existente ni se ejecutan eliminaciones basadas en ese recorrido |
| Archivo fuera del alcance solicitado | estaba en el inventario de `list_all()` pero no fue devuelto por el recorrido actual | Se conserva y se reconstruye mediante su ruta conocida; el filtro de esta ejecución no justifica eliminarlo |

Un documento de otra carpeta pertenece al inventario global. No se lo elimina por no aparecer en un recorrido diferente ni por un `PermissionError` temporal.

### 10.4. Cambio de configuración

Al iniciar:

1. leer metadatos;
2. construir un `MetadataModel`;
3. llamar a `requires_reindex(model, chunk_size, chunk_overlap)`;
4. si cambia chunk size u overlap, `synchronize()` deriva automáticamente a la reconstrucción total, aunque el usuario no haya llamado `reindex()`.

Esto evita conservar chunks creados con un tamaño o overlap anterior.

No se modifica el índice de otros modelos.

### 10.5. Recuperación de una reconstrucción

Si existe una entrada `reindex` al iniciar, la reconstrucción no se considera completa aunque el proceso anterior haya llamado a `clear()`:

1. adquirir el mismo bloqueo por modelo;
2. leer modelo, configuración, alcance e inventario congelado;
3. unir de forma estable las rutas congeladas con `FileCatalog.list_all()` actual;
4. si `current_file` está presente, conservarlo como diagnóstico, pero no asumir que su publicación terminó;
5. repetir el preflight de acceso y completitud;
6. si el preflight finaliza correctamente, rehacer `VectorStore.clear()`;
7. procesar nuevamente todas las rutas previstas;
8. no modificar ni borrar registros por fallos de acceso;
9. actualizar metadatos y eliminar el diario únicamente al terminar.

La reconstrucción puede repetir embeddings ya generados en el intento interrumpido. La copia de rutas en el diario garantiza que no se pierde el inventario aunque se hayan eliminado vectores o se haya interrumpido la actualización del catálogo. Si la colección se vació antes de la caída, la próxima ejecución vuelve a hacer `clear()` y reconstruye desde ese inventario. Si la colección no se vació, una precondición fallida conserva la versión anterior.

El diario está bajo almacenamiento central, se reemplaza atómicamente y no contiene contenido documental ni embeddings. Solo puede crecer con una lista de rutas y metadatos, manteniendo una estructura plana sin crear coordinadores, colas o tablas adicionales.

## 11. Manejo de errores y estados

### 11.1. Clasificación

| Condición | Estado/motivo |
|---|---|
| 0 bytes o texto útil vacío definido por el procesamiento | `skipped/empty` |
| Archivo sin texto extraíble, por ejemplo PDF sin texto y sin OCR | `skipped/no_text` |
| Tamaño superior al máximo de `Config` | `skipped/too_large` |
| Decodificación de texto ambigua/no legible, con `UnicodeError` reconocido | `skipped/garbled` |
| Documento protegido por contraseña/cifrado | `error/encrypted` |
| Parser reconoce un documento truncado, ZIP inválido o estructura corrupta | `error/corrupt` |
| `PermissionError`, bloqueo del archivo o acceso denegado | `error/locked` |
| Excepción documental inesperada, no atribuible a las anteriores | `error/unexpected` |

La clasificación se hará por tipos de excepción y señales concretas de cada biblioteca. El detalle conservará el nombre de la excepción y el mensaje, pero los mensajes externos no expondrán rutas internas de almacenamiento ni trazas.

No se utilizará una captura amplia para convertir fallos de ChromaDB, SQLite, validación de metadatos o bloqueo en `error/unexpected` del archivo.

### 11.2. Política de reintento

- `skipped`: no repetir si `size` y `mtime` no cambian.
- `error/locked`: repetir en cada sincronización.
- `error/encrypted`, `corrupt`, `unexpected`: no repetir mientras los atributos no cambien.
- Cualquier archivo se reintenta si cambia tamaño o `mtime`, aunque su estado anterior sea `skipped/error`.
- Un desajuste de conteo en ChromaDB fuerza recuperación aunque el estado sea `ok`.
- Una entrada pendiente en el diario fuerza recuperación aunque el conteo coincida, el hash de SQLite parezca anterior y el registro continúe siendo `ok`.
- Las interrupciones globales de persistencia se reparan en la siguiente ejecución mediante el diario; el conteo se usa después como defensa adicional.

### 11.3. Continuación y contadores

Un error documental:

1. registra el `FileModel`;
2. elimina sus chunks antiguos;
3. incrementa `files_failed` solo para `status=error`;
4. continúa con el siguiente documento.

`skipped` no incrementa `files_failed` ni `files_indexed`.

`files_indexed` cuenta únicamente archivos terminados con `ok` por una publicación nueva o modificada. No incrementa por `mtime` sin hash cambiado ni por documentos recuperados mediante un registro coherente.

`indexed_at` se actualiza:

- al publicar `ok`, `skipped` o `error`;
- al aceptar una actualización de solo atributos, si el contrato futuro decide renovar seguimiento; en todo caso no se regeneran chunks.

## 12. Control de concurrencia

### 12.1. Mecanismo

Se utilizará un bloqueo exclusivo de archivo del sistema operativo, bajo la ruta del modelo:

- Unix: `fcntl.flock`;
- Windows: `msvcrt.locking`;
- sin `filelock`, `portalocker` ni otra dependencia adicional.

Cada modelo tiene su propia ruta y su propio archivo de bloqueo. Dos modelos diferentes pueden sincronizarse simultáneamente.

### 12.2. Ciclo de vida

1. Abrir o crear el archivo de bloqueo mediante `FileSystem`.
2. Intentar el bloqueo no bloqueante.
3. Si está ocupado, lanzar un error explícito de índice ocupado.
4. Mantenerlo durante todo el recorrido, embeddings y escrituras.
5. Liberarlo en `finally` y cerrar el descriptor.

Al terminar un proceso por excepción o cierre inesperado, el sistema operativo libera el bloqueo aunque permanezca el archivo. La presencia del archivo no se interpreta como bloqueo permanente. No se crea una recuperación basada en PID ni en tiempos arbitrarios.

El bloqueo debe serializar `synchronize()` y `reindex()` del mismo modelo. La búsqueda futura podrá leer solo los resultados que ChromaDB permita observar; no se implementa un bloqueo global de lectores en esta etapa.

## 13. Secuencia de implementación propuesta

### Paso 1: Aplicar decisiones aprobadas

1. Aplicar la semántica total aprobada de `reindex()`.
2. Aplicar la extensión aprobada `config=None`.
3. Implementar la extensión aprobada `FileCatalog.list_all()`.
4. Implementar el bloqueo y el diario atómico aprobados dentro de `FileSystem`.
5. Aplicar la política aprobada de abortar la corrida ante fallos de almacenamiento.
6. Implementar recuperación por diario persistente, borrado previo e idempotencia; el conteo deja de ser el detector principal.

### Paso 2: Extender los contratos mínimos

1. Añadir enumeración de archivos a `FileCatalog`.
2. Añadir el contexto de bloqueo por modelo a `FileSystem`.
3. Añadir escritura/lectura/eliminación atómica del diario de operación.
4. Añadir pruebas unitarias de esas extensiones.
5. Incluir `index_synchronizer` en `pyproject.toml`.

### Paso 3: Construir `IndexSynchronizer`

1. Validar e inicializar componentes.
2. Implementar adquisición/liberación del bloqueo.
3. Implementar inicio y cierre de corrida.
4. Implementar lectura y detección de metadatos.
5. Implementar clasificación incremental.
6. Implementar procesamiento token-aware y embedding por lotes.
7. Implementar publicación y verificación por documento.
8. Implementar eliminados seguros.
9. Implementar reconstrucción y recuperación de su diario.

### Paso 4: Integrar estados y recuperación

1. Construir `FileModel` de cada resultado.
2. Clasificar excepciones documentales.
3. Recuperar primero entradas del diario y, además, forzar reparación por desajuste de conteo.
4. Mantener `finished_at = NULL` para interrupciones globales.
5. Liberar recursos en todos los caminos.

### Paso 5: Pruebas

1. Añadir fixtures temporales y el doble mecánico de `EmbeddingModel`.
2. Añadir una prueba de integración con `intfloat/multilingual-e5-small`.
3. Implementar todos los SYN listados en la sección 14.
4. Verificar SQLite y ChromaDB sin usar almacenamiento real.
5. Ejecutar regresión de todas las etapas anteriores.

### Paso 6: Verificación futura

La implementación se considerará completada solo si:

- las pruebas nuevas pasan;
- no se modifican expectativas existentes;
- los componentes mantienen encapsulación;
- no aparece acceso directo a SQLite o ChromaDB fuera de sus capas;
- no se crean bases dentro de las carpetas examinadas;
- no se han implementado CLI ni búsqueda final.

## 14. Pruebas automatizadas planificadas

Todas usan `tmp_path`, `Config(storage_path=tmp_path / "storage")`, SQLite y ChromaDB aislados. Cada test inspecciona solo a través de las APIs de `FileCatalog` y `VectorStore`.

Para pruebas mecánicas, un doble de embeddings devolverá un vector determinista de dimensión 3 y contará llamadas. La prueba SYN-001-REAL utilizará exclusivamente `intfloat/multilingual-e5-small`; no se usará otro modelo real. Las pruebas de aceptación existentes no se modificarán.

### 14.1. SYN-001 — Primera indexación

- **Archivos y contenido exacto**
  - `sync/ia.txt`: `El aprendizaje automático permite identificar patrones en conjuntos de datos.`
  - `sync/seguridad.txt`: `La autenticación multifactor protege las cuentas contra accesos no autorizados.`
  - `sync/redes.txt`: `Los routers permiten comunicar dispositivos entre diferentes redes.`
- **Estado inicial:** catálogo vacío; ChromaDB vacío; sin `runs`.
- **Operación:** `synchronize(sync, False, None, None)`.
- **Fallo simulado:** ninguno.
- **Resultado:** tres registros `ok`, todos con hash, `chunk_count > 0`; ChromaDB contiene los chunks de cada ruta; `files_indexed=3`.
- **Aserciones:** tres filas; una llamada de embedding por documento/lote; ningún archivo de base dentro de `sync`; `run.finished_at` no es nulo; cada conteo vectorial coincide con el catálogo.

### 14.2. SYN-002 — Segunda ejecución sin modificaciones

- **Archivos:** los tres de SYN-001.
- **Estado inicial:** resultado completo de SYN-001.
- **Operación:** segunda `synchronize` idéntica.
- **Fallo simulado:** ninguno.
- **Resultado:** `files_indexed=0`; conteos y hashes sin cambios.
- **Aserciones:** no hay nuevas llamadas a `encode_batch`; no se llaman `delete_by_file` ni `add_chunks`; los registros conservan tamaño, mtime y hash.

### 14.3. SYN-003 — Incorporación de documento

- **Archivos existentes:** los tres de SYN-001.
- **Nuevo:** `sync/bases.txt` con `Las bases de datos vectoriales comparan embeddings para recuperar información.`
- **Estado inicial:** resultado de SYN-001.
- **Operación:** sincronizar `sync`.
- **Fallo simulado:** ninguno.
- **Resultado:** solo `bases.txt` es `ok`; cuatro documentos indexados en total.
- **Aserciones:** `files_indexed=1`; embeddings solo para el nuevo archivo; los hashes y conteos de los tres anteriores no cambian.

### 14.4. SYN-004 — Modificación de contenido

- **Archivo inicial:** `ia.txt` = `La inteligencia artificial identifica patrones en datos.`
- **Contenido final exacto:** `Los sistemas de inteligencia artificial generativa producen texto a partir de instrucciones.`
- **Estado inicial:** primer texto indexado con `status=ok`.
- **Operación:** reemplazar el archivo y sincronizar.
- **Fallo simulado:** ninguno.
- **Resultado:** hash cambia, chunks previos desaparecen, solo aparece el texto final.
- **Aserciones:** `files_indexed=1`; embeddings solo para `ia.txt`; ningún chunk contiene `identifica patrones`; conteo real = `chunk_count`.

### 14.5. SYN-005 — Cambio de `mtime` sin cambio de hash

- **Archivo:** `nota.txt` = `Contenido semántico estable.`
- **Estado inicial:** indexado y con hash SHA-256 conocido.
- **Operación:** incrementar `mtime` con `os.utime` exactamente 60 segundos, sin modificar bytes; sincronizar.
- **Fallo simulado:** ninguno.
- **Resultado:** `size/mtime` registrados se actualizan, hash/chunks permanecen.
- **Aserciones:** `files_indexed=0`; cero llamadas de embedding; cero borrados/escrituras vectoriales; hash igual.

### 14.6. SYN-006 — Eliminación

- **Archivos:** `uno.txt` = `Primero.` y `dos.txt` = `Segundo.`
- **Estado inicial:** ambos indexados.
- **Operación:** borrar `uno.txt`; sincronizar su carpeta con recorrido completo.
- **Fallo simulado:** ninguno.
- **Resultado:** `uno.txt` deja de existir en SQLite y ChromaDB; `dos.txt` permanece.
- **Aserciones:** `files_deleted=1`; `count_by_file(uno)=0`; `find_by_path(uno)=None`; `dos` conserva hash/chunks.

### 14.7. SYN-007 — Renombrado

- **Archivo inicial:** `antes.txt` = `Este contenido cambia de nombre pero no de bytes.`
- **Estado inicial:** `antes.txt` indexado.
- **Operación:** renombrar exactamente a `despues.txt`; sincronizar la carpeta.
- **Fallo simulado:** ninguno.
- **Resultado:** `antes.txt` eliminado y `despues.txt` indexado como nueva ruta.
- **Aserciones:** un registro `ok`; un borrado; IDs del vector asociados a la nueva ruta; no hay dos registros simultáneos.

### 14.8. SYN-008 — Carpetas A y B centralizadas

- **Archivo A:** `A/a.txt` = `Documento de la carpeta A.`
- **Archivo B:** `B/b.txt` = `Documento de la carpeta B.`
- **Estado inicial:** vacío.
- **Operación:** sincronizar A; sincronizar B; sincronizar A otra vez.
- **Fallo simulado:** ninguno.
- **Resultado:** ambos documentos permanecen tras la tercera ejecución; la tercera no embebe A.
- **Aserciones:** dos rutas en SQLite; conteo ChromaDB para ambas; cero llamadas adicionales en la tercera; ninguna base dentro de A o B; el almacenamiento está bajo `Config`.

### 14.9. SYN-009 — Recorridos superpuestos

- **Archivos:** `root/raiz.txt` = `Raíz.` y `root/sub/hijo.txt` = `Hijo.`
- **Estado inicial:** vacío.
- **Operación:** sincronizar `root` recursivo; sincronizar `root/sub` recursivo.
- **Fallo simulado:** ninguno.
- **Resultado:** exactamente dos filas; el segundo recorrido no vuelve a indexar `hijo.txt`.
- **Aserciones:** ninguna ruta duplicada; `files_indexed=0` en el segundo recorrido; `raiz.txt` no se trata como eliminado.

### 14.10. SYN-010 — Extensión y profundidad

- **Archivos exactos:**
  - `scope/raiz.txt` = `Raíz TXT.`
  - `scope/raiz.md` = `Raíz MD.`
  - `scope/nivel1/uno.txt` = `Uno TXT.`
  - `scope/nivel1/dos/nivel2.txt` = `Dos TXT.`
- **Estado inicial:** vacío.
- **Operación 1:** sincronizar `scope`, `recursive=False`, `max_depth=1`, extensiones `["txt"]`.
- **Operación 2:** sincronizar `scope`, `recursive=True`, extensiones `["md"]`.
- **Fallo simulado:** ninguno.
- **Resultado:** primera operación indexa `raiz.txt` y `uno.txt`; segunda indexa `raiz.md` y no elimina `.txt`.
- **Aserciones:** `nivel2.txt` no existe tras ambas operaciones; tres registros totales; extensión excluida permanece indexada.

### 14.11. SYN-011 — Recorrido incompleto

- **Archivos:** `incompleto/visto.txt` = `Visible.` y `incompleto/bloqueado/ausente.txt` = `No debe eliminarse.`
- **Estado inicial:** ambos `ok`.
- **Operación:** eliminar físicamente `visto.txt` y simular `PermissionError` al recorrer `bloqueado`; sincronizar recursivamente.
- **Fallo simulado:** `FileSystem` devuelve archivos vacíos/parciales y `is_complete=False`.
- **Resultado:** ningún registro se elimina; se procesa lo encontrado con seguridad.
- **Aserciones:** `ausente.txt` sigue en SQLite y ChromaDB; `ScanRegistry.find_deleted_files` no se invoca para borrar; la corrida registra diagnóstico de recorrido.

### 14.12. SYN-012 — Vacío, corrupto y bloqueado

- **Archivos exactos:**
  - `errors/vacio.txt`: 0 bytes.
  - `errors/corrupto.pdf`: bytes `not-a-pdf`.
  - `errors/bloqueado.txt`: `Este archivo está temporalmente bloqueado.`
  - `errors/valido.txt`: `Documento válido que debe continuar.`
- **Estado inicial:** vacío.
- **Operación:** sincronizar la carpeta.
- **Fallos simulados:** procesador lanza la excepción de PDF corrupto para `corrupto.pdf`; `get_file_info` o apertura de `bloqueado.txt` lanza `PermissionError`; no se altera el archivo.
- **Resultado:** `vacio=skipped/empty`, `corrupto=error/corrupt`, `bloqueado=error/locked`, `valido=ok`.
- **Aserciones:** `files_failed=2`; cada no indexado tiene `chunk_count=0`; `valido` queda indexado; una segunda ejecución reintenta solo `bloqueado` si atributos no cambian; corrupto no se reintenta.

### 14.13. SYN-013 — Reconstrucción explícita

- **Archivos A/B:**
  - `A/a.txt` = `A conservado.`
  - `B/b.txt` = `B conservado.`
- **Estado inicial:** A y B indexados.
- **Operación:** `reindex(A, recursive=True, max_depth=None, extensions=None)`.
- **Fallo simulado:** ninguno.
- **Resultado:** se llama una vez a `VectorStore.clear()`; ambos documentos vuelven a indexarse; `FileCatalog.delete_all()` no se llama al inicio.
- **Aserciones:** ambos conteos son correctos; IDs/textos no pertenecen a versiones mezcladas; diario/metadatos quedan finalizados; otros modelos no se modifican.

### 14.14. SYN-014 — Cambio de chunking

- **Archivo:** `configuracion.txt` = `ABCDEFGHIJKLMNOPQRSTUVWXYZ` repetido hasta 3000 caracteres.
- **Estado inicial:** archivo indexado con `chunk_size=1000`, `chunk_overlap=150`.
- **Operación:** crear un sincronizador con `chunk_size=500`, `chunk_overlap=75`; sincronizar.
- **Fallo simulado:** ninguno.
- **Resultado:** reconstrucción total; nuevos chunks y `chunk_count`; meta contiene 500/75.
- **Aserciones:** se llama `clear()`; todos los chunks cumplen 500 caracteres antes de sub-división token-aware; el hash del archivo no cambia; no quedan chunks del conteo anterior.

### 14.15. SYN-015 — Interrupción durante la escritura

- **Configuración:** `chunk_size=64`, `chunk_overlap=0`; tokenización sustituida por un contador controlado que mantiene cada bloque de 64 caracteres en un chunk.
- **Generación determinista:** para `version` ∈ `{"V1","V2"}` y `i` ∈ `[0,39]`, `bloque(version, i) = f"{version}-{i:02d}-" + ("x" * 58)`. Cada bloque mide exactamente 64 caracteres. El contenido es `OLD = "".join(bloque("V1", i))` y `NEW = "".join(bloque("V2", i))`.
- **Archivo inicial:** `interrupcion.txt` = `OLD`.
- **Archivo final:** `interrupcion.txt` = `NEW`.
- **Estado inicial:** versión V1 `ok`, exactamente 40 chunks, diario ausente.
- **Operación:** sincronizar la versión final.
- **Fallo simulado:** instrumentar la segunda llamada a `VectorStore.add_chunks`; la primera recibe y persiste los chunks 0–31, y la segunda lanza antes de persistir los chunks 32–39.
- **Resultado:** la corrida queda sin `finished_at`; SQLite conserva hash V1 y `chunk_count=40`; ChromaDB contiene 32 chunks V2; el diario `file_update` identifica `target_hash=sha256(NEW)`.
- **Aserciones:** hay exactamente 32 chunks en ChromaDB; sus textos contienen prefijos `V2-` y ninguno contiene `V1-`; el hash/catalogado sigue siendo el de V1; el diario sigue persistente; no hay un `run` finalizado con éxito; el bloqueo se libera.

### 14.16. SYN-016 — Recuperación de interrupción

- **Archivo y contenido:** `interrupcion.txt = NEW` de SYN-015.
- **Estado inicial:** SQLite con hash V1 y 40 chunks; ChromaDB con los primeros 32 chunks V2; `sync-journal.json` todavía presente; bloqueo ya liberado.
- **Operación:** iniciar una nueva instancia de `IndexSynchronizer` y ejecutar `synchronize` sobre la carpeta.
- **Fallo simulado:** ninguno.
- **Resultado:** la entrada del diario se recupera antes del recorrido normal; se borran los 32 chunks V2 parciales, se escriben los 40 chunks V2 y se actualiza SQLite.
- **Aserciones:** el hash final es `sha256(NEW)`; `chunk_count=40`; se recuperan 40 chunks y todos contienen únicamente bloques `V2-`; no existe contenido `V1-`; los 40 identificadores son únicos y estables; el diario desaparece únicamente después de SQLite; `files_indexed=1`; una posterior ejecución indexa cero.

### 14.17. SYN-017 — Ejecuciones simultáneas

- **Archivo:** `concurrencia.txt` = `Solo una sincronización puede publicar esta versión.`
- **Estado inicial:** vacío.
- **Operación:** bloquear el modelo desde una instancia; iniciar otra `synchronize` en un hilo o proceso.
- **Fallo simulado:** segunda adquisición del mismo bloqueo.
- **Resultado:** la segunda falla explícitamente; la primera termina; no hay dos corridas de escritura activas.
- **Aserciones:** un solo registro `ok`; conteo vectorial correcto; el bloqueo se libera incluso si la primera falla; `model-b` puede adquirir su bloqueo durante la operación del `model-a`.

### 14.18. SYN-018 — Reconstrucción interrumpida

- **Archivos:** A y B de SYN-013.
- **Estado inicial:** ambos indexados con configuración anterior; el diario `reindex` contiene las dos rutas del inventario.
- **Operación:** `reindex` con fallo durante la escritura de B.
- **Fallo simulado:** excepción después de completar A y antes de terminar B.
- **Resultado inmediato:** diario `reindex`, su inventario y `current_file=B` permanecen; el catálogo anterior conserva A y B; colección incompleta; run no finalizado.
- **Segunda operación:** nueva instancia de `IndexSynchronizer.synchronize(...)`.
- **Resultado final:** se detecta el diario, se vacía la colección y se reconstruyen A y B desde el inventario congelado, aunque la segunda llamada haya solicitado únicamente A.
- **Aserciones:** al segundo intento se vuelve a llamar `clear()`; ambos conteos son correctos; no se pierde B por estar fuera del alcance de la segunda llamada; `current_file` no se interpreta como éxito y no se elimina el diario global hasta terminar; metadatos finales reflejan la configuración nueva.

### 14.19. SYN-019 — Conteos iguales entre versiones durante una interrupción

- **Configuración y generación:** las mismas 40 unidades de 64 caracteres de SYN-015.
- **Archivo inicial:** `mismo_conteo.txt = OLD`.
- **Archivo final:** `mismo_conteo.txt = NEW`.
- **Estado inicial:** SQLite conserva `sha256(OLD)` y `chunk_count=40`; ChromaDB contiene 40 chunks V1.
- **Operación:** sincronizar la versión NEW.
- **Fallo simulado:** permitir que `VectorStore.add_chunks` escriba los 40 chunks V2 por completo; lanzar antes o dentro de `FileCatalog.save_indexed`, después de que ChromaDB ya quedó con NEW y antes de actualizar SQLite.
- **Resultado inmediato:** `VectorStore.count_by_file(path) == FileModel.chunk_count == 40`, pero SQLite referencia V1 y ChromaDB contiene V2; el diario sigue pendiente.
- **Segunda operación:** reiniciar `IndexSynchronizer` y sincronizar.
- **Resultado final:** el diario fuerza borrar y reescribir V2, después se guarda `sha256(NEW)`.
- **Aserciones:** el caso inicial demuestra que la igualdad `40 == 40` no basta; antes del reinicio, inspeccionar chunks y verificar que todos son V2 pese al hash V1; tras la recuperación, hash, contenido y 40 chunks corresponden a NEW; el diario se elimina; una tercera sincronización no genera embeddings.

### 14.20. SYN-020 — Documento inaccesible durante reconstrucción

- **Archivos exactos:**
  - `A/disponible.txt` = `Contenido accesible de A.`
  - `B/inaccesible.txt` = `Contenido de B que debe conservarse.`
- **Estado inicial:** ambos indexados con `status=ok`; el inventario global contiene A y B.
- **Operación:** `reindex(A, recursive=True, max_depth=None, extensions=None)`.
- **Fallo simulado:** antes de `VectorStore.clear()`, `FileSystem.get_file_info` o la apertura de `B/inaccesible.txt` lanza `PermissionError`; además se devuelve un recorrido completo para A.
- **Resultado:** la reconstrucción se aborta antes del vaciado; el catálogo y los chunks de A y B permanecen; el diario conserva ambas rutas para el reintento.
- **Aserciones:** B sigue `ok` con su hash y `chunk_count`; `count_by_file(B)>0`; no se llama `delete_by_file` ni `delete_all` para B; no se llama `clear()`; A tampoco cambia; el reintento posterior, cuando desaparece el `PermissionError`, reconstruye ambas rutas.

### 14.21. SYN-001-REAL — Integración con modelo real

- **Modelo:** exclusivamente `intfloat/multilingual-e5-small`.
- **Archivo:** `real.txt` = `La autenticación multifactor agrega una capa de protección a las cuentas.`
- **Estado inicial:** SQLite y ChromaDB temporales vacíos.
- **Operación:** indexar; ejecutar segunda sincronización sin cambios.
- **Fallo simulado:** ninguno.
- **Resultado:** primera ejecución almacena un vector de 384 dimensiones; segunda no genera embeddings.
- **Aserciones:** `status=ok`, hash estable, conteo positivo, `files_indexed` 1 y después 0; no se tocan modelos o índices reales; no se cambia SYN-001 existente.

### 14.22. Criterios de aceptación conjuntos

La etapa será aceptable cuando:

- todos los escenarios obligatorios estén cubiertos;
- solo el caso real de embeddings cargue el modelo predeterminado;
- la segunda ejecución sin cambios no genera embeddings;
- A y B coexisten en el almacenamiento central;
- recorridos incompletos nunca eliminan documentos;
- no quedan documentos duplicados por rutas superpuestas;
- un fallo entre lotes es reparable;
- una operación pendiente se recupera incluso cuando las dos versiones producen la misma cantidad de chunks;
- una reconstrucción interrumpida conserva los documentos conocidos;
- una carpeta inaccesible fuera del alcance no provoca eliminaciones durante una reconstrucción;
- `status=ok` siempre tiene un conteo vectorial coincidente;
- `skipped/error` siempre tienen cero chunks;
- dos procesos del mismo modelo no escriben simultáneamente;
- modelos diferentes no comparten bloqueo;
- las pruebas de regresión existentes pasan sin modificar expectativas.

## 15. Dependencias entre pasos

```text
Decisiones de contrato
        |
        v
list_all + bloqueo + diario
        |
        v
IndexSynchronizer base
        |
        +---------------------------+
        v                           v
Sincronización incremental   Reconstrucción recuperable
        \                         /
         \                       /
          v                     v
        Estados, consistencia y borrado seguro
                       |
                       v
          Pruebas y regresión
```

`synchronize()` depende del bloqueo, catálogo, recorrido y componentes existentes. La recuperación depende primero del diario, la reconstrucción usa `FileCatalog.list_all()` y el inventario congelado, y la detección de eliminados depende de que el recorrido haya finalizado completo. El historial solo se considera final cuando la operación global no se interrumpe.

## 16. Riesgos técnicos

1. **Semántica de `reindex()` ambigua.** El plan propone reconstrucción total por modelo; aprobar solo alcance rompería la expectativa del flag y podría eliminar o invalidar otras carpetas.
2. **Reindexar documentos conocidos que ya no existen.** Solo se eliminarán cuando la ausencia esté confirmada; una ruta temporalmente inaccesible conservará su registro y el diario pendiente.
3. **Catálogo como inventario de reconstrucción.** Si se borrara con `delete_all()` antes de finalizar, una interrupción perdería la lista necesaria para restaurar otras carpetas. El catálogo se conserva y el diario congela además una copia persistente de rutas.
4. **Cambio físico entre estadística, hash y procesamiento.** Se requerirá comprobar estabilidad antes de publicar. Una verificación final evita registrar una versión distinta del contenido embebido.
5. **Bibliotecas con excepciones heterogéneas.** La clasificación de `encrypted/corrupt/locked/garbled` deberá cubrir tipos concretos sin depender de capturas silenciosas.
6. **ChromaDB durante escrituras parciales.** El diario se escribe antes de borrar, permanece durante todos los lotes y no se elimina hasta después de SQLite. No se necesita una tabla de operación por chunk.
7. **Conteo igual con contenido incorrecto.** El plan ya no asume que el conteo identifica una versión. Una entrada pendiente obliga a reconstruir la ruta aunque `40 == 40`; SYN-019 verifica específicamente este caso.
8. **Gran volumen.** El procesamiento será progresivo por documento y lotes de 32, pero `FileSystem` y `DocumentProcessor` ya devuelven listas; el plan no agrega un nuevo streaming no requerido.
9. **Carga del modelo.** Las pruebas del algoritmo usarán un doble; el caso real cargará solo el modelo predeterminado y no debe ejecutarse durante planificación.
10. **Bloqueo en Windows.** `msvcrt.locking` debe usarse con una posición y un byte estables; la implementación será validada con la prueba SYN-017, sin dependencia externa.
11. **Timestamps con precisión diferente.** `FileModel` compara `mtime` numérico. Un sistema puede volver a informar el mismo instante con distinta precisión; hash decide solo cuando hay una diferencia detectada.

## 17. Decisiones arquitectónicas aprobadas

Las nueve decisiones originales están aprobadas y se mantienen:

1. `reindex()` reconstruye toda la colección del modelo aunque reciba un path como alcance de descubrimiento.
2. El constructor admite `config: Config | None = None`, manteniendo los tres argumentos documentados.
3. `FileCatalog` incorpora `list_all()`.
4. `FileSystem` encapsula el bloqueo y el diario JSON sin exponer filesystem directo en `IndexSynchronizer`.
5. La persistencia mínima usa un único `sync-journal.json` atómico, sin tabla ni claves de `meta` nuevas.
6. Los fallos SQLite/ChromaDB abortan la corrida y se reparan, en vez de guardarse como `error/unexpected` del documento.
7. `FileCatalog.delete_all()` no se usa al inicio; el catálogo se conserva como inventario.
8. Un recorrido incompleto puede procesar lo encontrado, pero nunca ejecuta eliminaciones.
9. Las pruebas mecánicas usan un doble determinista y un único caso real usa el modelo predeterminado.

Las correcciones solicitadas no agregan una decisión arquitectónica nueva: concretan el contenido del diario, la instantánea de reconstrucción y las precondiciones de acceso. La implementación continúa bloqueada hasta aprobar esta revisión del plan.

## 18. Criterios de aceptación del plan

El plan queda listo para implementación cuando:

- las nueve decisiones aprobadas se conserven;
- las correcciones de diario, inventario, pruebas y accesos sean aprobadas;
- no existan requisitos arquitectónicos no resueltos;
- la semántica de `--reindex` quede clara;
- la política de recuperación cubra cada punto de fallo solicitado;
- el diseño no permita borrados tras recorridos incompletos;
- el uso de A/B y recorridos superpuestos no produzca pérdida ni duplicación;
- las pruebas describen datos exactos, estados iniciales, operación, fallos y aserciones;
- no se autorice todavía ninguna modificación de código.

## 19. Exclusiones explícitas

Este plan no autoriza:

- código Python;
- pruebas o descargas;
- instalación de dependencias;
- búsqueda semántica o CLI funcional;
- cambios a la especificación o al README;
- SQL fuera de `catalog/`;
- acceso ChromaDB fuera de `VectorStore`;
- procesamiento documental duplicado;
- mecanismos de persistencia complejos, colas o coordinación distribuida;
- nuevas claves de `meta` o cambios del DDL;
- borrado global de índices de otros modelos;
- modificación de documentos originales;
- inicio de implementación.
