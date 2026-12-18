Vamos a comenzar la cuarta etapa del proyecto Semantic Search, siguiendo el flujo de Spec-Driven Development definido en `.github/copilot-instructions.md`.

## Objetivo

Planificar la implementación de la generación de embeddings y del almacenamiento vectorial persistente, utilizando Sentence Transformers y ChromaDB.

Esta etapa debe permitir convertir consultas y chunks documentales en embeddings, almacenarlos, recuperarlos mediante similitud vectorial y eliminarlos cuando corresponda.

## Alcance

### 1. EmbeddingModel

Planificar la implementación de `embedding_model.py` y la clase `EmbeddingModel`.

Respetar los métodos definidos en la especificación:

- `__init__(model_name)`
- `encode(text)`
- `encode_batch(texts)`

Contemplar:

- Carga local del modelo de embeddings.
- Modelo predeterminado `intfloat/multilingual-e5-small`.
- Generación de vectores de 384 dimensiones para el modelo predeterminado.
- Aplicación automática de los prefijos `query:` y `passage:` según corresponda.
- Procesamiento por lotes.
- Reutilización del modelo cargado.
- Caché persistente de modelos.
- Validación de las dimensiones generadas.
- Manejo de errores de carga e inferencia.

Analizar si las firmas actuales permiten distinguir correctamente consultas de fragmentos documentales sin exponer al usuario los prefijos internos del modelo.

### 2. Validación de tokens

Planificar la validación del límite de entrada del modelo.

Para el modelo predeterminado:

- Longitud máxima: 512 tokens.
- Considerar prefijos y tokens especiales.
- Evitar truncamiento silencioso.
- Detectar chunks que superen el límite.
- Proponer una estrategia para subdividirlos sin perder contenido ni metadatos.

Reutilizar `ChunkModel` y `TextChunker` cuando corresponda, sin duplicar algoritmos de fragmentación.

Identificar explícitamente cualquier cambio de contrato necesario antes de implementar.

### 3. VectorStore

Planificar la implementación de `vector_store.py` y la clase `VectorStore`.

Respetar los métodos definidos:

- `__init__(model)`
- `add_chunks(chunks)`
- `delete_by_file(path)`
- `search(embedding, top, filters)`
- `count_by_file(path)`
- `clear()`

Contemplar:

- Uso de ChromaDB como almacenamiento vectorial persistente.
- Colección independiente por modelo de embeddings.
- Ubicación del almacenamiento determinada mediante `Config`.
- Almacenamiento de textos, embeddings y metadatos.
- Recuperación de fragmentos por similitud.
- Filtrado por ruta y formato cuando corresponda.
- Eliminación de todos los chunks de un documento.
- Conteo de chunks por archivo.
- Reconstrucción de la colección mediante `clear()`.
- Independencia entre modelos.
- Encapsulación completa de ChromaDB.

No introducir interfaces abstractas, factories ni carpetas adicionales para el almacenamiento vectorial.

### 4. Similitud vectorial

Planificar:

- Uso de similitud coseno.
- Normalización de embeddings cuando corresponda.
- Interpretación de las distancias devueltas por ChromaDB.
- Conversión a puntajes de similitud consistentes.
- Compatibilidad futura con `--min-score`, cuyo rango es de 0 a 1.

No asumir que las distancias de ChromaDB representan directamente porcentajes o probabilidades.

### 5. Integración con componentes existentes

Revisar y reutilizar:

- `Config`
- `ChunkModel`
- `DocumentProcessor`
- `TextChunker`

Mantener:

- `EmbeddingModel` responsable de generar embeddings.
- `VectorStore` responsable de almacenar y recuperar vectores.
- `ChunkModel` independiente de ChromaDB.
- Los detalles de persistencia ocultos al consumidor.

No modificar contratos existentes sin identificar previamente una incompatibilidad y proponer una solución.

### 6. Pruebas

Planificar pruebas automatizadas con `pytest` utilizando exclusivamente el modelo predeterminado.

Incluir:

- Carga correcta del modelo.
- Generación de embeddings de 384 dimensiones.
- Diferenciación entre consultas y documentos.
- Procesamiento por lotes.
- Validación del límite de tokens.
- Persistencia de embeddings entre ejecuciones.
- Recuperación de chunks por similitud.
- Eliminación de chunks por archivo.
- Conteo de chunks.
- Filtrado por metadatos.
- Independencia entre modelos.
- Verificación de puntajes de similitud.

Las pruebas deben utilizar almacenamiento temporal y no modificar los índices persistentes del usuario.

Para cada prueba, definir entradas concretas, operaciones y resultados esperados verificables.

No utilizar embeddings simulados para las pruebas de integración semántica.

## Instrucciones

1. Leé completamente `.github/copilot-instructions.md` y `spec/Semantic Search.md`.
2. Revisá los componentes implementados durante los Planes 0001, 0002 y 0003.
3. Registrá esta solicitud en `.github/prompts/prompt-0004-embeddings-vector-store.prompt.md`, conservando el texto original.
4. Analizá los requerimientos técnicos y contratos correspondientes.
5. Identificá dependencias, incompatibilidades, riesgos y decisiones pendientes.
6. Generá `plan/plan-0004-embeddings-vector-store.md`.

El plan debe incluir:

- Objetivo y alcance.
- Referencias a la especificación.
- Archivos y clases involucrados.
- Estrategia de generación de embeddings.
- Estrategia de validación de tokens.
- Estrategia de persistencia vectorial.
- Manejo de similitud y puntajes.
- Integración con componentes existentes.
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
