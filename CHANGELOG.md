# Changelog

Todos los cambios relevantes de Semantic Search se registran en este archivo.

## 0.0.1 - 2026-12-18

Primera versión preparada para publicación.

### Añadido

- Comando de terminal `semantic-search`.
- Búsqueda semántica local con ranking R0.
- Indexación persistente con SQLite y ChromaDB.
- Sincronización incremental y reutilización de embeddings.
- Procesamiento de PDF, DOCX, PPTX, Markdown y TXT.
- Filtros por carpeta, profundidad, formato, modelo, similitud y cantidad.
- Modos `--fast` y `--reindex`.
- Salidas `--verbose` y `--show-chunks`.
- Comandos informativos `about`, `--version` y ejecución sin parámetros.
- Licencia MIT para el código original.
- Metadatos preparados para el paquete PyPI `semantic-search-cli`.

### Conocido

- Los PDF escaneados requieren OCR, que no está incluido.
- La primera búsqueda puede descargar el modelo predeterminado.
- La revisión específica de compatibilidad de licencia de PyMuPDF queda pendiente.
