# Semantic Search

**Búsqueda semántica local de documentos desde la terminal.**

Semantic Search encuentra documentos por significado, incluso cuando la consulta no
contiene las mismas palabras que los archivos. Procesa documentos locales, genera
embeddings y mantiene un índice persistente reutilizable con SQLite y ChromaDB.

## Características

- Búsqueda semántica desde una CLI mediante `semantic-search`.
- Formatos admitidos: **PDF, DOCX, PPTX, Markdown y TXT**.
- Indexación automática antes de una búsqueda.
- Sincronización incremental de archivos nuevos, modificados y eliminados.
- Reutilización de embeddings para documentos sin cambios.
- Búsqueda acotada por carpeta, profundidad y formato.
- Índices separados por modelo de embeddings.
- Resultados agrupados por documento, con puntaje y procedencia opcional.
- Almacenamiento local separado de las carpetas examinadas.
- Comandos informativos que no cargan el modelo de embeddings.

## Requisitos

- Python 3.11 o posterior.
- Acceso inicial al modelo predeterminado y a sus dependencias si todavía no están
  disponibles en la caché local. Después de la descarga, el procesamiento y la
  búsqueda se ejecutan localmente.

## Instalación

El nombre de distribución en PyPI es `semantic-search-cli` y el comando instalado es
`semantic-search`.

Una vez publicada la versión:

```bash
python -m pip install semantic-search-cli
semantic-search --help
```

Para desarrollo desde un checkout del repositorio:

```bash
python -m pip install -e ".[dev]"
```

## Uso

Una búsqueda básica usa el directorio actual:

```bash
semantic-search "documentos sobre inteligencia artificial"
```

La primera ejecución sincroniza los documentos admitidos y la búsquedas posteriores
reutilizan embeddings cuando el contenido no cambió.

### Ejemplos

```bash
# Incluir subcarpetas
semantic-search "arquitectura RAG" --recursive

# Buscar dentro de otra carpeta
semantic-search "automatización" --path "./documentos"

# Limitar formatos y cantidad de resultados
semantic-search "modelos de machine learning" --type pdf,docx --top 10

# Limitar la profundidad; prevalece sobre --recursive
semantic-search "seguridad informática" --max-depth 2

# Consultar el índice existente sin sincronizar
semantic-search "bases de datos vectoriales" --fast

# Establecer similitud mínima
semantic-search "embeddings" --min-score 0.7

# Mostrar los fragmentos recuperados y su procedencia
semantic-search "autenticación multifactor" --show-chunks

# Mostrar diagnóstico y tiempos
semantic-search "embeddings" --verbose

# Reconstruir el índice antes de buscar
semantic-search "procesamiento de lenguaje natural" --reindex
```

La palabra `about` está reservada para mostrar información del programa.

### Comandos informativos

```bash
semantic-search
semantic-search --version
semantic-search about
semantic-search --help
```

Estos comandos no inician una búsqueda, no sincronizan archivos y no cargan el modelo
de embeddings.

### Parámetros

| Opción | Función |
|---|---|
| `CONSULTA` | Texto de la búsqueda; se debe proporcionar para buscar. |
| `--path DIR` | Carpeta raíz; por defecto, el directorio actual. |
| `--recursive` | Incluye todas las subcarpetas. |
| `--max-depth N` | Limita la profundidad de subcarpetas. |
| `--type TIPO` | Filtra por formato; puede repetirse o usarse con comas. |
| `--model NOMBRE` | Selecciona el modelo y su índice independiente. |
| `--fast` | Busca en el índice existente sin sincronizar. |
| `--min-score N` | Umbral de similitud entre 0 y 1. |
| `--top N` | Cantidad máxima de documentos. El valor predeterminado es 5. |
| `--reindex` | Reconstruye el índice antes de buscar. |
| `--version` | Muestra la versión instalada. |
| `--verbose` | Muestra diagnóstico y tiempos de ejecución. |
| `--show-chunks` | Muestra fragmentos recuperados y su procedencia. |
| `--help` | Muestra toda la ayuda. |

## Cómo funciona la indexación local

1. Recorre únicamente el alcance de la carpeta, profundidad y formatos solicitados.
2. Detecta archivos nuevos, modificados y eliminados.
3. Extrae texto y conserva la referencia de página, diapositiva o sección cuando está
   disponible.
4. Normaliza el texto y lo divide en chunks de 1.000 caracteres con un overlap de 150.
5. Genera embeddings por lotes y los almacena en ChromaDB.
6. Conserva el catálogo y el historial en SQLite.
7. Recupera los fragmentos más similares y agrupa el ranking final R0 por documento.

Los documentos originales no se modifican. La sincronización se limita al alcance
solicitado, de modo que buscar en otra carpeta no elimina documentos indexados fuera
de ese alcance. Si se generan archivos de salida dentro de una carpeta examinada, esos
archivos admitidos pueden indexarse en una sincronización posterior.

### Almacenamiento persistente

La instalación, el directorio buscado y el almacenamiento del índice son
independientes. En Windows, la ubicación predeterminada es:

```text
%LOCALAPPDATA%\semantic-search\
```

En macOS se utiliza `~/Library/Application Support/semantic-search/`; en Linux,
`$XDG_DATA_HOME/semantic-search/` o `~/.local/share/semantic-search/`.

Cada modelo mantiene su propio catálogo SQLite e índice ChromaDB. No se crean bases de
datos dentro de las carpetas examinadas.

## Modelo predeterminado

Semantic Search usa `intfloat/multilingual-e5-small`. La aplicación agrega internamente
los prefijos requeridos por E5, `query: ` para consultas y `passage: ` para documentos,
y respeta el límite de tokens del modelo.

El modelo se almacena en la caché correspondiente al entorno de Python o a Hugging
Face; sus pesos no forman parte del paquete distribuido.

## Limitaciones conocidas

- Los PDF deben contener texto extraíble. No se implementa OCR para documentos
  escaneados.
- La búsqueda es local y semántica; no incorpora búsqueda híbrida.
- No se generan respuestas mediante LLM ni existe interfaz gráfica.
- No se indexan imágenes, audio o video.
- No hay sincronización continua en segundo plano ni consulta de repositorios remotos.
- La primera búsqueda puede descargar el modelo predeterminado si no está en caché.
- Los resultados dependen de la calidad del contenido extraído y del modelo de
  embeddings.

## Desarrollo y pruebas

```bash
python -m pytest
python -m build --outdir <directorio-temporal>
```

Las pruebas usan directorios temporales y no deben modificar índices persistentes del
usuario. Los corpus e índices experimentales no forman parte del paquete.

## Autor

**Developed by Esteban Calabria, Microsoft Certified Trainer (MCT).**

## Licencia

El código original de Semantic Search se distribuye bajo la [licencia MIT](LICENSE).
Esta licencia no modifica ni sustituye las licencias de PyMuPDF, ChromaDB,
Sentence Transformers, el modelo predeterminado u otras dependencias.

La licencia MIT del proyecto tampoco autoriza a redistribuir documentos, modelos o
datasets de terceros. Los casos experimentales conservan su procedencia y condiciones
particulares. La revisión específica de compatibilidad de PyMuPDF queda pendiente para
una evaluación posterior.

## Enlaces

- [Repositorio](https://github.com/estebancalabria/semantic-search)
- [Documentación](https://github.com/estebancalabria/semantic-search#readme)
- [Issues](https://github.com/estebancalabria/semantic-search/issues)
- [Changelog](CHANGELOG.md)
