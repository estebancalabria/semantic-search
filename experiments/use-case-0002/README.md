# Caso 0002: recuperación biomédica

## Objetivo

Evaluar recuperación en documentos biomédicos donde el vocabulario técnico puede ser
similar sin implicar igual relevancia.

## Fuente y versión

- Dataset original: NFCorpus v1.
- URL original: <https://www.cl.uni-heidelberg.de/statnlpgroup/nfcorpus/>
- Distribución normalizada: BEIR `nfcorpus`.
- URL de distribución:
  <https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/nfcorpus.zip>
- Split seleccionado: `test`.
- MD5 publicado por BEIR: `a89dba18a62ef92f7d323ec890a0d38d`.
- Versión original: v1, publicado 19/02/2016.
- MD5 publicado por la fuente original: `49c061fbadc52ba4d35d0e42e2d742fd`.

BEIR declara que su licencia de software no concede derechos sobre los datasets. La
fuente original permite uso académico gratuito y exige consultar NutritionFacts.org
para otros usos; no declara una licencia general de redistribución. Por tanto, los
abstracts no se incorporarán al repositorio sin autorización. El caso puede prepararse
para materialización temporal durante una etapa posterior.

## Selección

- Seleccionar 10 consultas del split `test`.
- Semilla: `semantic-search/plan-0011/use-case-0002/v1`.
- Ordenar consultas por el hash SHA-256 de `seed + "|" + query_id`.
- Incluir todos los documentos con qrel positivo para las consultas seleccionadas.
- Elegir 20 documentos distractores del corpus que no tengan juicio para ninguna de
  las consultas seleccionadas.
- Ordenar distractores con una derivación de la misma semilla:
  `semantic-search/plan-0011/use-case-0002/v1|distractors`.
- Conservar `not_relevant` solo cuando la fuente contiene un juicio explícito cero o
  negativo; los distractores añadidos quedan `unjudged`.

No se fija una cantidad total de documentos porque depende de los qrels positivos de
las consultas seleccionadas. El criterio nunca elimina documentos relevantes para
cumplir un límite de tamaño.

## Relevancia

Los niveles originales de NFCorpus se conservan. Para recuperación, todo nivel positivo
se interpreta como relevante conocido; no se fusiona ni reetiqueta el grado original.
El informe debe mostrar la cobertura de juicio y distinguir `unjudged`.

## Validaciones requeridas

- archive y formato BEIR reconocidos;
- MD5 original y de BEIR verificados al materializar;
- exactamente 10 consultas;
- todos los qrels positivos preservados;
- exactamente 20 distractores sin juicio añadidos, si el universo lo permite;
- texto de título y abstract materializado según la fuente;
- atribución Boteva et al. (2016);
- ninguna redistribución de abstracts sin permiso confirmado.

## Bloqueo para la ampliación en Etapa 4

Etapa 4 construyó el subconjunto fuera del repositorio mediante
`experiments/scripts/materialize_beir.py`:

- 10 consultas;
- 272 documentos relevantes únicos;
- 20 distractores sin juicio;
- 292 documentos totales;
- 309 qrels originales;
- SHA-256 del archivo fuente BEIR:
  `10cc83ef1826b1425e6a87090b5140b39b27755d5a27e48215a88611c899991f`.

Los textos y el corpus permanecen fuera de Git. `selection.json` contiene únicamente
identificadores, rutas seguras, hashes y conteos.

Reconstrucción:

```powershell
python experiments\scripts\materialize_beir.py --case-id use-case-0002 --download-dir C:\Temp\beir-sources --output C:\Temp\plan-0011-nfcorpus
```

La ejecución R0/R1/R2 produjo 649 chunks por consulta y fue reproducible. La
redistribución de abstracts sigue bloqueada mientras no exista autorización general.
