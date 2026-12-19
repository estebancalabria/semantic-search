# Caso 0003: recuperación científica

## Objetivo

Evaluar recuperación de abstracts científicos para claims o consultas concretas,
conservando los tipos originales de evidencia.

## Fuente y versión

- Dataset original: AllenAI SciFact.
- URL: <https://github.com/allenai/scifact>
- Distribución normalizada: BEIR `scifact`.
- URL de distribución:
  <https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/scifact.zip>
- Split BEIR seleccionado: `test`, porque contiene qrels públicos para evaluación de
  recuperación.
- MD5 publicado por BEIR: `5f7d1de60b170fc8027bb7898e2efca1`.

Las claims y anotaciones originales están bajo CC BY 4.0. Los abstracts de S2ORC están
bajo ODC-By 1.0. Ambas licencias permiten redistribución con atribución. El código y su
licencia Apache 2.0 no sustituyen las licencias de claims y abstracts.

## Selección

- Seleccionar 10 consultas del split `test`.
- Semilla: `semantic-search/plan-0011/use-case-0003/v1`.
- Ordenar consultas por el hash SHA-256 de `seed + "|" + query_id`.
- Incluir todos los documentos con qrel positivo para las consultas seleccionadas.
- Elegir 20 documentos distractores que no tengan juicio para ninguna de las consultas
  seleccionadas.
- Semilla de distractores:
  `semantic-search/plan-0011/use-case-0003/v1|distractors`.

Los labels originales `SUPPORT` y `CONTRADICT` se conservan como metadatos de qrel.
Ambos indican evidencia relevante para la tarea de recuperación; no se convierten en
una escala de calidad que indique cuál tipo de evidencia es preferible.

## Relevancia

Los documentos con qrel positivo son relevantes conocidos. Un documento sin juicio
para la consulta actual queda `unjudged`, aunque pueda tener qrel para otra claim.
La ausencia de juicio no se transforma en irrelevancia.

## Validaciones requeridas

- MD5 BEIR verificado al materializar;
- exactamente 10 consultas;
- todos los documentos de qrels positivos preservados;
- 20 distractores sin juicio añadidos, si el universo lo permite;
- IDs originales, labels y texto sin modificación;
- atribución CC BY 4.0 y ODC-By 1.0 incluida;
- cobertura de juicios informada;
- hashes de texto materializado registrados.

## Construcción y atribución

Etapa 4 materializó en este caso:

- 10 consultas;
- 10 documentos relevantes únicos;
- 20 distractores sin juicio;
- 30 documentos totales;
- 10 qrels originales.

Los 30 archivos TXT conservan el campo `text` original de BEIR. Los títulos se
conservan como hash de procedencia en `selection.json`, sin anteponerlos al texto para
no alterar el embedding.

- Claims, consultas y anotaciones: CC BY 4.0.
- Abstracts: ODC-By 1.0, procedentes de S2ORC.
- Atribución: Wadden et al. (2020), *Fact or Fiction: Verifying Scientific Claims*.

Reconstrucción:

```powershell
python experiments\scripts\materialize_beir.py --case-id use-case-0003 --download-dir C:\Temp\beir-sources --output experiments\use-case-0003
```

La ejecución R0/R1/R2 produjo 68 chunks por consulta y fue reproducible.
