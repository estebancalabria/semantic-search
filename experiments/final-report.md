# Informe final — Plan 0011

## Alcance

Se evaluaron tres benchmarks con el modelo
`intfloat/multilingual-e5-small`, chunking `1000/150`, embeddings normalizados,
prefijos `query:`/`passage:` y distancia ChromaDB `cosine`.

Estrategias:

- R0: máximo score de chunk;
- R1: promedio de los tres mejores scores;
- R2: promedio ponderado con pesos 0.6, 0.3 y 0.1.

R4, R5 y R6 no se evaluaron porque no tienen una definición verificable.

## Resumen de corpus

| Benchmark | Consultas | Documentos | Qrels | Modalidad | Chunks recuperados por consulta |
|---|---:|---:|---:|---|---|
| StratRAG | 20 | 300 | 40 | controlled/global | 15–18 controlled; 315 global |
| NFCorpus | 10 | 292 | 309 | global | 649 |
| SciFact | 10 | 30 | 10 | global | 68 |

StratRAG usa 20 vistas controladas de 15 documentos y un corpus global de 300.
NFCorpus se materializa fuera de Git por su restricción de uso académico. SciFact se
versiona con sus atribuciones CC BY 4.0 y ODC-By 1.0.

## Métricas

Las métricas de modalidades y corpus diferentes se reportan por separado.

### StratRAG

| Modalidad | Estrategia | Precision@5 | Recall@5 | MRR@10 | nDCG@10 |
|---|---:|---:|---:|---:|---:|
| controlled | R0 | 0.3300 | 0.8250 | 0.8708 | 0.8432 |
| controlled | R1 | 0.3300 | 0.8250 | 0.8708 | 0.8444 |
| controlled | R2 | 0.3300 | 0.8250 | 0.8708 | 0.8444 |
| global | R0 | 0.3300 | 0.8250 | 0.8696 | 0.8376 |
| global | R1 | 0.3300 | 0.8250 | 0.8696 | 0.8428 |
| global | R2 | 0.3300 | 0.8250 | 0.8696 | 0.8428 |

R1/R2:

- no mejoraron Precision@5, Recall@5 ni MRR@10;
- mejoraron nDCG en 2/20 consultas controladas y 3/20 globales;
- no produjeron regresiones métricas;
- no omitieron relevantes conocidos en top 10;
- 285/300 documentos globales generaron un solo chunk y ninguno generó tres o más.

### NFCorpus

| Estrategia | Precision@5 | Recall@5 | MRR@10 | nDCG@10 |
|---:|---:|---:|---:|---:|
| R0 | 0.5200 | 0.1871 | 0.7667 | 0.5834 |
| R1 | 0.6000 | 0.2284 | 0.9000 | 0.6635 |
| R2 | 0.5800 | 0.2250 | 0.8500 | 0.6318 |

Deltas medios frente a R0:

| Estrategia | Δ Precision@5 | Δ Recall@5 | Δ MRR@10 | Δ nDCG@10 |
|---:|---:|---:|---:|---:|
| R1 | +0.0800 | +0.0413 | +0.1333 | +0.0801 |
| R2 | +0.0600 | +0.0379 | +0.0833 | +0.0484 |

Resultado por consulta:

- R1 mejoró `PLAIN-12`, `PLAIN-2740`, `PLAIN-320`, `PLAIN-3322` y `PLAIN-977`;
- R1 empeoró `PLAIN-2600`;
- R2 mejoró las mismas cinco consultas y no tuvo regresiones métricas;
- 87/292 documentos generaron tres o más chunks, 176 generaron dos y 29 uno;
- R0 dejó 266 documentos relevantes conocidos fuera de top 10 a lo largo de las
  diez consultas. Esto limita Recall@5 y debe interpretarse junto a la cobertura
  parcial y al número elevado de qrels por consulta.

### SciFact

| Estrategia | Precision@5 | Recall@5 | MRR@10 | nDCG@10 |
|---:|---:|---:|---:|---:|
| R0 | 0.2000 | 1.0000 | 0.9500 | 0.9631 |
| R1 | 0.2000 | 1.0000 | 0.9500 | 0.9631 |
| R2 | 0.2000 | 1.0000 | 0.9500 | 0.9631 |

Las tres estrategias produjeron métricas y rankings equivalentes:

- 10/10 consultas sin cambios;
- ningún documento relevante conocido quedó fuera de top 10;
- 8/30 documentos generaron tres o más chunks, 14 generaron dos y 8 uno;
- cada consulta tiene un único qrel conocido, por lo que la cobertura es útil para
  recuperación de ese relevante, pero no permite inferir relevancia sobre el resto.

## Reproducibilidad

Se repitieron NFCorpus y SciFact y ambos resultados fueron idénticos:

- deltas de métricas: cero entre ejecuciones;
- rankings modificados entre repeticiones: cero;
- consultas faltantes o adicionales: cero.

Las pruebas unitarias de métricas, qrels `unjudged`, empates, candidatos comunes,
recuperación incompleta e integridad fueron aprobadas.

## Mejoras y regresiones

NFCorpus es el único caso donde la agregación cambia de forma material las métricas.
R1 obtiene el mayor promedio, pero presenta una consulta regresiva. R2 obtiene una
mejora menor, sin regresión observada en las diez consultas.

StratRAG solo muestra pequeñas mejoras de orden reflejadas en nDCG. SciFact no
distingue las tres estrategias.

## Limitaciones

1. Cada corpus mide una condición distinta; sus métricas no son comparables entre sí.
2. La selección contiene solo diez consultas para NFCorpus y SciFact.
3. NFCorpus posee muchos qrels por consulta y Recall@5 tiene un techo bajo práctico
   para el análisis agregado.
4. Los documentos globales sin juicio permanecen `unjudged` y pueden ser relevantes.
5. Gran parte de StratRAG produce un solo chunk; allí R1/R2 suelen ser idénticas a R0.
6. SciFact tiene un solo documento relevante conocido por consulta y baja cobertura
   de juicio.
7. StratRAG conserva una restricción de redistribución no resuelta respecto de
   Apache-2.0/CC BY-SA 4.0.
8. NFCorpus se mantiene fuera de Git por restricción académica.
9. La conversión coseno satura similitudes negativas en 0.

## Conclusión

**No existe evidencia suficiente para afirmar que R1 o R2 deban reemplazar R0 en
producción.**

Existe una señal objetiva favorable a R1/R2 en NFCorpus, especialmente a R2 sin
regresiones en las diez consultas evaluadas. Sin embargo, la mejora no se reproduce
en SciFact ni de forma sustancial en StratRAG, las muestras son pequeñas y los
documentos de los casos más pequeños frecuentemente no generan suficientes chunks
para activar una agregación distinta de R0.

R2 puede considerarse una hipótesis a investigar en una evaluación futura más amplia.
No se recomienda cambiar el ranking de producción basándose en estas diferencias.
