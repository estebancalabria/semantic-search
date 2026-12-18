Vamos a comenzar la sexta etapa del proyecto Semantic Search, siguiendo el flujo de Spec-Driven Development establecido en `.github/copilot-instructions.md`.

## Objetivo

Planificar la implementación de `SemanticSearch`, responsable de realizar búsquedas semánticas sobre los documentos previamente indexados.

Esta etapa debe integrar los componentes existentes para convertir una consulta en un embedding, recuperar los chunks relevantes y presentar resultados organizados por documento, respetando los contratos y criterios definidos en la especificación.

## 1. Lectura y análisis

Leé completamente:

- `.github/copilot-instructions.md`
- `spec/Semantic Search.md`
- Los planes 0001 a 0005.
- Los componentes implementados durante las etapas anteriores.

Prestá especial atención a:

- `EmbeddingModel`
- `VectorStore`
- `ChunkModel`
- `FileModel`
- `FileCatalog`
- `IndexSynchronizer`
- `Config`

Contrastá los contratos reales con la especificación antes de proponer la implementación.

## 2. Alcance

Planificá la implementación de `SemanticSearch` respetando la interfaz pública definida en la especificación.

Incluí:

1. Recepción y validación de consultas.
2. Generación del embedding de consulta mediante `EmbeddingModel`, utilizando `input_type="query"`.
3. Búsqueda vectorial mediante `VectorStore`.
4. Aplicación de filtros admitidos.
5. Conversión y tratamiento de puntajes de similitud.
6. Agrupación de chunks por documento.
7. Selección y ordenamiento de resultados.
8. Aplicación de límites de resultados.
9. Recuperación de metadatos relevantes.
10. Manejo de índices vacíos, consultas sin resultados y errores.

No implementes búsqueda textual tradicional, búsqueda híbrida ni reranking adicional salvo que estén explícitamente requeridos por la especificación.

## 3. Resultados y relevancia

Revisá los requisitos exactos de la especificación para determinar:

- Cómo se calcula y representa la similitud.
- Cómo se seleccionan los chunks relevantes.
- Cómo se agrupan los resultados pertenecientes al mismo documento.
- Qué puntaje representa a cada documento.
- Cómo se ordenan los documentos.
- Cómo se resuelven empates.
- Cómo se aplica `top`.
- Qué información debe contener cada resultado.
- Cómo se presentan los fragmentos relevantes.
- Qué ocurre cuando varios chunks del mismo documento aparecen entre los mejores resultados.

No inventes fórmulas, umbrales ni estrategias de ranking que no estén respaldados por la especificación.

Si existe una ambigüedad importante, identificala como decisión pendiente de aprobación.

## 4. Filtros y alcance

Planificá los filtros definidos en la especificación.

Verificá especialmente:

- Filtrado por ruta.
- Filtrado por extensión o formato.
- Combinación de filtros.
- Tratamiento de rutas normalizadas.
- Comportamiento cuando no existen coincidencias.

Reutilizá las capacidades existentes de `VectorStore` y `FileSystem`.

No implementes un sistema de filtros nuevo si los contratos actuales ya permiten resolverlo.

## 5. Integridad y consistencia

Considerá que el índice se mantiene mediante `IndexSynchronizer`.

Analizá:

- Qué sucede si una búsqueda se realiza mientras se sincroniza el índice.
- Qué ocurre cuando existen operaciones pendientes en `sync-journal.json`.
- Cómo evitar presentar resultados inconsistentes durante una reconstrucción.
- Cómo manejar documentos que fueron eliminados o modificados.
- Si la búsqueda necesita alguna coordinación adicional con el bloqueo de escritura existente.

No introduzcas bloqueos ni mecanismos de coordinación nuevos sin justificar su necesidad.

## 6. Diseño modular

`SemanticSearch` debe reutilizar las capas existentes:

- `EmbeddingModel` para consultas.
- `VectorStore` para recuperación vectorial.
- `FileCatalog` cuando sea necesario obtener información adicional.
- `Config` para configuración y almacenamiento.

No debe:

- Acceder directamente a SQLite.
- Acceder directamente a ChromaDB.
- Procesar documentos originales.
- Generar embeddings de documentos.
- Modificar el índice.
- Duplicar lógica de sincronización.

Identificá cualquier extensión mínima necesaria en los componentes existentes, justificando su necesidad y manteniendo compatibilidad.

## 7. Pruebas automatizadas

Planificá pruebas con `pytest` y almacenamiento temporal aislado.

Incluí escenarios para:

- Consulta válida.
- Consulta vacía.
- Índice vacío.
- Recuperación de un documento relevante.
- Recuperación de múltiples documentos.
- Varios chunks pertenecientes al mismo documento.
- Agrupación y ordenamiento.
- Puntajes de similitud.
- Aplicación de `top`.
- Filtros por ruta.
- Filtros por formato.
- Filtros combinados.
- Ausencia de coincidencias.
- Documentos eliminados.
- Documentos modificados.
- Persistencia entre instancias.
- Búsqueda durante una sincronización.
- Reconstrucción interrumpida.
- Errores de embeddings y almacenamiento vectorial.

Cada prueba debe especificar:

1. Identificador.
2. Documentos y contenido exacto.
3. Estado inicial del índice.
4. Consulta y parámetros.
5. Resultado esperado.
6. Aserciones concretas.

Utilizá dobles deterministas cuando corresponda para verificar ranking, agrupación y filtros.

Incluí al menos una prueba de integración con embeddings reales utilizando exclusivamente `intfloat/multilingual-e5-small`.

No modifiques las pruebas de aceptación existentes.

## 8. Entregables

Registrá esta solicitud en:

`.github/prompts/prompt-0006-semantic-search.prompt.md`

Conservá el texto original del prompt.

Generá:

`plan/plan-0006-semantic-search.md`

El plan debe incluir:

- Objetivo.
- Alcance y exclusiones.
- Referencias a la especificación.
- Contratos existentes.
- Arquitectura propuesta.
- Flujo de búsqueda.
- Ranking y agrupación.
- Filtros.
- Consistencia con sincronización.
- Manejo de errores.
- Archivos involucrados.
- Secuencia de implementación.
- Pruebas y criterios de aceptación.
- Riesgos técnicos.
- Decisiones pendientes de aprobación.

## 9. Restricciones

- No implementes código Python.
- No modifiques componentes existentes.
- No modifiques la especificación ni el README.
- No implementes funcionalidades de CLI.
- No instales dependencias.
- No descargues modelos.
- No ejecutes pruebas.
- No generes otro plan ni otro identificador.
- No avances al Plan 0007.
- No introduzcas funcionalidades fuera de la especificación.

Creá únicamente los dos documentos solicitados.

Al finalizar, presentá un resumen del plan y las decisiones que requieran mi aprobación.

**Detenete y esperá mi autorización antes de implementar.**
