# Preparación de benchmarks de recuperación

Esta carpeta contiene la preparación común, el corpus del caso 0001 construible
fuera del repositorio y la infraestructura de evaluación del Plan 0011.

## Casos

| Caso | Dataset | Estado |
|---|---|---|
| `use-case-0001` | StratRAG, derivado de HotpotQA distractor | preparación completa; licencia pendiente de compatibilidad |
| `use-case-0002` | NFCorpus | preparación completa; redistribución restringida |
| `use-case-0003` | SciFact | preparación completa; redistribución compatible con atribución |

Cada caso contiene únicamente:

- `README.md`: objetivo, procedencia, selección, modalidades y validaciones;
- `manifest.json`: fuente, versión, licencia, selección, contratos y pendientes;
- `config.json`: configuración experimental fija, sin datos de resultados.

Los textos protegidos de StratRAG, corpus, consultas, qrels, índices, cachés y
resultados detallados se mantienen fuera del repositorio.

## Ejecución y evaluación

Desde la raíz:

```powershell
python experiments\use-case-0001\materialize.py --output C:\Temp\semantic-search-plan-0011-use-case-0001
python experiments\scripts\run_benchmark.py --materialized-root C:\Temp\semantic-search-plan-0011-use-case-0001 --output C:\Temp\semantic-search-plan-0011-runs
python experiments\scripts\compare_runs.py --run C:\Temp\semantic-search-plan-0011-runs\<run-id>
```

`run_benchmark.py` reutiliza `IndexSynchronizer`, `EmbeddingModel` y
`SemanticSearch`. Requiere almacenamiento de entrada y salida fuera del repositorio,
valida hashes antes de indexar y falla ante recuperación incompleta.

`evaluate_benchmark.py` contiene las métricas y agregaciones puras. Puede usarse sin
cargar el modelo. `compare_runs.py` compara R1/R2 con R0 dentro de cada modalidad o
compara dos ejecuciones.

Para NFCorpus y SciFact:

```powershell
python experiments\scripts\materialize_beir.py --case-id use-case-0002 --download-dir C:\Temp\beir-sources --output C:\Temp\plan-0011-nfcorpus
python experiments\scripts\materialize_beir.py --case-id use-case-0003 --download-dir C:\Temp\beir-sources --output experiments\use-case-0003
python experiments\scripts\run_benchmark.py --case-id use-case-0002 --materialized-root C:\Temp\plan-0011-nfcorpus --output C:\Temp\plan-0011-runs
python experiments\scripts\run_benchmark.py --case-id use-case-0003 --materialized-root experiments\use-case-0003 --output C:\Temp\plan-0011-runs
```

El informe consolidado de Etapa 4 está en `final-report.md`.

## Contratos comunes

### Consultas (`queries.jsonl`)

Una línea JSON por consulta:

```json
{"query_id":"original-id","text":"original query","source_split":"original-split","source_record_id":"original-record-id"}
```

Reglas:

- `query_id`, `text` y `source_split` son obligatorios;
- el texto no se traduce, resume, corrige ni complementa;
- `source_record_id` es obligatorio cuando la fuente usa una fila o claim distinta
  del ID de consulta;
- no se incorporan consultas creadas por Semantic Search;
- las extensiones específicas se guardan como campos adicionales y no sustituyen los
  campos comunes.

### Juicios (`qrels.jsonl`)

Una línea por juicio original o relación derivada explícitamente:

```json
{"query_id":"original-id","doc_id":"original-doc-id","relevance":1,"original_relevance":1,"label":"relevant","source_relation":"source-defined relation"}
```

Estados:

- `relevant`: qrel positiva explícita;
- `not_relevant`: qrel cero o juicio negativo explícito;
- `unjudged`: no existe etiqueta para el par consulta-documento.

`unjudged` no se escribe como un qrel cero ni se almacena en `qrels.jsonl` como una
etiqueta artificial. Los rankings podrán marcarlo como estado de presentación y deben
informar la cobertura de juicio.

En modalidades globales, un documento relevante para otra consulta puede ser también
relevante para la consulta actual sin tener una etiqueta. Debe permanecer `unjudged`;
las métricas no pueden interpretarlo automáticamente como irrelevante.

### Documentos (`corpus/<safe-doc-id>.txt`)

- un `doc_id` original por archivo;
- contenido sin resumen, traducción, limpieza ni corrección;
- la combinación de título y texto se decide según el formato original y queda
  registrada en el manifiesto;
- hash SHA-256 sobre bytes UTF-8 materializados;
- un nombre seguro no sustituye ni oculta el `doc_id` original.

### Manifiesto (`manifest.json`)

El manifiesto congela:

- fuente, revisión, formato y checksums publicados o esperados;
- licencia, atribución, restricciones y estado de redistribución;
- split, tamaño, semilla y algoritmo de selección;
- número máximo de entradas y política de deduplicación;
- presencia y límites de juicios;
- contratos de datos;
- decisiones pendientes que bloquean una etapa posterior.

No se escribe un checksum de corpus ni una lista de IDs seleccionados hasta que la
Etapa 2 o 4 los materialice.

### Configuración (`config.json`)

Valores comunes:

- modelo: `intfloat/multilingual-e5-small`;
- chunking: 1000 caracteres y overlap 150;
- `min_score`: 0.0;
- `top`: cantidad de documentos candidatos de la modalidad;
- distancia ChromaDB esperada: `cosine`;
- embeddings normalizados;
- prefijos `query:` y `passage:`;
- conversión: `clamp(1 - distancia, 0, 1)`;
- estrategias disponibles: R0, R1 y R2;
- métricas: Precision@5, Recall@5, MRR@10 y nDCG@10.

`min_score=0.0` evita el filtrado posterior por score, pero no garantiza recuperación
completa. La validación futura debe exigir el mismo conjunto exacto de chunks para
todas las estrategias y fallar ante cualquier faltante.

### Resultado por consulta (`per_query.jsonl`)

Formato futuro:

```json
{"run_id":"id","case_id":"use-case-NNNN","modality":"mode","strategy":"R0","query_id":"id","candidate_count":0,"judged_at_k":{"k":10,"judged":0,"unjudged":0},"ranking":[],"metrics":{},"omitted_relevant_doc_ids":[]}
```

### Resumen (`summary.json`)

Debe registrar promedios macro por caso, modalidad y estrategia; conteos de mejoras,
empates y regresiones frente a R0; cobertura de juicios; y advertencias de
interpretación. No se mezclan métricas de modalidades no equivalentes.

### Ejecución (`run.json`)

Debe registrar fuente/revisión, hashes de entradas, modelo/snapshot, Python y
dependencias efectivas, normalización/prefijos, configuración ChromaDB, modalidad,
candidatos/chunks esperados y recuperados, validación exacta, estrategias, métricas,
fecha UTC y versión del formato.

## Selección determinista

Algoritmo común:

1. congelar fuente, split y revisión;
2. ordenar IDs originales con comparación lexicográfica de sus cadenas;
3. calcular `SHA-256(seed + "|" + original_id)`;
4. ordenar por `(digest, original_id)`;
5. tomar los primeros N;
6. registrar semilla, N y SHA-256 del listado resultante;
7. no usar resultados del buscador para seleccionar ni reajustar.

## Estrategias experimentales

- R0: máximo score de chunk;
- R1: media de los tres scores más altos, o todos si hay menos;
- R2: media ponderada de los tres scores más altos con pesos `0.6`, `0.3` y `0.1`,
  normalizados cuando existen menos de tres chunks;
- R4, R5 y R6: no definidas en el repositorio actual y excluidas de la preparación;
- no se incorporan estrategias nuevas.
