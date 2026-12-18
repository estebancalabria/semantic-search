Vamos a comenzar la tercera etapa del proyecto Semantic Search, siguiendo el flujo de Spec-Driven Development definido en `.github/copilot-instructions.md`.

## Objetivo

Planificar la implementación del procesamiento documental, incluyendo extracción de texto, limpieza, normalización y generación de chunks.

Esta etapa debe permitir transformar documentos de los cinco formatos admitidos en objetos `ChunkModel`, conservando los metadatos de origen.

## Alcance

### 1. Procesamiento documental

Planificar la implementación de los siguientes componentes dentro de `document_processing/`:

- `DocumentProcessor`
- `PdfProcessor`
- `DocxProcessor`
- `PptxProcessor`
- `MarkdownProcessor`
- `TxtProcessor`
- `TextCleaner`
- `TextChunker`

Respetar las responsabilidades, atributos y métodos definidos en la especificación.

### 2. Extracción por formato

Contemplar:

- PDF mediante PyMuPDF, conservando números de página.
- DOCX mediante python-docx, respetando el orden de párrafos y tablas.
- PPTX mediante python-pptx, conservando números de diapositiva.
- Markdown mediante markdown-it-py, respetando encabezados y secciones.
- TXT mediante lectura de texto y manejo adecuado de codificaciones.

Los procesadores específicos deben encargarse de extraer texto y metadatos, sin implementar individualmente el algoritmo de chunking.

### 3. Limpieza y normalización

Planificar `TextCleaner` para:

- Normalización Unicode NFC.
- Normalización de espacios y saltos de línea.
- Eliminación de caracteres de control innecesarios.
- Corrección conservadora de palabras divididas por guiones.
- Preservación del significado y la estructura útil del texto.

No eliminar stopwords, puntuación ni convertir indiscriminadamente todo el texto a minúsculas.

### 4. Chunking

Planificar `TextChunker` utilizando:

- `chunk_size = 1000` caracteres.
- `chunk_overlap = 150` caracteres.

Contemplar:

- Cortes preferentemente por párrafos y oraciones.
- Respeto del tamaño máximo.
- Aplicación correcta del overlap.
- Conservación de todo el contenido.
- Metadatos de página, diapositiva o sección.
- Generación progresiva de chunks cuando corresponda.
- Manejo de documentos vacíos o sin texto útil.

Identificar cómo se verificará posteriormente el límite de tokens del modelo de embeddings sin introducir en esta etapa una dependencia directa con Sentence Transformers.

### 5. Integración con componentes existentes

- Reutilizar `ChunkModel`, `Config` y `FileSystem` implementados anteriormente.
- No duplicar sus responsabilidades.
- Mantener `DocumentProcessor` como punto de entrada público para procesar documentos.
- No generar embeddings.
- No interactuar con SQLite ni ChromaDB.
- No modificar contratos existentes sin identificar previamente una incompatibilidad.

### 6. Pruebas

Planificar pruebas automatizadas mediante `pytest`.

Incluir obligatoriamente los casos de aceptación definidos en la especificación:

- DOC-001: extracción PDF.
- DOC-002: extracción DOCX.
- CHK-001: división de texto y overlap.

Además, contemplar pruebas específicas para PPTX, Markdown, TXT y limpieza de texto.

Cada prueba debe definir exactamente:

- Documento utilizado.
- Contenido de entrada.
- Procedimiento de generación o fuente del documento.
- Operación ejecutada.
- Resultado esperado.
- Aserciones verificables.

No utilizar descripciones genéricas como «crear un documento con varios párrafos» sin especificar su contenido exacto.

Las pruebas deben utilizar archivos temporales y no modificar documentos reales del usuario.

## Instrucciones

1. Leé completamente `.github/copilot-instructions.md` y `spec/Semantic Search.md`.
2. Revisá los componentes implementados en los Planes 0001 y 0002, especialmente `ChunkModel`, `Config` y `FileSystem`.
3. Registrá esta solicitud en `.github/prompts/prompt-0003-document-processing.prompt.md`, conservando el texto original.
4. Analizá los requerimientos y contratos correspondientes.
5. Identificá dependencias, inconsistencias, riesgos y decisiones pendientes.
6. Generá `plan/plan-0003-document-processing.md`.

El plan debe incluir:

- Objetivo y alcance.
- Referencias a la especificación.
- Archivos y clases involucrados.
- Estrategia de extracción por formato.
- Estrategia de limpieza y chunking.
- Integración con componentes existentes.
- Secuencia de implementación.
- Pruebas y criterios de aceptación.
- Riesgos y decisiones pendientes.
- Exclusiones explícitas.

## Restricciones

- No generes código Python.
- No implementes funcionalidades.
- No instales dependencias.
- No ejecutes pruebas.
- No modifiques archivos existentes.
- No modifiques la especificación ni el README.
- No avances a la implementación.

Creá únicamente los dos documentos solicitados.

Al finalizar, presentá un resumen del plan e identificá las decisiones que requieren mi aprobación.

Esperá mi autorización antes de implementar.
