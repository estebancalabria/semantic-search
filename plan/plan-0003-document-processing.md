# Plan 0003 — Procesamiento documental

## Estado

**Implementado y validado técnicamente por Plan 0008.** El cierre definitivo del proyecto permanece pendiente de la prueba manual posterior y de la conformidad del usuario.

Prompt registrado: [prompt-0003-document-processing.prompt.md](../.github/prompts/prompt-0003-document-processing.prompt.md)

## 1. Objetivo

Implementar, una vez aprobado este plan, el procesamiento completo de documentos de los cinco formatos admitidos:

- extracción de texto y metadatos mediante un procesador específico;
- limpieza y normalización compartida;
- división en fragmentos con tamaño máximo y overlap;
- creación de objetos `ChunkModel` que conserven la procedencia;
- punto de entrada único mediante `DocumentProcessor`.

La etapa terminará antes de generar embeddings y no incorporará SQLite, ChromaDB, sincronización ni búsqueda semántica.

## 2. Alcance

### Incluido

1. Crear el paquete `document_processing/` y sus ocho componentes previstos por la especificación.
2. Extraer contenido de:
   - PDF;
   - DOCX;
   - PPTX;
   - Markdown;
   - TXT.
3. Conservar metadatos de:
   - página;
   - diapositiva;
   - sección de Markdown.
4. Centralizar la limpieza de texto y no duplicarla en los extractores específicos.
5. Aplicar `chunk_size = 1000` caracteres y `chunk_overlap = 150` caracteres mediante `TextChunker`.
6. Procurar cortes por párrafos, oraciones y palabras, con corte por caracteres como último recurso.
7. Generar todos los chunks sin perder contenido y sin superar el tamaño configurado.
8. Manejar documentos vacíos o sin texto útil mediante un resultado vacío, dejando el registro de estado `no_text`, `empty` o `garbled` para una etapa coordinadora posterior.
9. Propagar explícitamente los errores de apertura, corrupción, cifrado, permisos o lectura para que una etapa futura pueda clasificarlos como `corrupt`, `encrypted`, `locked` o `unexpected`.
10. Reutilizar `Config`, `FileSystem` y `ChunkModel`.
11. Declarar las dependencias documentales necesarias en `pyproject.toml`.
12. Añadir pruebas con `pytest`, documentos temporales y contenido exacto.

### No incluido

- Generación, simulación o validación mediante embeddings.
- Carga de `intfloat/multilingual-e5-small` o incorporación de Sentence Transformers.
- Almacenamiento en ChromaDB o catálogo SQLite.
- `IndexSynchronizer`, `EmbeddingModel`, `VectorStore`, `SemanticSearch` o CLI.
- OCR para PDF escaneados.
- Formatos `.doc`, `.ppt` o documentos distintos de los cinco admitidos.
- Descarga o modificación de documentos reales.
- Cambios a la especificación o al README.
- Modificación de contratos existentes sin resolver las incompatibilidades descritas en la sección 10.

## 3. Situación inicial

Los resultados de los Planes 0001 y 0002 ya están presentes:

- `Config` en `config.py` define:
  - `chunk_size = 1000`;
  - `chunk_overlap = 150`;
  - los formatos admitidos;
  - el tamaño máximo de archivo;
  - la ruta de almacenamiento independiente de la carpeta examinada.
- `FileSystem` en `file_system.py` encapsula la existencia, metadatos, normalización y hash de archivos.
- `ChunkModel` en `models/chunk_model.py` contiene:
  - `id`;
  - `file_path`;
  - `text`;
  - `chunk_index`;
  - `page`;
  - `slide`;
  - `embedding`;
  - validación y serialización de metadatos.
- `pyproject.toml` publica `models` y `catalog`, pero todavía no incorpora las bibliotecas de extracción documental ni el futuro paquete `document_processing`.
- No existe todavía `document_processing/`.

Esta etapa no duplicará `Config`, la lectura física centralizada o las validaciones de `ChunkModel`.

## 4. Referencias relevantes de la especificación

Las referencias corresponden a [spec/Semantic Search.md](../spec/Semantic%20Search.md).

| Área | Referencias |
|---|---|
| Formatos admitidos y etapas de procesamiento | Secciones 4.1 y 4.2 |
| Conservación de origen | RF-17, RF-18 y Sección 8 |
| Documentos sin texto o con errores | RF-17, RF-18 y RT-21 |
| Modularidad y extensibilidad | RNF-04, RNF-05 y RNF-08 |
| Procesamiento incremental y por lotes futuro | RNF-03 y RNF-04 |
| Independencia entre componentes | RNF-06 y RT-26 |
| Conservación del documento original | RT-24 |
| Valores centralizados de chunking | RT-25 |
| Estrategia de chunking | “Especificación técnica”, sección 2 |
| Tamaño en caracteres frente a tokens | “Especificación técnica”, sección 3 |
| Flujo de extracción a embeddings | “Especificación técnica”, sección 4 |
| Contratos documentales | “Document Processing” |
| Contrato de chunks | “Model”, `ChunkModel` |
| Pruebas obligatorias | `DOC-001`, `DOC-002` y `CHK-001` |
| Aislamiento y repetibilidad de pruebas | “Especificación de pruebas automatizadas”, secciones 1 y 7 |
| Dependencias de extracción | “Librerías Utilizadas” |

## 5. Archivos y clases involucrados

### Se crearán únicamente durante una implementación aprobada

- `document_processing/__init__.py`
  - exportará `DocumentProcessor` como punto de entrada público;
  - no expondrá detalles internos de los parsers, salvo que un test importe específicamente el procesador definido por la especificación.
- `document_processing/document_processor.py`
  - `DocumentProcessor`;
  - `__init__(chunk_size, chunk_overlap)`;
  - `process(path)`;
  - `_get_processor(extension)`.
- `document_processing/pdf_processor.py`
  - `PdfProcessor`;
  - `extract(path)`.
- `document_processing/docx_processor.py`
  - `DocxProcessor`;
  - `extract(path)`.
- `document_processing/pptx_processor.py`
  - `PptxProcessor`;
  - `extract(path)`.
- `document_processing/markdown_processor.py`
  - `MarkdownProcessor`;
  - `extract(path)`.
- `document_processing/txt_processor.py`
  - `TxtProcessor`;
  - `extract(path)`.
- `document_processing/text_cleaner.py`
  - `TextCleaner`;
  - `clean(text)`;
  - `_normalize_unicode(text)`;
  - `_normalize_whitespace(text)`;
  - `_remove_control_characters(text)`;
  - `_fix_hyphenation(text)`.
- `document_processing/text_chunker.py`
  - `TextChunker`;
  - `__init__(chunk_size, chunk_overlap)`;
  - `split(text, source_metadata)`;
  - `_find_split_point(text, start, max_length)`;
  - `_calculate_next_start(chunk_end)`.
- `tests/test_pdf_processor.py`
- `tests/test_docx_processor.py`
- `tests/test_pptx_processor.py`
- `tests/test_markdown_processor.py`
- `tests/test_txt_processor.py`
- `tests/test_text_cleaner.py`
- `tests/test_text_chunker.py`
- `tests/test_document_processor.py`
- `tests/conftest.py`, solamente si reduce duplicación real entre fixtures temporales.
- `tests/fixtures/`, únicamente para los documentos cuya creación está definida por la especificación o por este plan.

### Archivos existentes previstos para modificación

- `pyproject.toml`
  - incluir `document_processing` entre los paquetes;
  - declarar exclusivamente las dependencias de extracción y generación de fixtures que se aprueben.
- `models/chunk_model.py`
  - implementar los contratos aprobados de la sección 10 para `embedding` y `section`.
- `tests/test_chunk_model.py`
  - verificar el ciclo de vida aprobado de `embedding` y el metadato `section`.

No se prevén cambios a `Config`, `FileSystem`, `catalog/`, los demás archivos de `models/`, `app.py`, `cli/`, la especificación ni el README.

## 6. Modelo común de extracción

Los procesadores específicos compartirán una representación interna mínima de unidades de contenido. Cada unidad contendrá:

- `text`;
- cero o uno de los metadatos `page`, `slide`;
- `section` para Markdown;
- un orden estable.

Esta representación es interna a `document_processing/`; no se creará un modelo adicional en `models/` ni se expondrá como requisito público. Cada procesador devolverá una secuencia ordenada mediante una estructura tipada equivalente, sin conocer `TextChunker`.

Las unidades serán suficientes para impedir que una sola sección, página o diapositiva mezcle accidentalmente su metadato con otra. Si una unidad supera el tamaño máximo, `TextChunker` la dividirá conservando el mismo metadato.

`DocumentProcessor.process(path)` será el único flujo que:

1. normaliza la ruta;
2. obtiene y valida el formato;
3. selecciona el extractor;
4. extrae unidades en orden;
5. limpia cada texto;
6. descarta unidades sin texto útil;
7. envía cada unidad a `TextChunker`;
8. normaliza el índice global `chunk_index`;
9. devuelve los `ChunkModel` generados.

Los extractores no limpiarán, dividirán ni crearán chunks por separado. La orquestación no utilizará SQL, ChromaDB, Sentence Transformers ni embeddings.

## 7. Estrategia de extracción por formato

### 7.1. PDF

`PdfProcessor` utilizará PyMuPDF.

1. Abrir el documento en modo de solo lectura.
2. Recorrer sus páginas en orden.
3. Extraer texto mediante la API de texto de página.
4. Emitir una unidad por página, incluso si la página está vacía; `DocumentProcessor` decidirá después si se omite por falta de texto útil.
5. Etiquetar la primera página como `page = 1`.
6. No intentar OCR.
7. No capturar ni convertir silenciosamente excepciones de cifrado, corrupción o acceso.

La representación exacta para DOC-001 será una secuencia de tres unidades, cada una con su texto y página.

### 7.2. DOCX

`DocxProcessor` utilizará python-docx, pero no concatenará primero todos los párrafos y después todas las tablas.

1. Abrir el documento en modo de solo lectura.
2. Recorrer en orden los elementos del cuerpo del documento.
3. Para un párrafo, extraer su texto.
4. Para una tabla, recorrer las filas y celdas en orden y emitir cada valor de celda por separado para preservar las relaciones de orden verificables.
5. Mantener la secuencia intercalada de párrafo, tabla y párrafo.
6. No extraer encabezados, pies de página, notas ni contenido no exigido.
7. No inventar un metadato de página.

El procesador puede devolver una unidad textual agregada cuando conserva estrictamente el orden, o una unidad por elemento. La estrategia preferida es una unidad por párrafo y una por celda, lo que mantiene el orden explícito sin introducir el algoritmo de chunking en el extractor. La decisión no afecta el resultado final observable de DOC-002.

### 7.3. PPTX

`PptxProcessor` utilizará python-pptx.

1. Abrir la presentación en modo de solo lectura.
2. Recorrer diapositivas en orden.
3. Recorrer las formas de cada diapositiva en el orden del modelo XML.
4. Extraer texto únicamente de formas que expongan contenido textual.
5. Recorrer tablas, cuando correspondan, por fila y celda sin duplicar su texto.
6. Concatenar las formas de una diapositiva con saltos de línea útiles dentro de una sola unidad.
7. Etiquetar la primera diapositiva como `slide = 1`.
8. No extraer imágenes ni realizar OCR.

### 7.4. Markdown

`MarkdownProcessor` utilizará markdown-it-py.

1. Leer el archivo mediante `TxtProcessor` o una función de decodificación común, sin duplicar la política de codificaciones.
2. Obtener los tokens estructurales del documento.
3. Reconstruir texto legible sin marcadores de formato.
4. Preservar encabezados como separadores estructurales.
5. Agrupar contenido bajo la última jerarquía de encabezado que lo contiene.
6. Emitir una unidad por sección, con `section` igual al texto del encabezado.
7. Mantener listas como líneas, enlaces con su texto visible, código como contenido y reglas horizontales como separación, sin convertir el archivo en HTML.
8. No eliminar puntuación ni alterar minúsculas/mayúsculas.

Para contenido previo al primer encabezado, se usará `section = None`.

### 7.5. TXT

`TxtProcessor` será la única capa que conoce la política de lectura de archivos de texto sin parser especializado.

1. Leer los bytes mediante `FileSystem` u operaciones de lectura encapsuladas por esta etapa, sin modificar el documento.
2. Aplicar UTF-8 con BOM cuando esté presente.
3. Aplicar UTF-16 con BOM cuando corresponda.
4. Intentar UTF-8 sin BOM.
5. Utilizar `charset-normalizer` como detección de respaldo, únicamente cuando las estrategias anteriores no produzcan una decodificación confiable.
6. Exigir una confianza alta o equivalencia inequívoca de candidatos antes de aceptar la detección de respaldo; si la detección es ambigua, producir un error explícito.
7. Conservar saltos de línea relevantes y emitir una sola unidad sin metadatos adicionales.
8. Propagar errores de lectura o una excepción específica de contenido ilegible; no reemplazar silenciosamente caracteres ni aplicar una política destructiva de `errors=replace`.

Ningún procesador escribirá en los archivos de origen.

## 8. Limpieza y normalización

`TextCleaner` operará en cuatro pasos internos, en este orden:

1. `_remove_control_characters`
   - elimina controles distintos de tabulación y salto de línea;
   - conserva el separador estructural entre líneas.
2. `_normalize_unicode`
   - aplica Unicode NFC;
   - no translitera ni elimina acentos;
   - no convierte el texto a minúsculas.
3. `_fix_hyphenation`
   - no une automáticamente secuencias alfabéticas separadas por `-\n` o `-\r\n`;
   - corrige únicamente cuando ocurra una de estas condiciones verificables:
     - el par exacto de fragmentos pertenece a una lista conservadora y versionada de reparaciones aprobadas; la entrada inicial será `("auto", "matización") -> "automatización"`;
     - o la palabra concatenada aparece exactamente, sin guion, en otra parte de la misma unidad de texto;
   - una reparación fuera de esas condiciones no tendrá fallback general;
   - cada nueva entrada de la lista conservadora deberá acompañarse de una prueba explícita;
   - conserva el guion y el salto de línea cuando la palabra resultante no pueda confirmarse;
   - no modifica guiones semánticos, palabras compuestas ni expresiones legítimas como `estado-del-arte`, `costo-beneficio` o `bienestar-social`;
   - no incorpora una dependencia lingüística o un diccionario externo en esta etapa.
4. `_normalize_whitespace`
   - convierte finales de línea a `\n`;
   - convierte tabulaciones y espacios repetidos en un solo espacio dentro de una línea;
   - recorta espacios alrededor de líneas;
   - reduce saltos de línea vacíos redundantes conservando el límite de párrafos;
   - recorta únicamente el principio y final global.

No se eliminarán stopwords, puntuación, números, símbolos, mayúsculas, minúsculas ni acentos. Si la entrada limpia queda vacía, `clean()` devolverá una cadena vacía para que `DocumentProcessor` omita esa unidad sin crear un chunk.

## 9. Estrategia de chunking

### 9.1. Configuración y validación

`TextChunker` validará las mismas invariantes que `Config`:

- `chunk_size > 0`;
- `0 <= chunk_overlap < chunk_size`.

La implementación predeterminada recibirá los valores desde `Config` por medio de `DocumentProcessor`; los valores no se duplicarán como constantes locales.

### 9.2. Selección de cortes

Para cada unidad limpia:

1. Si el texto restante cabe, devolverlo completo.
2. En la ventana máxima de `chunk_size`, buscar un punto de corte en este orden:
   - final de párrafo;
   - final de oración;
   - límite entre palabras;
   - `start + chunk_size` cuando no exista una alternativa.
3. No seleccionar un punto anterior que produzca un fragmento vacío.
4. No superar `chunk_size` incluso cuando existe un separador cercano después del límite.
5. Calcular el siguiente inicio con `chunk_end - chunk_overlap`.
6. Garantizar progreso cuando el overlap sea igual o mayor que el punto de corte efectivo.
7. Repetir hasta consumir todo el texto.

El solapamiento se define en caracteres. Un corte semántico puede reducir la longitud del chunk, y `_calculate_next_start(chunk_end)` deberá asegurar que el siguiente fragmento mantiene hasta `chunk_overlap` caracteres cuando existen.

El chunking se ejecuta independientemente dentro de cada unidad de contenido extraída. No se aplica overlap entre unidades correspondientes a páginas, diapositivas o secciones diferentes, ni se concatenan sus textos para forzar un fragmento común. Al terminar una unidad se reinicia el cálculo local de inicio y overlap; el único estado que continúa entre unidades es la numeración global de `chunk_index`.

### 9.3. Conservación de contenido

En CHK-001 se empleará el texto repetitivo sin espacios, por lo que `_find_split_point` deberá elegir los límites posicionales exactos:

- `0:1000`;
- `850:1850`;
- `1700:2700`;
- `2550:3000`.

Para entradas con límites semánticos, la reconstrucción completa se verificará concatenando cada chunk y eliminando su overlap respecto del anterior. Ningún tramo no solapado podrá desaparecer.

### 9.4. Progresividad y memoria

`TextChunker.split` conservará la firma pública y devolverá los objetos esperados. Internamente podrá calcular cada fragmento de forma progresiva y cederlo a la lógica coordinadora en lugar de precalcular todas las combinaciones. La implementación evitará duplicar todas las unidades y chunks del documento simultáneamente.

La normalización completa de cada unidad seguirá requiriendo memoria proporcional a esa unidad, no a todos los documentos.

### 9.5. Metadatos e identificadores

Cada chunk conservará:

- la ruta absoluta del documento;
- `page` o `slide` cuando provenga de ese tipo de unidad;
- `section` cuando corresponda a Markdown;
- exclusivamente los metadatos propios de su unidad de origen, sin heredar los de la unidad anterior;
- un `chunk_index` global, consecutivo y único desde cero para todo el documento;
- un identificador determinista basado en la ruta normalizada y `chunk_index`.

El identificador será el SHA-256 hexadecimal de la ruta absoluta normalizada y del `chunk_index`:

`sha256(file_path_absoluta_normalizada + ":" + chunk_index)`

Se utilizará la representación hexadecimal completa. El identificador no incorporará el embedding, el texto ni metadatos de ChromaDB, por lo que el mismo documento y la misma posición producirán siempre el mismo identificador.

### 9.6. Documentos vacíos

- No se emitirán chunks para texto vacío o compuesto solo por espacios.
- Una extracción vacía terminará con lista vacía, no con una excepción.
- Los errores de parser, cifrado, permisos o corrupción no se convertirán en listas vacías.
- Esta etapa no construirá `FileModel` ni guardará códigos `no_text`, `empty`, `garbled`, `encrypted`, `corrupt` o `locked`; esa clasificación pertenece a la coordinación futura.

## 10. Integración y contratos aprobados

### 10.1. `ChunkModel.embedding`

La implementación actual exige resolver la siguiente incompatibilidad:

- `DocumentProcessor` debe producir chunks antes de `EmbeddingModel`;
- el prompt excluye explícitamente la generación de embeddings;
- `ChunkModel.validate()` exige actualmente que `embedding` contenga al menos un valor;
- `to_metadata()` llama a `validate()` y, por tanto, no puede serializar un chunk aún no embebido.

Decisión aprobada:

1. Permitir que `ChunkModel.embedding` sea opcional, con valor por defecto `None`.
2. Permitir que un chunk documental exista y se valide antes de generar su embedding.
3. Cuando `embedding` esté presente, conservar la validación de secuencia no vacía con valores numéricos y finitos.
4. Mantener no obligatorio el embedding en la validación propia de esta etapa.
5. Verificar su obligatoriedad antes de almacenar el chunk en `VectorStore`, durante una etapa posterior.
6. Crear los chunks de esta etapa con `embedding = None`.
7. No introducir vectores ficticios, marcadores ni dependencias de Sentence Transformers.

Esta decisión queda aprobada y será aplicada únicamente al iniciar la implementación del Plan 0003.

### 10.2. Sección de Markdown

La implementación actual exige resolver la siguiente incompatibilidad:

- el prompt exige conservar la sección;
- la especificación indica que `TextChunker` conserva metadatos como sección;
- `ChunkModel` solamente posee `page` y `slide`;
- `to_metadata()` no puede representar `section`.

Decisión aprobada:

1. Añadir `section: str | None = None` al final del contrato de `ChunkModel` para conservar compatibilidad con llamadas existentes por palabras clave.
2. Conservar los atributos y métodos existentes.
3. Validar `section` como una cadena no vacía cuando esté informada.
4. Incluirlo en `to_metadata()` cuando corresponda.
5. Conservar `page` para PDF y `slide` para PPTX.
6. Mantener mutuamente significativos los metadatos; para un chunk Markdown se usará `section`, mientras que `page` y `slide` permanecerán en `None`.

Esta decisión queda aprobada y será aplicada únicamente al iniciar la implementación del Plan 0003.

### 10.3. Firmas nombradas por la especificación

La implementación real conserva `ChunkModel.to_document()`, no el nombre especificado originalmente como `to_chroma_document()`. El plan utilizará el contrato existente `to_document()` y no volverá a introducir acoplamiento con ChromaDB.

La especificación llama `to_chroma_metadata()`, mientras que el Plan 0002 aprobó y la implementación usa `to_metadata()`. El plan continuará usando `to_metadata()`.

Estas dos diferencias ya están resueltas por la etapa anterior y no requieren una modificación adicional.

### 10.4. Validación posterior del límite de tokens

Esta etapa no importará Sentence Transformers ni conocerá el tokenizador.

El contrato de salida permitirá que una etapa posterior:

1. reciba cada `ChunkModel`;
2. añada el prefijo `passage:`;
3. utilice el tokenizador de `EmbeddingModel`;
4. mida tokens incluyendo prefijo y tokens especiales;
5. vuelva a dividir un chunk demasiado largo;
6. conserve `file_path`, `page`, `slide`, `section` y el orden;
7. genere embeddings únicamente para entradas compatibles.

Para no perder información y mantener el orden, el límite de tokens deberá revisarse antes de almacenar o generar embeddings, no truncando silenciosamente dentro de `TextChunker`. La etapa 0003 verificará como límite propio únicamente la longitud en caracteres.

## 11. Dependencias propuestas

Durante la implementación aprobada, `pyproject.toml` incorporará las dependencias documentadas necesarias:

- `pymupdf`;
- `python-docx`;
- `python-pptx`;
- `markdown-it-py`;
- `charset-normalizer`.

`charset-normalizer` se declara como dependencia de ejecución por su uso como mecanismo de detección de respaldo de TXT, con aceptación conservadora y sin reemplazo silencioso.

Para DOC-001:

- `reportlab` deberá declararse solo como dependencia de desarrollo, porque la suite debe generar el PDF exacto de tres páginas.

Las restricciones concretas de versión se verificarán durante la implementación con Python 3.11; no se instalarán paquetes durante la planificación.

## 12. Secuencia de implementación propuesta

La ejecución de estos pasos queda bloqueada hasta la aprobación general de este plan. Las decisiones técnicas de la sección 10 ya están aprobadas.

### Paso 1: Aplicar los contratos aprobados

1. Actualizar el ciclo de vida de `ChunkModel.embedding` para permitir `None` antes de `EmbeddingModel`.
2. Incorporar `section` y su serialización conservando los atributos existentes.
3. Aplicar la política aprobada de codificaciones con `charset-normalizer`.
4. Utilizar IDs SHA-256 construidos con la ruta absoluta normalizada y `chunk_index`.
5. Mantener el overlap limitado a cada unidad de contenido.

### Paso 2: Preparar empaquetado y pruebas

1. Añadir `document_processing` a `pyproject.toml`.
2. Añadir solo las dependencias aprobadas.
3. Declarar `reportlab` como dependencia de desarrollo.
4. Crear fixtures temporales compartidas solo si evitan duplicación real.

### Paso 3: Implementar extracción específica

1. Implementar `PdfProcessor`.
2. Implementar `DocxProcessor`.
3. Implementar `PptxProcessor`.
4. Implementar `TxtProcessor` con la política de codificación aprobada.
5. Implementar `MarkdownProcessor` sobre el tokenizador estructural.
6. Verificar por separado los casos de prueba de cada formato.

### Paso 4: Implementar `TextCleaner`

1. Aplicar NFC.
2. Controlar caracteres y saltos.
3. Reparar guionado dividido de forma conservadora.
4. Proteger puntuación, casos, stopwords, números y compuestos semánticos.

### Paso 5: Implementar `TextChunker`

1. Validar configuración.
2. Calcular cortes en orden semántico.
3. Aplicar overlap y garantizar progreso.
4. Generar IDs deterministas.
5. Conservar metadatos y aplicar el índice global.
6. Admitir listas vacías para entrada sin contenido.

### Paso 6: Implementar `DocumentProcessor`

1. Construir el registro interno de extensiones.
2. Seleccionar el procesador mediante `_get_processor`.
3. Coordinar extracción, limpieza y chunking.
4. Rechazar extensiones no admitidas explícitamente.
5. No importar ni crear componentes de embeddings, SQLite o ChromaDB.

### Paso 7: Añadir pruebas focalizadas

1. Implementar DOC-001, DOC-002 y CHK-001 con los datos exactos de la especificación.
2. Añadir pruebas exactas de PPTX, Markdown, TXT, limpieza y orquestación.
3. Añadir casos de vacío, invalidación de parámetros, contenido mayor que el límite y extensión no admitida.
4. Ejecutar primero la suite documental y después la regresión existente.

## 13. Pruebas y criterios de aceptación

Todos los documentos se generarán bajo el directorio temporal de `pytest` y no dentro de repositorios ni carpetas reales del usuario. Los nombres de `tests/fixtures/` de la especificación se reproducirán mediante fixtures temporales o materiales generados en el entorno aislado.

### 13.1. DOC-001: extracción PDF

**Documento y generación**

- Nombre: `documento_prueba.pdf`.
- Generación con `reportlab`, tres páginas exactas.
- Página 1: `La inteligencia artificial permite desarrollar sistemas capaces de realizar tareas que normalmente requieren inteligencia humana.`
- Página 2: `El aprendizaje automático utiliza algoritmos para identificar patrones y relaciones en conjuntos de datos.`
- Página 3: `Las bases de datos vectoriales permiten recuperar información mediante comparaciones de similitud semántica.`
- No agregar encabezados, pies ni otro contenido.

**Operación**

- Crear `PdfProcessor`.
- Ejecutar `extract(ruta_absoluta)`.

**Aserciones**

- El PDF generado tiene tres páginas.
- La extracción devuelve exactamente tres unidades.
- Los textos coinciden exactamente con las tres cadenas anteriores después de la limpieza permitida.
- Los metadatos de página son `1`, `2` y `3`.
- No se produce una excepción.

### 13.2. DOC-002: extracción DOCX

**Documento y generación**

- Nombre: `documento_prueba.docx`.
- Crear con python-docx, sin títulos, encabezados ni pies.
- Elemento 1: párrafo `El aprendizaje automático permite identificar patrones en conjuntos de datos y construir modelos predictivos.`
- Elemento 2: tabla 2×2:
  - `Concepto`
  - `Descripción`
  - `Embeddings`
  - `Representaciones vectoriales de información textual.`
- Elemento 3: párrafo `Las bases de datos vectoriales permiten recuperar documentos mediante búsquedas por similitud semántica.`

**Operación**

- Crear `DocxProcessor`.
- Ejecutar `extract(ruta_absoluta)`.

**Aserciones**

- Cada párrafo aparece exactamente una vez.
- Aparecen exactamente los cuatro valores de celda.
- El orden observable es:
  1. primer párrafo;
  2. `Concepto`;
  3. `Descripción`;
  4. `Embeddings`;
  5. `Representaciones vectoriales de información textual.`;
  6. segundo párrafo.
- No se omite ni duplica ningún elemento.
- No se produce una excepción.

### 13.3. CHK-001: chunking y overlap

**Documento y generación**

- Nombre: `chunk_test.txt`.
- Contenido UTF-8 de exactamente 3000 caracteres.
- Repetir `ABCDEFGHIJKLMNOPQRSTUVWXYZ` y cortar a 3000 caracteres.
- No agregar espacios ni saltos de línea.

**Operación**

- Leer exactamente ese contenido.
- Crear `TextChunker(chunk_size=1000, chunk_overlap=150)`.
- Ejecutar `split(text, source_metadata)` con metadatos de ruta y fuente.

**Aserciones**

- El documento tiene 3000 caracteres.
- Hay cuatro chunks.
- Las longitudes son `1000`, `1000`, `1000` y `450`.
- Los textos son exactamente las rebanadas `0:1000`, `850:1850`, `1700:2700` y `2550:3000`.
- Los últimos 150 caracteres de cada chunk completo coinciden con los primeros 150 del siguiente.
- El primer chunk seguido por cada siguiente texto sin sus primeros 150 caracteres reconstruye exactamente el documento.
- Todos los chunks heredan los metadatos de origen.

### 13.4. PPTX

**Documento y generación**

- Nombre: `presentacion_prueba.pptx`.
- Generar con python-pptx.
- Diapositiva 1:
  - `Arquitectura`
  - `Los servicios independientes intercambian mensajes.`
- Diapositiva 2:
  - `Persistencia`
  - `La base de datos almacena documentos indexados.`
- Insertar un cuadro de texto por cada cadena, en el orden indicado.

**Operación**

- Ejecutar `PptxProcessor.extract`.

**Aserciones**

- Se obtienen dos unidades.
- La primera unidad contiene ambas cadenas de la diapositiva 1 en orden.
- La segunda contiene ambas cadenas de la diapositiva 2 en orden.
- Los valores `slide` son `1` y `2`.
- No hay duplicación de texto de tablas o formas.

### 13.5. Markdown

**Documento y generación**

- Nombre: `guia_prueba.md`.
- Contenido exacto:

```markdown
# Introducción

La búsqueda **semántica** recupera información por significado.

## Instalación

1. Crear un entorno virtual.
2. Instalar el paquete.
```

**Operación**

- Ejecutar `MarkdownProcessor.extract`.

**Aserciones**

- Se obtienen dos unidades estructurales.
- La primera tiene `section = "Introducción"` y el texto `Introducción` seguido de `La búsqueda semántica recupera información por significado.` como contenido legible.
- La segunda tiene `section = "Instalación"` y conserva los dos elementos de la lista en orden.
- No permanecen los marcadores `#`, `**`, `1.` o `2.` como sintaxis, pero sí el contenido.
- No se incorporan etiquetas HTML.

### 13.6. TXT

**Documentos y generación**

1. `utf8_prueba.txt`, codificado UTF-8 sin BOM con:
   `Búsqueda semántica en español: información útil.`
2. `utf8_bom_prueba.txt`, codificado UTF-8 con BOM con:
   `Primera línea.\nSegunda línea.`
3. `utf16_bom_prueba.txt`, codificado UTF-16 con BOM con:
   `Niñez\nInformación`
4. `cp1252_prueba.txt`, codificado Windows-1252 con:
   `Cotización: 25 € en 2026.`

**Operación**

- Ejecutar `TxtProcessor.extract` para cada archivo.

**Aserciones**

- El primer texto se obtiene sin cambios, incluidos `ú` y `ñ`.
- El segundo conserva dos líneas con `\n`.
- El tercero no contiene el BOM y conserva `ñ`.
- El cuarto conserva `€` mediante la detección conservadora de respaldo.
- Un candidato ambiguo de codificación genera un error explícito.
- Un byte inválido no se reemplaza silenciosamente; genera un error explícito.

### 13.7. Limpieza de texto

**Entradas exactas**

1. Unicode:
   - entrada: `Cafe\u0301`
   - salida: `Café`
2. Espacios:
   - entrada: `  Uno\t dos  \r\n\r\n\r\n  Tres   `
   - salida: `Uno dos\n\nTres`
3. Controles:
   - entrada: `A\u0000B\u0007C\nD`
   - salida: `ABC\nD`
4. Guionado de línea:
   - entrada: `La auto-\nmatización conserva el contexto.`
   - salida: `La automatización conserva el contexto.`
5. Guionado semántico:
   - entrada: `estado-del-arte y costo-beneficio`
   - salida sin cambios.
6. Guionado legítimo con salto de línea:
   - entrada: `Un sistema de\nbienestar-social mantiene su estructura.`
   - salida sin cambios.
7. División ambigua:
   - entrada: `El servicio auto-\nprogramable debe revisarse.`
   - salida sin cambios.
8. Evidencia local:
   - entrada: `La automatización mejora procesos. La auto-\nmatización conserva el contexto.`
   - salida: `La automatización mejora procesos. La automatización conserva el contexto.`
9. Significado:
   - entrada: `La IA, con Mayúsculas y PUNTUACIÓN, sirve de ayuda.`
   - salida sin cambios.
10. Texto no útil:
   - entrada: ` \t\r\n `
   - salida: cadena vacía.

**Operación**

- Ejecutar `TextCleaner.clean` para cada entrada.

**Aserciones**

- Cada salida coincide exactamente con la esperada.
- `auto-\nmatización` se corrige únicamente por la evidencia conservadora prevista.
- Las expresiones con guiones legítimos y las divisiones ambiguas permanecen sin cambios.
- Una división reparable por evidencia local se corrige solo si la palabra concatenada exacta aparece en otra parte de la misma unidad.
- Los pares no incluidos en la lista conservadora y sin evidencia local permanecen intactos.
- No se eliminan stopwords, signos, números ni cambios de caso.

### 13.8. Chunking estructural y metadatos

**Entrada**

```text
Primer párrafo. Continúa una idea breve.

Segundo párrafo. La explicación mantiene sentido.
```

**Configuración y metadatos**

- `chunk_size = 50`;
- `chunk_overlap = 10`;
- `file_path` absoluto de `documento.md`;
- `section = "Contenido"`.

**Aserciones**

- Ningún chunk supera 50 caracteres.
- Los primeros cortes prefieren el párrafo y luego la oración.
- Cada chunk conserva `section = "Contenido"`.
- Los índices comienzan en cero y no tienen huecos.
- La reconstrucción eliminando overlaps conserva todo el texto limpio.
- Cada identificador es determinista para la misma ruta e índice.
- No se comparte overlap con unidades de origen diferentes.

**Prueba adicional de aislamiento entre unidades**

- Unidad 1: página 1 con 900 caracteres `A`.
- Unidad 2: página 2 con 900 caracteres `B`.
- `chunk_size = 1000`;
- `chunk_overlap = 150`.
- La primera unidad genera un chunk de página 1 y la segunda un chunk de página 2.
- Ningún chunk mezcla `A` y `B`.
- Ningún chunk de página 2 comparte contenido con página 1.
- Los `chunk_index` resultantes son `0` y `1`.

### 13.9. `DocumentProcessor`

**Documento**

- Nombre: `integracion_prueba.txt`.
- Contenido: `Primer párrafo.\n\nSegundo párrafo.`

**Operación**

- Construir `DocumentProcessor(1000, 150)` con `Config`.
- Ejecutar `process(ruta_absoluta)`.

**Aserciones**

- Devuelve al menos un `ChunkModel` no vacío.
- `file_path` es absoluto y corresponde al documento.
- `chunk_index` comienza en cero.
- `page`, `slide` y `section` son `None`.
- El texto no contiene caracteres de control.
- `embedding` es `None` y `ChunkModel.validate()` acepta el chunk.
- `to_metadata()` conserva los metadatos disponibles sin exigir embedding.
- Para una extensión `.csv`, produce un error explícito y no un resultado vacío.
- Para un archivo vacío, devuelve una lista vacía sin excepción.

### 13.10. Validación y regresión

- `TextChunker(0, 0)` y cualquier `chunk_overlap >= chunk_size` se rechazan explícitamente.
- Un `ChunkModel` con `embedding = None` se valida sin representar un vector ficticio.
- Un `ChunkModel` con embedding presente acepta únicamente valores numéricos finitos.
- Un `ChunkModel` rechaza `section = ""` y `section = "   "` cuando se informa ese campo.
- `to_metadata()` incluye `section` únicamente cuando está presente.
- Dos llamadas para la misma ruta normalizada y `chunk_index` producen el mismo identificador SHA-256.
- Dos `chunk_index` distintos en el mismo documento producen identificadores distintos.
- Cambiar la representación del embedding no cambia el identificador.
- El overlap nunca cruza páginas, diapositivas o secciones distintas.
- Un archivo DOCX, PDF o PPTX corrupto propaga una excepción reconocible.
- Los casos de permisos se propagan sin reclasificarlos como documento vacío.
- Las pruebas existentes de `Config`, `FileSystem`, modelos y catálogo continúan pasando.
- No se ejecuta ninguna prueba en esta fase de planificación.

## 14. Dependencias entre pasos

```text
Decisiones de contrato aprobadas
              |
              v
      Dependencias y paquete
              |
              v
 Extractores específicos ----> TextCleaner
              \                   /
               \                 v
                \----------> TextChunker
                                |
                                v
                       DocumentProcessor
                                |
                                v
                Pruebas documentales y regresión
```

`DocumentProcessor` depende de todos los extractores, del limpiador y del chunker. Los extractores no dependen entre sí, salvo la reutilización opcional de la decodificación TXT por parte de Markdown. `TextChunker` depende del contrato final de `ChunkModel`.

## 15. Riesgos, inconsistencias y decisiones aprobadas

### Decisiones incorporadas

1. **Chunks sin embeddings**
   - Se permite `ChunkModel.embedding = None` hasta la etapa de `EmbeddingModel`.
   - Los embeddings presentes mantienen su validación numérica y finita.
   - La obligatoriedad se verificará antes de `VectorStore`.

2. **Metadato `section`**
   - Se añade `section: str | None = None` a `ChunkModel` y a `to_metadata()`.
   - Los metadatos existentes de página y diapositiva se conservan.

3. **Codificación TXT**
   - Se utiliza UTF-8, reconocimiento BOM UTF-8/UTF-16 y `charset-normalizer` como respaldo conservador.
   - No se reemplazarán silenciosamente bytes ilegibles ni candidatos ambiguos.

4. **Identificador de chunk**
   - Se utiliza SHA-256 hexadecimal de la ruta absoluta normalizada y `chunk_index`.
   - El embedding no forma parte del identificador.

5. **Overlap entre unidades**
   - El overlap se aplica solo dentro de la página, diapositiva o sección que origina el chunk.
   - `chunk_index` continúa globalmente dentro del documento.

### Riesgos técnicos

- La API de python-docx no devuelve párrafos y tablas intercalados por una sola colección; recorrer el XML del cuerpo puede introducir complejidad específica pero es necesario para DOC-002.
- La heurística de orden de formas en PPTX puede variar en presentaciones complejas; la prueba se limita a formas de texto simples en orden conocido.
- La extracción de Markdown debe distinguir encabezados, listas y sintaxis sin reintroducir HTML.
- Una reparación agresiva de guiones convertiría compuestos semánticos o palabras ambiguas en contenido incorrecto. La regla será deliberadamente conservadora, utilizará una lista de reparaciones versionada o evidencia exacta dentro de la misma unidad, y conservará el original ante duda.
- La lista conservadora inicial cubre de forma intencional el caso aprobado, pero no pretende resolver toda división tipográfica. Nuevas entradas requerirán pruebas para evitar convertirla en una regla indiscriminada.
- Un algoritmo de corte semántico puede no respetar la fórmula exacta de cantidad de chunks; el tamaño real será menor o igual al máximo.
- El overlap por límite semántico puede variar ligeramente; el contenido completo y el máximo deben prevalecer sobre un conteo rígido, salvo en CHK-001.
- Reiniciar el cálculo de overlap en cada unidad puede reducir el tamaño efectivo de algunos chunks en los límites de página, diapositiva o sección, pero evita mezclar procedencias y metadatos.
- Un documento puede superar los 512 tokens incluso con 1000 caracteres; esta etapa no puede resolverlo sin conocer el tokenizador, por lo que su responsabilidad termina antes del embedding.
- `PyMuPDF`, python-docx y python-pptx utilizan formatos internos distintos; los errores deben conservar contexto de archivo sin exponer detalles innecesarios al usuario.

## 16. Exclusiones explícitas

Este plan no autoriza:

- código Python en esta conversación;
- cambios a la especificación, README o planes anteriores;
- instalación de dependencias o ejecución de pruebas;
- generación de embeddings reales o simulados;
- dependencia directa de Sentence Transformers en `document_processing/`;
- tokenización, truncamiento silencioso o validación de 512 tokens en esta etapa;
- SQLite, ChromaDB, catálogo o VectorStore;
- sincronización incremental, detección de eliminaciones o clasificación persistente de fallos;
- OCR, imágenes, audio, video o formatos no admitidos;
- modificación de documentos originales;
- nuevas abstracciones, servicios o carpetas fuera de la estructura especificada;
- implementación de decisiones incompatibles antes de la aprobación.

## 17. Condiciones de aprobación

Las decisiones técnicas sobre embeddings opcionales, secciones Markdown, codificación TXT, identificadores y límites del overlap ya están aprobadas e incorporadas al plan.

Para iniciar la implementación se requiere únicamente la aprobación explícita del plan revisado en su conjunto.

Hasta recibir esa aprobación no se generará código, no se modificarán contratos, no se instalarán dependencias y no se ejecutarán pruebas.
