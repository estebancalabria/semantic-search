# Semantic Search

**Búsqueda semántica local de documentos desde la terminal.**

Semantic Search es un proyecto en Python para encontrar documentos por su **significado**, incluso cuando la consulta no utiliza las mismas palabras que aparecen en los archivos. Está diseñado como una herramienta de línea de comandos (CLI) que procesa documentos locales, genera embeddings y mantiene un índice vectorial persistente.

> **Estado del proyecto:** implementación y validación automatizada técnica completadas. El cierre definitivo permanece pendiente de una prueba manual posterior con archivos PDF y de la conformidad del usuario.

## Objetivos

- Buscar documentos utilizando consultas en lenguaje natural.
- Admitir archivos **PDF, DOCX, PPTX, Markdown y TXT**.
- Mostrar los documentos más relevantes con sus fragmentos coincidentes y, cuando corresponda, la página o diapositiva.
- Mantener un índice local reutilizable, con **sincronización incremental** de archivos nuevos, modificados o eliminados.
- Ejecutarse desde cualquier directorio sin crear bases de datos en las carpetas examinadas.
- Permitir seleccionar modelos de embeddings y conservar índices separados por modelo.

## Uso previsto

El comando proyectado es `semantic-search`:

```bash
semantic-search "documentos sobre inteligencia artificial"
```

Por defecto, buscará en el directorio de trabajo actual, sincronizará los archivos admitidos y mostrará hasta **5 documentos**, ordenados por similitud semántica.

### Ejemplos

```bash
# Incluir subcarpetas
semantic-search "arquitectura RAG" --recursive

# Buscar en otra carpeta
semantic-search "automatización" --path "./documentos"

# Limitar formatos y cantidad de resultados
semantic-search "modelos de machine learning" --type pdf,docx --top 10

# Limitar la profundidad
semantic-search "seguridad informática" --max-depth 2

# Consultar el índice existente sin sincronizar
semantic-search "bases de datos vectoriales" --fast

# Establecer similitud mínima
semantic-search "embeddings" --min-score 0.7

# Reconstruir el índice
semantic-search "procesamiento de lenguaje natural" --reindex
```

### Opciones previstas

| Opción | Función |
|---|---|
| `--path DIR` | Carpeta raíz; por defecto, el directorio actual. |
| `--recursive` | Incluye subcarpetas. |
| `--max-depth N` | Limita niveles de subcarpetas; prevalece sobre `--recursive`. |
| `--type TIPO` | Filtra por `pdf`, `docx`, `pptx`, `md` o `txt`; admite varios tipos. |
| `--model NOMBRE` | Selecciona el modelo de embeddings. |
| `--top N` | Máximo de archivos mostrados; predeterminado: `5`. |
| `--min-score N` | Umbral de similitud de `0` a `1`. |
| `--fast` | Busca sin sincronizar el índice. |
| `--reindex` | Reconstruye el índice según la política definida en la especificación. |
| `--help` | Muestra la ayuda. |

## Funcionamiento previsto

1. **Descubrimiento:** recorre la carpeta indicada respetando profundidad y formatos.
2. **Sincronización:** compara los archivos con el catálogo mediante tamaño, fecha de modificación y hash cuando corresponde.
3. **Extracción:** obtiene texto de cada formato y conserva referencias de origen.
4. **Preparación:** normaliza el texto y lo divide en chunks con solapamiento.
5. **Indexación:** genera embeddings por lotes y los guarda en ChromaDB.
6. **Búsqueda:** convierte la consulta en un embedding, recupera fragmentos similares y los agrupa por archivo.
7. **Presentación:** muestra rutas, puntajes y fragmentos relevantes.

La sincronización se limita al alcance solicitado: buscar en otra carpeta **no debe borrar ni reconstruir** los documentos indexados en ubicaciones ajenas.

## Tecnologías y configuración inicial

| Componente | Tecnología o valor previsto |
|---|---|
| Lenguaje | Python |
| CLI | Typer |
| Embeddings | Sentence Transformers |
| Modelo predeterminado | `intfloat/multilingual-e5-small` |
| Dimensiones del modelo predeterminado | 384 |
| Chunk size | 1.000 caracteres |
| Chunk overlap | 150 caracteres |
| Índice vectorial | ChromaDB |
| Catálogo e historial | SQLite |
| Pruebas | pytest |

El modelo E5 requiere los prefijos `query: ` para consultas y `passage: ` para documentos. La aplicación deberá aplicarlos internamente. El tamaño de cada fragmento también deberá respetar el límite de tokens del modelo.

Los valores de chunking son **parámetros iniciales sujetos a evaluación**, no valores universalmente óptimos.

## Instalación prevista

El proyecto se instalará como paquete Python mediante `pyproject.toml`, exponiendo el comando `semantic-search` a través de un punto de entrada de consola (`console_scripts`). **No se requiere un ejecutable `.exe` independiente** en la primera versión.

Una vez implementado el empaquetado, el flujo de desarrollo previsto será:

```bash
python -m pip install -e .
semantic-search --help
```

El comando estará disponible desde cualquier directorio siempre que el directorio de scripts del entorno de Python esté en el `PATH`.

### Almacenamiento

La ubicación de instalación, la carpeta examinada y el almacenamiento del índice son independientes. En Windows, la ubicación persistente prevista es:

```text
%LOCALAPPDATA%\semantic-search```

El índice se comparte entre las carpetas examinadas para un mismo modelo, sin crear una base por directorio. Las rutas de los documentos se identifican de forma absoluta y normalizada.

## Organización del código prevista

```text
semantic-search/
├── app.py
├── config.py
├── file_system.py
├── embedding_model.py
├── index_synchronizer.py
├── semantic_search.py
├── vector_store.py
├── models/
│   ├── file_model.py
│   ├── chunk_model.py
│   └── metadata_model.py
├── catalog/
│   ├── tracked_files.py
│   ├── scanned_files.py
│   ├── index_metadata.py
│   ├── sync_runs.py
│   └── _database_connection.py
├── document_processing/
│   ├── document_processor.py
│   ├── pdf_processor.py
│   ├── docx_processor.py
│   ├── pptx_processor.py
│   ├── markdown_processor.py
│   ├── txt_processor.py
│   ├── text_cleaner.py
│   └── text_chunker.py
└── cli/
    ├── commands.py
    └── output.py
```

`app.py` será un punto de entrada mínimo. Los detalles de acceso al filesystem, SQLite, ChromaDB y modelos de embeddings permanecerán encapsulados en sus respectivos componentes.

## Pruebas y criterios de aceptación

La especificación define cinco casos automatizados con `pytest`:

- **DOC-001:** extracción de texto y páginas de un PDF generado con contenido conocido.
- **DOC-002:** extracción ordenada de párrafos y tablas de un DOCX.
- **CHK-001:** división en chunks y comprobación del overlap.
- **SYN-001:** primera indexación, reutilización sin cambios y actualización de un archivo modificado.
- **SEA-001:** recuperación semántica utilizando el modelo predeterminado real.

Las pruebas deberán utilizar archivos temporales aislados, verificar resultados explícitos y no modificar los documentos originales ni los índices del usuario. La ejecución satisfactoria de estas pruebas **no se presupone**.

## Fuera del alcance inicial

- Chatbot o generación de respuestas mediante un LLM.
- OCR para PDF escaneados.
- Indexación de imágenes, audio o video.
- Interfaz gráfica.
- Sincronización continua en segundo plano.
- Búsqueda híbrida textual y vectorial.
- Consulta de repositorios remotos.

## Desarrollo guiado por especificaciones

Este proyecto sigue un enfoque de **Spec-Driven Development**: primero se definen objetivos, requerimientos, arquitectura, contratos y pruebas; después se implementa el código, con apoyo de GitHub Copilot.

La documentación de referencia se mantendrá en la carpeta `spec/`. La especificación es la fuente de verdad para la implementación y las pruebas, y los resultados esperados no deben modificarse únicamente para hacer pasar una prueba fallida.
