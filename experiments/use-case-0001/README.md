# Caso 0001: recuperación con distractores

## Objetivo

Evaluar recuperación semántica sobre 20 consultas de StratRAG, conservando cada
pool original de 15 candidatos y sus dos documentos dorados.

## Fuente y versión

- Dataset: `Aryanp088/StratRAG`.
- URL: <https://huggingface.co/datasets/Aryanp088/StratRAG>
- Revisión fijada: `9168476d302ec6e1d4368ce3f22b075b7fcbcc8c`.
- Split usado: `train` (`metadata.split` = `train`).
- Procedencia: HotpotQA distractor, semilla original 42.
- Archivo fuente: `train.jsonl`.
- SHA-256 del archivo fuente:
  `8b6f00531d2cc58ca47ae7d3d8d6b7bb8a0948a8822f224afbecd6f4a2dae60d`.

La UI pública fue reportada con CC BY 4.0, mientras el `README.md` y los metadatos
de la revisión exacta declaran Apache-2.0. HotpotQA declara CC BY-SA 4.0. Hasta no
confirmar la compatibilidad de ambas condiciones, no se versionan textos de consultas,
qrels ni documentos. Solo se conservan IDs, hashes, atribuciones, selección y el
procedimiento de reconstrucción.

## Selección

- Universo autorizado en Etapa 2: 2.000 filas del split `train`.
- Muestra: 20 consultas.
- Semilla: `semantic-search/plan-0011/use-case-0001/v1`.
- Orden: menor `SHA-256(seed + "|" + query_id)`, con `query_id` como desempate.
- Cada fila conserva exactamente 15 candidatos.
- Máximo absoluto: 300 entradas documentales.
- La deduplicación solo une IDs idénticos con texto idéntico y nunca aumenta el total.
- Se conservan los dos índices de `gold_doc_indices`.

El split original `validation` se descartó después de verificar que solo 10 de sus
200 filas tenían dos `gold_doc_indices`; 139 tenían cero y 51 tenían uno. La ampliación
al split `train` fue autorizada explícitamente. Las 2.000 filas de `train` tienen 15
candidatos y dos índices dorados.

## Resultado construido

- 20 consultas;
- 300 entradas candidatos;
- 300 documentos únicos;
- 40 qrels positivos;
- cero colisiones de `doc_id` con contenido diferente;
- SHA-256 de IDs seleccionados:
  `31dca5913ed06edaf73ce38189577c31cd4937025b9c279383d9c055591da6e5`;
- SHA-256 de `queries.jsonl` materializado:
  `2fd40cdfe20f3f21515c6b51c3fc0379e43198d3db720346a836a0b446f2957d`;
- SHA-256 de `qrels.jsonl` materializado:
  `2a23d7996f35b3d661459b115abf111c93f042000afb8ff63ca4fdff77270a45`.

Los textos y los archivos JSONL no se incorporaron a Git. El detalle de IDs,
candidatos, relaciones de modalidad y hashes se encuentra en `selection.json`.

## Modalidades

### Controlada

Cada consulta se evalúa mediante una vista temporal que contiene únicamente sus 15
candidatos originales. Las dos entradas doradas son relevantes conocidas. Los demás
candidatos permanecen según el juicio original; al no existir un qrel cero explícito,
se conservan como `unjudged`.

### Global

Un corpus conjunto contiene todos los documentos únicos de las 20 consultas. Cada
consulta se ejecuta contra ese corpus. Se conservan únicamente los qrels positivos
originales de la consulta. Un documento relevante para otra consulta puede ser
pertinente también para la consulta actual, aunque no tenga etiqueta; por tanto
permanece `unjudged`.

Los resultados de ambas modalidades se guardan por separado y no se comparan como
condiciones equivalentes.

## Reconstrucción

Desde la raíz del repositorio, materializar fuera de Git:

```powershell
python experiments\use-case-0001\materialize.py --output C:\Temp\semantic-search-plan-0011-use-case-0001
```

El materializador:

1. descarga `train.jsonl` desde la revisión fijada;
2. comprueba su SHA-256;
3. rechaza destinos dentro del repositorio;
4. aplica la semilla y selección deterministas;
5. valida 15 candidatos y dos documentos dorados por consulta;
6. escribe corpus global, 20 vistas controladas, `queries.jsonl`, `qrels.jsonl` y
   metadatos de selección;
7. falla ante colisiones de ID, hashes inesperados o conteos incorrectos.

## Licencia y atribución

- StratRAG: Aryan Patodiya, 2026, revisión
  `9168476d302ec6e1d4368ce3f22b075b7fcbcc8c`; la revisión fijada declara
  Apache-2.0.
- HotpotQA: Yang et al., 2018; CC BY-SA 4.0.
- Procedencia declarada de StratRAG:
  `hotpot_qa(distractor)`, semilla 42.

La atribución se conserva. La compatibilidad entre la licencia de la derivación y
ShareAlike de HotpotQA no se infiere ni se presume.

## Validaciones requeridas

- revisión y licencia efectivas documentadas;
- exactamente 20 consultas;
- 15 candidatos por consulta;
- como máximo 300 entradas;
- dos documentos dorados por consulta;
- identidad y hash exactos antes/después de cualquier vista temporal;
- ninguna selección basada en scores;
- misma consulta, documentos y bytes en ambas modalidades;
- recuperación exacta de chunks o fallo explícito;
- cobertura de juicios y `unjudged` informados.

## Bloqueo para Etapa 3

La Etapa 3 puede usar una materialización externa; no existe bloqueo técnico de datos
o formato. La redistribución de corpus, consultas o resultados que incorporen texto
StratRAG/HotpotQA permanece bloqueada hasta resolver la compatibilidad de licencias.
