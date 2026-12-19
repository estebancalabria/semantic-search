# Plan 0012 — Preparación de Semantic Search v0.0.1 para PyPI

## Estado

**Pendiente de revisión y aprobación. No implementado, no publicado y sin operaciones Git de escritura.**

Este documento constituye una única unidad de trabajo completa. La aprobación de este
plan autoriza la ejecución conjunta de todos los cambios descritos; no se divide en
etapas con autorizaciones independientes. La publicación en PyPI, la creación de una
release, commits, pushes y la promoción pública quedan expresamente fuera de alcance.

Prompt registrado:
[prompt-0012-pypi-preparation.prompt.md](../.github/prompts/prompt-0012-pypi-preparation.prompt.md)

## 1. Objetivo

Preparar Semantic Search para su primera versión pública, instalable y documentada,
con versión `0.0.1`, sin alterar la funcionalidad de búsqueda ni el ranking R0
confirmado durante el Plan 0011.

El trabajo debe dejar:

1. metadatos de paquete completos y coherentes;
2. una única fuente de verdad para la versión;
3. comandos informativos seguros y sin carga del modelo;
4. una licencia de proyecto explícita y delimitada;
5. documentación fiel a la implementación actual;
6. wheel y distribución fuente construibles;
7. instalación comprobable desde un entorno Python limpio;
8. ejecución comprobable fuera del repositorio, incluido indexado y búsqueda reales.

## 2. Alcance

### Incluido

- Cambio de la versión efectiva de `1.0.0.0` a `0.0.1`.
- Corrección y ampliación de metadatos PEP 621 en `pyproject.toml`.
- Selección de un nombre de distribución utilizable en PyPI, pendiente de decisión
  previa a la implementación.
- Conservación del comando de consola `semantic-search`.
- Incorporación del modo informativo `semantic-search about`.
- Simplificación de `semantic-search --version` para mostrar la versión instalada.
- Salida informativa de `semantic-search` sin parámetros.
- Conservación completa de `semantic-search --help`.
- Evaluación y adopción condicionada de MIT para el código original del proyecto.
- Revisión documental de licencias de dependencias y de datasets experimentales.
- Actualización de `README.md` y creación de `CHANGELOG.md`.
- Pruebas específicas de CLI, metadatos, wheel, sdist y entorno limpio.
- Verificación del contenido de las distribuciones y exclusión de artefactos locales.

### Excluido

- Publicar en PyPI o usar TestPyPI.
- Crear tags, releases, commits o pushes.
- Cambiar R0, el score documental, la recuperación o la agrupación de resultados.
- Ejecutar nuevos experimentos de ranking o modificar los resultados del Plan 0011.
- Cambiar el modelo predeterminado o la configuración de chunking.
- Añadir formatos, OCR, búsqueda híbrida, generación mediante LLM, GUI o servicios.
- Modificar especificaciones funcionales o técnicas.
- Modificar pruebas o fixtures de aceptación existentes.
- Incorporar corpus experimentales, índices, embeddings, cachés, benchmarks o datos
  privados a la distribución.
- Realizar la publicación en LinkedIn.

## 3. Estado actual

### 3.1 Arquitectura e implementación

La arquitectura especificada está implementada y separada en las responsabilidades
esperadas:

- `app.py` contiene únicamente la delegación al comando;
- `cli/` procesa argumentos, orquesta y presenta resultados;
- `FileSystem` encapsula recorrido y locking;
- `DocumentProcessor` coordina extracción, limpieza y chunking;
- `EmbeddingModel` encapsula el modelo;
- `VectorStore` encapsula ChromaDB;
- `catalog/` encapsula SQLite;
- `IndexSynchronizer` coordina la indexación incremental;
- `SemanticSearch` coordina recuperación y R0;
- `models/` define las entidades validadas.

No se requiere reconstruir ni reubicar estos componentes para preparar la versión.

### 3.2 CLI y salida informativa

`cli/commands.py` implementa actualmente una sola invocación Typer plana:

- argumento posicional `CONSULTA`;
- `--path`, `--recursive`, `--max-depth`, `--model`, `--type`;
- `--fast`, `--min-score`, `--top`, `--reindex`;
- `--version`, `--verbose`, `--show-chunks`;
- `--help`.

La consulta se inicializa y se carga el modelo únicamente en el flujo de búsqueda.
`--version` ya evita el modelo, el sincronizador y la búsqueda, pero actualmente
presenta información técnica adicional y construye `Config` para mostrar rutas de
SQLite y ChromaDB.

`no_args_is_help=True` hace que una invocación sin parámetros reciba el manejo de ayuda
de Typer. El comportamiento observado por las pruebas actuales es un error de CLI
porque la consulta es obligatoria. Debe convertirse en una presentación informativa
exitosa, sin buscar ni cargar el modelo.

No existe `about`. Al conservar la sintaxis actual, `semantic-search "consulta"`
debe seguir siendo una búsqueda directa, sin convertir la interfaz en un grupo Typer
que exija un subcomando `search`.

### 3.3 Versión y empaquetado

`pyproject.toml` ya usa `setuptools.build_meta`, declara el punto de entrada
`semantic-search = "app:main"` y enumera explícitamente:

- módulos de producción de nivel superior;
- paquetes `cli`, `models`, `catalog` y `document_processing`;
- dependencias de ejecución;
- extras de desarrollo.

El comando instalado y el listado `SOURCES.txt` existente confirman que todos los
módulos necesarios están considerados por el empaquetado actual. El `wheel` no debe
depender de archivos del repositorio después de la instalación.

Problemas observados:

1. `[project].version` conserva `1.0.0.0`; debe ser `0.0.1`.
2. Las pruebas de packaging y CLI todavía esperan `1.0.0.0`.
3. `pyproject.toml` no declara autor, licencia, URLs, keywords ni clasificadores.
4. No existe `LICENSE` ni `CHANGELOG.md`.
5. El README aún describe partes del proyecto como proyectadas, aunque ya están
   implementadas, y contiene una instalación únicamente editable.
6. `--version` muestra más datos técnicos de los solicitados para la versión pública.
7. No hay prueba de construcción e instalación de wheel/sdist en un entorno limpio.
8. El nombre de distribución propuesto `semantic-search` **ya está registrado en
   PyPI** y no está disponible para este repositorio.

El último punto impide publicar bajo el nombre propuesto. El nombre del punto de
entrada de consola puede seguir siendo `semantic-search` aun cuando el nombre de
distribución en PyPI sea diferente.

### 3.4 Dependencias

Las dependencias directas declaradas cubren los imports de producción actuales:

| Área | Dependencia directa |
|---|---|
| índice vectorial | ChromaDB |
| detección de codificación de TXT | charset-normalizer |
| descarga de modelos | huggingface-hub |
| Markdown | markdown-it-py |
| PDF | PyMuPDF |
| DOCX | python-docx |
| PPTX | python-pptx |
| presentación de terminal | Rich |
| embeddings | sentence-transformers |
| CLI | Typer |

Python 3.11 es el mínimo declarado y coincide con el código y las pruebas existentes.
No se observaron dependencias directas claramente redundantes. Durante la
implementación deben verificarse:

- compatibilidad de los rangos con el Python mínimo;
- resolución desde un entorno limpio;
- presencia de cada dependencia necesaria y sólo las necesarias;
- licencias efectivas de las versiones seleccionadas.

### 3.5 Pruebas existentes

La suite usa pytest y cubre:

- procesamiento de PDF, DOCX, PPTX, Markdown y TXT;
- validación de modelos y configuración;
- chunking, tokens y limpieza;
- catálogo SQLite, sincronizaciones e interrupciones;
- ChromaDB, recuperación, R0 y persistencia;
- parsing y orquestación de la CLI;
- salida Rich y progreso;
- integración con modelo real;
- ejecución del comando instalado fuera del repositorio;
- validación integral de los cinco formatos.

Las pruebas de aceptación existentes no deben modificarse. Podrán ampliarse o
ajustarse las pruebas unitarias directamente vinculadas al nuevo contrato informativo,
la versión `0.0.1` y la distribución.

No se ejecutaron pruebas durante la elaboración de este plan.

## 4. Referencias relevantes

La implementación se apoya en:

- RF-01 y RF-03 a RF-16: comandos, alcance, formatos, indexación y resultados;
- RF-21: ayuda de línea de comandos;
- RNF-01, RNF-02, RNF-05, RNF-07 y RNF-09: ejecución local, persistencia,
  modularidad, tolerancia y facilidad de uso;
- RT-01 a RT-03: paquete Python, ejecución fuera del repositorio y punto de entrada;
- RT-04 a RT-07: resolución independiente de rutas;
- RT-08 a RT-12: almacenamiento persistente, separado por modelo y compartido entre
  directorios;
- configuración aprobada: modelo `intfloat/multilingual-e5-small`, chunking `1000/150`,
  formatos PDF/DOCX/PPTX/Markdown/TXT;
- Plan 0009: salida informativa temprana y CLI instalada sin cargar módulos pesados;
- Plan 0011: R0 conservado tras la evaluación del benchmark;
- `.github/copilot-instructions.md`: empaquetado, licencias, experimentos, pruebas,
  alcance y conservación de archivos originales.

Las nuevas funcionalidades informativas no requieren cambios en la especificación:
documentan y exponen capacidad ya existente o metadatos del paquete.

## 5. Cambios necesarios

### 5.1 Nombre de distribución y metadatos

Actualizar `[project]` en `pyproject.toml` con el nombre de distribución aprobado.
El nombre definitivo queda pendiente porque `semantic-search` no está disponible.

Los metadatos deben incluir:

- versión: `0.0.1`;
- descripción exacta: `Local semantic document search from the command line`;
- autor: `Esteban Calabria`, sin correo;
- README como descripción larga;
- requisito Python mínimo revisado y conservado en `>=3.11` si la validación confirma
  compatibilidad;
- licencia del proyecto;
- URLs:
  - repositorio,
  - README/documentación,
  - incidencias;
- keywords prudentes que describan CLI, búsqueda semántica y documentos;
- clasificadores válidos para Alpha, consola/CLI, Python 3.11, sistema independiente
  y licencia aprobada;
- punto de entrada `semantic-search`.

El número `0.0.1` debe existir solamente en `pyproject.toml` y en documentación
histórica o ejemplos donde sea contenido visible, no como constante de ejecución.
La CLI obtendrá la versión mediante `importlib.metadata` y los metadatos de la
distribución instalada.

Si el nombre de distribución cambia, el código debe consultar el nombre aprobado.
No se debe inferir la versión desde `README.md`, Git, una constante manual o la fecha.

### 5.2 CLI informativa

Implementar los siguientes caminos en `cli/`, manteniendo `app.py` mínimo:

#### `semantic-search --version`

- debe finalizar con código 0;
- debe mostrar únicamente la versión instalada y una etiqueta mínima;
- no debe crear `Config`;
- no debe abrir SQLite o ChromaDB;
- no debe resolver rutas persistentes;
- no debe cargar el modelo;
- no debe importar `chromadb`, `sentence_transformers`, `torch` o
  `index_synchronizer`;
- no debe requerir consulta.

#### `semantic-search about`

- debe reconocer `about` antes de la validación de una búsqueda;
- debe finalizar con código 0;
- debe mostrar:
  - Nombre: Semantic Search;
  - versión instalada;
  - descripción;
  - autor;
  - repositorio;
  - formatos admitidos;
  - modelo predeterminado;
  - licencia;
- debe usar metadatos instalados para nombre, versión, descripción, autor, repositorio
  y licencia;
- debe obtener formatos y modelo desde `Config`, sin abrir persistencia;
- no debe construir `EmbeddingModel`, `IndexSynchronizer`, `SemanticSearch` ni
  `VectorStore`.

La propuesta mantiene la CLI plana: `about` pasa a ser un valor reservado del
argumento posicional y queda descrito explícitamente en `--help`. Esto evita romper
la sintaxis existente `semantic-search "consulta"`. La consecuencia y alternativa se
detallan como decisión D2.

#### `semantic-search` sin parámetros

- debe finalizar con código 0;
- debe mostrar nombre, versión instalada, descripción y autor;
- debe indicar `semantic-search --help`;
- no debe iniciar sincronización, indexación o búsqueda;
- no debe cargar ni descargar modelos;
- no debe crear almacenamiento persistente.

#### `semantic-search --help`

- debe terminar con código 0;
- debe conservar todos los parámetros existentes;
- debe conservar la forma directa de búsqueda;
- debe mencionar `about`;
- no debe cargar componentes pesados.

### 5.3 Licencia del proyecto

Crear `LICENSE` con MIT y copyright de Esteban Calabria si la adopción de MIT queda
aprobada junto con este plan.

La licencia del proyecto debe referirse al código y documentación originales. README
debe aclarar que MIT:

- no cambia las licencias de ChromaDB, Sentence Transformers, PyMuPDF y demás
  dependencias;
- no autoriza redistribuir documentos o datasets de terceros;
- no cubre automáticamente el modelo `multilingual-e5-small`;
- no reemplaza las atribuciones particulares de los casos experimentales.

Los datasets experimentales no deben incluirse en wheel ni sdist. Las licencias y
manifestaciones existentes de los casos 0001 a 0003 deben permanecer intactas.

Durante la implementación debe documentarse una revisión de las licencias de las
dependencias directas. La instalación observada identifica como riesgo material que
PyMuPDF se declare dual: AGPL-3.0 o licencia comercial de Artifex. Esto no se trata
como conclusión jurídica ni como incompatibilidad automática con el código MIT, pero
sí exige dejar explícito:

- bajo qué opción se espera usar PyMuPDF;
- las restricciones que pueden afectar redistribuciones o uso comercial combinados;
- si el alcance público Alpha acepta esa condición;
- que reemplazar PyMuPDF no está cubierto por este plan.

Si esa condición no resulta aceptable, la implementación debe detenerse y solicitar
una decisión sobre una dependencia PDF alternativa; no se incorporará una
alternativa no aprobada durante este plan.

También debe verificarse y documentarse la licencia efectiva del modelo predeterminado,
sin agregar el modelo o sus pesos a la distribución.

### 5.4 README

Reescribir `README.md` para describir únicamente el comportamiento implementado:

1. descripción y objetivo;
2. características actuales;
3. requisitos: Python 3.11 y acceso inicial al modelo cuando no esté en caché;
4. instalación desde PyPI usando el nombre de distribución aprobado;
5. ejemplos reales de búsqueda, rutas, filtros, profundidad, `--fast`, `--reindex`,
   `--show-chunks`, `--verbose`, `about`, `--version` y ayuda;
6. comandos y parámetros tal como aparecen en la CLI;
7. formatos admitidos y limitación OCR para PDF sin texto extraíble;
8. indexación local, persistencia, sincronización incremental y almacenamiento por
   modelo;
9. modelo predeterminado y cache;
10. limitaciones reales, sin presentar mejoras futuras como disponibles;
11. autor y texto:
    `Developed by Esteban Calabria, Microsoft Certified Trainer (MCT).`;
12. licencia MIT condicionada a la aprobación, con aclaración sobre terceros;
13. enlaces al repositorio, documentación, issues y changelog.

Debe eliminarse el lenguaje de “proyectado” o “previsto” cuando describa funcionalidad
ya implementada. Debe evitarse prometer una publicación hasta que el paquete exista en
PyPI.

### 5.5 CHANGELOG

Crear `CHANGELOG.md` para `0.0.1` con:

- fecha de preparación o publicación solo cuando esté disponible y aprobada;
- capacidades iniciales realmente implementadas;
- formatos admitidos;
- indexación incremental;
- búsqueda con R0;
- comandos informativos;
- problemas conocidos;
- enlaces de comparación/versiones solo cuando exista un destino real.

No debe incluir cambios del algoritmo que el Plan 0011 no autorizó.

### 5.6 Configuración de construcción y contenido

Conservar `setuptools.build_meta` como backend. Ajustar su configuración únicamente
cuando la validación de metadatos o contenido lo exija.

La distribución debe incluir:

- `app.py`;
- `config.py`;
- `embedding_model.py`;
- `file_system.py`;
- `index_synchronizer.py`;
- `semantic_search.py`;
- `vector_store.py`;
- paquetes `cli`, `catalog`, `document_processing` y `models`;
- metadatos, README, licencia y changelog donde corresponda.

No debe incluir en wheel ni sdist:

- `experiments/`;
- corpus, consultas o resultados experimentales;
- documentos SciFact/BEIR/StratRAG/NFCorpus;
- SQLite o ChromaDB;
- embeddings o pesos de modelo;
- cachés;
- `.venv`;
- `.pytest_cache`, `__pycache__` o `*.pyc`;
- archivos temporales;
- documentos privados o rutas absolutas del usuario.

Los tests pueden permanecer únicamente en la sdist si el backend los incluye como
fuentes; no deben convertirse en paquetes instalados del wheel. El criterio de
aceptación se basa en inspeccionar ambos artefactos, no en confiar en la configuración
de forma abstracta.

Los artefactos temporales de construcción se generarán fuera del repositorio.

## 6. Archivos y componentes involucrados

### Modificación prevista

| Archivo/componente | Cambio previsto |
|---|---|
| `pyproject.toml` | versión, nombre aprobado, autor, URLs, licencia, clasificadores y build/dev |
| `cli/commands.py` | sin parámetros, `--version` y `about`, sin inicializar componentes pesados |
| `cli/output.py` | presentación de identidad, versión y `about` |
| `README.md` | instalación y documentación real |
| `tests/test_cli_commands.py` | contratos unitarios de los nuevos caminos informativos |
| `tests/test_packaging.py` | metadatos, artefactos, instalación limpia y ejecución externa |
| `.gitignore` | solo si la construcción o validación revela artefactos no cubiertos |

### Creación prevista

| Archivo | Propósito |
|---|---|
| `LICENSE` | texto MIT para código y documentación originales |
| `CHANGELOG.md` | registro de la versión inicial `0.0.1` |

### Lectura y verificación, sin modificación prevista

- `app.py`;
- `config.py`;
- `embedding_model.py`;
- `document_processing/`;
- `catalog/`;
- `models/`;
- `file_system.py`;
- `index_synchronizer.py`;
- `semantic_search.py`;
- `vector_store.py`;
- pruebas de aceptación y fixtures;
- `spec/`;
- `experiments/` y sus manifests/licencias.

Si una prueba integrada revela que un componente de producción debe cambiar, se
detendrá la implementación y se informará al mantenedor, porque sería una desviación
material respecto de este plan.

## 7. Pasos ordenados de implementación

1. Aprobar el nombre de distribución disponible en PyPI y resolver la condición de
   licencia de PyMuPDF.
2. Actualizar metadatos, licencia y dependencias de desarrollo necesarias para
   construir y verificar la distribución.
3. Implementar la resolución de metadatos instalados y los tres flujos informativos,
   conservando el flujo de búsqueda.
4. Añadir las pruebas unitarias nuevas y ajustar únicamente expectativas unitarias
   incompatibles con `0.0.1` o el comportamiento requerido.
5. Reescribir README y crear CHANGELOG.
6. Ejecutar las pruebas unitarias y de integración existentes, sin modificar
   expectativas de aceptación para ocultar fallos.
7. Construir wheel y sdist fuera del repositorio.
8. Inspeccionar ambos artefactos: módulos, metadatos, dependencias, archivos excluidos,
   README, licencia y punto de entrada.
9. Crear un entorno virtual limpio y un directorio temporal externo.
10. Instalar el wheel sin acceder al repositorio y ejecutar `--version`, `about` y
    `--help` desde ese directorio.
11. Ejecutar `semantic-search` sin parámetros y confirmar que no crea almacenamiento.
12. En el entorno instalado, crear documentos controlados fuera del repositorio,
    indexarlos, buscar, cerrar y repetir la búsqueda para comprobar persistencia y
    reutilización.
13. Instalar desde la sdist en otro entorno limpio o, si el backend de pip requiere
    build, construir e instalar el wheel resultante desde la sdist.
14. Ejecutar la verificación final de metadatos y contenido, registrar limitaciones y
    dejar el paquete preparado sin publicarlo.

Los pasos forman una sola secuencia y un solo resultado; no habilitan publicaciones ni
gates parciales.

## 8. Criterios de aceptación

El Plan 0012 se considera implementado cuando:

1. la versión instalada es `0.0.1`;
2. la versión proviene de los metadatos de `pyproject.toml`, sin literal ejecutable
   duplicado;
3. `about`, `--version` y la invocación sin parámetros muestran la misma versión;
4. `--version` no carga modelos ni abre persistencia;
5. `about` muestra todos los campos solicitados y no carga componentes pesados;
6. la invocación sin parámetros muestra identidad, autor y ayuda, sin buscar;
7. `--help` conserva los flags, tipos y opciones existentes;
8. el comando de consola funciona desde otro directorio;
9. wheel y sdist se construyen sin errores;
10. ambos artefactos contienen los módulos necesarios y no contienen experimentos,
    índices, modelos, cachés o documentos privados;
11. el wheel incluye metadatos correctos y el punto de entrada `semantic-search`;
12. el README de instalación usa el nombre de distribución finalmente aprobado;
13. MIT y las licencias de terceros están separadas y documentadas;
14. PyMuPDF y la licencia del modelo predeterminado tienen una decisión registrada;
15. el paquete puede instalarse en un Python limpio;
16. una búsqueda real indexa documentos fuera del repositorio y encuentra un resultado
    relevante;
17. una segunda ejecución reutiliza el índice sin regenerar documentos sin cambios;
18. las pruebas automatizadas pasan;
19. no se publica ni se modifica un registro PyPI durante el trabajo;
20. no se ejecutan commits, pushes, tags ni releases.

## 9. Pruebas requeridas

### 9.1 CLI

- sin argumentos: código 0, identidad, versión, autor, `--help` y cero efectos;
- `about`: todos los campos, formato del repositorio, código 0 y cero componentes
  pesados;
- `--version`: texto y versión exacta, código 0 y cero configuración/persistencia;
- `--help`: código 0, opciones antiguas completas y referencia a `about`;
- comandos informativos con `CliRunner` y desde el ejecutable instalado;
- búsqueda normal: sin regresión de todas las opciones existentes;
- `--fast`, `--reindex`, formatos, profundidad, score y top siguen funcionando.

### 9.2 Metadatos

- `importlib.metadata` devuelve nombre, versión, autor, descripción y URLs esperados;
- la dependencia `README` se representa como descripción larga;
- la licencia MIT está declarada y el archivo está incluido;
- las dependencias de ejecución declaradas son instalables;
- el clasificador Alpha y el entorno Console están presentes;
- no se inventan correos u otros datos personales.

### 9.3 Construcción e instalación

- construir wheel y sdist en directorios temporales externos;
- verificar inventario de ambos artefactos;
- instalar wheel en un entorno sin editable del repositorio;
- ejecutar los comandos con CWD diferente y sin `PYTHONPATH` hacia el repositorio;
- instalar/compilar desde sdist y repetir controles informativos;
- confirmar que los imports de producción no dependen de archivos no empaquetados.

### 9.4 Integración real

- crear documentos controlados en un directorio temporal;
- ejecutar indexación y búsqueda con el modelo predeterminado;
- comprobar resultado relevante y fragmentos reales;
- repetir para confirmar reutilización;
- ejecutar búsqueda `--fast` para verificar persistencia;
- confirmar que bases e índices se crean en almacenamiento de usuario, no junto a los
  documentos;
- verificar que los documentos originales conservan su contenido y no se eliminan.

## 10. Riesgos y limitaciones

1. **Nombre PyPI bloqueado.** `semantic-search` está ocupado. La publicación no puede
   realizarse con ese nombre de distribución salvo que se adquiera/obtenga control, lo
   que está fuera de alcance. El comando de consola sí puede conservar el nombre.
2. **Licencia de PyMuPDF.** La condición AGPL/comercial puede restringir redistribución
   y uso combinado. No debe ocultarse bajo la licencia MIT del código propio.
3. **Licencia del modelo.** El modelo se descarga de un tercero; sus pesos no son parte
   del wheel y conservan una licencia independiente.
4. **Datasets.** Los manifests experimentales muestran restricciones distintas para
   StratRAG, NFCorpus y SciFact. La licencia MIT no concede derechos sobre sus textos.
5. **CLI plana.** Reservar `about` como consulta informativa impide buscar literalmente
   la palabra `about` sin una futura sintaxis adicional. Evitar un rediseño de comandos
   supera el alcance y preserva compatibilidad.
6. **Primera descarga del modelo.** Una instalación limpia requiere red o una caché
   existente para realizar una búsqueda real por primera vez, aunque el procesamiento
   y almacenamiento sean locales.
7. **Tamaño de dependencias.** La distribución puede ser pequeña, pero instalarla
   resolverá dependencias pesadas de embeddings y ML.
8. **Versión Alpha.** La versión `0.0.1` comunica una primera versión inestable y no
   promete compatibilidad de API.
9. **Metadatos de origen local.** Los comandos informativos deben probarse desde una
   instalación real; el acceso a metadatos no instalado desde un checkout sin instalar
   no es un escenario público soportado.

## 11. Decisiones pendientes

### D1 — Nombre de distribución PyPI

Debe aprobarse un nombre disponible. Esta decisión es bloqueante para completar la
implementación y documentación de instalación.

El nombre elegido no debe confundirse con el punto de entrada: el paquete puede
instalarse con otro nombre y continuar exponiendo el comando `semantic-search`.

### D2 — Forma de incorporar `about`

Recomendación del plan: reservar `about` dentro de la invocación plana actual y
mostrarlo en la ayuda.

Alternativa: introducir un grupo Typer con subcomandos, lo que normalmente obligaría a
una forma como `semantic-search search "consulta"` o requeriría lógica de parsing
personalizada. Esa alternativa rompe o complica la CLI existente y no se recomienda.

### D3 — Aceptación de MIT y PyMuPDF

Confirmar que:

- MIT es aceptable para el código original;
- la opción AGPL de PyMuPDF es aceptable para el alcance público inicial o que se cuenta
  con otra base/licencia válida;
- la documentación de la limitación es suficiente o se requiere asesoramiento legal
  específico.

### D4 — Fecha del changelog

La fecha no debe inventarse. Durante la preparación puede usarse “Unreleased”; la
fecha de `0.0.1` puede fijarse únicamente al cerrar la preparación o la futura
publicación aprobada.

## 12. Entregables

1. `pyproject.toml` preparado para `0.0.1` y el nombre de distribución aprobado.
2. CLI instalada con `about`, `--version`, invocación sin parámetros y ayuda completa.
3. `LICENSE` con MIT, si se aprueba D3.
4. `README.md` actualizado.
5. `CHANGELOG.md` para `0.0.1`.
6. Pruebas unitarias e integradas de packaging y CLI.
7. Evidencia local de construcción e instalación de wheel y sdist.
8. Registro de licencias, limitaciones y contenido excluido.
9. Ningún artefacto publicado, commit, push, tag o release.

## 13. Actividad futura, fuera del Plan 0012

Una vez que el paquete haya sido preparado y aprobado:

1. publicar `0.0.1` en PyPI;
2. instalarlo desde PyPI en un entorno limpio, sin utilizar el repositorio local;
3. ejecutar comandos informativos;
4. indexar documentos reales;
5. ejecutar búsquedas semánticas;
6. verificar persistencia y reutilización del índice;
7. confirmar el comportamiento como usuario común.

La publicación en LinkedIn solo se realizará después de validar satisfactoriamente esa
instalación pública. Esta actividad no forma parte de Plan 0012 ni queda autorizada
por su aprobación.

## 14. Exclusión explícita de implementación

Este documento no implementa cambios ni autoriza por sí mismo publicar. El mantenedor
debe revisar el plan, resolver D1 a D3 y aprobar explícitamente su ejecución. Hasta
entonces no se modificará el comportamiento de la aplicación, no se cambiará el
versionado efectivo, no se construirán artefactos de distribución y no se publicará
nada.
