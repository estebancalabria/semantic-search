# Plan 0008 — Validación integral y cierre del proyecto Semantic Search

## Estado

**Decisiones D1–D9 aprobadas; implementación pendiente de autorización.** Este documento planifica la validación integral, pero no autoriza todavía modificar código, añadir pruebas, instalar dependencias, ejecutar pruebas, descargar modelos, realizar operaciones Git de escritura ni publicar el paquete.

Prompt registrado: [prompt-0008-integral-validation.prompt.md](../.github/prompts/prompt-0008-integral-validation.prompt.md)

## 1. Objetivo y alcance

### Objetivo

Determinar, mediante evidencia reproducible, si la implementación resultante de los Planes 0001 a 0007:

- satisface los requisitos funcionales, técnicos y no funcionales de la especificación;
- integra correctamente los componentes de archivos, procesamiento documental, catálogo, embeddings, almacenamiento vectorial, sincronización, búsqueda y CLI;
- funciona de extremo a extremo mediante el comando `semantic-search`;
- preserva el índice y mantiene coherencia entre SQLite y ChromaDB;
- maneja errores y límites sin pérdida ni inconsistencia;
- ofrece un comportamiento de rendimiento y uso de recursos suficiente y verificable;
- puede preparar una prueba manual final para el usuario;
- permite identificar de forma objetiva los defectos, riesgos o decisiones que impidan declarar el desarrollo finalizado.

### Alcance incluido

1. Verificar los requisitos RF-01 a RF-21, RNF-01 a RNF-09 y RT-01 a RT-30.
2. Contrastar la implementación con los casos y los datos exactos definidos en la especificación.
3. Ejecutar, únicamente después de aprobar este plan:
   - las pruebas existentes;
   - pruebas adicionales que aporten evidencia necesaria para vacíos de verificación;
   - pruebas de integración real con el modelo predeterminado;
   - pruebas de extremo a extremo mediante la CLI instalada;
   - pruebas de persistencia, recuperación, sincronización y reconstrucción;
   - mediciones descriptivas de rendimiento, calidad y consumo de recursos.
4. Mantener todo almacenamiento, documento y modelo utilizado en pruebas dentro de ubicaciones temporales o controladas.
5. Preparar, al finalizar la validación automatizada, los comandos e instrucciones de una prueba manual que será ejecutada posteriormente por el usuario sobre un directorio separado con archivos PDF.
6. Clasificar cualquier falla encontrada sin convertir silenciosamente un requisito incumplido en una expectativa ajustada.
7. Aplicar únicamente correcciones mínimas de defectos confirmados y directamente relacionados con requisitos existentes. No modificar contratos ni incorporar funcionalidades nuevas.
8. Evaluar la preparación para la prueba manual sin publicarla en PyPI.
9. La ejecución automatizada exitosa no constituye por sí sola el cierre definitivo; este quedará condicionado al resultado de la prueba manual posterior y a la conformidad del usuario.

### Fuera de alcance

- Implementar funcionalidades nuevas.
- Modificar la especificación o relajar sus requisitos.
- Publicar el paquete en PyPI, TestPyPI u otro registro.
- Generar un ejecutable mediante PyInstaller.
- Añadir OCR, GUI, chatbot, LLM generativo, búsqueda híbrida, monitoreo en segundo plano, servicios externos o formatos nuevos.
- Cargar o probar modelos reales distintos de `intfloat/multilingual-e5-small`.
- Ejecutar la prueba manual final durante la implementación del Plan 0008.
- Crear el directorio PDF de prueba manual o ejecutar comandos contra él durante la implementación.
- Ejecutar commits, pushes, reescrituras o cualquier otra operación que modifique el historial de Git.
- Probar operativamente Linux o macOS en esta etapa.
- Afirmar el estado de las pruebas antes de ejecutarlas.
- Crear directorios de planificación adicionales, archivos de tareas o documentos de progreso no solicitados.

## 2. Estado actual del proyecto

### 2.1. Implementación observada

La inspección estática encuentra implementados los componentes previstos por los Planes 0001 a 0007:

| Área | Estado observado |
|---|---|
| Fundamentos | [app.py](../app.py), [config.py](../config.py), [file_system.py](../file_system.py) y el empaquetado de [pyproject.toml](../pyproject.toml) están presentes. |
| Modelos y catálogo | Los tres modelos y los cuatro componentes públicos de `catalog/` existen, con SQLite encapsulado en [catalog/_database_connection.py](../catalog/_database_connection.py). |
| Procesamiento documental | Existen extractores para PDF, DOCX, PPTX, Markdown y TXT, junto con limpieza, chunking e integración en [document_processing/document_processor.py](../document_processing/document_processor.py). |
| Embeddings y vectores | [embedding_model.py](../embedding_model.py) encapsula Sentence Transformers; [vector_store.py](../vector_store.py) encapsula ChromaDB. |
| Sincronización | [index_synchronizer.py](../index_synchronizer.py) implementa indexación incremental, reindexación, locking, diario y recuperación. |
| Búsqueda | [semantic_search.py](../semantic_search.py) selecciona alcance, recupera, agrupa, ordena y limita documentos. |
| CLI | [cli/commands.py](../cli/commands.py) integra los componentes y [cli/output.py](../cli/output.py) formatea salida, errores y advertencias. |

Se identifican 27 archivos `test_*.py` en `tests/`. La existencia de esas pruebas no se considera evidencia de aprobación: no se ejecutaron durante esta planificación.

### 2.2. Cobertura existente, observada sin ejecutar

La suite existente contiene:

- pruebas de configuración, rutas, recorrido, locking, diario y empaquetado;
- pruebas de modelos, SQLite, catálogo, historial y eliminación limitada al alcance;
- los cinco casos de aceptación nombrados por la especificación: DOC-001, DOC-002, CHK-001, SYN-001 y SEA-001;
- pruebas adicionales de PPTX, Markdown, TXT, limpieza, tokens, VectorStore, recuperación de interrupciones y CLI;
- pruebas reales con `intfloat/multilingual-e5-small` en embeddings, VectorStore, sincronización, búsqueda e integración mediante `CliRunner`;
- dobles deterministas para aislar lógica mecánica sin sustituir las pruebas semánticas reales.

En términos de planificación, `cubierto por prueba existente` significa que hay una aserción en el repositorio relacionada con el requisito. No significa que la prueba haya pasado en el entorno actual.

### 2.3. Vacíos conocidos de verificación

La inspección identifica estas áreas sin cobertura suficientemente integral:

1. **CLI instalada de extremo a extremo.** La prueba instalada verifica `--help`; la prueba semántica completa usa `CliRunner`, no el ejecutable de consola en un proceso y CWD externos.
2. **Cinco formatos en un único flujo CLI.** Se prueban los extractores por separado, pero no una carpeta con PDF, DOCX, PPTX, Markdown y TXT procesada por una única invocación.
3. **Errores documentales completos.** Hay pruebas para vacío, corrupción y bloqueo; faltan verificaciones integradas para PDF cifrado, PDF sin texto, archivo demasiado grande y contenido ilegible/clasificación `garbled`.
4. **Puntaje y ranking end-to-end.** SEA-001 valida los tres rankings obligatorios. No se ampliará por ahora el corpus ni se calcularán `Recall@5` o `MRR`; si estas métricas no se miden, no se afirmarán.
5. **Recursos.** No existen mediciones comparables de tiempo de indexación, memoria máxima, número de chunks ni espacio ocupado.
6. **Volumen.** La mayoría de las pruebas usa pocos archivos; no hay una prueba controlada de escala y progreso por lotes.
7. **Concurrencia entre procesos.** El locking se prueba dentro de un proceso y mediante objetos; falta comprobar la exclusión entre dos procesos reales del mismo modelo.
8. **Portabilidad de rutas.** Hay rutas con espacios y caracteres Unicode, pero no una prueba operativa con rutas UNC ni unidades de Windows distintas.
9. **Almacenamiento.** No hay prueba explícita de error de permisos de escritura, ubicación de caché del modelo ni recuperación ante almacenamiento no disponible.
10. **Modelo alternativo.** Se mantienen las pruebas existentes de aislamiento lógico de índices, pero no se cargará ningún modelo alternativo real.
11. **Integridad física de documentos.** Las pruebas de errores comprueban documentos originales, pero falta una comprobación integral de hash antes/después sobre los cinco formatos.
12. **Estado de control de versiones.** La inspección actual muestra los componentes de la aplicación como archivos no rastreados por Git. Esto no prueba una falla funcional, pero exige identificar y conservar el conjunto exacto validado sin modificar el historial.
13. **Trazabilidad documental.** Los encabezados de los Planes 0001 a 0007 continúan indicando estados pendientes pese a que el solicitante señala que fueron implementados. [README.md](../README.md) también mantiene el estado “en desarrollo”. Su actualización está autorizada únicamente después de una validación técnica satisfactoria y sin modificar la especificación.

### 2.4. Referencias relevantes de la especificación

La fuente principal es [spec/Semantic Search.md](../spec/Semantic%20Search.md). Se utilizarán como referencia:

| Área | Secciones |
|---|---|
| Funcionalidad visible | RF-01 a RF-21 y ejemplos de uso |
| Calidad y arquitectura | RNF-01 a RNF-09 |
| Instalación, rutas, persistencia e integridad | RT-01 a RT-30 |
| Modelo y chunking | Especificación técnica de embeddings, secciones 1 a 8 |
| Casos obligatorios | DOC-001, DOC-002, CHK-001, SYN-001 y SEA-001 |
| Reglas de prueba | Especificación de pruebas automatizadas, secciones 1 y 7 |
| Cierre funcional | Criterios generales de aceptación de la sección 10 |

### 2.5. Archivos y componentes involucrados

#### Evidencia que se revisará

- punto de entrada y empaquetado:
  - `app.py`;
  - `pyproject.toml`;
  - `cli/commands.py`;
  - `cli/output.py`;
- configuración y filesystem:
  - `config.py`;
  - `file_system.py`;
- datos y persistencia:
  - `models/`;
  - `catalog/`;
- procesamiento documental:
  - `document_processing/`;
- embeddings, vectores y coordinación:
  - `embedding_model.py`;
  - `vector_store.py`;
  - `index_synchronizer.py`;
  - `semantic_search.py`;
- cobertura automatizada:
  - todos los archivos de `tests/`.

#### Archivos que podrán modificarse durante una implementación aprobada

Solo si una brecha o un defecto confirmado lo exige:

- pruebas relacionadas dentro de `tests/`;
- el componente directamente responsable del incumplimiento;
- `pyproject.toml`, únicamente si una prueba demuestra que la declaración existente es insuficiente;
- documentación de estado de los Planes 0001–0007 y del README, únicamente después de una validación técnica satisfactoria.

No se permiten cambios a la especificación.

## 3. Matriz de trazabilidad entre requisitos y verificaciones

### Convención de cobertura

- **Existente:** ya hay una prueba relacionada, aún no ejecutada en esta etapa.
- **Parcial:** la prueba existente cubre solo una parte del requisito.
- **Adicional:** se necesita una prueba o verificación nueva.
- **Estática/manual:** se verifica por inspección de código, estructura o ejecución manual.

### 3.1. Requisitos funcionales

| ID | Verificación existente | Estado | Verificación propuesta |
|---|---|---|---|
| RF-01 | `test_packaging.py`, `test_cli_commands.py` | Parcial | Ejecutar el console script instalado, no solo `CliRunner`; consulta válida y ausente. |
| RF-02 | SEA-001 en `test_vector_store.py` y `test_semantic_search.py` | Existente | Ejecutar ambas pruebas reales y comprobar ausencia de coincidencia literal en el ranking. |
| RF-03 | CWD, `--path` y preflight en pruebas unitarias | Parcial | Ejecutar el comando instalado desde dos CWD externos con rutas relativas y absolutas. |
| RF-04 | FileSystem, SemanticSearch y CLI cubren recursividad y profundidad | Existente | Escenario CLI con raíz, nivel 1, nivel 2 y `max_depth` prevaleciendo sobre `--recursive`. |
| RF-05 | Pruebas de `--type` y filtros internos | Existente | Un flujo CLI con repetición, CSV y carpeta que contenga todos los formatos. |
| RF-06 | Configuración compartida y almacenamiento separado por nombre de modelo | Parcial | Confirmar índices aislados para dos identificadores sin cargar un segundo modelo real. |
| RF-07 | Integración real `CliRunner -> synchronizer -> search` | Parcial | Capturar el estado antes/después de una invocación del ejecutable instalado. |
| RF-08 | SYN-001 a SYN-005 y pruebas reales | Existente | Repetir la secuencia nueva/sin cambio/modificado y verificar llamadas de embedding. |
| RF-09 | SYN-005 y actualización de solo atributos | Existente | Confirmar hash, chunks, vectores e historial invariantes tras cambiar únicamente `mtime`. |
| RF-10 | CHK-001, token-aware splitting y configuración | Existente | Medir tamaño, overlap, conteo de chunks y límite de tokens sobre los cinco formatos. |
| RF-11 | Reapertura de catálogo/ChromaDB y segunda instancia de búsqueda | Existente | Detener procesos, crear nuevas instancias y ejecutar búsqueda rápida sin reconstrucción. |
| RF-12 | SYN-013, SYN-014 y reindex CLI | Existente | Confirmar reconstrucción total por modelo, conservación de otras carpetas y metadatos finales. |
| RF-13 | Pruebas `--fast` de CLI y persistencia | Existente | Probar CLI instalada sin inspección física: documento modificado/eliminado tras la sincronización. |
| RF-14 | Búsqueda y CLI validan `[0,1]`; frontera inclusiva | Existente | Caso CLI con umbral que incluya exactamente el resultado límite y otro que descarte resultados. |
| RF-15 | Ranking agrupa por documento antes de limitar | Existente | Documento con varios chunks y tres documentos; `--top 2` mediante CLI instalada. |
| RF-16 | `test_cli_output.py` valida ruta, score, fragmento y origen | Existente | Confirmar salida real para PDF, DOCX, PPTX, Markdown y TXT. |
| RF-17 | Vacío y error `no_text` parcial; archivo de 0 bytes | Parcial | Añadir PDF sin texto y contenido limpiado a vacío; comprobar que los demás continúan. |
| RF-18 | Corrupto y bloqueado con continuación | Parcial | Añadir cifrado, `too_large`, `garbled`, errores de almacenamiento y diagnóstico sin traza. |
| RF-19 | Eliminación, alcance, prefijos y recorridos incompletos | Existente | Escenario CLI: borrar dentro del alcance, conservar otra carpeta y preservar ante fallo de recorrido. |
| RF-20 | `SyncHistory` prueba inicio, fin y cuatro contadores | Existente | Validar historial de flujo real, incluyendo corrida incompleta e historial por modelo. |
| RF-21 | Prueba `--help` de Typer y console script | Existente | Ejecutar el comando instalado y comparar todas las opciones con la especificación. |

### 3.2. Requisitos no funcionales

| ID | Verificación existente | Estado | Verificación propuesta |
|---|---|---|---|
| RNF-01 | Los componentes y pruebas de modelo son locales | Parcial | Ejecutar el flujo en una sesión ya provista del modelo; registrar cualquier descarga inicial y fallo sin red. |
| RNF-02 | Reaperturas de SQLite, ChromaDB y búsqueda | Existente | Reinicio de proceso entre indexación y búsqueda; verificar que no se pierde contenido. |
| RNF-03 | Batch encoding y no reproceso sin cambios | Parcial | Medir indexación inicial, segunda sin cambios y lote de archivos; confirmar cero embeddings nuevos. |
| RNF-04 | Separación por documento y lote de 32 observada en código | Adicional | Medir RSS máximo y validar que no escala por carga simultánea de todos los documentos. |
| RNF-05 | Estructura modular y pruebas por componente | Existente | Auditoría estática de responsabilidades, importaciones y llamadas públicas. |
| RNF-06 | Pruebas de los límites y contratos encapsulados | Parcial | Búsqueda de acceso directo a SQLite/ChromaDB/filesystem fuera de las capas responsables. |
| RNF-07 | Fallos por documento, diario y recuperación SYN-015 a SYN-020 | Existente | Fallos en documento, SQLite, ChromaDB y reconstrucción; verificar estado observable. |
| RNF-08 | Diseño de procesadores y selección por extensión | Parcial | Verificar que se pueda localizar el registro de formatos sin tocar sincronización o búsqueda; no añadir formato. |
| RNF-09 | Búsqueda básica de CLI y valores predeterminados | Existente | Ejecución automatizada instalada con solo consulta y `--path`, sin configuración adicional. |

### 3.3. Requisitos técnicos

| ID | Verificación existente | Estado | Verificación propuesta |
|---|---|---|---|
| RT-01 | `pyproject.toml` y `test_packaging.py` | Existente | Instalar de manera aislada según el entorno aprobado y confirmar el console script. |
| RT-02 | `--help` instalado desde otro CWD | Parcial | Ejecutar búsqueda completa desde CWD externo, no solo ayuda. |
| RT-03 | `app.py` mínimo inspeccionado | Existente | Verificar importaciones y delegación única mediante revisión estática. |
| RT-04 | Prueba de CWD y defaults de CLI | Parcial | Ejecutar dos búsquedas desde CWD distintos usando la omisión de `--path`. |
| RT-05 | Resolución y hash con rutas absolutas | Existente | Repetir la misma ruta relativa/absoluta entre ejecuciones y comprobar una sola identidad. |
| RT-06 | Espacios, acentos/ñ y normalización | Parcial | Verificar UNC y unidades distintas si el entorno Windows lo permite; en otro caso registrar la limitación sin bloquear el cierre. |
| RT-07 | Symlinks no seguidos en FileSystem | Existente | Probar enlace raíz, archivo, directorio y duplicidad de recorrido. |
| RT-08 | Config y pruebas temporales; exclusión de storage | Existente | Confirmar que no se crean DB en las carpetas examinadas. |
| RT-09 | Reapertura y rutas independientes de instalación | Parcial | Dos procesos/CWD distintos con el mismo storage; verificar inventario persistente. |
| RT-10 | Índices aislados por nombre en catálogo/VectorStore | Parcial | Prueba integrada de aislamiento por identificador sin cargar un modelo alternativo real. |
| RT-11 | Modelo real cargado en varias suites | Parcial | Medir segundo arranque, comprobar caché reutilizada y simular modelo/caché no disponible. |
| RT-12 | SYN-008 conserva A y B en el mismo índice | Existente | Ejecutar vía CLI dos carpetas dispares y luego `--fast`. |
| RT-13 | Primera sincronización y CLI normal | Existente | Carpeta nueva con los cinco formatos y búsqueda posterior. |
| RT-14 | SYN nueva/modificada/eliminada/sin cambio | Existente | Repetir secuencia mediante pruebas automatizadas; la prueba manual posterior será definida solo como instrucciones. |
| RT-15 | Filtro por carpeta, profundidad y formato | Existente | Verificar que un barrido filtrado no modifica documentos excluidos. |
| RT-16 | Recorrido incompleto y bloqueo de eliminaciones | Existente | Repetir con permisos denegados y fallo entre subcarpetas. |
| RT-17 | Recorridos superpuestos y paths normalizados | Existente | Probar carpeta padre e hija sin regenerar ni duplicar chunks. |
| RT-18 | Conteos y diario; caso de conteos iguales | Existente | Fallar en cada frontera crítica y verificar que no queda `ok`/vector incorrecto. |
| RT-19 | Recuperaciones SYN-015 a SYN-020 | Existente | Reiniciar el sincronizador y el proceso para forzar recuperación persistente. |
| RT-20 | Lock en hilo/proceso actual y por modelo | Parcial | Añadir prueba con dos procesos reales del mismo modelo y dos modelos. |
| RT-21 | Bloqueo, reintento y recorrido incompleto | Parcial | Verificar que archivo bloqueado se reintenta y que una ausencia temporal no es eliminación. |
| RT-22 | Exclusión del storage interno | Parcial | Añadir caché de modelo dentro del alcance y archivos temporales; confirmar exclusión o documentar limitación. |
| RT-23 | DDL y errores de archivo, sin permisos de storage | Adicional | Ejecutar con raíz de almacenamiento no escribible y verificar diagnóstico sin DB alternativa. |
| RT-24 | Sin escrituras de documento en los procesadores | Parcial | Registrar tamaño, hash y timestamp antes/después para los cinco formatos y una falla. |
| RT-25 | Valores de Config centralizados | Existente | Auditoría para detectar duplicados incompatibles de defaults en componentes. |
| RT-26 | Clases y pruebas de límites tecnológicos | Parcial | Auditoría de importaciones: SQLite solo en `catalog/`, ChromaDB solo en `vector_store.py`. |
| RT-27 | Reindex por configuración y modelo aislado | Existente | Cambiar chunk size/overlap en Config de prueba y preservar índices de otros modelos. |
| RT-28 | Historial, advertencia y clasificación | Existente | Comprobar `runs`, mensaje agregado en stderr y detalle persistido sin fuga interna. |
| RT-29 | Console script declarado | Existente | Verificar paquete e invocación instalada desde un CWD externo. |
| RT-30 | Ningún ejecutable independiente usado | Estática | Confirmar que el plan y las verificaciones no añaden PyInstaller ni suponen `.exe` propio. |

## 4. Escenarios de prueba propuestos

### 4.1. Baseline automatizada

| Escenario | Propósito | Datos |
|---|---|---|
| VAL-001 | Ejecutar todas las pruebas existentes sin modificar expectativas | Suite completa de `tests/` |
| VAL-002 | Confirmar los cinco casos obligatorios de la especificación | DOC-001, DOC-002, CHK-001, SYN-001, SEA-001 |
| VAL-003 | Separar fallas de código, entorno, dependencias y modelo | Resultado de cada prueba con ID y traza controlada |
| VAL-004 | Repetir pruebas críticas | Segunda ejecución de persistencia, no reproceso, `--fast` y búsqueda real |

Ninguna prueba contará como aprobada solo por estar presente en el repositorio.

### 4.2. Procesamiento e indexación de los cinco formatos

Crear una carpeta temporal con un documento de cada formato:

- PDF exacto de DOC-001;
- DOCX exacto de DOC-002;
- PPTX con textos definidos por el Plan 0003;
- Markdown con las dos secciones definidas por el Plan 0003;
- TXT con contenido UTF-8 de las pruebas existentes.

Verificaciones:

1. una sola sincronización registra los cinco;
2. cada registro `ok` tiene hash y chunks;
3. los chunks conservan página, diapositiva o sección cuando corresponde;
4. no se modifica ningún documento original;
5. cada conteo de catálogo coincide con ChromaDB;
6. no se crea SQLite ni ChromaDB dentro de la carpeta;
7. una segunda sincronización no genera embeddings;
8. se recuperan al menos los tres resultados previstos por SEA-001.

### 4.3. Ciclo incremental mediante CLI

1. Ejecutar una búsqueda normal.
2. Confirmar que indexa los archivos nuevos.
3. Ejecutar otra vez y registrar `files_indexed = 0`.
4. Cambiar únicamente `mtime` de un archivo.
5. Confirmar que no se regeneran embeddings.
6. Cambiar realmente el contenido.
7. Confirmar reemplazo completo del vector anterior.
8. Añadir un documento.
9. Borrar un documento dentro del alcance.
10. Sincronizar una segunda carpeta y comprobar que los documentos previos se conservan.
11. Ejecutar `--fast` después de una modificación física no sincronizada.
12. Ejecutar `--reindex` y comprobar la persistencia de documentos fuera del CWD.

### 4.4. Errores y casos límite

| Escenario | Resultado esperado |
|---|---|
| TXT vacío | `skipped/empty`, cero chunks, continúan los demás |
| PDF solo imagen o sin texto | `skipped/no_text`, sin OCR |
| PDF cifrado | `error/encrypted` o clasificación específica demostrada |
| PDF/DOCX/PPTX corrupto | `error/corrupt`, continuación segura |
| Archivo bloqueado | `error/locked` y reintento en la siguiente corrida |
| Bytes de TXT ambiguos | `skipped/garbled`, sin reemplazo destructivo |
| Archivo mayor al máximo configurado | `skipped/too_large`, sin extracción ni embeddings |
| Lectura del directorio incompleta | No eliminar candidatos ausentes de `seen` |
| Fallo entre lotes ChromaDB | Diario persistente y recuperación al reiniciar |
| Fallo después de ChromaDB y antes de SQLite | Recuperación aunque los conteos coincidan |
| Reconstrucción interrumpida | Conservar inventario global y reconstruir |
| Storage no escribible | Error operativo explícito, sin fallback en carpeta protegida |
| Modelo no disponible | Error operativo claro, no lista vacía |
| Consulta de más de 512 tokens | Error explícito, sin truncamiento |

### 4.5. Extremo a extremo con la CLI instalada

La invocación se realizará mediante el ejecutable registrado, desde un directorio externo al repositorio:

1. `--help`.
2. Búsqueda mínima con consulta, `--path` relativo.
3. `--recursive`.
4. `--max-depth` prevaleciendo sobre `--recursive`.
5. `--type` repetido y separado por comas.
6. `--model` predeterminado explícito.
7. `--min-score`.
8. `--top`.
9. `--fast`.
10. `--reindex`.
11. conflicto `--fast --reindex`.
12. ruta inexistente y ruta que identifica un archivo.
13. ausencia de resultados.
14. `Ctrl+C` o interrupción controlada, si puede generarse de forma estable.
15. salida con página, diapositiva, sección y fragmentos completos.

Los flujos de error deben comprobar stdout, stderr y código de salida.

### 4.6. Preparación de la prueba manual posterior

La implementación de Plan 0008 no ejecutará la prueba manual. Al finalizar la validación automatizada, preparará en el resultado final una lista de comandos e instrucciones para que el usuario ejecute después una prueba en un directorio separado que contenga archivos PDF.

Las instrucciones cubrirán:

1. selección de un directorio separado con PDF;
2. registro de hashes antes y después;
3. primera búsqueda normal;
4. segunda búsqueda sin cambios;
5. búsqueda rápida;
6. modificación, renombre o eliminación controlada de un PDF del conjunto de prueba;
7. reindexación;
8. comprobación de ruta, puntaje, fragmentos y página;
9. comprobación de ausencia de cambios en los documentos originales;
10. recopilación de códigos de salida, stdout, stderr y cualquier limitación observada.

El cierre definitivo permanecerá pendiente del resultado de esta prueba manual y de la conformidad expresa del usuario.

## 5. Estrategia de validación funcional y técnica

### 5.1. Fase A — Línea base

1. Confirmar el estado del worktree e identificar el conjunto exacto de archivos que se validará, sin realizar commits, pushes ni otras modificaciones del historial.
2. Registrar versión de Python, plataforma, SQLite, dependencias instaladas y disponibilidad del modelo, sin instalar dependencias en esta etapa.
3. Ejecutar la suite focalizada por capas y luego la suite completa en Windows.
4. Registrar cada caso como `PASS`, `FAIL`, `ERROR` o `NO EJECUTADO`.
5. No alterar expectativas, saltar pruebas ni marcar como aprobada una prueba no ejecutada.

### 5.2. Fase B — Trazabilidad y auditoría estática

1. Recorrer la matriz RF/RNF/RT.
2. Asociar cada fila con:
   - una prueba automatizada;
   - una verificación manual;
   - una inspección estática;
   - o una combinación.
3. Buscar accesos a SQLite fuera de `catalog/`.
4. Buscar accesos a ChromaDB fuera de `vector_store.py`.
5. Buscar Sentence Transformers fuera de `embedding_model.py`.
6. Confirmar que `app.py` solo delega.
7. Confirmar que los defaults están centralizados en `Config`.
8. Verificar que las rutas originales no se modifican.
9. Revisar estáticamente la compatibilidad prevista con Linux/macOS y registrar que no fue probada operativamente en esta etapa.

### 5.3. Fase C — Integración por capas

1. Procesamiento de los cinco formatos.
2. Generación y validación de embeddings reales.
3. Persistencia SQLite/ChromaDB.
4. Sincronización incremental y recuperación.
5. Búsqueda semántica y ranking.
6. Orquestación y presentación CLI.

Cada fase debe usar el resultado real de la anterior; no se reemplazarán componentes por dobles en la prueba integral.

### 5.4. Fase D — Pruebas adicionales

Solo crear pruebas que fallen si falta una verificación:

- errores integrados no cubiertos;
- permisos de storage;
- ruta UNC/unidad únicamente si el entorno Windows lo permite;
- locking entre procesos;
- console script instalado completo;
- corpus de los cinco formatos;
- memoria, tiempo y tamaño;
- reejecución y compatibilidad Windows.

Las pruebas conservarán datos exactos cuando la especificación los proporcione. No se incorporarán corpus ampliados ni pruebas exploratorias que no aporten evidencia necesaria para los requisitos.

### 5.5. Fase E — Rendimiento y consumo de recursos

Capturar, en una única configuración documentada:

- plataforma, CPU, RAM y Python;
- versión y disponibilidad del modelo;
- cantidad y tamaño de documentos;
- tiempo de carga inicial;
- tiempo de primera indexación;
- tiempo de segunda sincronización;
- cantidad de embeddings generados;
- cantidad de chunks;
- memoria RSS máxima del proceso;
- tamaño de SQLite;
- tamaño de ChromaDB;
- tiempo de búsqueda fría y rápida;
- tiempo de reindexación.

Comparaciones mínimas:

1. la segunda sincronización sin cambios debe producir cero embeddings nuevos;
2. el procesamiento debe trabajar por documento/lote, sin cargar el corpus completo como unidad;
3. `--fast` no debe recorrer ni modificar documentos;
4. reindexar un modelo no debe afectar otro;
5. los fallos de la medición no deben clasificarse como fallos funcionales ni ocultarse.

La especificación no define límites absolutos de segundos, memoria o almacenamiento. Estos valores se registrarán de forma descriptiva y no se convertirán en umbrales bloqueantes inventados. Los criterios funcionales obligatorios se mantienen como bloqueantes.

### 5.6. Fase F — Calidad de recuperación

Usar exclusivamente las tres consultas exactas de SEA-001 como conjunto obligatorio de calidad:

1. verificar el documento esperado en la primera posición;
2. comprobar unicidad de documentos, orden descendente, ruta y fragmentos;
3. registrar puntajes como observaciones, sin tratarlos como probabilidades;
4. ejecutar con `intfloat/multilingual-e5-small` y la configuración inicial 1000/150;
5. no preparar el corpus ampliado de aproximadamente 20 consultas;
6. no calcular ni afirmar Recall@5/MRR en esta etapa;
7. no cambiar chunk size, overlap o modelo para optimizar resultados.

### 5.7. Fase G — Triage y cierre

Cada defecto encontrado se registrará, al menos en el informe final de ejecución, con:

- ID;
- requisito incumplido;
- evidencia;
- severidad;
- reproducibilidad;
- componente responsable;
- impacto sobre el cierre;
- decisión propuesta.

Clasificación:

- **Bloqueante:** impide un requisito, criterio general de aceptación o integridad de datos.
- **Alta:** causa pérdida funcional frecuente o manejo de error inseguro.
- **Media:** limita un caso concreto no esencial al flujo principal.
- **Limitación aceptada:** resultado documentado que no contradice la especificación.

No se degradará la severidad para cerrar el plan.

## 6. Criterios de aceptación

### 6.1. Criterios bloqueantes

Plan 0008 podrá declarar la validación automatizada satisfactoria solamente si:

1. todas las pruebas de la especificación DOC-001, DOC-002, CHK-001, SYN-001 y SEA-001 pasan;
2. todas las pruebas existentes se ejecutan y pasan, o sus fallas están resueltas sin cambiar expectativas;
3. toda fila de la matriz RF/RNF/RT tiene evidencia ejecutada o una decisión explícita de no aplicabilidad;
4. los cinco formatos completan una indexación y una búsqueda reales;
5. segunda sincronización sin cambios produce `files_indexed = 0` y ningún embedding nuevo;
6. contenido modificado reemplaza la versión anterior sin chunks residuales;
7. borrado, recorrido incompleto y filtros no eliminan documentos fuera del alcance;
8. `--fast` no inspecciona ni sincroniza físicamente;
9. `--reindex` reconstruye la colección del modelo conservando el inventario global;
10. un proceso reiniciado recupera diarios pendientes y no conserva estados incoherentes;
11. SQLite y ChromaDB mantienen conteos coherentes al final de operaciones completas;
12. el CLI instalado funciona desde un CWD externo;
13. los códigos 0, 1, 2 y 130 se validan cuando corresponde;
14. salida, stderr, puntajes y procedencia coinciden con el contrato;
15. los hashes de documentos originales permanecen iguales antes y después;
16. no existen defectos bloqueantes o altos abiertos;
17. la medición descriptiva de recursos completa sin caída ni evidencia de carga simultánea del corpus completo;
18. no se crean bases en carpetas examinadas ni se alteran índices de otros modelos;
19. `app.py`, la modularidad y la encapsulación tecnológica se preservan;
20. la validación real se realiza únicamente con `intfloat/multilingual-e5-small`;
21. el proyecto no se publica ni depende de publicación para aprobarse;
22. el conjunto exacto validado queda identificado y conservado sin commits, pushes ni cambios del historial;
23. no quedan verificaciones necesarias omitidas por falta de Windows, permisos o errores de entorno;
24. se han preparado comandos e instrucciones para la prueba manual posterior, sin ejecutarlos dentro del Plan 0008.

Una validación automatizada satisfactoria autoriza recomendar la ejecución de la prueba manual. El cierre definitivo no se recomendará hasta recibir su resultado y la conformidad del usuario.

### 6.2. Aceptación funcional

- Búsqueda básica con solo consulta y ruta predeterminada.
- Alcance, profundidad, formatos, modelo, score, top, fast y reindex.
- Resultados agrupados por archivo, ordenados, con fragmentos y procedencia.
- Errores individuales no interrumpen otros documentos.
- Errores globales no se presentan como ausencia de resultados.
- Persistencia entre procesos.
- Modelos separados.

### 6.3. Aceptación técnica

- No hay acceso directo a SQLite, ChromaDB o sistema de archivos fuera de las capas aprobadas.
- No hay truncamiento silencioso de chunks.
- No se mezclan configuraciones ni versiones.
- Locking y diario evitan escrituras incompatibles y permiten recuperación.
- Los defaults y versiones de dependencias son coherentes con `pyproject.toml`.
- La instalación mantiene el console script.

### 6.4. Criterio de “preparado para prueba manual”

El proyecto está preparado para entregar al usuario la prueba manual cuando:

- la baseline está verde;
- las pruebas adicionales aprobadas están verdes;
- no queda un bloqueo conocido;
- el conjunto de datos manual, comandos y verificaciones está definido;
- el almacenamiento de prueba está aislado;
- se puede repetir el flujo desde otra sesión sin reconstrucción innecesaria;
- las mediciones descriptivas están registradas;
- las limitaciones de plataforma, UNC o unidades especiales están documentadas;
- los comandos e instrucciones manuales están incluidos en el informe de validación automatizada.

## 7. Riesgos y limitaciones

| Riesgo | Impacto | Tratamiento propuesto |
|---|---|---|
| La suite no se ejecutó durante esta planificación | No existe evidencia real de estado | Ejecutar únicamente después de aprobación y reportar cada resultado |
| Requiere descargar/cargar el modelo real | Primera ejecución lenta o dependiente de caché/red | Validar caché y distinguir error ambiental de defecto |
| Pruebas reales de embeddings pueden ser sensibles al modelo | Ranking variable entre versiones no fijadas | Conservar la versión declarada y no cambiar expectativas para forzar PASS |
| `file_paths` grandes pueden exceder límites de ChromaDB | Recuperación exacta puede fallar a escala | Medir un corpus volumétrico y detenerse si el motor limita filtros |
| Recuperación exacta consume más memoria | Mayor presión en índices grandes | Medir RSS; no inventar una estrategia de optimización no aprobada |
| No hay umbral absoluto de rendimiento | No se puede convertir segundos o MB en PASS/FAIL objetivo | Registrar métricas descriptivas y conservar los criterios funcionales como bloqueantes |
| Locking solo verificado intra-proceso | Dos procesos podrían competir | Añadir prueba de procesos reales |
| Rutas UNC/unidades distintas no están cubiertas | Posible fallo Windows específico | Verificar si el entorno lo permite; registrar la limitación sin bloquear |
| Caché interna/modelo no se excluye por prueba explícita | Podría indexarse si entra en el alcance | Validar ubicación y política, sin crear exclusiones nuevas sin necesidad |
| Falla de permisos de storage no cubierta | La herramienta podría degradar o elegir ubicación no permitida | Probar storage no escribible |
| PDFs cifrados o sin texto no cubiertos integralmente | Estado o continuidad podría diferir | Añadir documentos y verificar motivo |
| Documentos de Planes 0001–0007 conservan estados “Pendiente” | Trazabilidad documental contradictoria | Actualizarlos solo después de una validación técnica satisfactoria |
| README sigue en desarrollo | Estado externo puede no reflejar la validación satisfactoria | Actualizarlo únicamente después de una validación técnica satisfactoria |
| Código no rastreado por Git | Riesgo de perder el conjunto validado | Identificar y conservar el baseline sin commits, pushes ni cambios del historial |
| Python y dependencias instaladas pueden diferir | Resultados no reproducibles | Capturar versión y entorno de cada ejecución |
| Pruebas de CPU/GPU pueden variar | Tiempos no comparables | Registrar hardware y dispositivo real; no comparar entre entornos sin normalizar |

## 8. Decisiones aprobadas

1. **Alcance de reparación de defectos.**
   - Aprobada la opción A.
   - Se permiten correcciones mínimas de defectos confirmados y directamente relacionadas con requisitos existentes.
   - No se modificarán contratos ni se incorporarán funcionalidades nuevas.
   - Si la corrección necesaria excede ese límite, se detendrá la ejecución y se solicitará una nueva decisión.

2. **Umbrales de rendimiento y calidad.**
   - Se medirán de forma descriptiva tiempo, memoria, almacenamiento y calidad de recuperación.
   - No se inventarán umbrales bloqueantes que la especificación no establece.
   - Los criterios funcionales obligatorios se mantienen como bloqueantes.

3. **Modelo alternativo.**
   - Las pruebas reales utilizarán exclusivamente `intfloat/multilingual-e5-small`.
   - Se conservan las verificaciones existentes de aislamiento lógico entre identificadores de modelo.
   - No se cargará un modelo alternativo real.

4. **Cobertura de plataformas.**
   - La validación operativa se realizará en Windows.
   - Linux y macOS se cubrirán únicamente mediante revisión estática y quedará documentado que no fueron probados.

5. **Rutas especiales.**
   - Se verificarán rutas UNC y unidades diferentes únicamente si el entorno Windows lo permite.
   - Si no puede probarse, se registrará una limitación sin bloquear la validación.

6. **Control del baseline.**
   - Se identificarán y conservarán los archivos exactos usados en la validación.
   - No se realizarán commits, pushes, rebase, checkout, reset ni otras operaciones Git que modifiquen el historial o el baseline sin autorización explícita.

7. **Actualización documental posterior.**
   - Se autoriza actualizar los estados de los Planes 0001–0007 y del README únicamente después de una validación técnica satisfactoria.
   - No se modificará la especificación.

8. **Datos del benchmark.**
   - No se incorporará el corpus ampliado de aproximadamente 20 consultas.
   - Se mantendrán las consultas y criterios obligatorios de SEA-001.
   - No se calcularán ni afirmarán métricas Recall@5/MRR.

9. **Criterio para defectos medios.**
   - Solo pueden permanecer limitaciones documentadas y aceptadas que no contradigan la especificación.
   - Los defectos bloqueantes o altos deben resolverse antes de recomendar el cierre.
   - El cierre definitivo también queda condicionado a la prueba manual posterior del usuario y a su conformidad.

**Decisiones pendientes antes de implementar:** ninguna.

## 9. Pasos ordenados de implementación del plan

Solo después de la autorización explícita para implementar este plan, cuyas decisiones D1–D9 ya están aprobadas:

1. Fijar e identificar el baseline y el entorno de ejecución sin modificar el historial Git.
2. Ejecutar en Windows la baseline completa y los cinco casos obligatorios.
3. Consolidar la matriz RF/RNF/RT con resultados reales.
4. Añadir únicamente las pruebas adicionales necesarias para requisitos no cubiertos.
5. Ejecutar integración automatizada por capas con los cinco formatos y el modelo predeterminado real.
6. Ejecutar el CLI instalado desde un CWD externo.
7. Verificar persistencia, sincronización, fast, reindex y recuperación por diario.
8. Ejecutar pruebas de errores, permisos, locking entre procesos y rutas especiales aplicables.
9. Medir de forma descriptiva rendimiento, calidad, memoria y almacenamiento, sin umbrales inventados.
10. Corregir defectos mínimos dentro de D1 o detenerse si requieren cambio de contrato o funcionalidad nueva.
11. Repetir pruebas afectadas y después la suite completa.
12. Tras una validación técnica satisfactoria, aplicar si corresponde la actualización documental autorizada por D7.
13. Preparar los comandos e instrucciones de la prueba manual posterior con un directorio separado de PDF, sin ejecutarla.
14. Elaborar el informe de validación automatizada exigido por las instrucciones del proyecto, sin crear archivos de progreso adicionales.
15. Recomendar la prueba manual al usuario.
16. Mantener el cierre definitivo pendiente de esa prueba manual y de la conformidad del usuario, sin publicar en PyPI.

## 10. Pruebas y verificación

### Ejecución automatizada

- Todos los archivos de `tests/`.
- Casos obligatorios de la especificación.
- Pruebas adicionales resultantes de brechas reales de cobertura.
- Pruebas de regresión completas tras cualquier corrección.

### Ejecución integrada

- Los cinco formatos en una única carpeta.
- Dos ejecuciones sin cambios.
- Nueva creación, cambio de contenido, renombre y eliminación.
- Múltiples carpetas, alcance filtrado y recorridos superpuestos.
- Persistencia entre procesos.
- Búsqueda normal, fast y reindex.
- Recuperación de fallos entre SQLite y ChromaDB.

### Verificación manual

Esta sección describe la prueba que ejecutará posteriormente el usuario; no es una acción de implementación del Plan 0008.

- Un directorio separado que contenga archivos PDF.
- Invocación del console script instalado con un CWD aprobado.
- Primera búsqueda, segunda sin cambios, `--fast` y `--reindex`.
- Salida visible, errores y códigos.
- Índices aislados.
- Verificación de hashes antes/después.
- Recolección de puntajes, páginas, fragmentos y cualquier limitación.

### Evidencia mínima del cierre

- lista de pruebas ejecutadas;
- resultado por prueba;
- matriz completa;
- versiones y entorno;
- métricas de rendimiento;
- defectos abiertos o aceptados;
- hashes de documentos;
- evidencia del console script;
- decisión explícita de cierre o bloqueo.

Para la fase automatizada, la evidencia terminará con la recomendación de proceder a la prueba manual. La evidencia del cierre definitivo deberá incorporar además el resultado y la conformidad posterior del usuario.

## 11. Riesgos de implementación y exclusiones

### Dependencias

```text
Decisiones D1–D9 aprobadas
          |
          v
Autorización de implementación
          |
          v
Baseline y suite completa en Windows
          |
          +--------------------------+
          v                          v
Matriz y cobertura           Pruebas integradas
          \                          /
           \                        /
            v                      v
         Defectos y mediciones de recursos
                       |
                       v
          Correcciones mínimas D1
                       |
                       v
        Regresión + instrucciones manuales
                       |
                       v
        Prueba manual posterior por el usuario
                        |
                        v
          Conformidad y cierre definitivo
```

### Exclusiones explícitas

Este plan no autoriza:

- código o pruebas implementadas durante la presente etapa;
- instalación o actualización de dependencias;
- descarga o carga de modelos durante la planificación;
- ejecución de pytest, CLI o benchmarks;
- publicación o preparación de publicación en PyPI;
- modificación de requisitos;
- cambios de chunking/modelo para optimizar sin aprobación;
- simulación de embeddings en las pruebas semánticas obligatorias;
- acceso SQL o ChromaDB fuera de las capas encapsuladas;
- modificación de documentos originales;
- crear archivos de planificación o seguimiento adicionales;
- ejecutar la prueba manual dentro de Plan 0008;
- declarar finalizado el proyecto antes de la prueba manual y la conformidad del usuario.
