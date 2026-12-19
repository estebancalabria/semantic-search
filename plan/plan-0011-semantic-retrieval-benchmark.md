# Plan 0011 — Benchmark reproducible de recuperación semántica

## Estado

**Plan 0011 completado. Los tres casos fueron preparados y evaluados con R0/R1/R2.
StratRAG/NFCorpus permanecen materializados fuera del repositorio por sus
restricciones de licencia; SciFact fue versionado con atribución. Los índices y
resultados detallados permanecen fuera de Git. No se modificó el ranking de producción.**

Prompt registrado:
[prompt-0011-semantic-retrieval-benchmark.prompt.md](../.github/prompts/prompt-0011-semantic-retrieval-benchmark.prompt.md)

## 1. Objetivo y justificación

Preparar una infraestructura experimental reproducible para comparar la recuperación
semántica del proyecto sobre corpus públicos con consultas y juicios de relevancia
verificables.

El plan debe permitir:

1. evaluar R0 como línea base;
2. comparar, sin cambiar producción, las estrategias ya existentes y definidas;
3. medir Precision@5, Recall@5, MRR@10 y nDCG@10;
4. reproducir cada selección de corpus y cada resultado;
5. explicar mejoras y regresiones por consulta;
6. identificar documentos relevantes no recuperados;
7. distinguir relevancia conocida de documentos no juzgados;
8. preservar licencias, procedencia, identificadores y contenido original;
9. evitar que resultados del buscador influyan en la selección de los ejemplos.

El benchmark será exclusivamente experimental. No forma parte de la CLI, no publica
datos mediante la aplicación y no modifica la semántica de búsqueda aprobada.

## 2. Alcance

### Incluido

- validación documental de fuentes, licencias, versiones y formatos;
- selección determinista previa a cualquier ejecución;
- tres casos de uso: StratRAG, NFCorpus y SciFact;
- corpus pequeños, consultas, qrels y configuración versionados;
- documentos en formato admitido por la aplicación;
- scripts reutilizables de preparación, ejecución, evaluación y comparación;
- almacenamiento temporal y externo al repositorio para índices y cachés;
- resultados resumidos y metadatos suficientes para comparar ejecuciones;
- ejecución de R0 y de estrategias experimentales previamente definidas;
- pruebas automatizadas de validación y métricas.

### Excluido

- modificar `SemanticSearch` o el ranking R0 de producción;
- agregar comandos o flags a la CLI;
- buscar híbrida, BM25, LLM reranking o generación de respuestas;
- crear estrategias R3, R7 u otras estrategias nuevas;
- modificar `spec/Semantic Search.md`, pruebas de aceptación o fixtures existentes;
- publicar paquetes, realizar commits/pushes o actualizar dependencias;
- descargar datos como parte de esta etapa de planificación;
- incorporar documentos cuya redistribución no esté autorizada;
- modificar contenido original de un dataset;
- usar `C:\Temp\semantic-test` o datos privados del usuario;
- convertir documentos sin qrels en irrelevantes.

## 3. Referencias de especificación

El plan se apoya en:

- [Semantic Search.md — Criterios generales](../spec/Semantic%20Search.md):
  agrupación por archivo, orden por relevancia, reutilización del índice,
  almacenamiento separado del directorio buscado y ejecución local;
- RF-08, RF-10, RF-11, RF-12 y RF-13: sincronización, procesamiento, persistencia,
  reconstrucción y búsqueda;
- RT-02 y RT-04 a RT-07: resolución independiente del directorio y rutas normalizadas;
- RT-08 a RT-20: almacenamiento central, separación por modelo, recuperación,
  consistencia e integridad;
- RT-22 a RT-27: protección, conservación de originales y reindexación por
  configuración;
- RT-28: registro verificable de operaciones;
- [Especificación técnica de embeddings](../spec/Semantic%20Search.md),
  secciones 1 a 5: modelo `intfloat/multilingual-e5-small`, prefijos, chunking
  `1000/150`, límite de tokens, similitud coseno y agrupación;
- modelo E5: `https://huggingface.co/intfloat/multilingual-e5-small`, especialmente
  prefijos `query:`/`passage:` y normalización;
- configuración ChromaDB:
  `https://docs.trychroma.com/docs/collections/configure`, especialmente métricas
  `l2`, `cosine`, `ip` y el carácter aproximado de HNSW;
- DOC-001, DOC-002, CHK-001, SYN-001 y SEA-001: pruebas y fixtures existentes;
- `.github/copilot-instructions.md`: organización, reproducibilidad, licencias y
  almacenamiento temporal de experimentos;
- Plan 0010: evidencia sobre R0, R1, R2, diagnóstico de ChromaDB y benchmark sintético.

## 4. Estado actual y componentes reutilizables

### 4.1 Arquitectura actual

`IndexSynchronizer` ya coordina recorrido, procesamiento, chunking, generación de
embeddings y persistencia. Puede trabajar con un directorio temporal externo y conserva
la configuración aprobada:

- modelo: `intfloat/multilingual-e5-small`;
- chunk size: 1000 caracteres;
- overlap: 150 caracteres;
- formatos: PDF, DOCX, PPTX, Markdown y TXT;
- catálogo SQLite aislado por modelo;
- ChromaDB encapsulado por `VectorStore`.

`SemanticSearch.search(...)` solicita todos los chunks registrados para los archivos
elegibles y fija `top` al límite de documentos solicitado. Con `min_score=0.0` y `top`
igual a la cantidad de archivos elegibles, la implementación puede conservar todos los
documentos devueltos por la query y sus fragmentos. Esto no constituye por sí solo una
garantía de recuperación completa, porque ChromaDB utiliza HNSW, un índice de vecinos
más cercanos aproximado. La validación posterior de `SemanticSearch` exige que la
cantidad y los IDs de chunks recuperados coincidan con el catálogo; ante una
discrepancia falla explícitamente en lugar de entregar un ranking parcial.

Para comparar agregaciones experimentales, los scripts deben ejecutar una sola
recuperación validada por consulta y aplicar las estrategias al mismo conjunto de
fragmentos, sin modificar `semantic_search.py`.

`SemanticSearch` no acepta una lista arbitraria de IDs candidatos: su alcance se
determina por ruta, profundidad, formato y estado en el catálogo. Por ello, la
modalidad controlada deberá preparar vistas temporales por consulta, mediante copias o
enlaces externos al repositorio de los mismos 15 documentos ya materializados. La
modalidad global utilizará el corpus conjunto. Ambos modos deberán demostrar igualdad
de texto e IDs mediante hashes; no se alterará la interfaz de búsqueda para aceptar
candidatos explícitos.

`Config(storage_path=...)` permite dirigir SQLite y ChromaDB a un árbol temporal externo
al repositorio. `IndexSynchronizer` acepta una instancia compartida de `EmbeddingModel`,
evitando cargas repetidas durante una corrida.

### 4.2 Reutilización prevista

| Capacidad | Componente actual | Uso previsto |
|---|---|---|
| Resolución de rutas y formatos | `FileSystem` | localizar corpus y normalizar sus rutas |
| Extracción y limpieza | `DocumentProcessor` | convertir los TXT del corpus a chunks |
| Configuración de indexado | `Config` | fijar modelo, chunking y almacenamiento temporal |
| Embeddings reales | `EmbeddingModel` | consultas y documentos con los prefijos E5 |
| Indexación incremental | `IndexSynchronizer` | construir y reusar el índice experimental |
| Solicitud completa y validación | `SemanticSearch` | obtener fragmentos y detectar recuperación incompleta antes del ranking |
| Aislamiento ChromaDB | `VectorStore` | mantener detalles del índice fuera de scripts |
| Persistencia y catálogo | `catalog/` | reutilizada por el flujo de indexación existente |
| Benchmark R0/R1/R2 previo | `tests/test_plan_0010_retrieval_quality.py` | referencia de metodología, no fixture compartido |

No es necesario duplicar indexación, generación de embeddings, SQL o lógica ChromaDB en
`experiments/`.

### 4.3 Configuración vectorial efectiva

La revisión del código actual establece los siguientes hechos previos al benchmark:

1. `EmbeddingModel.encode_batch(...)` llama a `SentenceTransformer.encode(...)` con
   `normalize_embeddings=True`, tanto para consultas como para documentos. Por
   tanto, los embeddings generados por ambas rutas quedan normalizados;
2. `EmbeddingModel._prepare_text(...)` antepone `query: ` cuando
   `input_type="query"` y `passage: ` cuando `input_type="passage"`, coherentemente
   con la documentación de `multilingual-e5-small`;
3. `IndexSynchronizer` genera los embeddings documentales con
   `input_type="passage"` y `SemanticSearch` genera el embedding de la consulta con
   `input_type="query"`;
4. `VectorStore._create_collection(...)` crea o abre la colección ChromaDB con
   `metadata={"hnsw:space": "cosine"}` y rechaza una colección existente cuya
   configuración efectiva no sea `cosine`;
5. para el espacio `cosine`, ChromaDB devuelve una distancia `1 - similitud_coseno`;
6. `VectorStore._distance_to_score(...)` convierte esa distancia mediante
   `score = clamp(1 - distancia, 0, 1)`;
7. `SemanticSearch` ordena primero por el score transformado y usa el máximo score de
   chunk como R0, por lo que la conversión conserva el orden de similitud coseno para
   scores no negativos;
8. las similitudes coseno negativas se saturan en `0`, de modo que varias pueden
   empatar tras la conversión;
9. `Config` fija modelo, chunking y almacenamiento, pero no expone una opción de
   métrica vectorial. La métrica está codificada y verificada dentro de
   `VectorStore`, lo que no constituye una discrepancia de métrica pero sí exige
   registrarla explícitamente en la configuración del benchmark.

Esta implementación coincide con la especificación en el uso de similitud coseno y con
la recomendación de E5 de normalizar y usar producto escalar equivalente a coseno. No se
detectó una discrepancia entre la métrica declarada (`coseno`) y la implementada
(`hnsw:space=cosine`). Se documenta como limitación la saturación de similitudes
negativas y la ausencia de una propiedad de `Config` que publique la métrica.

### 4.4 Estado real de las estrategias

La inspección del repositorio confirma:

- **R0:** producción; score documental igual al máximo score de chunk;
- **R1:** definida solo experimentalmente en Plan 0010 y su prueba: promedio de los
  mejores tres chunks;
- **R2:** definida solo experimentalmente en Plan 0010 y su prueba: promedio ponderado
  de los tres mejores chunks;
- **R4, R5 y R6:** no existe implementación, fórmula ni definición rastreable en los
  archivos actuales del repositorio.

Por tanto, R0/R1/R2 pueden planificarse sin interpretación adicional. R4/R5/R6 quedan
bloqueadas para compararse hasta que el mantenedor aporte una referencia inequívoca de
código, commit o definición. Este plan no inventará su significado.

## 5. Benchmarks públicos y fuentes

### 5.1 Caso 0001 — StratRAG

Fuentes:

- dataset: `https://huggingface.co/datasets/Aryanp088/StratRAG`;
- procedencia declarada por sus filas: `hotpot_qa(distractor)`;
- dataset base: `https://hotpotqa.github.io/`.

Formato observado:

- repositorio Hugging Face, aproximadamente 2.2k ejemplos;
- archivos de origen JSONL y conversión automática Parquet;
- cada fila incluye `id`, `query`, `reference_answer`, `doc_pool`, `gold_doc_indices`,
  `metadata`, `created_at` y `provenance`;
- `doc_pool` contiene 15 documentos por ejemplo;
- cada documento tiene `doc_id`, `source` y `text`;
- `gold_doc_indices` identifica dos candidatos relevantes por orden del `doc_pool`;
- el conjunto base declarado es HotpotQA distractor, con semilla 42 en los ejemplos
  observados.

Licencia:

- la UI indicada para StratRAG reporta **CC BY 4.0**, pero el `README.md` y los
  metadatos de la revisión exacta
  `9168476d302ec6e1d4368ce3f22b075b7fcbcc8c` declaran `apache-2.0`;
- HotpotQA declara **CC BY-SA 4.0**;
- al ser StratRAG un derivado de HotpotQA, deberá verificarse jurídicamente si la
  licencia declarada para la versión exacta permite redistribuir los documentos y si
  la obligación ShareAlike de HotpotQA exige tratar el subconjunto derivado bajo una
  licencia compatible.

Decisión planificada:

1. registrar una revisión concreta de Hugging Face mediante commit SHA;
2. confirmar cuál licencia aparece en la revisión exacta y documentar su compatibilidad
   con la licencia CC BY-SA 4.0 de HotpotQA antes de versionar contenido derivado;
3. si esa compatibilidad o la licencia efectiva no pueden confirmarse, no incorporar
   los textos al repositorio;
4. alternativa compatible: versionar únicamente manifiesto, IDs, selección, hashes,
   atribución y un script que reconstruya el subconjunto desde la fuente oficial; la
   ejecución lo materializará en almacenamiento temporal;
5. otra alternativa autorizable es reproducir la selección desde HotpotQA original solo
   si se demuestra que los IDs y textos de cada candidato coinciden exactamente con la
   representación StratRAG; no se hará una sustitución silenciosa.

La Etapa 2 aplicó la alternativa conservadora: materialización fuera del repositorio y
versionado únicamente de IDs, hashes, selección, atribución y procedimiento. Los
textos no se incorporan a Git mientras no se confirme la compatibilidad con HotpotQA.

### 5.2 Caso 0002 — NFCorpus

Fuentes:

- BEIR: `https://github.com/beir-cellar/beir/wiki/Datasets-available`;
- dataset original:
  `https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/`.

Formato y escala:

- BEIR publica `corpus.jsonl`, `queries.jsonl` y `qrels/<split>.tsv`;
- `corpus.jsonl`: `_id`, `title`, `text`;
- `queries.jsonl`: `_id`, `text`;
- qrels TREC: `query-id`, `corpus-id`, `score`;
- la distribución BEIR lista 3.6k documentos y 323 consultas, con aproximadamente 38.2
  juicios por consulta;
- la fuente original declara 3.244 consultas, 9.964 documentos y niveles 1, 2 y 3
  derivados de enlaces directos, indirectos y conexiones por tema.

Licencia:

- la página oficial permite uso gratuito para fines académicos;
- exige consultar los términos de NutritionFacts.org para otros usos;
- no declara una licencia general de redistribución;
- la licencia Apache 2.0 de BEIR cubre el software de BEIR, no concede automáticamente
  derechos sobre cada dataset.

Decisión planificada:

- no versionar abstracts NFCorpus hasta confirmar que la redistribución desde un
  repositorio público es compatible con la condición académica;
- implementar la alternativa segura si no existe permiso: manifiesto y selección
  versionados, descarga oficial reproducible, validación de hash y materialización
  temporal;
- no depender de `datasets`, `ir_datasets` ni BEIR como nuevas dependencias del paquete.
  El preparador podrá consumir formatos descargados mediante bibliotecas estándar.

### 5.3 Caso 0003 — SciFact

Fuentes:

- BEIR: `https://github.com/beir-cellar/beir/wiki/Datasets-available`;
- original: `https://github.com/allenai/scifact`.

Formato y escala:

- BEIR distribuye `corpus.jsonl`, `queries.jsonl` y `qrels/test.tsv`;
- lista aproximadamente 5k documentos, 300 consultas y 1.1 juicios por consulta;
- el original usa `corpus.jsonl`, `claims_train.jsonl`, `claims_dev.jsonl` y
  `claims_test.jsonl`;
- cada claim contiene `id`, `claim`, `evidence` por `doc_id`, etiquetas `SUPPORT` o
  `CONTRADICT` y `cited_doc_ids`;
- cada documento contiene `doc_id`, `title`, `abstract` como lista de oraciones y
  `structured`;
- para recuperar, los documentos con evidencia explícita serán relevantes; las
  etiquetas SUPPORT/CONTRADICT se conservarán como metadatos, pero no cambian la
  relevancia de recuperación.

Licencia:

- claims y anotaciones: **CC BY 4.0**;
- abstracts: **ODC-By 1.0**, procedentes de S2ORC;
- ambas licencias permiten uso y redistribución con atribución.

Decisión planificada:

- SciFact sí podrá incorporar una selección pequeña al repositorio, conservando título,
  abstract y atribución;
- se versionará el aviso de licencia y la procedencia;
- las conversiones de estructura deberán ser pérdida cero respecto del texto original.

## 6. Diseño común de los casos de uso

### 6.1 Estructura prevista

```text
experiments/
|-- scripts/
|   |-- prepare_benchmark.py
|   |-- run_benchmark.py
|   |-- evaluate_benchmark.py
|   `-- compare_runs.py
|-- use-case-0001/
|   |-- README.md
|   |-- corpus/
|   |   `-- <original-doc-id>.txt
|   |-- queries.jsonl
|   |-- qrels.jsonl
|   |-- manifest.json
|   |-- config.json
|   `-- results/
|       `-- <run-id>/
|           |-- summary.json
|           |-- per_query.jsonl
|           `-- run.json
|-- use-case-0002/
|   `-- ...
`-- use-case-0003/
    `-- ...
```

Si la licencia impide versionar un corpus, su directorio `corpus/` no se incorporará al
repositorio. Se materializará fuera de Git y `manifest.json` indicará la fuente,
versión, IDs y hashes esperados.

No se crearán estos directorios durante la planificación.

### 6.2 Contratos de datos

Cada `queries.jsonl` conservará:

- `query_id`;
- `text`;
- fuente y split original;
- referencias de tipo original, si existen.

Cada `qrels.jsonl` conservará:

- `query_id`;
- `doc_id`;
- nivel o relación original;
- una relevancia de recuperación derivada de forma explícita, sin reetiquetar a
  posteriori.

Cada documento se guardará sin modificar su contenido. El nombre de archivo será una
versión segura del `doc_id` original. Los metadatos se guardarán separadamente en el
manifiesto; no se antepondrán al contenido para cambiar los embeddings.

Cuando sea necesario convertir JSON a TXT:

- se utilizará el campo textual que la fuente define como documento;
- título y texto se combinarán solo si el benchmark original lo define o si se guarda
  una decisión experimental explícita y reproducible;
- no se resumirá, traducirá, limpiará ni corregirá el texto;
- el hash SHA-256 se calculará sobre los bytes exactos materializados.

`manifest.json` registrará:

- identificador del caso;
- nombre, URL y revisión de la fuente;
- fecha de adquisición durante la implementación;
- checksum del archivo fuente;
- licencia, atribución y restricciones;
- algoritmo y parámetros de selección;
- IDs originales seleccionados;
- hashes de corpus, consultas y qrels;
- cantidad de documentos y consultas;
- decisión sobre documentos no redistribuibles.

### 6.3 Configuración experimental

Cada `config.json` fijará:

- modelo `intfloat/multilingual-e5-small`;
- chunk size `1000`;
- overlap `150`;
- estrategia base R0;
- estrategias autorizadas;
- `min_score` y `top`;
- criterio de empate;
- rutas relativas o placeholders;
- modalidad de evaluación;
- conjunto esperado de candidatos;
- prefijos, normalización y espacio vectorial;
- versión de formato del benchmark;
- versión de Python y dependencias relevantes registradas en la ejecución.

`--min-score` se fijará en `0.0` para evitar excluir chunks por el filtro posterior de
score. La aplicación no será modificada para soportar un ranking experimental.

Esta configuración no garantiza por sí sola recuperación completa. El flujo real es:

1. `SemanticSearch` selecciona del catálogo los archivos `ok`, con chunks, bajo la
   ruta, profundidad y formato solicitados;
2. construye un filtro ChromaDB con todas esas rutas y, cuando corresponde, formato;
3. solicita a `VectorStore.search(...)` `n_results` igual a la suma de
   `chunk_count` del catálogo;
4. ChromaDB aplica el filtro y realiza búsqueda HNSW aproximada con espacio `cosine`;
5. `SemanticSearch` verifica que los chunks retornados sean únicos, pertenezcan al
   alcance y cubran exactamente el conteo esperado;
6. solo después de esa verificación se descartan chunks con score menor que
   `min_score`;
7. los chunks restantes se agrupan por archivo, se calcula R0, se aplica el orden y
   finalmente se limita `top` a documentos.

No existe un límite explícito de chunks en `SemanticSearch` o `VectorStore`, pero sí la
limitación inherente de la recuperación ANN de ChromaDB. Si HNSW no devuelve el conjunto
completo solicitado, el benchmark falla con el diagnóstico existente. `top` debe ser
igual o mayor que la cantidad de archivos candidatos esperados. Si una condición
impide obtener el conjunto completo, el caso queda inválido o se segmenta por modalidad;
no se modificará producción ni se aceptará un resultado parcial.

## 7. Selección determinista

Las reglas deben ejecutarse y congelarse antes de obtener cualquier resultado del
buscador.

### 7.1 Regla común

1. fijar fuente, split y revisión;
2. ordenar por el identificador original, sin usar scores del buscador;
3. calcular `SHA-256(seed + "|" + id)` con una semilla textual versionada;
4. seleccionar los primeros N por hash y por ID como desempate;
5. registrar el universo elegible, algoritmo, semilla, versión y salida;
6. verificar manualmente solo integridad y balance estructural, no resultados.

El hash solo ordena; no fabrica aleatoriedad dependiente de la máquina.

### 7.2 Caso 0001

- universo usado en la ejecución autorizada: split `train`;
- el split `validation` no pudo utilizarse porque solo 10 de 200 filas contenían
  exactamente dos `gold_doc_indices`; 139 contenían cero y 51 contenían uno;
- seleccionar 20 filas por la regla común;
- mantener las 15 entradas originales de cada `doc_pool`: 300 candidatos teóricos;
- conservar los dos `gold_doc_indices` y su correspondencia con `doc_id`;
- deduplicar archivos por `doc_id` solo si un mismo ID tiene exactamente el mismo texto;
- si hay colisión o contenido distinto, fallar con error explícito;
- guardar una relación `query_id -> candidate_doc_ids` para no evaluar documentos que
  no pertenecen al pool del ejemplo.

El corpus conjunto contiene como máximo 300 entradas documentales: 20 ejemplos por
15 candidatos. La deduplicación por `doc_id` con texto idéntico solo puede reducir la
cantidad de archivos únicos. Si una implementación genera más de 300 documentos, o
altera un `doc_id`/texto para hacerlo, deberá fallar la validación.

El caso 0001 tendrá dos modalidades experimentales separadas, construidas con los
mismos documentos y consultas:

#### Modalidad A — Evaluación controlada

- cada consulta se ejecuta únicamente contra sus 15 candidatos originales;
- se conservan como relevantes conocidos los dos documentos identificados por
  `gold_doc_indices`;
- los otros 13 candidatos se conservan como distractores; solo se tratarán como
  no relevantes si la fuente los marca explícitamente, de lo contrario serán
  `unjudged`;
- la ruta o filtro aplicable mantiene aislado cada `doc_pool`, sin materializar ni
  buscar documentos de otros ejemplos. Como `SemanticSearch` delimita por ruta, se
  preparará una vista temporal por consulta con los mismos documentos/bytes del
  corpus seleccionado;
- reproduce la condición original de StratRAG para cada consulta;
- sus métricas se registran con `modality=controlled`.

#### Modalidad B — Evaluación global

- se construye un corpus conjunto con los documentos originales de los 20 ejemplos;
- deduplicación se permite únicamente por `doc_id` con texto idéntico;
- cada consulta se ejecuta contra todos los archivos del corpus conjunto;
- se conservan los dos juicios positivos originales;
- todo documento que no tenga juicio explícito para esa consulta queda `unjudged`;
- representa un escenario más próximo al uso habitual de Semantic Search;
- sus métricas se registran con `modality=global`.

Las métricas de ambas modalidades se calcularán y publicarán por separado. No se
compararán directamente como si fueran condiciones equivalentes: la cantidad de
candidatos, la cobertura de juicios y la presencia de distractores externos difieren.
En modalidad global, dos documentos relevantes conocidos representan una fracción muy
pequeña de un universo en el que la mayoría de candidatos cruzados carece de juicio.
Además, un documento relevante para otra consulta puede también ser relevante para la
consulta actual aunque no tenga una etiqueta para ese par. Esos documentos se conservan
como `unjudged`, nunca como irrelevantes. Esta cobertura incompleta puede sesgar
Precision, Recall y nDCG, o hacerlas artificialmente conservadoras, si no se informa
explícitamente.

### 7.3 Caso 0002

- universo inicial: split `test` de NFCorpus;
- seleccionar 10 consultas por la regla común;
- incluir todos los documentos con qrels positivos conocidos para esas consultas;
- para incorporar distractores, seleccionar de manera independiente 20 documentos por
  hash del universo de documentos no relevantes en los qrels seleccionados;
- clasificar esos 20 distractores como **unjudged**, no como irrelevantes;
- limitar documentos por presupuesto de bytes solo mediante una regla definida antes
  de medir, preservando siempre todos los qrels de las consultas elegidas;
- si el corpus de candidatos es excesivo, reducir el número de consultas, no eliminar
  documentos relevantes.

### 7.4 Caso 0003

- universo inicial: `claims_dev` o el split BEIR equivalente que contenga qrels públicos;
- seleccionar 10 claims por la regla común;
- incluir todos los documentos en `evidence` con sus relaciones SUPPORT/CONTRADICT;
- mantener los `cited_doc_ids` como referencia original;
- agregar 20 distractores por hash, marcados `unjudged`;
- no usar claims de test sin etiquetas públicas.

## 8. Metodología de evaluación

### 8.1 Ejecución

Para cada caso, estrategia y consulta:

1. materializar el corpus exacto;
2. validar IDs, hashes, textos, consultas y qrels;
3. indexar el corpus en un directorio temporal fuera del repositorio;
4. verificar contadores y consistencia con SQLite/ChromaDB;
5. registrar la configuración vectorial efectiva: modelo, snapshot, prefijos,
   normalización, dimensión, espacio ChromaDB y conversión distancia-score;
6. para la modalidad aplicable, ejecutar la consulta original contra el alcance exacto;
7. solicitar todos los chunks candidatos con `top` igual a la cantidad de archivos
   elegibles y `min_score=0.0`;
8. exigir que la validación exacta de chunks finalice sin diagnóstico de faltantes;
9. aplicar todas las estrategias al mismo conjunto de fragments devuelto;
10. confirmar que ninguna estrategia recibió un conjunto distinto de candidatos;
11. resolver empates por score descendente y luego `doc_id` ascendente;
12. persistir ranking completo y top 10;
13. calcular métricas y cobertura de juicios;
14. guardar metadatos de ejecución.

Los rankings se compararán sobre los mismos documentos, chunks y embeddings. Ninguna
estrategia regenerará texto o consultas.

### 8.2 Ranking experimental

- R0: máximo score de chunk, igual que producción;
- R1: promedio de los tres mejores scores, o todos si hay menos de tres;
- R2: pesos `0.6`, `0.3` y `0.1`, normalizados cuando existan menos de tres chunks;
- R4/R5/R6: solo se agregarán tras registrar su definición e implementación real;
- `min_score=0.0` evita el filtrado posterior por umbral porque todos los scores
  transformados están en `[0, 1]`, pero la recuperación completa se acepta solo si la
  verificación exacta de ChromaDB concluye antes del ranking;
- todas las estrategias reciben el mismo catálogo de archivos elegibles y los mismos
  pares chunk-score.

Las fórmulas R1/R2 se tomarán de la evidencia del Plan 0010, no de una nueva elección.
No se incorporan estrategias nuevas.

### 8.3 Métricas

Para una consulta \(q\):

- **Precision@5:** relevantes conocidos en los cinco primeros resultados, divididos
  entre 5; los documentos con juicio negativo o sin juicio ocupan posiciones pero no
  aportan aciertos. Un conjunto con menos de cinco candidatos se considerará una
  anomalía del caso salvo que la fuente garantice ese tamaño;
- **Recall@5:** relevantes recuperados entre los cinco primeros, divididos entre todos
  los relevantes conocidos en las qrels;
- **MRR@10:** recíproco de la posición del primer documento relevante, o 0 si no aparece
  entre los diez primeros;
- **nDCG@10:** DCG con ganancia `2^rel - 1`, normalizado por el ideal de los documentos
  juzgados disponibles; para relevancia binaria, los relevantes conocidos tienen
  `rel=1` y los no relevantes conocidos `rel=0`. Los documentos sin juicio no se
  convierten en juicios `0`: para ejecutar la fórmula se asigna ganancia computacional
  cero sin alterar las qrels, y se informa por separado la cobertura de juicios.

Se distinguirán tres estados, preservados por la fuente:

1. **relevante conocido:** qrel positiva explícita;
2. **no relevante conocido:** qrel cero o juicio negativo explícito;
3. **unjudged:** no existe etiqueta para la pareja consulta-documento.

Además se registrarán:

- cantidad y proporción de relevantes conocidos, no relevantes conocidos y
  `unjudged` en top 5/top 10;
- `JudgmentCoverage@5` y `JudgmentCoverage@10`;
- densidad de juicios por consulta y proporción de candidatos evaluados que tienen qrel;
- `Unjudged@5` y `Unjudged@10`;
- consultas sin relevante conocido recuperado;
- documentos relevantes omitidos;
- posición de cada relevante;
- ranking y score por estrategia;
- diferencia de posición y de métrica contra R0;
- conteos de docs, chunks, tokens, fallos y duración;
- modelo, snapshot, chunking, versión de formato y versiones de dependencias.

Tratamiento de no juzgados:

- un documento sin qrel **no se marcará ni guardará como no relevante**;
- permanecerá con estado `unjudged`;
- Precision@5 se reportará como precisión sobre relevancia conocida, no como una
  afirmación sobre la verdadera no relevancia;
- si `Unjudged@k` es alto, el informe advertirá que la métrica es conservadora o
  incompleta;
- Recall y MRR usan únicamente el denominador/rangos de relevantes conocidos;
- Recall puede verse distorsionado en modalidad global si existen documentos
  relevantes no etiquetados que no forman parte del denominador;
- nDCG reportará la métrica normalizada sobre juicios disponibles y la cobertura de
  juicio, sin afirmar que un `unjudged` sea un no relevante;
- podrá añadirse como diagnóstico una precisión restringida al conjunto con juicio,
  pero no sustituirá las cuatro métricas previstas.

### 8.4 Requisitos de reproducibilidad

Cada ejecución producirá un `run.json` con:

- timestamp UTC;
- ID de la corrida;
- commit del repositorio, si existe un SHA disponible;
- estado de trabajo sin incluir contenido privado;
- versión del caso y manifest;
- modelo y revisión efectiva;
- modalidad de evaluación (`controlled` o `global`, cuando corresponda);
- conjunto de candidatos esperado y hashes de rutas/IDs;
- cantidad de chunks esperados y recuperados;
- resultado de la verificación exacta de recuperación;
- configuración de chunks;
- normalización y dimensión de embeddings;
- espacio vectorial ChromaDB (`cosine`) y fórmula de conversión distancia-score;
- versiones de Python, ChromaDB y sentence-transformers;
- sistema operativo;
- cantidad de documentos, chunks y consultas;
- hashes de entradas;
- estrategias ejecutadas;
- resultado de validaciones.

Los resultados persistidos no contendrán índices, embeddings ni rutas privadas reales.
Las rutas temporales se anonimizarán o reemplazarán por IDs.

## 9. Estrategia de comparación

Para cada estrategia:

1. agregar métricas con media simple entre consultas;
2. conservar macro-promedios, no mezclar consultas de distintos casos;
3. mostrar resultados globales por caso y desglosados por consulta;
4. separar y etiquetar resultados `controlled` y `global` del caso 0001;
5. no comparar métricas controladas y globales directamente como si fueran equivalentes;
6. calcular delta contra R0 de Precision@5, Recall@5, MRR@10 y nDCG@10 dentro de la
   misma modalidad;
7. contar mejoras, empates y regresiones;
8. listar consultas donde cambia el primer relevante;
9. listar documentos relevantes recuperados fuera de top 10;
10. evitar seleccionar una estrategia por inspeccionar repetidamente los mismos datos;
11. no promover R1/R2/R4/R5/R6 a producción como parte de este plan.

La infraestructura debe poder producir un resumen estable en JSON. La representación
Markdown o CSV será opcional solo para lectura, siempre derivada de JSON.

## 10. Etapas de implementación

La implementación requerirá aprobación explícita por etapa. Aprobar este documento no
autoriza automáticamente todas las etapas.

### Etapa 1 — Preparación

Trabajo:

1. congelar URLs, splits, revisiones y checksums de fuente;
2. cerrar o registrar la decisión de licencia de StratRAG y NFCorpus;
3. crear el formato común de manifiesto, consultas, qrels, configuración y resultados;
4. fijar algoritmos y semillas de selección;
5. crear el diseño detallado de los tres casos;
6. definir el comportamiento de documentos no juzgados;
7. localizar o recuperar una definición verificable de R4/R5/R6;
8. decidir el destino redistribuible o temporal de cada corpus;
9. verificar y documentar la configuración vectorial real:
   - normalización de consultas y documentos;
   - prefijos `query:` y `passage:`;
   - dimensión 384;
   - espacio efectivo `cosine` de la colección;
   - fórmula `score = clamp(1 - distancia, 0, 1)`;
   - saturación de similitudes negativas;
   - correspondencia entre la configuración efectiva y la especificación;
10. definir las modalidades `controlled` y `global` del caso 0001, sus alcances y
    sus límites de interpretación;
11. actualizar `.gitignore` solo para artefactos experimentales generados fuera o
   derivados del contenido, sin ocultar datos versionables.

Archivos involucrados:

- `experiments/scripts/` (definiciones comunes, sin implementar aún);
- `experiments/use-case-0001/manifest.json`;
- `experiments/use-case-0002/manifest.json`;
- `experiments/use-case-0003/manifest.json`;
- `.gitignore`, solo si la validación demuestra reglas faltantes.

Criterio de aprobación:

- cada fuente tiene URL, revisión, licencia o restricción documentada;
- no hay selección dependiente de scores;
- existe un formato completo y validable;
- el caso 0001 tiene una ruta legal de materialización o queda explícitamente bloqueado;
- la modalidad controlada y la global usan los mismos documentos y consultas, pero
  tienen alcances de candidatos y resultados separados;
- la normalización, los prefijos, el espacio vectorial y la conversión distancia-score
  coinciden con la implementación revisada y quedan documentados;
- cualquier discrepancia vectorial se registra como riesgo y bloquea comparaciones
  hasta una autorización separada; este plan no autoriza corregirla;
- se conocen las fórmulas de todas las estrategias que se ejecutarán;
- no existen decisiones pendientes que alteren el significado de una métrica.

### Etapa 2 — Construcción del primer benchmark

Solo se implementa el caso 0001.

Trabajo:

1. crear `experiments/use-case-0001/`;
2. materializar los 20 ejemplos seleccionados;
3. conservar candidatos y qrels originales;
4. registrar texto, IDs, hashes, fuente y licencia;
5. crear documentación y configuración;
6. agregar validadores de esquema e integridad;
7. ejecutar pruebas de preparación sin indexar el contenido en repositorio real;
8. preparar los manifiestos que identifiquen para cada query sus 15 candidatos
   controlados y el universo conjunto global;
9. demostrar reconstrucción desde fuente si el corpus no puede versionarse.

Criterio de aprobación:

- exactamente 20 consultas seleccionadas por la regla congelada;
- cada candidato conserva `doc_id` y bytes/texto esperados;
- los relevantes coinciden con `gold_doc_indices`;
- ningún resultado R0/R1/R2 participó en la selección;
- hashes y conteos pasan desde una limpieza completa;
- no hay archivos de SQLite, ChromaDB, modelos o caché dentro de Git;
- se cumple la atribución y licencia confirmada;
- las modalidades `controlled` y `global` comparten documentos y consultas originales;
- el caso conserva dos positivos y distingue juicios negativos explícitos de
  documentos `unjudged`.

### Etapa 3 — Infraestructura de evaluación

Trabajo:

1. implementar scripts compartidos con la biblioteca estándar y componentes existentes;
2. preparar corpus y directorio temporal;
3. sincronizar mediante `IndexSynchronizer`;
4. recuperar mediante `SemanticSearch`;
5. calcular R0 y estrategias habilitadas;
6. implementar Precision@5, Recall@5, MRR@10 y nDCG@10;
7. registrar unjudged, omisiones, rankings y deltas;
8. comparar resultados entre ejecuciones por hashes y configuración;
9. ejecutar modalidad controlada y global por separado;
10. validar que todas las estrategias reciben exactamente los mismos chunks recuperados;
11. fallar la ejecución cuando la verificación exacta de ChromaDB detecte faltantes;
12. agregar pruebas unitarias de métricas con ejemplos controlados;
13. agregar una prueba del caso 0001 con embeddings reales si el corpus está disponible
    y el tiempo/coste está justificado; las pruebas de métricas no deben depender del
    modelo.

Criterio de aprobación:

- las métricas coinciden con casos calculados manualmente para binario y graduado;
- MRR termina en 10 y nDCG usa ideal top 10;
- documentos sin qrel permanecen `unjudged`;
- resultados controlados y globales se almacenan y resumen por separado;
- todas las estrategias de una consulta reciben exactamente los mismos candidatos;
- los scores ordenados son coherentes con la distancia coseno y su conversión;
- una recuperación incompleta produce fallo, no una evaluación parcial;
- el `run.json` registra normalización, prefijos, espacio vectorial y conversión;
- dos preparaciones limpias generan los mismos hashes y IDs;
- dos ejecuciones con misma configuración permiten comparar resultados de manera
  determinista o documentar diferencias conocidas;
- no existe importación directa de SQLite o ChromaDB desde scripts experimentales;
- no se modificó ninguna interfaz de producción.

### Etapa 4 — Ampliación y comparación

Trabajo:

1. incorporar los casos 0002 y 0003 conforme a sus restricciones;
2. ejecutar R0 como línea base en los tres casos;
3. ejecutar R1/R2;
4. ejecutar R4/R5/R6 únicamente si sus definiciones fueron cerradas en Etapa 1;
5. calcular métricas y deltas;
6. producir resultados por consulta, caso y estrategia;
7. documentar mejoras, regresiones, cobertura de juicios y limitaciones;
8. informar por separado modalidad controlada y global en el caso 0001;
9. redactar conclusiones sin alterar el corpus ni las qrels.

Criterio de aprobación:

- los tres casos tienen manifiestos, hashes, consultas, qrels y metadatos;
- NFCorpus/SciFact cumplen el tratamiento de licencia acordado;
- R0 se ejecuta en todos los casos sin modificación de producción;
- cada estrategia comparada tiene fórmula y procedencia verificables;
- se documentan consultas mejoradas, empeoradas y con relevantes omitidos;
- las métricas de modalidades distintas no se comparan directamente;
- los resultados permiten reproducir y comparar ejecuciones posteriores;
- no se promueve ninguna estrategia sin un plan de cambio separado.

## 11. Criterios de aceptación verificables

El Plan 0011 se considerará completado únicamente cuando:

1. los tres casos tienen selección determinista e IDs originales;
2. las licencias o restricciones de redistribución están documentadas;
3. los documentos versionados conservan el texto original;
4. los corpus no redistribuibles se reconstruyen fuera del repositorio con hashes;
5. `queries.jsonl`, `qrels.jsonl`, `manifest.json` y `config.json` son válidos;
6. la infraestructura reutiliza indexación, embeddings y búsqueda existentes;
7. Precision@5, Recall@5, MRR@10 y nDCG@10 tienen pruebas de frontera;
8. los documentos sin juicios no se consideran explícitamente irrelevantes;
9. R0 es la referencia en todas las comparaciones;
10. R4/R5/R6 solo aparecen si sus definiciones reales están disponibles;
11. cada ejecución registra modelo, chunking, versión, hashes y resultados;
12. las diferencias se describen por estrategia, caso y consulta;
13. índices, embeddings, modelos y cachés no se versionan;
14. no cambian producción, especificación, aceptación ni fixtures;
15. el caso 0001 conserva resultados separados para modalidad controlada y global;
16. todas las estrategias reciben los mismos chunks y se bloquean resultados parciales;
17. los informes distinguen relevantes, no relevantes explícitos y `unjudged`;
18. cada ejecución registra la configuración vectorial efectiva y su validación;
19. todo el trabajo termina sin commit, push ni publicación.

## 12. Pruebas

Se utilizará `pytest`.

Pruebas planificadas:

- selección determinista con misma fuente y semilla;
- cambio de semilla o revisión produce una salida distinta y visible;
- preservación exacta de IDs y relaciones query/document;
- rechazo de hash o archivo fuente no coincidente;
- rechazo de IDs duplicados con contenido diferente;
- prueba de que modalidad controlada mantiene exactamente 15 candidatos por consulta;
- prueba de que modalidad global usa el corpus conjunto sin modificar las qrels;
- prueba de que ambas modalidades comparten los mismos documentos y consultas;
- parseo de schemas originales StratRAG, BEIR/NFCorpus y SciFact;
- cálculo conocido de Precision@5 con menos de cinco resultados;
- Recall@5 con varios relevantes;
- MRR@10 con relevante en posición 1, 10 y 11;
- nDCG@10 binario y graduado;
- tratamiento separado de relevante, no relevante explícito y `unjudged`;
- cobertura de juicios y advertencias por `Unjudged@k`;
- verificación de normalización y prefijos antes de codificar;
- verificación de que la colección efectiva usa `cosine`;
- verificación de la conversión distancia-score con distancias 0, 1, 2 y negativas;
- desempatado determinista;
- fallo explícito si la recuperación no cubre todos los chunks candidatos;
- igualdad de conjuntos de pares chunk-score entregados a R0/R1/R2;
- estabilidad del resumen de dos rankings idénticos;
- comparación R0 frente a R1/R2 mediante fragments simulados;
- prueba de integridad del caso 0001;
- una prueba opcional de integración con embeddings reales y almacenamiento temporal.

No se modificarán los valores esperados de DOC-001, DOC-002, CHK-001, SYN-001 o
SEA-001.

## 13. Archivos y componentes involucrados

Nuevos, durante una implementación aprobada:

- `experiments/scripts/prepare_benchmark.py`;
- `experiments/scripts/run_benchmark.py`;
- `experiments/scripts/evaluate_benchmark.py`;
- `experiments/scripts/compare_runs.py`;
- `experiments/use-case-0001/README.md`;
- datos, configuración, manifiestos, consultas, qrels y resultados de cada caso;
- pruebas específicas bajo `tests/`;
- posibles reglas nuevas en `.gitignore`.

Reutilizados sin modificación funcional:

- `config.py`;
- `embedding_model.py`;
- `index_synchronizer.py`;
- `semantic_search.py`;
- `vector_store.py`;
- `document_processing/`;
- `catalog/`;
- `models/`.

No se espera modificar:

- `app.py`;
- `cli/`;
- la especificación;
- los fixtures existentes;
- `IndexSynchronizer`;
- `SemanticSearch`;
- `VectorStore`.

## 14. Riesgos, limitaciones e incompatibilidades

| Riesgo o incompatibilidad | Impacto | Tratamiento |
|---|---|---|
| StratRAG muestra una discrepancia de licencia entre la referencia CC BY 4.0 y metadatos Apache 2.0 observados en otra revisión | incertidumbre sobre licencia efectiva y compatibilidad con CC BY-SA 4.0 | fijar SHA, confirmar licencia exacta y compatibilidad antes de redistribuir |
| NFCorpus limitado a uso académico | no puede publicarse contenido sin permiso adicional | manifiesto + descarga temporal; gate legal |
| R4/R5/R6 no están en el código actual | no se pueden comparar sin inventar lógica | aportar definición/código antes de Etapa 4 |
| ChromaDB HNSW es ANN | `n_results` igual al total no garantiza por sí solo cobertura exacta | verificar IDs/conteos y fallar si no se recuperan todos |
| `SemanticSearch` no admite una lista arbitraria de candidatos | la modalidad controlada no puede pasarse como `file_paths` directos | crear vistas temporales por consulta con hashes de los mismos documentos |
| similitudes coseno negativas se convierten a score 0 | empates artificiales para negativos y pérdida de orden fino | registrar saturación; no corregir ni cambiar métrica en este plan |
| `top` se aplica después del ranking R0 | una estrategia experimental no puede ver documentos fuera de `top` | fijar `top` al total de archivos y validar que todos aparezcan |
| métricas con pocos juicios | Precision/Recall/nDCG pueden ser incompletas | registrar cobertura, no relevantes explícitos y `unjudged` |
| modalidades 0001 no equivalentes | comparación aparente de métricas puede ser inválida | separar resultados y no compararlos directamente |
| pocos documentos juzgados | Precision y nDCG pueden ser engañosos | reportar `Unjudged@k` y cobertura |
| 15 candidatos × 20 consultas | máximo de 300 entradas documentales; el total real puede ser menor por deduplicación | fallar si se supera 300 y deduplicar solo por ID/texto exactos |
| qrels y esquemas difieren entre fuentes | riesgo de normalización con pérdida | conservar campos originales y registrar derivaciones |
| indexar texto convertido | contenido puede diferir del original JSON | hash exacto y manifiesto de la materialización |
| costos del modelo real | ejecuciones lentas o poco reproducibles | caché externa, índices temporales persistentes, misma revisión del modelo |
| índices externos persistentes | pueden contaminar comparaciones | identificar por hash de config; validar o recrear ante discrepancia |
| scores próximos y empates | ranking dependiente del orden | desempate fijo por `doc_id` |
| SciFact “evidence” expresa soporte/refutación | no equivale exactamente a grado de relevancia | usar presencia de evidencia para retrieval y conservar label aparte |
| comportamiento R0 recupera todos los chunks | memoria/coste crece con corpus | mantener subconjuntos pequeños y medir chunks |
| instrucciones exigen datos temporales fuera del repo | contradice una expectativa de índices persistidos en `experiments/` | persistir caché/índice en almacenamiento temporal externo, nunca en Git |

## 15. Decisiones pendientes

Antes de aprobar la Etapa 1:

1. fijar la revisión y resolver la licencia efectiva de StratRAG, así como su
   compatibilidad con CC BY-SA 4.0 de HotpotQA;
2. confirmar si el proyecto satisface el uso académico requerido por NFCorpus y si puede
   redistribuir sus abstracts;
3. aportar ubicación, commit o especificación de R4, R5 y R6.

La Etapa 1 fijó semillas y tamaños. Durante Etapa 2 se autorizó sustituir `validation`
por `train` para StratRAG debido a la integridad insuficiente del split original. La
selección resultante contiene 20 consultas, 300 documentos únicos y 40 qrels, con
R1/R2 como estrategias exclusivamente experimentales. R4/R5/R6 permanecen fuera de
ejecución hasta recibir definición verificable. La compatibilidad StratRAG/HotpotQA
debe resolverse antes de versionar textos; NFCorpus puede seguir con materialización
temporal si se acepta su alcance académico.

## 16. Entregables esperados

Al completar todas las etapas aprobadas:

1. formato común y scripts reutilizables;
2. manifiesto y procedimiento de selección de cada caso;
3. corpus 0001 con documentación y procedencia;
4. corpus 0002 y 0003 conforme a licencias;
5. consultas y etiquetas originales preservadas;
6. configuración reproducible de ejecución;
7. informe de configuración vectorial y recuperación exacta;
8. pruebas de integridad y métricas;
9. resultados separados para modalidades controlada y global del caso 0001;
10. resultados R0, R1, R2 y estrategias restantes autorizadas;
11. comparaciones por caso, modalidad y consulta;
12. análisis de documentos relevantes no recuperados;
13. README de cada caso con metodología, resultados, limitaciones y conclusiones;
14. reglas de exclusión para índices y cachés.

## 17. Exclusión explícita de implementación

Este documento no aprueba ni inicia la implementación. Antes de crear directorios,
descargar datasets, escribir scripts, ejecutar embeddings o modificar `.gitignore`, el
mantenedor deberá revisar este plan y autorizar explícitamente la etapa correspondiente.
