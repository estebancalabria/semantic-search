Vamos a comenzar la quinta etapa del proyecto Semantic Search, siguiendo el flujo de Spec-Driven Development definido en `.github/copilot-instructions.md`.

## Objetivo

Planificar la implementación de `IndexSynchronizer`, responsable de mantener sincronizados los documentos del sistema de archivos, el catálogo SQLite y el almacenamiento vectorial ChromaDB.

La sincronización debe ser incremental, respetar el alcance solicitado y permitir recuperarse de errores e interrupciones sin perder información ni generar inconsistencias.

## 1. Alcance

Planificar la implementación de `index_synchronizer.py` y la clase `IndexSynchronizer`, respetando los contratos definidos en la especificación:

- `__init__(model, chunk_size, chunk_overlap)`
- `synchronize(path, recursive, max_depth, extensions)`
- `reindex(path, recursive, max_depth, extensions)`

No implementar todavía la búsqueda semántica ni la CLI funcional.

## 2. Integración con componentes existentes

Revisar los contratos reales implementados durante los Planes 0001 a 0004.

Reutilizar:

- `Config`
- `FileSystem`
- `FileModel`
- `ChunkModel`
- `MetadataModel`
- `FileCatalog`
- `ScanRegistry`
- `IndexMetadata`
- `SyncHistory`
- `DatabaseConnection`
- `DocumentProcessor`
- `TextChunker`
- `EmbeddingModel`
- `VectorStore`

No duplicar responsabilidades ni acceder directamente a SQLite, ChromaDB o librerías de procesamiento documental.

Identificar cualquier incompatibilidad entre los contratos existentes antes de proponer modificaciones.

## 3. Sincronización incremental

Planificar el siguiente comportamiento:

1. Resolver el directorio solicitado mediante `FileSystem`.
2. Determinar el alcance según carpeta, profundidad y extensiones.
3. Registrar el inicio de la sincronización.
4. Recorrer los archivos admitidos.
5. Identificar documentos nuevos, modificados y sin cambios.
6. Comparar tamaño y fecha de modificación antes de calcular hashes.
7. Evitar regenerar embeddings cuando el contenido no cambió.
8. Extraer, limpiar y dividir documentos nuevos o modificados.
9. Aplicar la validación token-aware antes de generar embeddings.
10. Generar embeddings por lotes.
11. Actualizar ChromaDB y SQLite.
12. Detectar archivos eliminados dentro del alcance examinado.
13. Registrar el resultado de la sincronización.

Respetar la política de reintentos definida para archivos `skipped` y `error`.

## 4. Consistencia entre SQLite y ChromaDB

Este es un requisito prioritario.

Analizar cómo garantizar la consistencia cuando:

- Un documento cambia.
- Se eliminan sus chunks anteriores.
- Se almacenan nuevos chunks.
- Se actualiza su registro en SQLite.
- Ocurre una excepción o interrupción entre esas operaciones.

El plan debe proponer una estrategia concreta de recuperación.

Considerar especialmente:

- Escrituras parciales por lotes.
- Interrupciones durante la generación de embeddings.
- Fallos durante operaciones ChromaDB.
- Fallos durante operaciones SQLite.
- Documentos que quedaron parcialmente indexados.
- Reejecución después de un cierre inesperado.
- Evitar chunks duplicados o mezclados entre versiones.

No asumir que SQLite y ChromaDB comparten una transacción atómica.

No agregar mecanismos complejos de persistencia o coordinación sin justificar su necesidad.

## 5. Sincronización entre diferentes directorios

El sistema utiliza almacenamiento centralizado por modelo.

Planificar y verificar este escenario:

1. Sincronizar una carpeta A.
2. Sincronizar una carpeta B diferente.
3. Volver a sincronizar A sin modificaciones.

Resultados esperados:

- Los documentos de A permanecen indexados al sincronizar B.
- Los documentos de B permanecen indexados al regresar a A.
- La segunda sincronización de A no regenera embeddings innecesariamente.
- No se crean bases de datos dentro de A ni B.
- Los recorridos superpuestos no generan documentos duplicados.

## 6. Detección segura de archivos eliminados

Utilizar `ScanRegistry` y el resultado estructurado de `FileSystem`.

Contemplar:

- Directorio raíz.
- Profundidad máxima.
- Filtros por extensión.
- Archivos fuera del alcance.
- Directorios inaccesibles.
- Recorridos incompletos.
- Rutas que comparten prefijos.
- Diferentes directorios sincronizados previamente.

Los archivos deben considerarse eliminados únicamente cuando el recorrido correspondiente haya terminado correctamente.

Una exploración incompleta no debe provocar eliminaciones accidentales.

## 7. Reconstrucción del índice

Planificar el comportamiento de `reindex()`.

Analizar y resolver explícitamente:

- Si reconstruye toda la colección del modelo o únicamente los documentos del alcance solicitado.
- Cómo se coordinan `VectorStore.clear()` y `FileCatalog.delete_all()`.
- Qué ocurre cuando cambia `chunk_size` o `chunk_overlap`.
- Cómo se evita perder documentos previamente indexados de otras carpetas.
- Cómo se recupera una reconstrucción interrumpida.

No modificar la semántica de `--reindex` sin identificar las implicaciones sobre la especificación existente.

## 8. Errores y estados de archivos

Contemplar los estados definidos:

- `ok`
- `skipped`
- `error`

Y sus motivos:

- `no_text`
- `empty`
- `too_large`
- `garbled`
- `encrypted`
- `corrupt`
- `locked`
- `unexpected`

Planificar:

- Clasificación de errores.
- Política de reintentos.
- Registro de información diagnóstica.
- Continuación segura con otros documentos.
- Tratamiento de documentos sin texto útil.
- Registro correcto de `chunk_count`.
- Actualización de `indexed_at`.
- Conservación de información consistente entre ejecuciones.

## 9. Ejecuciones simultáneas

Analizar el mecanismo mínimo necesario para evitar que dos sincronizaciones modifiquen simultáneamente el mismo índice.

Contemplar:

- Bloqueo de escritura por modelo.
- Liberación del bloqueo al finalizar.
- Recuperación después de una interrupción.
- Evitar bloqueos permanentes.
- No bloquear innecesariamente índices de modelos diferentes.

Identificar si el mecanismo requiere una dependencia adicional y justificarla.

## 10. Pruebas automatizadas

Planificar pruebas con `pytest` que utilicen directorios temporales, SQLite y ChromaDB aislados.

Incluir obligatoriamente:

- Primera indexación.
- Segunda ejecución sin modificaciones.
- Incorporación de un documento.
- Modificación de contenido.
- Cambio de `mtime` sin cambio de hash.
- Eliminación de un documento.
- Renombrado de un documento.
- Sincronización entre carpetas A y B.
- Recorridos superpuestos.
- Filtros por extensión y profundidad.
- Recorridos incompletos.
- Documentos vacíos, corruptos y bloqueados.
- Reconstrucción del índice.
- Cambio de configuración de chunking.
- Interrupción durante la escritura de chunks.
- Recuperación después de una interrupción.
- Ejecuciones simultáneas.

Cada caso debe especificar:

1. Identificador.
2. Archivos utilizados.
3. Contenido exacto de los archivos.
4. Estado inicial del catálogo y del índice.
5. Operación ejecutada.
6. Fallo simulado, cuando corresponda.
7. Resultado esperado.
8. Aserciones concretas.

No utilizar descripciones ambiguas como «modificar un archivo» sin indicar exactamente qué contenido se reemplaza.

Utilizar exclusivamente `intfloat/multilingual-e5-small` para las pruebas con embeddings reales.

No modificar las pruebas de aceptación existentes para hacerlas pasar.

## 11. Instrucciones

1. Leé completamente `.github/copilot-instructions.md` y `spec/Semantic Search.md`.
2. Revisá los planes y componentes implementados durante las etapas 0001 a 0004.
3. Registrá esta solicitud en `.github/prompts/prompt-0005-synchronization.prompt.md`, conservando el texto original.
4. Analizá los requerimientos y contratos correspondientes.
5. Identificá dependencias, incompatibilidades y riesgos técnicos.
6. Generá `plan/plan-0005-synchronization.md`.

El plan debe incluir:

- Objetivo y alcance.
- Referencias a la especificación.
- Archivos y componentes involucrados.
- Estrategia de sincronización incremental.
- Estrategia de consistencia y recuperación.
- Política de reconstrucción.
- Manejo de errores y estados.
- Control de concurrencia.
- Secuencia de implementación.
- Pruebas y criterios de aceptación.
- Riesgos y decisiones pendientes.
- Exclusiones explícitas.

## Restricciones

- No generes código Python.
- No implementes funcionalidades.
- No instales dependencias.
- No descargues modelos.
- No ejecutes pruebas.
- No modifiques archivos existentes.
- No modifiques la especificación ni el README.
- No avances a la implementación.

Creá únicamente los dos documentos solicitados.

Al finalizar, presentá un resumen del plan e identificá las decisiones que requieren mi aprobación.

Esperá mi autorización antes de implementar.
