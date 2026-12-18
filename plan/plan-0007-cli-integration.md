# Plan 0007 — Integración de la CLI

## Estado

**Implementado y validado técnicamente por Plan 0008.** El cierre definitivo del proyecto permanece pendiente de la prueba manual posterior y de la conformidad del usuario.

Prompt registrado: [prompt-0007-cli-integration.prompt.md](../.github/prompts/prompt-0007-cli-integration.prompt.md)

## 1. Objetivo

Integrar, después de una aprobación explícita, los componentes implementados en los Planes 0001 a 0006 para que el comando instalado `semantic-search` permita:

- recibir una consulta obligatoria y las opciones documentadas;
- resolver valores predeterminados mediante `Config`;
- sincronizar o reconstruir el índice mediante `IndexSynchronizer`;
- omitir la sincronización cuando se utilice `--fast`;
- buscar mediante `SemanticSearch`;
- presentar resultados, puntajes, fragmentos y procedencia en la terminal;
- convertir entradas inválidas y errores operativos en mensajes y códigos de salida coherentes;
- mantener `app.py` como punto de entrada mínimo;
- conservar encapsulados SQLite, ChromaDB, el sistema de archivos, el procesamiento documental y los embeddings.

La CLI será una capa de orquestación y presentación. No repetirá el recorrido, el chunking, la generación de embeddings, la sincronización, el ranking ni el acceso a persistencia.

## 2. Alcance

### Incluido

1. Implementación funcional de la aplicación Typer ya registrada en `cli/commands.py`.
2. Consulta posicional obligatoria para `semantic-search`.
3. Opciones:
   - `--path DIR`;
   - `--recursive`;
   - `--max-depth N`;
   - `--model NOMBRE`;
   - `--type TIPO`, repetible y compatible con valores separados por comas;
   - `--fast`;
   - `--min-score N`;
   - `--top N`;
   - `--reindex`;
   - `--help`.
4. Precedencia de `max_depth` sobre `recursive` mediante los contratos existentes.
5. Uso de todos los formatos admitidos cuando `--type` no se indica.
6. Uso del modelo predeterminado de `Config` cuando `--model` no se indica.
7. Ejecución de `IndexSynchronizer.synchronize` antes de la búsqueda, salvo en modo `--fast`.
8. Uso de `IndexSynchronizer.reindex` cuando se solicite `--reindex`.
9. Ejecución de `SemanticSearch.search` con el mismo modelo, `Config`, ruta, profundidad y formatos usados para la sincronización.
10. Presentación de cero o más documentos, ordenados como los entrega `SemanticSearch`, sin volver a ordenar ni recalcular puntajes.
11. Presentación de todos los fragmentos relevantes entregados, incluidos `page`, `slide` y `section` cuando estén disponibles.
12. Mensajes de uso, validación y error sin trazas internas por defecto.
13. Códigos de salida documentados y verificables.
14. Pruebas unitarias de parsing, orquestación, salida y errores.
15. Pruebas de integración del comando instalado con almacenamiento aislado.
16. Regresión de empaquetado, sincronización y búsqueda.
17. Rechazo explícito de `--fast --reindex` antes de crear coordinadores.
18. Advertencia agregada a stderr cuando una sincronización termine correctamente con `files_failed > 0`.
19. Validación física previa, solo durante búsquedas normales, de que `--path` existe y representa un directorio.

### Fuera de alcance

- Cambios a `IndexSynchronizer`, `SemanticSearch`, `EmbeddingModel`, `VectorStore`, `catalog/`, `DocumentProcessor`, `FileSystem`, modelos o configuración, salvo una incompatibilidad material aprobada antes de implementar.
- Nuevos flags, subcomandos, aliases abreviados o flags de la sección “posibles para una versión futura”.
- Formato JSON, XML, colores configurables, modo silencioso, progreso interactivo, paginación o salida legible por máquinas.
- OCR, búsqueda textual, híbrida o reranking.
- Sincronización en segundo plano.
- Servicios externos o generación de respuestas mediante un modelo de lenguaje.
- Nuevas dependencias.
- Factories, servicios, contenedores de aplicación o capas adicionales no exigidas por la estructura especificada.
- Modificación de la especificación, el README, prompts o planes anteriores.
- Ejecución de pruebas durante la planificación.
- Implementación del Plan 0008.

## 3. Referencias relevantes de la especificación

Las referencias corresponden a [spec/Semantic Search.md](../spec/Semantic%20Search.md).

| Área | Referencias |
|---|---|
| Ejecución desde terminal | RF-01, RT-01, RT-02, RT-03, RT-29 |
| Directorio actual, rutas y ejecución externa | RF-03, RT-04, RT-05, RT-06 |
| Recursividad y profundidad | RF-04 |
| Filtrado por formato | RF-05 |
| Selección y aislamiento por modelo | RF-06, RT-10 |
| Sincronización automática | RF-07, RT-13, RT-14 |
| Búsqueda rápida sin sincronización | RF-13 |
| Filtro de similitud | RF-14 |
| Cantidad de resultados | RF-15 |
| Presentación | RF-16, sección 8 |
| Errores documentales | RF-17, RF-18, RNF-07, RT-21, RT-28 |
| Reconstrucción | RF-12, RT-27 |
| Ayuda | RF-21 |
| Facilidad de uso y valores predeterminados | RNF-09, RT-25 |
| Modularidad y encapsulación | RNF-05, RNF-06, RT-26 |
| Ejemplos de invocación | Sección 7 y “Flags” |
| Flujo completo de alto nivel | “Pseudocódigo” |
| Contratos de componentes | “Aplicación”, “Sincronización” y “Búsqueda semántica” |
| Reglas de pruebas | “Especificación de pruebas automatizadas”, secciones 1 y 7 |

## 4. Situación inicial y contratos reutilizados

La CLI mínima existente conserva dos elementos válidos:

- `app.py` contiene `main()` y delega en `cli.commands.run()`;
- `cli/commands.py` construye una aplicación Typer denominada `semantic-search`, pero todavía no recibe la consulta ni las opciones funcionales.

Los componentes de Planes 0005 y 0006 ya exponen los contratos necesarios:

### `IndexSynchronizer`

```python
IndexSynchronizer(model, chunk_size, chunk_overlap, config=None)
synchronize(path, recursive=False, max_depth=None, extensions=None) -> dict[str, int]
reindex(path, recursive=False, max_depth=None, extensions=None) -> dict[str, int]
```

La CLI:

- no abrirá SQLite ni ChromaDB;
- no recorrerá documentos por separado;
- no clasificará errores de documentos;
- no volverá a detectar cambios de chunking;
- usará `files_failed` únicamente para emitir la advertencia agregada aprobada;
- no presentará un resumen general de `files_scanned`, `files_indexed` o `files_deleted`.

### `SemanticSearch`

```python
SemanticSearch(model, config=None)
search(
    prompt,
    path,
    recursive=False,
    max_depth=None,
    extensions=None,
    min_score=0.0,
    top=None,
) -> list[SearchResult]
```

`SearchResult` contiene:

- `path`;
- `score`;
- `fragments`.

Cada `SearchFragment` contiene:

- `text`;
- `score`;
- `chunk_index`;
- `page`;
- `slide`;
- `section`.

La CLI no volverá a agrupar, filtrar por `min_score`, limitar por documentos ni ordenar los resultados. Consumirá el resultado final tal como lo entrega `SemanticSearch`.

### `Config`

La misma instancia de `Config` proporcionará:

- modelo predeterminado;
- chunk size;
- chunk overlap;
- top predeterminado;
- formatos admitidos;
- ubicación persistente.

La configuración solo se compartirá entre los componentes de una invocación; no se expondrá como opción CLI ni se duplicarán sus valores.

## 5. Arquitectura y responsabilidades

```text
semantic-search (console script)
        |
      app.py
        |
  cli.commands
        |
        +--> Config
        |
        +--> IndexSynchronizer  (synchronize o reindex, salvo --fast)
        |
        +--> SemanticSearch     (búsqueda sobre el índice)
        |
        +--> cli.output         (formato de terminal)
```

### `app.py`

Continuará con una única responsabilidad:

```text
main() -> delegar a cli.commands.run()
```

No contendrá parsing, instanciación de componentes, sincronización, búsqueda, presentación ni manejo de errores de infraestructura.

### `cli/commands.py`

Será el coordinador de la invocación:

1. declarar la interfaz Typer;
2. validar los valores que corresponden a la capa CLI;
3. rechazar `--fast --reindex` antes de construir componentes;
4. en una búsqueda normal, validar mediante `FileSystem` que `--path` existe y es un directorio;
5. no ejecutar esa validación física en `--fast`;
6. instanciar una única `Config`;
7. seleccionar el modelo efectivo;
8. normalizar la entrada repetida/combinada de `--type`;
9. salvo `--fast`, crear `IndexSynchronizer` y ejecutar `reindex()` o `synchronize()`;
10. si la sincronización termina correctamente con `files_failed > 0`, emitir una advertencia agregada a stderr;
11. crear `SemanticSearch` con el mismo modelo y la misma configuración;
12. ejecutar `search()`;
13. delegar la presentación a `cli/output.py`;
14. convertir excepciones esperadas en mensajes y códigos de salida;
15. no acceder a implementaciones internas ni atributos privados de los componentes.

### `cli/output.py`

Se creará únicamente para mantener la separación entre orquestación y presentación.

Responsabilidades:

- imprimir resultados de búsqueda;
- imprimir exactamente `No se encontraron resultados.` en stdout cuando no haya coincidencias;
- imprimir mensajes de error de CLI;
- imprimir advertencias agregadas;
- formatear puntajes y procedencia;
- no consultar el catálogo, ChromaDB, el sistema de archivos ni los modelos.

No se creará un framework de renderer ni una jerarquía de abstracciones.

## 6. Interfaz de línea de comandos

### 6.1. Sintaxis

```text
semantic-search CONSULTA [OPCIONES]
```

La consulta será un argumento posicional obligatorio.

### 6.2. Opciones documentadas

| Opción | Tipo | Valor predeterminado | Comportamiento |
|---|---|---:|---|
| `--path` | ruta | `.` | En modo normal, se valida antes de sincronizar mediante `FileSystem`; luego se pasa como alcance al sincronizador y a la búsqueda. En `--fast`, no se comprueba su existencia física. |
| `--recursive` | flag | `False` | Incluye descendientes durante sincronización y búsqueda. |
| `--max-depth` | entero `>= 0` | `None` | Tiene prioridad sobre `--recursive`. |
| `--model` | texto no vacío | `Config.get_default_model()` | Selecciona catálogo, colección e inferencia del mismo modelo. |
| `--type` | valor repetible | todos los formatos | Acepta valores individuales, repetidos y separados por comas. |
| `--fast` | flag | `False` | No construye ni invoca `IndexSynchronizer`, ni inspecciona físicamente `--path`; busca solamente el índice existente. |
| `--min-score` | número finito | `0.0` | Debe estar entre 0 y 1, inclusive. |
| `--top` | entero positivo | `Config.get_default_top()` | Limita documentos, no chunks. |
| `--reindex` | flag | `False` | Usa `IndexSynchronizer.reindex` y después busca. |
| `--help` | ayuda estándar | — | Muestra uso y opciones y termina con éxito. |

No se implementarán abreviaturas, porque la especificación las marca como posibles para una versión futura.

La combinación `--fast --reindex` queda rechazada como uso inválido. En ese caso no se crean `Config`, `FileSystem`, `IndexSynchronizer` ni `SemanticSearch`, y no se sincroniza, reconstruye ni busca.

### 6.3. `--type`

Typer recibirá la opción como una lista de strings para permitir repetición. La CLI dividirá cada elemento por coma, eliminará espacios y descartará únicamente entradas vacías antes de pasar la secuencia normalizada.

Ejemplos equivalentes:

```text
--type pdf --type docx
--type pdf,docx
--type "pdf, docx"
```

La validación final de extensiones admitidas permanecerá en los componentes existentes. Se añadirá una validación CLI solo para rechazar una opción que no produce ningún formato útil, si Typer no lo detecta antes.

### 6.4. Ruta y modelo

- `--path` relativo se resolverá desde el CWD en que se ejecutó el comando, no desde `app.py` ni el paquete instalado.
- La CLI no implementará normalización, lectura de directorios ni comprobaciones mediante `pathlib` u operaciones directas del sistema operativo.
- En modo normal, construirá un `FileSystem` con la misma `Config` y ejecutará `list_files` como preflight limitado al directorio raíz. Se utilizará una extensión vacía y profundidad cero para detectar solamente los errores públicos `not_found` o `not_a_directory`, sin duplicar la lógica de `FileSystem`.
- El resultado del preflight no se reutilizará como sustituto del recorrido de `IndexSynchronizer`: se limita a validar el directorio solicitado antes de iniciar la sincronización.
- Si el preflight informa que la ruta no existe o no es un directorio, la CLI falla antes de crear `IndexSynchronizer`.
- En modo `--fast` no se llamará a `list_files`, `normalize_path`, `exists` ni a otro método que inspeccione la ruta física.
- Se pasará la misma ruta textual a sincronización y búsqueda dentro de una invocación, sin recalcularla en la CLI.
- Se seleccionará una sola vez el modelo efectivo.
- No se sanitizará ni construirá manualmente la ruta de almacenamiento en `cli/`.

## 7. Flujo de una invocación

### 7.1. Búsqueda normal

1. Parsear argumentos y opciones.
2. Rechazar `--fast --reindex` si ambos están presentes.
3. Crear `Config`.
4. Ejecutar el preflight de `--path` mediante `FileSystem`.
5. Si la ruta no existe o no es un directorio, escribir el error en stderr y terminar con código 1 sin construir sincronizador ni buscador.
6. Obtener el modelo efectivo.
7. Obtener chunk size, overlap y top de `Config`.
8. Crear `IndexSynchronizer(model, chunk_size, chunk_overlap, config)`.
9. Ejecutar:
   - `reindex(...)` si `--reindex`;
   - `synchronize(...)` en otro caso.
10. Si el resultado tiene `files_failed > 0`, imprimir en stderr `Advertencia: N documento(s) no pudieron indexarse.`
11. Crear `SemanticSearch(model, config)`.
12. Ejecutar `search(...)` con la consulta y el mismo alcance.
13. Imprimir la salida.
14. Terminar con el código correspondiente.

### 7.2. Modo `--fast`

1. Parsear argumentos y opciones.
2. Rechazar `--fast --reindex` si ambos están presentes.
3. Crear `Config`.
4. No crear ni consultar `FileSystem` para validar la existencia física del alcance.
5. No crear `IndexSynchronizer`.
6. No invocar `synchronize`, `reindex`, `FileSystem.list_files` ni lógica de actualización desde la CLI.
7. Crear `SemanticSearch`.
8. Buscar en el índice existente.
9. Presentar resultados o ausencia de resultados.

Un resultado obsoleto deliberadamente —por cambios físicos posteriores a la última sincronización— es válido en `--fast`; la CLI no corregirá ese estado.

### 7.3. `--reindex` y cambio de configuración

`--reindex` invocará el método público `reindex()`. La reconstrucción seguirá siendo total por modelo, de acuerdo con la decisión aprobada en el Plan 0005.

La CLI no llamará `VectorStore.clear`, `FileCatalog.delete_all` ni componentes internos. Tampoco decidirá reconstruir por chunking; esa detección seguirá dentro de `IndexSynchronizer`.

## 8. Presentación en terminal

### 8.1. Resultado aprobado

Para cada documento:

```text
Resultado N
Archivo: <ruta>
Similitud: 0.890

  <procedencia>: <valor>
  Fragmento: <texto>
  Similitud del fragmento: 0.890
```

Reglas:

- mantener el orden de `SearchResult`;
- mostrar cada documento una sola vez;
- no recalcular su puntaje;
- mostrar tres decimales;
- mostrar `Página: N` si `page` está disponible;
- mostrar `Diapositiva: N` si `slide` está disponible;
- mostrar `Sección: <texto>` si `section` está disponible;
- mostrar todos los fragmentos que llegaron desde `SemanticSearch`;
- conservar el orden de los fragmentos entregado;
- no truncar texto silenciosamente;
- escribir la salida normal en stdout;
- separar resultados con una línea en blanco.

### 8.2. Sin coincidencias

Si `search()` devuelve una lista vacía, la salida aprobada es:

```text
No se encontraron resultados.
```

Este texto exacto se emite en español a stdout y la ejecución termina con código 0.

### 8.3. Contadores de sincronización

`IndexSynchronizer` devuelve `files_scanned`, `files_indexed`, `files_deleted` y `files_failed`.

No se presentará un resumen general de sincronización. La política aprobada es:

- no imprimir un resumen de sincronización en una búsqueda normal;
- no confundir fallos individuales ya registrados con un fallo global de la CLI;
- continuar hasta la búsqueda cuando `IndexSynchronizer` terminó y devolvió contadores;
- si `files_failed > 0`, escribir en stderr:

```text
Advertencia: N documento(s) no pudieron indexarse.
```

- no emitir la advertencia cuando `files_failed == 0`;
- mantener código 0 si la sincronización y la búsqueda finalizan correctamente;
- no acceder al catálogo para obtener detalles;
- no ocultar una excepción global de sincronización.

## 9. Validación y manejo de errores

### 9.1. Validación de capa CLI

Typer y la función de comando validarán antes de crear coordinadores:

- consulta ausente;
- `--max-depth` negativo;
- `--min-score` fuera de `[0, 1]`, no numérico, NaN o infinito;
- `--top` menor o igual a cero;
- `--model` vacío o compuesto solo por espacios;
- `--type` sin valores útiles;
- combinación `--fast` con `--reindex`;
- en modo normal, `--path` inexistente;
- en modo normal, `--path` que identifica un archivo u otra ruta que no sea un directorio.

Los formatos específicos se validarán por la normalización ya implementada en `IndexSynchronizer` y `SemanticSearch`, evitando otra tabla de formatos en la CLI.

La traducción de errores de uso no debe ser un `except Exception` general ni convertir fallos inesperados en éxito.

La validación física del directorio se realizará únicamente después de resolver `--fast --reindex`, por lo que la combinación inválida mantiene código 2 aunque la ruta también sea inexistente.

### 9.2. Errores esperados

La CLI tratará explícitamente:

- `TypeError` y `ValueError` de parámetros;
- `PermissionError`, `FileNotFoundError` y otros `OSError` esperables de rutas o almacenamiento;
- `RuntimeError` de modelo, sincronización, bloqueo, diario pendiente, ChromaDB o inconsistencia de índice.

Comportamiento:

1. escribir un mensaje comprensible en stderr;
2. no imprimir resultados parciales antes de completar la operación;
3. no exponer trazas por defecto;
4. mantener la causa en el encadenamiento interno de Python;
5. terminar con un código distinto de cero.

Errores inesperados no se convertirán en listas vacías. Si no existe una categoría operativa documentada, se conservará la falla para diagnóstico en pruebas o modo de desarrollo; la implementación no añadirá un `traceback` visible para el usuario final sin una decisión aprobada.

### 9.3. Preflight de directorio

Durante una búsqueda normal:

1. `FileSystem.list_files` recibe la ruta, `recursive=False`, `max_depth=0` y un conjunto de extensiones vacío que no selecciona documentos.
2. Si el resultado contiene el error público `not_found`, la CLI escribe un error comprensible en stderr y termina con código 1.
3. Si contiene el error público `not_a_directory`, la CLI escribe un error comprensible en stderr y termina con código 1.
4. No se construyen `IndexSynchronizer` ni `SemanticSearch`.
5. Otros errores de acceso del preflight siguen la política de error operativo de código 1; la CLI no los interpreta como ausencia física ni ejecuta eliminaciones.

Esta ruta de validación no se utiliza con `--fast`.

### 9.4. Índice ocupado o diario pendiente

Estos errores ya son producidos por los componentes:

- sincronización activa;
- búsqueda bloqueada por un escritor;
- diario pendiente de recuperación.

La CLI los presentará como errores operativos de nivel 1 y no realizará una reconstrucción implícita. En particular:

- `--fast` no elimina un diario;
- una búsqueda no llama a sincronización para recuperar el índice;
- el mensaje sugerirá ejecutar una sincronización normal solamente si esta acción se deriva con certeza del error y no oculta otra causa.

### 9.5. Fallos de documentos individuales

Los estados `skipped` y `error` se registran dentro de `IndexSynchronizer`. Si la sincronización finaliza, la búsqueda puede continuar con los documentos disponibles.

No se abrirán catálogos desde la CLI para imprimir detalles por archivo. La única información disponible será `files_failed`; se emitirá la advertencia agregada aprobada, sin interrumpir la búsqueda ni cambiar su código de salida.

## 10. Códigos de salida aprobados

| Código | Significado |
|---:|---|
| `0` | Ayuda, búsqueda válida con resultados o búsqueda válida sin resultados. |
| `1` | Error operativo: ruta inexistente/no directorio, carga de modelo, sincronización, almacenamiento, locking, diario pendiente, lectura/escritura o búsqueda. |
| `2` | Uso inválido detectado por Typer: consulta u opción ausente, tipo incorrecto, rango inválido o `--fast --reindex`. |
| `130` | Interrupción mediante `Ctrl+C`. |

La implementación no mostrará trazas internas por defecto.

## 11. Archivos y componentes involucrados

### Se crearán únicamente después de aprobar el plan

- `cli/output.py`
  - formateo de `SearchResult` y `SearchFragment`;
  - mensajes estables de ausencia de resultados y error.
- `tests/test_cli_commands.py`
  - parsing, validación y orquestación mediante dobles;
  - verificará que `--fast` no llama al sincronizador.
- `tests/test_cli_output.py`
  - formato exacto, procedencia y ausencia de resultados.
- `tests/test_cli_integration.py`
  - invocación de la app Typer y del comando instalado;
  - almacenamiento temporal;
  - flujo sincronizar-buscar y búsqueda rápida.

### Archivos existentes previstos para modificación

- `cli/commands.py`
  - reemplazar el callback vacío por el comando funcional;
  - agregar opciones y orquestación;
  - mantener `run()`.
- `tests/test_packaging.py`
  - ampliar las verificaciones existentes del comando instalado solo si no se duplica con la integración.
- `pyproject.toml`
  - no se prevé modificación: `cli` ya está incluido como paquete y el punto de entrada ya es `app:main`.

### No se modificarán

- `app.py`;
- `cli/__init__.py`, salvo una necesidad concreta de exportar el nuevo formatter, que no se prevé;
- `config.py`;
- `file_system.py`;
- `index_synchronizer.py`;
- `semantic_search.py`;
- `embedding_model.py`;
- `vector_store.py`;
- `catalog/`;
- `models/`;
- `document_processing/`;
- `.github/copilot-instructions.md`;
- `spec/Semantic Search.md`;
- `README.md`;
- los planes y prompts anteriores.

## 12. Secuencia de implementación propuesta

La secuencia solo se ejecutará después de una autorización explícita posterior. Las decisiones D1 a D4 ya están aprobadas.

### Paso 1: Aplicar las decisiones aprobadas

1. Rechazar la combinación `--fast --reindex` con código 2.
2. Aplicar la salida en español, exacta, sin truncamiento y con tres decimales.
3. Aplicar los códigos 0, 1, 2 y 130.
4. Emitir la advertencia agregada aprobada cuando `files_failed > 0`.
5. Validar directorios de búsquedas normales mediante el preflight de `FileSystem`.

### Paso 2: Implementar el formatter

1. Crear `cli/output.py`.
2. Aceptar estructuras públicas `SearchResult`/`SearchFragment`.
3. Aplicar el formato exacto aprobado.
4. Escribir por los flujos correctos: resultados a stdout y errores a stderr.
5. No importar Typer salvo que sea necesario solo para escribir; preferir funciones de salida simples inyectables en pruebas.

### Paso 3: Implementar el comando

1. Convertir la aplicación Typer mínima en un comando de búsqueda único.
2. Declarar argumento y opciones.
3. Reutilizar `Config`.
4. Ejecutar el preflight de ruta solo fuera de `--fast`.
5. Preparar tipos para el sincronizador.
6. Crear `IndexSynchronizer` solo cuando no se usa `--fast`.
7. Elegir `synchronize()` o `reindex()`.
8. Emitir la advertencia aprobada si corresponde.
9. Crear `SemanticSearch` con la misma configuración.
10. Pasar exactamente el mismo modelo, alcance, formatos, `min_score` y `top`.
11. Delegar la salida.

### Paso 4: Integrar errores

1. Traducir errores de validación a uso de código 2.
2. Traducir excepciones operativas a mensajes de stderr y código 1.
3. Preservar `KeyboardInterrupt` para terminar con el código 130.
4. No capturar todo ni marcar como éxito una operación fallida.
5. Evitar impresión parcial antes de que la sincronización y la búsqueda terminen.

### Paso 5: Añadir pruebas unitarias

1. Reemplazar componentes coordinados mediante `monkeypatch`, sin cargar modelos reales.
2. Verificar los argumentos exactos de cada llamada.
3. Verificar que se pasa una misma instancia de `Config`.
4. Verificar normal, `--reindex`, `--fast`, filtros, errores y salida.
5. Verificar códigos `0`, `1`, `2` y `130`.
6. Verificar preflight de directorio, advertencia agregada y ausencia total de inspección física en `--fast`.

### Paso 6: Añadir integración

1. Verificar el flujo real `Typer -> IndexSynchronizer -> SemanticSearch` con almacenamiento temporal.
2. Verificar el comando instalado desde un CWD externo.
3. Incluir una prueba semántica real con el modelo predeterminado y los textos exactos aplicables de SEA-001.
4. Reutilizar las expectativas existentes sin modificarlas.
5. Verificar que `--fast` consulta el índice persistido en una invocación o instancia posterior.

### Paso 7: Verificación futura

Ejecutar primero las pruebas focalizadas de CLI y luego las regresiones necesarias. No se afirmará que la implementación está verificada hasta observar resultados reales.

## 13. Pruebas automatizadas planificadas

Todas las pruebas unitarias usarán almacenamiento temporal y dobles. Las pruebas con embeddings reales utilizarán exclusivamente `intfloat/multilingual-e5-small`, de acuerdo con la especificación.

### CLI-001 — Ayuda

- **Operación:** invocar `semantic-search --help`.
- **Resultado:** código 0; aparecen consulta, `--path`, `--recursive`, `--max-depth`, `--model`, `--type`, `--fast`, `--min-score`, `--top`, `--reindex` y `--help`.
- **Aserciones:** no se construyen `IndexSynchronizer` ni `SemanticSearch`; no se carga el modelo; el comando puede ejecutarse fuera del repositorio.

### CLI-002 — Consulta obligatoria

- **Operación:** invocar `semantic-search` sin consulta.
- **Resultado:** error de uso y código 2.
- **Aserciones:** se muestra el uso; no se construye ningún componente de indexación ni búsqueda.

### CLI-003 — Búsqueda básica

- **Operación:** `semantic-search "consulta exacta"` desde una carpeta temporal.
- **Estado:** dobles registran llamadas.
- **Resultado:** una sincronización seguida de una búsqueda.
- **Aserciones:**
  - `path` efectivo corresponde al CWD de la invocación;
  - `recursive=False`;
  - `max_depth=None`;
  - se usan todos los formatos efectivos al pasarlos como `None` o secuencia completa acordada;
  - modelo, chunk size, overlap y top proceden de la misma `Config`;
  - la salida final contiene un resultado.

### CLI-004 — Alcance y profundidad

- **Operaciones:**
  1. `--path ./documentos --recursive`;
  2. `--path ./documentos --recursive --max-depth 2`;
- **Aserciones:** ambos valores llegan sin reinterpretación al sincronizador y a la búsqueda; `max_depth=2` permanece explícito aunque `recursive=True`.
- **Caso adicional:** `--max-depth 2` con `recursive` ausente; la prioridad depende de los componentes existentes y no de una transformación CLI.

### CLI-005 — Formatos repetidos y CSV

- **Operaciones equivalentes:**
  - `--type pdf --type docx`;
  - `--type pdf,docx`;
  - `--type "pdf, docx"`.
- **Resultado:** las tres invocaciones entregan la secuencia normalizada `{pdf, docx}`.
- **Aserciones:** no se aceptan duplicados observables; una extensión desconocida termina en error de validación, no en filtro vacío silencioso.

### CLI-006 — Modelo y configuración compartidos

- **Operación:** `--model "modelo-x"`.
- **Aserciones:** se construyen sincronizador y búsqueda con exactamente `"modelo-x"`; ambos reciben el mismo objeto `Config`; no se crea una ruta de almacenamiento en `cli/`.

### CLI-007 — `--fast`

- **Estado:** existe un índice previamente sincronizado.
- **Operación:** `semantic-search "consulta" --fast`.
- **Aserciones:** nunca se construye `IndexSynchronizer`; no se recorre, sincroniza, reindexa, crea ni recupera el diario; `SemanticSearch.search` sí se invoca; cambios físicos posteriores no son inspeccionados.
- **Aserciones adicionales:** no se construye `FileSystem` ni se llaman `list_files`, `normalize_path` o `exists` desde la CLI.

### CLI-008 — `--reindex`

- **Operación:** `semantic-search "consulta" --reindex`.
- **Aserciones:** se llama exactamente una vez a `IndexSynchronizer.reindex`; no se llama también a `synchronize`; después se llama a `SemanticSearch.search`.

### CLI-009 — `--fast --reindex`

- **Operación:** combinar ambos flags.
- **Resultado esperado:** error de uso comprensible con código 2.
- **Aserciones:** no se construyen coordinadores ni `FileSystem`; no se ejecuta sincronización, reconstrucción ni búsqueda; no existe prioridad implícita.

### CLI-010 — `--min-score` y `--top`

- **Operación:** `--min-score 0.6 --top 10`.
- **Aserciones:** se conservan como `0.6` y `10` hasta `SemanticSearch`; no se filtran ni limitan otra vez en la CLI.
- **Casos inválidos:** `-0.1`, `1.1`, NaN, infinito, cero, negativos y valores no numéricos.

### CLI-011 — Profundidad inválida

- **Entradas:** `--max-depth -1`, valor no entero.
- **Resultado:** código 2 y mensaje de uso.
- **Aserciones:** no se construyen coordinadores.

### CLI-012 — Error de sincronización

- **Fallo simulado:** `IndexSynchronizer.synchronize` lanza `RuntimeError("storage unavailable")`.
- **Resultado:** código 1; stdout sin resultados; stderr contiene un mensaje comprensible.
- **Aserciones:** no se construye o invoca `SemanticSearch`; no se devuelve código 0 ni lista vacía.

### CLI-013 — Índice ocupado o diario pendiente

- **Fallos simulados:**
  - sincronización ocupada;
  - búsqueda con diario pendiente.
- **Resultado:** código 1 con mensaje operativo.
- **Aserciones:** no se elimina el bloqueo o diario; no se intentan recuperaciones desde la CLI.

### CLI-014 — Error de modelo

- **Fallo simulado:** carga o inferencia de `EmbeddingModel` falla dentro del componente.
- **Resultado:** código 1.
- **Aserciones:** no se imprimen fragmentos; stderr identifica que no fue posible inicializar o utilizar la búsqueda sin revelar trazas ni detalles internos innecesarios.

### CLI-015 — Salida con fragmentos

- **Datos:** dos resultados con:
  - PDF, score de documento `0.8912`, fragmento de página 4;
  - PPTX, score `0.7834`, fragmento de diapositiva 7;
- **Resultado:** formato aprobado, en ese mismo orden, scores con la precisión aprobada y ambos metadatos.
- **Aserciones:** los textos completos aparecen una vez; no se incluye el embedding; no se recalculan scores.

### CLI-016 — Varios fragmentos y sección

- **Datos:** un documento Markdown con dos fragmentos, incluyendo `section`.
- **Resultado:** un único bloque documental y ambos fragmentos en el orden entregado.
- **Aserciones:** la CLI no agrupa ni ordena otra vez; el `chunk_index` no se vuelve a usar como criterio de presentación.

### CLI-017 — Sin resultados

- **Estado:** `SemanticSearch.search` devuelve `[]`.
- **Resultado:** código 0 y el mensaje único aprobado en D2.
- **Aserciones:** no se imprime un documento vacío ni se considera error operacional.

### CLI-018 — Orden y top ya aplicados

- **Datos:** doble devuelve exactamente dos documentos.
- **Aserciones:** la CLI muestra exactamente esos dos, sin aplicar `top` a la salida ni volver a ordenar por ruta/score.

### CLI-019 — `Ctrl+C`

- **Fallo simulado:** sincronización o búsqueda lanza `KeyboardInterrupt`.
- **Resultado:** código 130.
- **Aserciones:** no se transforma en un error de código 1; no se presenta una marca falsa de éxito.

### CLI-020 — Integración instalada

- **Estado:** paquete instalado de forma editable o mediante el mecanismo ya usado por `test_packaging.py`.
- **Operación:** ejecutar el script `semantic-search` desde un directorio temporal ajeno al repositorio.
- **Documentos exactos:** los tres de SEA-001.
- **Resultado:** se sincronizan y se busca con el modelo predeterminado.
- **Aserciones:** primera ejecución indexa; el resultado esperado ocupa la primera posición; no se crean SQLite ni ChromaDB dentro de los documentos; CWD externo no cambia el almacenamiento persistente; las bases y modelos se aíslan mediante configuración controlada cuando la invocación lo permita.

### CLI-021 — Persistencia con segunda invocación rápida

1. Ejecutar una búsqueda normal sobre un documento temporal.
2. Ejecutar una segunda invocación con `--fast`.
3. Eliminar o modificar físicamente el documento solo después de la primera ejecución.
4. Verificar que la segunda invocación usa deliberadamente el índice anterior.
5. Verificar que no se llama al sincronizador.

### CLI-022 — Advertencia agregada por fallos individuales

- **Estado:** `IndexSynchronizer.synchronize` termina correctamente y devuelve, entre otros contadores, `files_failed=2`.
- **Resultado de búsqueda:** un documento válido.
- **Resultado esperado:** stderr contiene exactamente `Advertencia: 2 documento(s) no pudieron indexarse.`; stdout contiene los resultados; código 0.
- **Aserciones:** la advertencia se escribe una sola vez; se continúa con `SemanticSearch.search`; no se accede al catálogo; no se imprime un resumen adicional; con `files_failed=0` no se escribe advertencia.

### CLI-023 — Directorio inexistente y ruta que no es directorio

- **Casos:**
  1. `--path <ruta-inexistente>`;
  2. `--path <archivo-txt-existente>`.
- **Estado:** no existen otros fallos ni índices pendientes.
- **Operación:** ejecutar una búsqueda normal sin `--fast`.
- **Resultado esperado:** código 1 y mensaje comprensible en stderr para cada caso.
- **Aserciones:** se usa `FileSystem.list_files` como preflight; no se construyen ni invocan `IndexSynchronizer` o `SemanticSearch`; no aparece salida de resultados en stdout; no se usa acceso físico directo desde `cli/`.

### CLI-024 — `--fast` no inspecciona rutas físicas

- **Operaciones:**
  1. `--path <ruta-inexistente> --fast`;
  2. `--path <archivo-existente> --fast`.
- **Resultado esperado:** la CLI intenta directamente la búsqueda sobre el índice existente.
- **Aserciones:** no se construye `FileSystem`; no se llama `list_files`, `normalize_path` o `exists` desde la CLI; no se construye `IndexSynchronizer`; el resultado depende exclusivamente del contrato de `SemanticSearch` y del índice.

## 14. Criterios de aceptación

El Plan 0007 se considerará implementado cuando:

1. `semantic-search "consulta"` sincroniza y después busca.
2. `--fast` no construye ni llama a `IndexSynchronizer`.
3. `--reindex` usa `reindex()` y no llama además a `synchronize()`.
4. consulta ausente, rangos inválidos y el conflicto de D1 producen error de uso.
5. la ruta se interpreta respecto del CWD de ejecución.
6. `max_depth` tiene prioridad sobre `recursive`.
7. `--type` admite repetición y listas separadas por comas.
8. un modelo seleccionado se usa de forma uniforme en ambos componentes.
9. sincronización y búsqueda reciben la misma instancia de `Config`.
10. `top` conserva la semántica de documentos.
11. `min_score` conserva su semántica inclusiva.
12. los resultados conservan el orden y los puntajes de `SemanticSearch`.
13. cada documento aparece una vez y se muestran sus fragmentos.
14. `page`, `slide` o `section` se muestran cuando están disponibles.
15. ayuda termina con código 0 sin cargar el modelo.
16. resultados válidos y ausencia de resultados terminan con código 0.
17. errores operativos y de uso terminan con los códigos aprobados.
18. los errores no imprimen trazas ni silencian fallas como “sin resultados”.
19. una sincronización normal con `files_failed > 0` emite la advertencia aprobada en stderr, continúa buscando y conserva código 0.
20. un `--path` inexistente o que sea archivo termina en código 1 antes de sincronizar, salvo en `--fast`.
21. `--fast` no inspecciona físicamente el directorio solicitado.
22. `--fast --reindex` termina con código 2 antes de construir componentes.
23. no se accede a SQLite, ChromaDB, parsers o embeddings fuera de las capas existentes.
24. `app.py` permanece mínimo.
25. no se agregan dependencias.
26. las pruebas nuevas y las regresiones relevantes pasan sin modificar expectativas.
27. no se modifican especificación, README ni documentación ajena al plan.

## 15. Dependencias entre pasos

```text
Decisiones D1–D4 aprobadas
          |
          v
      Formatter CLI
          |
          v
   Comando y orquestación
          |
          v
 Validación y códigos de salida
          |
     +----+----------------+
     v                     v
Pruebas unitarias   Integración instalada
     \                     /
      v                   v
       Regresión y aceptación
```

El formatter depende de las dataclasses públicas de `SemanticSearch`. El comando depende de `Config`, `IndexSynchronizer`, `SemanticSearch` y del formatter. La integración depende del punto de entrada existente y del paquete instalable. Ningún paso necesita crear acceso nuevo a persistencia o una dependencia externa.

## 16. Decisiones arquitectónicas aprobadas

### D1 — Conflicto entre `--fast` y `--reindex`

La especificación dice:

- `--fast`: no indexa;
- `--reindex`: reconstruye el índice antes de buscar.

**Decisión aprobada:** se rechazan como uso inválido con código 2. No existe prioridad implícita y no se sincroniza, reconstruye ni busca.

### D2 — Formato exacto de salida

**Decisión aprobada:** el formato será:

- resultados en stdout;
- encabezado `Resultado N`;
- `Archivo`, `Similitud`, `Página`/`Diapositiva`/`Sección` y `Fragmento`;
- errores y advertencias en stderr;
- scores con tres decimales;
- mensaje `No se encontraron resultados.`;
- una línea en blanco entre documentos;
- sin resumen de sincronización.

Todos los fragmentos relevantes se conservan completos y en el orden entregado por `SemanticSearch`.

### D3 — Códigos de salida

**Decisión aprobada:**

- 0 para éxito, incluida ausencia de resultados;
- 1 para error operacional;
- 2 para uso inválido;
- 130 para interrupción.

### D4 — Advertencias por fallos individuales

**Decisión aprobada:** si la sincronización termina correctamente y `files_failed > 0`, se emite a stderr `Advertencia: N documento(s) no pudieron indexarse.`, se continúa con la búsqueda y se conserva código 0 si el resto finaliza correctamente. No se imprime advertencia para cero fallos ni un resumen adicional.

## 17. Riesgos e incompatibilidades identificados

1. **Dos cargas del modelo.** `IndexSynchronizer` y `SemanticSearch` construyen hoy su propio `EmbeddingModel`. Una búsqueda normal puede inicializar/cargar el modelo más de una vez. Compartir una instancia requeriría cambiar contratos aprobados y queda fuera de este plan.
2. **Modelo cargado al construir.** `SemanticSearch` carga el componente de embeddings en `__init__`; un índice vacío puede cargar el modelo antes de saber que no hay candidatos. Un lazy loading cambiaría Plan 0006 y no se incorporará aquí.
3. **Doble escaneo superficial.** Para conservar los componentes sin cambios, el preflight reutiliza `FileSystem.list_files` con profundidad cero y extensiones vacías, seguido por el recorrido completo del sincronizador. Esto puede enumerar la raíz dos veces, pero no duplica lógica ni recorre subdirectorios durante el preflight.
4. **Errores de recorrido incompleto.** `IndexSynchronizer` preserva la seguridad frente a eliminaciones, pero no expone todos los errores de `FileScanResult` a la CLI. Un error global posterior al preflight continúa llegando como error operativo; una mejora de diagnóstico por archivo requeriría una API específica futura.
5. **Salida potencialmente extensa.** `SemanticSearch` entrega todos los fragmentos sobre el umbral. La CLI los mostrará completos, porque está aprobado que no haya truncamiento.
6. **Typer y códigos de interrupción.** La conversión de `KeyboardInterrupt` a 130 debe verificarse con `CliRunner` y una invocación subprocess, sin cambiar el contrato aprobado.
7. **Filtros sin modelos reales.** Las pruebas unitarias usarán dobles para orquestación, pero una regresión real deberá cargar solo el modelo predeterminado y puede ser lenta en la primera ejecución.
8. **Modelos alternativos no verificados.** La CLI pasará cualquier nombre válido a los componentes, pero la prueba semántica real queda limitada por la especificación al modelo predeterminado.

## 18. Exclusiones explícitas

Este plan no autoriza:

- escribir código Python;
- modificar componentes existentes;
- instalar o actualizar dependencias;
- descargar modelos;
- ejecutar pytest o cualquier prueba;
- crear `cli/output.py` durante esta sesión de planificación;
- modificar la especificación, el README o planes anteriores;
- cambiar los contratos de `IndexSynchronizer` o `SemanticSearch`;
- agregar acceso directo a SQLite o ChromaDB;
- duplicar sincronización, ranking o formateo semántico;
- introducir aliases abreviados no aprobados;
- incorporar JSON, GUI, OCR, servicios externos o progreso;
- avanzar al Plan 0008;
- iniciar la implementación antes de la aprobación explícita.

## 19. Condición de aprobación

Las decisiones D1 a D4 quedan aprobadas e incorporadas al Plan 0007, junto con el control previo de directorio para búsquedas normales.

La implementación solo podrá comenzar cuando el usuario:

1. apruebe el plan actualizado;
2. autorice explícitamente iniciar Plan 0007.

Hasta entonces no se modificará código ni se ejecutarán pruebas.
