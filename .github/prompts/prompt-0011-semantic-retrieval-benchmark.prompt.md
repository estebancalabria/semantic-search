Quiero que elabores un nuevo plan de desarrollo para el proyecto Semantic Search.

**Nombre propuesto:** Plan 0011 - Benchmark reproducible de recuperación semántica.

## 1. Contexto

Estamos desarrollando un buscador semántico local de documentos que utiliza embeddings y permite recuperar archivos relevantes a partir de consultas en lenguaje natural.

Ya realizamos experimentos con distintas estrategias de ranking (R0, R1, R2, R4, R5 y R6), pero necesitamos una infraestructura de evaluación más rigurosa.

El objetivo es disponer de corpus públicos con documentos conocidos, consultas predefinidas y etiquetas de relevancia verificables.

Esto nos permitirá comparar estrategias de recuperación utilizando métricas objetivas, sin depender exclusivamente de documentos sintéticos o evaluaciones manuales.

## 2. Preparación

Antes de elaborar el plan:

1. Revisá la arquitectura actual del proyecto.
2. Leé `.github/copilot-instructions.md`.
3. Revisá los planes anteriores, especialmente el Plan 0010.
4. Identificá los experimentos y scripts que ya existen.
5. Revisá las pruebas de aceptación y sus restricciones.
6. Identificá las capacidades actuales de indexación, búsqueda y ranking.

Respetá las convenciones existentes para la creación de planes.

No dupliques funcionalidades que ya estén implementadas.

## 3. Benchmarks públicos

Investigá los siguientes benchmarks y sus datasets originales.

### Caso 0001: Recuperación con distractores

Fuente:

https://huggingface.co/datasets/Aryanp088/StratRAG

Objetivo:

Evaluar la capacidad del buscador para recuperar documentos relevantes cuando existen otros documentos semánticamente relacionados que pueden confundir el ranking.

Propuesta inicial:

- Seleccionar 20 ejemplos.
- Conservar los documentos candidatos originales.
- Conservar las consultas originales.
- Registrar los documentos relevantes.
- Evaluar las posiciones obtenidas.

### Caso 0002: Recuperación biomédica

Fuente:

https://github.com/beir-cellar/beir/wiki/Datasets-available

Dataset: NFCorpus.

Objetivo:

Evaluar la recuperación de documentos médicos y biomédicos, especialmente cuando existen documentos con vocabulario parecido pero relevancia diferente.

Seleccionar un subconjunto pequeño, reproducible y adecuado para versionar en Git.

### Caso 0003: Recuperación científica

Fuente:

https://github.com/beir-cellar/beir/wiki/Datasets-available

Dataset: SciFact.

Objetivo:

Evaluar la recuperación de documentos científicos relacionados con afirmaciones o consultas concretas.

Seleccionar un subconjunto pequeño que permita realizar evaluaciones reproducibles.

### Requisitos para los datasets

Para cada benchmark:

1. Verificar su disponibilidad.
2. Verificar la licencia de los documentos y su posibilidad de redistribución.
3. Identificar los formatos originales.
4. Identificar cómo se representan las consultas y las etiquetas de relevancia.
5. Definir un procedimiento determinista de selección.
6. Preservar los identificadores originales.
7. Registrar fuente, versión y procedencia.
8. Evitar modificar el contenido de los documentos.
9. Evitar seleccionar ejemplos en función de los resultados obtenidos por nuestro buscador.

Si algún dataset no permite incorporar sus documentos al repositorio, documentar la restricción y proponer una alternativa compatible.

No asumir que los documentos sin etiquetas de relevancia son necesariamente irrelevantes.

## 4. Organización

Utilizar las convenciones definidas en `.github/copilot-instructions.md`.

Estructura prevista:

- `experiments/scripts/`
- `experiments/use-case-0001/`
- `experiments/use-case-0002/`
- `experiments/use-case-0003/`

Cada caso deberá contener:

- Documentos del corpus.
- Consultas.
- Etiquetas de relevancia.
- Configuración experimental.
- Documentación.
- Resultados y métricas.

Los documentos descargados deben quedar dentro del repositorio y versionarse en Git, siempre que sus licencias lo permitan.

Mantener los corpus pequeños para evitar incrementar innecesariamente el tamaño del repositorio.

Los índices SQLite y ChromaDB podrán persistir localmente para evitar regenerar embeddings en cada ejecución, pero deberán estar excluidos de Git.

Los archivos intermedios descartables podrán ser temporales.

## 5. Métricas

Planificar una infraestructura común para calcular:

- Precision@5.
- Recall@5.
- MRR@10.
- nDCG@10.

Las métricas deben calcularse utilizando las etiquetas de relevancia de los benchmarks.

Los resultados deben permitir:

- Comparar estrategias de ranking.
- Identificar consultas donde una estrategia mejora.
- Identificar consultas donde una estrategia empeora.
- Analizar documentos relevantes que no fueron recuperados.
- Comparar resultados entre ejecuciones.

Registrar también el modelo de embeddings, configuración de chunking y parámetros relevantes de cada ejecución.

## 6. Estrategias experimentales

Utilizar R0 como referencia inicial.

Planificar posteriormente la comparación con las estrategias experimentales existentes:

- R1.
- R2.
- R4.
- R5.
- R6.

Revisar sus implementaciones y definiciones reales antes de incluirlas.

No modificar el algoritmo de producción.

No incorporar estrategias nuevas en este plan.

## 7. Etapas del plan

Organizar el trabajo en cuatro etapas.

### Etapa 1: Preparación

- Validación de fuentes y licencias.
- Selección de subconjuntos.
- Definición de formatos.
- Diseño de la estructura de casos de uso.

### Etapa 2: Construcción del primer benchmark

Implementar únicamente el caso 0001.

- Descargar los documentos seleccionados.
- Incorporar consultas y etiquetas de relevancia.
- Preparar la estructura experimental.
- Documentar la procedencia.
- Verificar la integridad de los datos.

### Etapa 3: Infraestructura de evaluación

- Implementar scripts reutilizables.
- Ejecutar búsquedas sobre el corpus.
- Calcular métricas.
- Registrar resultados.
- Permitir comparaciones reproducibles.

### Etapa 4: Ampliación y comparación

- Incorporar los casos 0002 y 0003.
- Ejecutar la estrategia R0.
- Comparar las estrategias experimentales existentes.
- Documentar resultados y conclusiones.

Definir criterios de aceptación verificables para cada etapa.

## 8. Restricciones

- No modificar el comportamiento de producción.
- No modificar la especificación funcional.
- No alterar los casos de aceptación existentes.
- No modificar los fixtures originales.
- No introducir generación de respuestas mediante LLM.
- No implementar búsqueda híbrida.
- No incorporar dependencias innecesarias.
- No publicar en PyPI.
- No realizar commits ni pushes.
- No descargar todavía los datasets.
- No implementar scripts ni experimentos durante esta tarea.

## 9. Entregable

Crear únicamente el documento del Plan 0011, siguiendo la ubicación, nomenclatura y estructura utilizadas por los planes existentes.

El plan debe incluir:

1. Objetivo y justificación.
2. Estado actual y componentes reutilizables.
3. Benchmarks seleccionados y sus fuentes.
4. Diseño de los casos de uso.
5. Organización de archivos.
6. Metodología de evaluación.
7. Etapas de implementación.
8. Criterios de aceptación.
9. Riesgos y limitaciones.
10. Entregables esperados.

Al finalizar, indicá:

- La ubicación del plan creado.
- Un resumen de sus etapas.
- Las decisiones técnicas pendientes.
- Las posibles incompatibilidades con la arquitectura actual.

**No ejecutes el plan todavía. Quiero revisarlo antes de autorizar su implementación.**
