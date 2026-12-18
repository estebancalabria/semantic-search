# Plan 0002 — Modelos de datos y catálogo SQLite

## Estado

**Implementado y validado técnicamente por Plan 0008.** El cierre definitivo del proyecto permanece pendiente de la prueba manual posterior y de la conformidad del usuario.

Prompt registrado: [prompt-0002-models-catalog.prompt.md](../.github/prompts/prompt-0002-models-catalog.prompt.md)

## 1. Objetivo

Implementar, una vez aprobado este plan, los modelos definidos en `models/` y la capa de persistencia SQLite definida en `catalog/`, de forma compatible con:

- los contratos de la especificación;
- el aislamiento de índices por modelo de embeddings;
- la sincronización incremental futura;
- los componentes `Config` y `FileSystem` producidos en el Plan 0001;
- la encapsulación completa de rutas, conexiones, SQL y transacciones.

La etapa terminará en una capa de modelos y catálogo verificable de manera aislada. No implementará todavía sincronización, procesamiento documental, embeddings, ChromaDB ni búsqueda semántica.

## 2. Alcance

### Incluido

1. Creación del paquete `models/` con `FileModel`, `ChunkModel` y `MetadataModel`.
2. Validación de los atributos, estados, motivos, fechas, hashes, conteos y relaciones definidas por la especificación.
3. Creación del paquete `catalog/` con:
   - `FileCatalog`;
   - `ScanRegistry`;
   - `IndexMetadata`;
   - `SyncHistory`;
   - `DatabaseConnection`.
4. Creación y verificación de las tablas persistentes `files`, `meta` y `runs`, y de la tabla temporal `seen`.
5. Aplicación literal de las restricciones del DDL, los índices y la inicialización de `schema_version`.
6. Persistencia, recuperación, actualización y eliminación de objetos `FileModel`.
7. Registro de resultados `ok`, `skipped` y `error`, con los motivos admitidos.
8. Registro de metadatos del índice y del historial de sincronización.
9. Detección catalogada de archivos eliminados limitada al directorio y profundidad examinados.
10. Independencia de almacenamiento por modelo, obtenida mediante `Config.get_storage_path(model)`.
11. Administración interna de conexiones, transacciones, rollback y conservación de la tabla temporal `seen`.
12. Pruebas unitarias con SQLite alojado en directorios temporales.
13. Inclusión de los nuevos paquetes en la configuración de empaquetado, sin alterar los contratos públicos existentes.

### No incluido

- Implementación de `IndexSynchronizer` o coordinación entre SQLite y ChromaDB.
- Bloqueo completo de sincronizaciones concurrentes a nivel de proceso o interproceso.
- Implementación de `EmbeddingModel`, `VectorStore` o `SemanticSearch`.
- Procesamiento documental, generación de chunks, embeddings o índices vectoriales.
- CLI, flags adicionales o presentación de resultados.
- Cambios de `Config` o `FileSystem`, salvo una incompatibilidad confirmada durante una implementación aprobada.
- Migraciones entre versiones futuras del esquema.
- Modificación de la especificación, el README o la documentación de Plan 0001.

## 3. Situación inicial y resultados del Plan 0001

La implementación actual contiene los componentes base previstos por el Plan 0001:

- [config.py](../config.py) implementa `Config`, incluidos los valores iniciales de chunking, límites, formatos admitidos y rutas persistentes por modelo.
- [file_system.py](../file_system.py) implementa `FileSystem`, rutas absolutas normalizadas, metadatos, SHA-256 y un resultado de recorrido con estado de completitud.
- [pyproject.toml](../pyproject.toml) distribuye explícitamente los módulos raíz y `cli`, por lo que deberá incorporar los paquetes `models` y `catalog` durante la futura implementación.
- Los modelos y el catálogo todavía no existen.

El plan mantendrá el siguiente contrato entre etapas:

- `Config` será la única fuente de la ruta base y de la ruta específica del modelo.
- `FileSystem` seguirá siendo la única fuente de los datos físicos de archivos.
- `catalog/` no repetirá recorrido, hash, resolución o normalización propios del sistema de archivos.
- Los consumidores de `catalog/` solicitarán operaciones semánticas por modelo y objeto; no abrirán conexiones ni construirán SQL.

## 4. Referencias relevantes de la especificación

Las referencias corresponden a [spec/Semantic Search.md](../spec/Semantic%20Search.md).

| Área | Referencias |
|---|---|
| Reutilización y estados incrementales | RF-08, RF-09, RF-17, RF-18, RF-19, RF-20 |
| Persistencia y consistencia | RF-11, RNF-02, RNF-06, RNF-07 |
| Rutas y almacenamiento | RT-04, RT-05, RT-08, RT-09, RT-12 |
| Separación e independencia por modelo | RF-06, RT-10, RT-27 |
| Sincronización dentro de un alcance | RT-13, RT-14, RT-15, RT-16, RT-17 |
| Integridad y recuperación | RT-18, RT-19, RT-21 |
| Configuración centralizada y encapsulación | RT-25, RT-26, RT-28 |
| Modelos de datos | “Model”, `FileModel`, `ChunkModel` y `MetadataModel` |
| Contratos del catálogo | “Catalog” y `DatabaseConnection` |
| Tablas y restricciones | “Modelo de Datos”, “Estructura de Datos” y “DDL” |
| Configuración del índice | “Especificación técnica: Modelo de embeddings y estrategia de chunking”, sección 6 |
| Pruebas con `pytest` y aislamiento temporal | “Especificación de pruebas automatizadas”, secciones 1 y 7 |

## 5. Archivos y componentes involucrados

### Se crearán en una implementación aprobada

- `models/__init__.py`
  - exportará explícitamente los tres modelos, sin lógica adicional.
- `models/file_model.py`
  - `FileModel`;
  - atributos, `is_modified`, `has_same_content`, `needs_retry` y `validate`.
- `models/chunk_model.py`
  - `ChunkModel`;
  - `validate`, `to_metadata` y `to_chroma_document`.
- `models/metadata_model.py`
  - `MetadataModel`;
  - `validate`, `requires_reindex` y `to_dict`.
- `catalog/__init__.py`
  - exportará las clases públicas `FileCatalog`, `ScanRegistry`, `IndexMetadata` y `SyncHistory`;
  - mantendrá `DatabaseConnection` como componente interno.
- `catalog/_database_connection.py`
  - aplicará DDL;
  - resolverá `catalog.sqlite3` dentro del almacenamiento del modelo mediante `Config`;
  - administrará internamente las conexiones y las transacciones;
  - permitirá compartir la misma sesión interna entre componentes cuando sea necesario;
  - no expondrá conexiones SQLite en interfaces públicas.
- `catalog/tracked_files.py`
  - implementará `FileCatalog`.
- `catalog/scanned_files.py`
  - implementará `ScanRegistry`.
- `catalog/index_metadata.py`
  - implementará `IndexMetadata`.
- `catalog/sync_runs.py`
  - implementará `SyncHistory`.
- `tests/conftest.py` o ampliación del existente
  - fixtures de configuración y almacenamiento temporal, sin bases de datos reales.
- `tests/test_file_model.py`
- `tests/test_chunk_model.py`
- `tests/test_metadata_model.py`
- `tests/test_database_connection.py`
- `tests/test_file_catalog.py`
- `tests/test_scan_registry.py`
- `tests/test_index_metadata.py`
- `tests/test_sync_history.py`
- `pyproject.toml`
  - agregará `models` y `catalog` al conjunto de paquetes distribuidos.

### No se modificarán

- `.github/copilot-instructions.md`
- `spec/Semantic Search.md`
- `README.md`
- `config.py`
- `file_system.py`
- `app.py`
- `cli/`
- Los componentes excluidos del Plan 0002.

`pyproject.toml` es el único archivo existente previsto para modificación, exclusivamente para incluir los dos nuevos paquetes. Cualquier otra modificación de un archivo existente exigiría revisar el plan y obtener una aprobación actualizada.

## 6. Estrategia de implementación

### 6.1. Modelos como contratos validados

Los modelos se implementarán como clases de datos tipadas y simples. Cada modelo incorporará sus validaciones en `validate()` y las operaciones de persistencia volverán a validar antes de escribir, sin delegar la corrección únicamente a SQLite.

#### `FileModel`

Se preservarán exactamente los atributos:

- `path`, `dir`, `ext`, `size`, `mtime`, `hash`;
- `chunk_count`, `status`, `reason`, `detail`, `indexed_at`.

Las validaciones reflejarán el DDL:

- `path` y `dir` no vacíos;
- `path` absoluto y normalizado;
- `dir` correspondiente a la carpeta contenedora del archivo;
- extensión incluida en los formatos admitidos, en minúsculas;
- `size`, `mtime` y `chunk_count` no negativos;
- hash nulo, SHA-256 hexadecimal de 64 caracteres o hash hexadecimal de 128 caracteres;
- timestamp ISO 8601 en UTC;
- estado exclusivamente `ok`, `skipped` o `error`;
- `ok`: motivo y detalle nulos, hash presente y al menos un chunk;
- `skipped`: motivo únicamente `no_text`, `empty`, `too_large` o `garbled`, sin chunks;
- `error`: motivo únicamente `encrypted`, `corrupt`, `locked` o `unexpected`, sin chunks.

`is_modified(size, mtime)` comparará ambos valores. `has_same_content(hash)` realizará una comparación exacta del hash registrado. `needs_retry()` solo devolverá verdadero para estados reintentables definidos por la especificación, concretamente `error` con motivo `locked`; el resto conservará la política documentada.

#### `ChunkModel`

Se conservarán los atributos de la especificación, incluida la separación entre `text`, `embedding` y metadatos de origen.

`validate()` comprobará:

- identificador no vacío;
- ruta de archivo absoluta;
- texto no vacío después de considerar espacios;
- índice de chunk no negativo;
- página o diapositiva positiva cuando estén informadas;
- embedding iterable, no vacío y compuesto por valores numéricos finitos.

`to_chroma_document()` se mantendrá según la especificación actual y devolverá únicamente el texto. `to_metadata()` reemplazará a `to_chroma_metadata()` y devolverá metadatos serializables e independientes de cualquier motor. `ChunkModel` no conocerá ChromaDB, no transformará datos a su formato ni incorporará prefijos de modelo. La adaptación específica a los metadatos requeridos por ChromaDB corresponderá a `VectorStore`.

#### `MetadataModel`

`MetadataModel` validará:

- nombre de modelo no vacío;
- versión de esquema positiva;
- fecha de última sincronización válida cuando exista;
- `chunk_size > 0`;
- `0 <= chunk_overlap < chunk_size`.

`requires_reindex()` comparará modelo, tamaño de chunk y overlap; el timestamp no formará parte de esa decisión. `to_dict()` producirá las claves del conjunto definido por la tabla `meta`.

### 6.2. Acceso SQLite encapsulado

`DatabaseConnection` será el único componente que conozca:

- el nombre físico y la ubicación del archivo SQLite;
- `sqlite3`;
- `PRAGMA`;
- creación de tablas;
- gestión de conexiones;
- `commit`, `rollback` y cierre.

Los demás componentes recibirán resultados tipados, modelos y valores de dominio. No devolverán conexiones ni filas SQL como parte de su interfaz pública.

Los constructores de los componentes del catálogo mantendrán `model` como primer argumento y aceptarán opcionalmente `config: Config | None = None`. Cuando no se proporcione configuración, utilizarán `Config()`. La instancia se resolverá internamente sin exponer rutas físicas ni conexiones SQLite al consumidor.

La inicialización de cada catálogo se asociará al modelo recibido. La base se denominará `catalog.sqlite3` y se ubicará dentro de `Config.get_storage_path(model)`, evitando duplicar sanitización o reglas de plataforma.

Los componentes podrán compartir internamente una misma sesión de conexión cuando una operación coordinada lo requiera, sin introducir un marco complejo de sesiones ni una abstracción adicional independiente de `DatabaseConnection`.

Las operaciones:

- habilitarán claves foráneas;
- configurarán y comprobarán modo WAL;
- verificarán que la versión de SQLite soporte tablas `STRICT` antes de aplicar el esquema, informando explícitamente cualquier incompatibilidad;
- aplicarán el DDL una sola vez por inicialización;
- preservarán `CREATE IF NOT EXISTS`;
- insertarán `schema_version = 1` mediante `INSERT OR IGNORE`.

No se relajarán, eliminarán ni duplicarán las restricciones de integridad. Las validaciones del modelo detectarán errores antes de llegar a SQLite, mientras que el DDL seguirá siendo la última barrera de coherencia.

### 6.3. Ciclo de vida de la conexión y tabla `seen`

La tabla `seen` es temporal y pertenece a una conexión SQLite, no a una base de datos. La implementación deberá reutilizar una misma conexión entre `start_scan()`, `mark_as_scanned()` y `find_deleted_files()`.

La estrategia propuesta será:

1. `DatabaseConnection` administrará internamente una sesión de conexión sencilla para la vida útil necesaria.
2. `ScanRegistry` conservará la misma sesión durante todo el recorrido y entre `start_scan()`, `mark_as_scanned()` y `find_deleted_files()`.
3. `start_scan()` no cerrará ni recreará la conexión y ejecutará `DELETE FROM seen`, dejando que el esquema temporal ya exista para esa conexión.
4. Las operaciones que lo requieran usarán un contexto interno de transacción que haga `commit` al terminar o `rollback` ante excepciones.
5. Una operación no terminará dejando una transacción abierta después de un error.
6. Otros componentes del catálogo podrán compartir internamente esa sesión cuando sea necesario, sin recibir conexiones como parámetros públicos.
7. Se ofrecerá un cierre interno para liberar el recurso cuando termine la sesión.

Una implementación aprobada deberá evitar un patrón “abrir conexión nueva por método” porque perdería `seen` entre llamadas.

### 6.4. `FileCatalog`

`FileCatalog` encapsulará las operaciones sobre `files`:

- `find_by_path(path)` recuperará y materializará un `FileModel`, o `None`;
- `save_indexed(file)` guardará mediante upsert un registro coherente con `status = ok`;
- `save_skipped(file)` guardará un `skipped` con motivo permitido;
- `save_error(file)` guardará un `error` con motivo permitido;
- `update_modification_data(path, size, mtime)` actualizará exclusivamente esos dos valores;
- `delete_by_path(path)` eliminará únicamente la fila indicada;
- `delete_all()` vaciará el catálogo del modelo actual.

Cada método será atómico. Los métodos de guardado validarán el modelo, pero no recalcularán datos físicos ni accederán directamente al archivo. La conversión entre filas SQL y `FileModel` permanecerá en este módulo.

`update_modification_data` no alterará hash, chunks, estado, motivo ni timestamp. Esto conserva embeddings cuando un archivo fue tocado sin cambiar su contenido.

### 6.5. `ScanRegistry`

`ScanRegistry` administrará únicamente `seen`:

- `start_scan()` limpiará los elementos de la sincronización anterior;
- `mark_as_scanned(paths)` normalizará el lote y hará una inserción por lotes, tolerando duplicados sin producir filas repetidas;
- `find_deleted_files(folder, max_depth, extensions=None)` comparará `files` contra `seen`.

La consulta de eliminados:

- partirá solo de `files`;
- se limitará al directorio y profundidad solicitados;
- respetará límites de ruta por componentes o separador, evitando confundir `/carpeta` con `/carpeta-similar`;
- excluirá cualquier ruta presente en `seen`;
- considerará únicamente las extensiones de `extensions` cuando se proporcione el filtro;
- conservará los archivos de formatos excluidos y nunca los tratará como eliminados;
- no consultará el sistema de archivos;
- no borrará por sí misma registros o vectores.

La implementación comparará rutas por límites reales de componentes o mediante separadores escapados, no con un simple prefijo textual. Así, una carpeta llamada `documentos` no abarcará otra llamada `documentos-viejos`.

### 6.6. `IndexMetadata`

`IndexMetadata` aplicará `get_value` y `set_value` sobre la tabla `meta`.

- Solo aceptará las claves permitidas por el DDL.
- Convertirá desde y hacia `str` exclusivamente dentro del catálogo.
- Mantendrá `schema_version` sin exponer SQL al consumidor.
- Permitirá leer claves ausentes como `None`.
- Dejará que `MetadataModel` describa el conjunto de configuración cuando un consumidor lo requiera.

### 6.7. `SyncHistory`

`SyncHistory.start()` generará un timestamp UTC en formato ISO 8601 consistente, insertará una fila con contadores en cero y devolverá su ID.

`SyncHistory.finish(run_id, counters)`:

- fijará el timestamp UTC de finalización con el mismo formato;
- actualizará `files_scanned`, `files_indexed`, `files_deleted` y `files_failed`;
- rechazará contadores negativos;
- respetará `files_indexed + files_failed <= files_scanned`;
- fallará explícitamente si `run_id` no existe;
- actualizará una corrida de forma atómica.

Si una operación se interrumpe, el registro conservará `finished_at = NULL`, tal como contempla el esquema.

### 6.8. Independencia por modelo

Cada `DatabaseConnection(model, config=None)` obtendrá `Config.get_storage_path(model)` y utilizará `catalog.sqlite3` dentro de esa carpeta. No habrá una tabla o archivo compartido entre modelos.

Las pruebas verificarán que:

- dos modelos generan catálogos separados;
- guardar y eliminar en un modelo no afecta al otro;
- cada catálogo tiene sus propios metadatos e historial.

### 6.9. Empaquetado

`pyproject.toml` incluirá los paquetes `models` y `catalog` junto a `cli`. No se agregarán dependencias: esta etapa utilizará `sqlite3` de la biblioteca estándar y `pytest` ya disponible para desarrollo.

## 7. Secuencia de trabajo propuesta

Solo se ejecutará después de aprobar explícitamente el plan y sus decisiones pendientes.

### Paso 1: Aplicar las decisiones aprobadas

1. Utilizar `catalog.sqlite3` dentro de la carpeta correspondiente al modelo.
2. Mantener `model` como primer argumento y aceptar `config: Config | None = None`.
3. Administrar conexiones y transacciones dentro de `DatabaseConnection`.
4. Conservar la misma sesión durante el recorrido de `ScanRegistry` y permitir su compartición interna.
5. Aplicar `find_deleted_files(folder, max_depth, extensions=None)`.
6. Verificar compatibilidad SQLite con tablas `STRICT`.
7. Utilizar timestamps UTC ISO 8601 comparables.
8. Mantener `ChunkModel` independiente de ChromaDB mediante `to_metadata()`.

### Paso 2: Preparar los paquetes

1. Añadir `models/` y `catalog/`.
2. Actualizar únicamente la lista explícita de paquetes en `pyproject.toml`.
3. Evitar servicios, fábricas o abstracciones no exigidas por la arquitectura.

### Paso 3: Implementar y verificar los modelos

1. Implementar `FileModel`, `ChunkModel` y `MetadataModel`.
2. Reutilizar sus validaciones en las futuras operaciones de persistencia.
3. Añadir pruebas focalizadas para casos válidos y cada familia de invalidez.

### Paso 4: Implementar `DatabaseConnection`

1. Resolver una ruta segura mediante `Config`.
2. Usar `catalog.sqlite3` en el directorio del modelo, sin crear bases de datos en la carpeta examinada.
3. Verificar compatibilidad con tablas `STRICT`.
4. Configurar PRAGMAs, conexión, DDL, índices y metadato inicial.
5. Mantener la tabla temporal y el contexto de transacción para la sesión.
6. Permitir compartir la sesión internamente sin exponer la conexión.
7. Garantizar rollback y cierre correcto.

### Paso 5: Implementar componentes persistentes

1. Implementar `IndexMetadata`.
2. Implementar `FileCatalog`.
3. Implementar `SyncHistory`.
4. Implementar `ScanRegistry`, verificando que reutiliza su conexión para `seen`.

### Paso 6: Añadir pruebas de persistencia e integridad

1. Usar `Config(storage_path=tmp_path)` para que cada prueba disponga de una raíz temporal.
2. Verificar DDL, índices y restricciones mediante SQLite temporal.
3. Verificar round trips, estados, metadatos, historia, eliminación por alcance, modelos separados y rollback.
4. Confirmar que ninguna prueba usa la ruta persistente real del usuario.

### Paso 7: Verificar la etapa aprobada

1. Ejecutar únicamente las pruebas nuevas y las pruebas de regresión existentes.
2. Verificar que se pasa el control completo al plan aprobado y que no se implementaron componentes excluidos.
3. Informar resultados reales sin simular pruebas ni alterar expectativas.

## 8. Pruebas y criterios de aceptación

### Modelos

- `FileModel.validate()` acepta cada estado con su conjunto permitido de motivos.
- Rechaza extensiones fuera de `.pdf`, `.docx`, `.pptx`, `.txt` y `.md`.
- Rechaza tamaños, timestamps, hashes, chunks y relaciones estado/motivo inválidos.
- `ok` exige hash y `chunk_count > 0`.
- `skipped` y `error` exigen `chunk_count = 0`.
- `needs_retry()` es verdadero para `error/locked` y falso para los demás casos documentados.
- `ChunkModel` rechaza texto vacío, índice negativo, metadatos inválidos y embeddings no finitos.
- `to_metadata()` devuelve datos serializables independientes de ChromaDB.
- `to_chroma_document()` conserva la forma definida por la especificación actual.
- `MetadataModel` rechaza chunking inválido y detecta cambios de modelo, tamaño u overlap.

### DDL y conexión

- Se crean exactamente las tablas persistentes esperadas y sus índices.
- La tabla `seen` es temporal.
- Se insertan inicialmente `schema_version = 1` y los `PRAGMA` requeridos.
- La inicialización usa `catalog.sqlite3` dentro del almacenamiento del modelo.
- Se detecta de forma explícita una versión de SQLite sin soporte para `STRICT`.
- Ninguna restricción del DDL se elimina ni se relaja para mejorar compatibilidad.
- Las restricciones impiden hashes, estados, motivos, fechas, conteos, extensiones y metadatos inválidos.
- Los constructores usan `Config()` por defecto y aceptan una configuración temporal sin exponer su ruta ni la conexión.
- Fallar una operación dentro de una transacción mantiene el estado anterior.
- Reabrir la base después de cerrar la sesión conserva `files`, `meta` y `runs`, pero no `seen`.
- Los componentes comparten una sesión internamente cuando se requiere, sin exponer conexiones.

### Catálogo de archivos

- Un `FileModel` se guarda y se recupera sin pérdida de atributos.
- Los estados `ok`, `skipped` y `error` se validan y persisten correctamente.
- Un guardado posterior actualiza la misma ruta sin duplicarla.
- `update_modification_data` cambia solo `size` y `mtime`.
- `delete_by_path` y `delete_all` afectan únicamente el modelo actual.
- Los errores de SQLite o de integridad se propagan con contexto; no se ocultan como éxito.

### Exploración y eliminaciones

- `start_scan()` deja `seen` vacío.
- `mark_as_scanned()` admite lotes y evita duplicados.
- El contenido de `seen` permanece disponible entre llamadas de `ScanRegistry`.
- `find_deleted_files(folder, max_depth, extensions=None)` devuelve solo archivos dentro de la carpeta, profundidad y formatos de la corrida.
- Un directorio con nombre que comparte prefijo no se considera hijo.
- Los archivos marcados en `seen` no se consideran eliminados.
- Los archivos con una extensión excluida no se consideran eliminados.
- Archivos fuera del alcance solicitado permanecen en `files`.
- Con el contrato de extensiones aprobado, los formatos fuera del filtro no se consideran eliminados.

### Metadatos e historial

- Las cinco claves de `meta` admitidas pueden persistirse y recuperarse.
- Una clave inexistente devuelve `None`.
- El valor inválido se rechaza.
- `start()` crea una corrida inacabada con ID.
- `finish()` registra fin y contadores coherentes.
- Los timestamps se guardan en UTC ISO 8601 y permiten una comparación cronológica válida.
- Una corrida no existente produce un error explícito.
- Los contadores negativos o incompatibles con `files_scanned` no se persisten.

### Independencia y aislamiento

- Dos modelos no comparten archivos, metadatos, historial ni `seen`.
- Todas las pruebas usan directorios temporales de `pytest`.
- Ninguna prueba modifica `%LOCALAPPDATA%/semantic-search` ni otra ruta real.
- Se conservan y pasan las pruebas existentes de `Config`, `FileSystem` y empaquetado.

## 9. Dependencias, riesgos e inconsistencias

### Dependencias

```text
Decisiones aprobadas
        |
        v
Modelos validados
        |
        v
DatabaseConnection
        |
        +----------------+----------------+
        v                v                v
  FileCatalog       IndexMetadata     SyncHistory
        |
        v
  ScanRegistry
        |
        v
Pruebas del catálogo y regresión
```

`ScanRegistry` depende de `DatabaseConnection` y del contenido de `files`, pero no debe ejecutar borrados. Las pruebas de integración del catálogo podrán construirse únicamente cuando los modelos y la conexión estén completos.

### Inconsistencias resueltas y decisiones aprobadas

1. **Nombre físico del archivo SQLite.**
   - La especificación indica que `DatabaseConnection` determina internamente la base correspondiente al modelo, pero no fija el nombre.
   - Decisión aprobada: usar `catalog.sqlite3` dentro de `Config.get_storage_path(model)`.
   - El nombre permanece interno y no es observable para los consumidores.

2. **Configuración temporal en pruebas.**
   - Los constructores documentados solo reciben `model`, pero las pruebas deben aislar el almacenamiento real.
   - Decisión aprobada: conservar `model` como primer argumento y aceptar opcionalmente `config: Config | None = None`; el valor por defecto usa `Config()`.
   - `FileCatalog`, `ScanRegistry`, `IndexMetadata`, `SyncHistory` y `DatabaseConnection` recibirán o propagarán esa instancia sin exponer una ruta física.

3. **Firma de `find_deleted_files` frente al filtro de formatos.**
   - RT-15 exige que una sincronización respete carpeta, profundidad y formatos.
   - La firma especificada es `find_deleted_files(folder, max_depth)` y no acepta extensiones.
   - Si `seen` contiene solo los formatos de la corrida y `files` contiene todos los formatos, la consulta literal marcaría como eliminados archivos meramente excluidos por `--type`.
   - Decisión aprobada: usar `find_deleted_files(folder, max_depth, extensions=None)`.
   - Una sincronización filtrada conservará los archivos de formatos fuera del alcance.

4. **Ciclo de vida y compartición de la conexión.**
   - `seen` se pierde al abrir otra conexión.
   - Decisión aprobada: `DatabaseConnection` administra conexiones y transacciones internamente, y `ScanRegistry` conserva la misma sesión entre `start_scan`, `mark_as_scanned` y `find_deleted_files`.
   - Los componentes del catálogo podrán compartir esa sesión internamente cuando sea necesario, sin incluir conexiones en APIs públicas ni crear una arquitectura compleja de sesiones.

5. **Versión de SQLite.**
   - El DDL usa tablas `STRICT`, que requieren una versión compatible de SQLite.
   - Decisión aprobada: verificar esta capacidad durante la inicialización y emitir un error explícito si no está disponible.
   - No se eliminarán ni relajararán restricciones ni se degradará el DDL silenciosamente.

6. **Prefijos de ruta en el DDL.**
   - El `CHECK (substr(path, 1, length(dir)) = dir)` exige que `dir` sea prefijo, pero no verifica por sí mismo un límite de componente después del directorio.
   - No se modifica el DDL.
   - La validación de `FileModel` y la generación de `dir` a partir de la ruta normalizada deberán impedir registros semánticamente incorrectos.

7. **Formato de timestamps.**
   - Decisión aprobada: generar timestamps UTC con un formato ISO 8601 consistente.
   - El formato deberá ser aceptado por `datetime()` de SQLite y mantener el orden cronológico cuando se comparen como texto.

8. **Independencia de `ChunkModel` frente a ChromaDB.**
   - Decisión aprobada: reemplazar `to_chroma_metadata()` por `to_metadata()`.
   - `ChunkModel` devolverá metadatos serializables sin conocer ChromaDB.
   - `VectorStore` será responsable de adaptar esos metadatos al formato de ChromaDB.
   - `to_chroma_document()` se mantiene sin cambios respecto de la especificación actual.

### Riesgos técnicos

- Abrir conexiones por operación rompería la tabla temporal; la prueba deberá detectar la pérdida entre llamadas.
- Un `LIKE` no escapado podría interpretar `%` o `_` en nombres reales y borrar candidatos fuera de alcance. El plan exige una comparación segura.
- Normalizar de manera distinta rutas de Windows puede fragmentar registros; todas las rutas persistidas deberán proceder de `FileSystem` y `FileModel` no introducirá otra representación.
- Los timestamps deben ser comparables lexicalmente para `finished_at >= started_at`; se utilizará UTC con un formato ISO 8601 consistente.
- `save_*`, `start()` y `finish()` pueden convertir errores de integridad en estados aparentes de éxito si capturan excepciones indiscriminadamente. No se harán capturas amplias ni valores por defecto silenciosos.
- La publicación como paquete debe incluir ambos subpaquetes. Una actualización incompleta de `pyproject.toml` haría fallar importaciones después de instalar.

## 10. Exclusiones explícitas

Este plan no autoriza:

- código Python en esta conversación;
- cambios a la especificación o al README;
- ejecución de pruebas o instalación de dependencias;
- creación de entornos o archivos de seguimiento adicionales;
- catálogo compartido entre modelos;
- acceso a SQLite fuera de `catalog/`;
- exposición de rutas físicas a consumidores;
- operaciones sobre ChromaDB;
- generación de embeddings simulados o reales;
- sincronización, búsqueda, procesamiento documental, CLI funcional o locking completo de sincronizaciones;
- modificaciones a `Config`, `FileSystem` u otros archivos existentes distintas de la entrada de paquetes en `pyproject.toml`.

## 11. Condición de aprobación

Las decisiones técnicas de esta revisión ya están incorporadas como aprobadas. El Plan 0002 permanece **pendiente de aprobación general para iniciar su implementación**.

No se generará código, no se instalarán dependencias y no se ejecutarán pruebas hasta recibir esa autorización explícita.
