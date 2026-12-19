# Plan 0010 — Calidad de recuperación y robustez operativa

## Estado

**Etapa 1 implementada y verificada: 224 pruebas aprobadas. Decisiones D1–D8
preservadas y evidencia manual posterior incorporada. Etapa 2 pendiente de revisión,
decisiones específicas y autorización; no queda bloqueada por trabajo pendiente de
la Etapa 1.**

Este documento planifica correcciones necesarias para la operación local, una evaluación
comparativa de calidad de recuperación y mejoras conservadoras de robustez. No autoriza
modificar código, pruebas, dependencias, especificación, índice, documentos originales,
historial Git ni publicación.

Prompt registrado:
[prompt-0010-retrieval-quality.prompt.md](../.github/prompts/prompt-0010-retrieval-quality.prompt.md)

## 1. Objetivo y alcance

### Objetivo

Preparar una implementación futura, fundamentada en evidencia, que:

1. permita reutilizar completamente el modelo ya descargado sin depender de una conexión
   a Hugging Face Hub;
2. evite construir dos modelos de embeddings durante una invocación normal;
3. mida la calidad del ranking actual antes de modificarlo;
4. permita comparar el máximo por chunk con estrategias de agregación que reduzcan el
   sesgo hacia documentos extensos;
5. investigue la recuperación intermitentemente incompleta de ChromaDB sin ocultar
   resultados parciales;
6. evalúe anomalías de limpieza y chunking y prepare cambios conservadores para Etapa 2;
7. preserve la integridad entre SQLite y ChromaDB, los contratos actuales de la CLI y el
   modelo predeterminado `intfloat/multilingual-e5-small`.

### Organización en etapas

El Plan 0010 se divide en dos etapas con condiciones de autorización independientes.

#### Etapa 1 — Correcciones confirmadas y evaluación (completada)

Fue autorizada e implementada de manera independiente. Se completaron:

1. corrección de la carga offline mediante resolución del snapshot local;
2. reutilización mediante inyección de una única instancia de `EmbeddingModel`;
3. benchmark comparativo R0/R1/R2 sin modificar el ranking de producción;
4. pruebas de reproducción y diagnóstico para recuperación ChromaDB incompleta;
5. evaluación de anomalías de extracción, limpieza y overlap sin modificar todavía esos
   procesos;
6. pruebas de regresión de las correcciones efectivamente implementadas.

La Etapa 1 conservó R0 en producción, mantuvo el umbral por chunk, no aplicó
reintentos automáticos y no modificó extractores, limpiador ni chunker.

El informe de implementación confirmó 224 pruebas aprobadas y documentó:

- resultados de carga offline;
- evidencia de reutilización del modelo;
- Recall@5 y MRR de R0/R1/R2;
- resultados individuales por consulta;
- comparación por idioma y longitud documental;
- diagnóstico reproducido o limitaciones documentadas de ChromaDB;
- evaluación de calidad de extracción, limpieza y overlap;
- alternativas, riesgos y recomendaciones fundamentadas para la Etapa 2.

Posteriormente se realizaron pruebas manuales con los documentos de
`C:\Temp\semantic-test`. Sus resultados quedaron incorporados como evidencia manual,
separada del benchmark automatizado ejecutado en la Etapa 1.

#### Etapa 2 — Mejoras sujetas a aprobación posterior

La Etapa 1 finalizó. Su finalización no implica autorización de la Etapa 2.

La Etapa 2 podrá considerar, únicamente después de revisar la evidencia:

- cambiar la estrategia de ranking;
- modificar chunking u overlap;
- modificar limpieza documental;
- cambiar extractores;
- introducir política/versionado de reindexación o migración;
- implementar recuperación controlada ante resultados incompletos.

Cada modificación de la Etapa 2 requerirá:

1. justificación basada en el informe de la Etapa 1;
2. diseño explícito y alternativa descartada;
3. pruebas nuevas o actualizadas;
4. criterio objetivo de aceptación;
5. autorización específica posterior.

### Alcance incluido

#### Correcciones necesarias para cumplir la especificación

Estas áreas se consideran bloqueantes porque contradicen requisitos ya aprobados:

- carga local del modelo cuando una descarga completa ya está disponible;
- no dependencia de Internet después de la descarga;
- propagación explícita de caché ausente, incompleta o modelo no cargable;
- una sola carga efectiva del modelo por invocación normal;
- mantenimiento de consistencia entre catálogo y almacenamiento vectorial;
- ausencia de reconstrucción global o de resultados parciales silenciosos ante un fallo de
  recuperación.

#### Mejoras sujetas a evaluación

La Etapa 1 las midió o evaluó, pero no las implementó. Permanecen sujetas a una
aprobación posterior:

- reemplazo del score documental máximo;
- promedio de los mejores tres chunks;
- promedio ponderado;
- otra agregación documental;
- ajuste de overlap para favorecer fronteras de palabra;
- modificación de la política de limpieza Unicode;
- cambios en delimitación o estructura de tablas y código.

#### Investigación sin conclusión aún

- causa de `expected 809 chunks, received 808`;
- posible interacción entre filtros, HNSW, inserciones recientes y reaperturas persistentes;
- si una política futura de recuperación controlada sería segura y útil.

La Etapa 1 no implementó reintentos automáticos ni recuperación parcial.

### Fuera de alcance

- cambiar el modelo predeterminado;
- utilizar servicios externos de embeddings o ranking;
- búsqueda híbrida, BM25, reranking con LLM o cruce con motores de texto completo;
- transformar `score` en probabilidad o calibrarlo a una semántica de “confianza”;
- añadir OCR, nuevos formatos o nuevos comandos;
- cambiar la interfaz pública sin aprobación;
- introducir exclusiones automáticas de archivos;
- modificar `C:\Temp\semantic-test`, el índice real o documentos originales;
- publicar, instalar dependencias, ejecutar pruebas o reindexar durante esta planificación.

## 2. Referencias de la especificación

La planificación se apoya principalmente en
[spec/Semantic Search.md](../spec/Semantic%20Search.md):

| Área | Referencias |
|---|---|
| Ejecución local | RF-02, RNF-01, RT-11 |
| Búsqueda y resultados | RF-13, RF-14, RF-15, RF-16 |
| Procesamiento y chunks | RF-10, RF-17, RT-25 |
| Persistencia e integridad | RNF-02, RNF-07, RT-18, RT-19 |
| Sincronización y recuperación | RF-08, RF-11, RF-12, RT-20 |
| Encapsulación | RNF-05, RNF-06, RT-26 |
| Modelos y prefijos | Especificación técnica, secciones 1.2 y 4 |
| Chunking y tokens | Especificación técnica, secciones 2 y 3 |
| Similitud y agrupación | Especificación técnica, secciones 5.1 a 5.3 |
| Evaluación | Especificación técnica, secciones 7.1 y 7.2 |
| Casos existentes | DOC-001, DOC-002, CHK-001, SYN-001 y SEA-001 |

Los Planes 0004, 0005, 0006, 0008 y 0009 permanecen como antecedentes vinculantes.
Este plan no sustituye sus decisiones ni modifica sus contratos aprobados.

## 3. Estado actual y problemas confirmados

### 3.1 Carga y reutilización del modelo

Estado real:

- `EmbeddingModel` construye `SentenceTransformer` directamente con el identificador
  `intfloat/multilingual-e5-small`.
- `IndexSynchronizer` crea una instancia de `EmbeddingModel`.
- `SemanticSearch` crea otra instancia de `EmbeddingModel`.
- La CLI construye ambos componentes durante una búsqueda normal.

Evidencia de la auditoría:

- con las versiones instaladas, una carga en modo offline con el identificador de Hub
  falló aunque el snapshot completo existiera localmente;
- `local_files_only=True` usando el identificador Hub tampoco evitó la consulta;
- cargar la ruta completa del snapshot local permitió inicializar 384 dimensiones y 512
  tokens sin conectividad;
- la suite completa observada terminó con 216 pruebas aprobadas y una falla relativa a la
  ejecución instalada con `HF_HUB_OFFLINE=1`.

Impacto:

- incumplimiento de RNF-01 y RT-11;
- primera búsqueda o búsqueda posterior potencialmente dependiente de Internet;
- duplicación de carga, memoria y tiempo;
- dos barras o inicializaciones aparentes;
- resultados diferentes entre el uso online y el uso offline.

### 3.2 Recuperación y ranking

`EmbeddingModel`:

- prepara correctamente `query:` y `passage:`;
- normaliza los embeddings;
- valida dimensiones, valores finitos y tokens.

`VectorStore`:

- configura ChromaDB con distancia coseno;
- obtiene `distancia = 1 - similitud`;
- transforma a `max(0, min(1, 1 - distancia))`.

No existe evidencia de un error en esos pasos.

`SemanticSearch`:

1. suma `FileModel.chunk_count` para los archivos elegibles;
2. solicita exactamente esa cantidad de chunks a ChromaDB;
3. exige que todos estén presentes;
4. agrupa por archivo;
5. usa el score máximo de sus chunks como score documental;
6. ordena documentos por score y ruta;
7. aplica `top` a documentos.

El score documental actual puede otorgar una ventaja creciente al documento con más
chunks: cada chunk adicional crea otra oportunidad de producir el máximo observado.

#### 3.2.1 Evidencia manual incorporada

Esta evidencia fue obtenida manualmente al ejecutar el comando instalado desde
`C:\Temp\semantic-test`. No proviene del benchmark automatizado ni se reinterpretará como
verdad de contenido: los documentos reales no fueron inspeccionados durante esta
planificación. Los nombres de archivo, por sí solos, no establecen pertinencia.

La consulta `Power Automate` produjo:

| Posición | Archivo | Puntaje |
|---:|---|---:|
| 1 | `0050-Power-Platform-Ecosystem.pdf` | 0.866 |
| 2 | `0200-PowerAutomate-Approve-Flow.pdf` | 0.866 |
| 3 | `0300-PowerAutomate-Manage User Information.pdf` | 0.864 |
| 4 | `150-Power-Automate-Actions-And-Connectors.pdf` | 0.857 |
| 5 | `0400-Power-Automate-Data-Integration.pdf` | 0.856 |

Según la observación manual, los cinco resultados son pertinentes. Esta clasificación es
una etiqueta humana reportada, no una inferencia derivada de los nombres.

La consulta `Senado` produjo:

| Posición | Archivo | Puntaje |
|---:|---|---:|
| 1 | `Excel-Key Points.pdf` | 0.840 |
| 2 | `RAG para buscar documentos en el disco.pdf` | 0.836 |
| 3 | `Charla Senado-English-Linkedin.pdf` | 0.834 |
| 4 | `Semantic Search.pdf` | 0.831 |
| 5 | `Formato de carta de intencio_n docente (1).docx (1).pdf` | 0.829 |

La observación manual identifica al tercer resultado como el documento esperado, por
detrás de resultados aparentemente irrelevantes. No se concluye que los dos primeros sean
irrelevantes sin inspeccionar su contenido.

La consulta `medicina` produjo:

| Posición | Archivo | Puntaje |
|---:|---|---:|
| 1 | `Formato de carta de intencio_n docente (1).docx (1).pdf` | 0.855 |
| 2 | `Formato de carta de intencio_n docente (1).docx.pdf` | 0.855 |
| 3 | `VILLAMARIN, MARIA 3.pdf` | 0.854 |
| 4 | `AI-Powered-Data-Science-0100-Intro.pdf` | 0.853 |
| 5 | `VILLAMARIN, MARIA 2.pdf` | 0.853 |

La observación manual reporta documentos médicos mezclados con cartas docentes y
documentos de ciencia de datos. El benchmark no trasladará esa clasificación al corpus
automático sin evidencia de contenido o una etiqueta humana explícita.

La consulta `quiero los documentos que hablen de politica` produjo:

| Posición | Archivo | Puntaje |
|---:|---|---:|
| 1 | `Excel-Data-Analytics.pdf` | 0.845 |
| 2 | `Semantic Search.pdf` | 0.845 |
| 3 | `RAG para buscar documentos en el disco.pdf` | 0.844 |
| 4 | `RAG para buscar documentos en el disco_2.pdf` | 0.843 |
| 5 | `AI-Powered-Data-Science-0100-Intro.pdf` | 0.841 |

Según la observación manual, ninguno de los cinco resultados parece directamente
relacionado con política. La ausencia aparente de un resultado relevante debe evaluarse
con este alcance y sin asumir el contenido de archivos no inspeccionados.

Estos cuatro casos no demuestran por sí solos que el modelo sea defectuoso. Sí establecen
un patrón que el benchmark debe poder explicar: en unas consultas R0 produce cinco
resultados aceptables según la etiqueta manual, mientras que en otras el esperado baja
de posición o parecen dominar distractores con puntajes muy próximos. La banda estrecha
entre posiciones sucesivas impide tratar los puntajes como indicadores calibrados de
confianza o de relevancia absoluta.

### 3.3 Recuperación intermitentemente incompleta

Se observó una única vez:

```text
Vector store returned an incomplete search result: expected 809 chunks, received 808
```

Durante la auditoría:

- no se reprodujo;
- diez búsquedas repetidas devolvieron el mismo total;
- SQLite y ChromaDB concordaron en 809 chunks;
- no existían rutas huérfanas ni faltantes en la copia validada.

El detector existente es correcto: impide que una recuperación incompleta cambie
silenciosamente el ranking. Lo que no está confirmado es la causa.

### 3.4 Procesamiento documental

Confirmado:

- el overlap se calcula por posición;
- un inicio de chunk puede caer dentro de una palabra;
- el limpiador no elimina todos los caracteres Unicode privados;
- los saltos de línea simples sobreviven;
- la reparación de guiones es deliberadamente conservadora;
- PDF, DOCX y PPTX pierden parte de la estructura tabular o visual;
- Markdown distingue secciones, pero el código se aplana a texto;
- un `None` observado en un fragmento provenía del propio documento, no de una
  conversión accidental de Python.

No todo defecto visual afecta del mismo modo al embedding. La trazabilidad debe preservar
qué anomalía nace durante extracción, limpieza, chunking, persistencia o presentación.

### 3.5 Archivos de salida generados

`FileSystem` excluye el almacenamiento interno, pero indexa cualquier archivo admitido
dentro del alcance. Por ello, una redirección como:

```text
semantic-search ... > resultado.txt
```

puede crear un `.txt` visible al recorrido posterior.

La auditoría confirmó que `resultado.txt` llegó a tener estado `ok` y dos chunks. El
comportamiento actual es coherente con el alcance de archivos del usuario, pero puede
contaminar el ranking.

### 3.6 Evidencia operativa de las ejecuciones manuales

En las cuatro ejecuciones reportadas:

- se detectaron 35 archivos;
- se informaron 34 sin cambios y 1 omitido;
- no hubo errores de sincronización;
- apareció una sola barra `Loading weights`;
- no apareció la advertencia anterior de solicitudes no autenticadas a Hugging Face;
- las búsquedas finalizaron entre 0.18 y 0.21 segundos, sin contar la inicialización.

Esto es evidencia operacional favorable para las ejecuciones concretas, no una prueba
automática de offline ni de reutilización. No permite afirmar por sí sola que se haya
eliminado toda posibilidad de acceso a la red ni que la causa de carga duplicada quede
resuelta en todos los modos. La Etapa 1 conservó las pruebas controladas de esas
condiciones.

La ejecución de `--version` mostró `0.1.0`, aunque la versión aprobada y declarada en
`pyproject.toml` es `1.0.0.0`. La discrepancia debe tratarse como una diferencia posible
entre el comando instalado y el código fuente, no como una falla de ranking. La futura
validación de instalación deberá registrar distribución, ejecutable, metadatos de
paquete y versión del código antes de concluir que el artefacto instalado corresponde al
proyecto evaluado.

## 4. Principios de diseño

1. **Evidencia antes de cambio:** no reemplazar la agregación sin benchmark comparativo.
2. **No suponer una falla del modelo:** primero verificar preparación de entrada,
   extracción, chunking y métrica.
3. **Local primero:** un snapshot local completo debe evitar red.
4. **Descarga solo cuando falte:** no descargar o “actualizar” si una revisión completa ya
   está cargable.
5. **Fallo explícito:** caché incompleta, carga fallida y recuperación incompleta no se
   convertirán en éxito, lista vacía o score inventado.
6. **Integridad sobre disponibilidad:** no se mostrarán resultados parciales silenciosos.
7. **Cambios localizados:** la resolución de caché pertenece a `EmbeddingModel`; la
   recuperación vectorial a `VectorStore`; la agregación a `SemanticSearch`.
8. **Preservar contratos:** no se agregarán flags, factories, módulos o tipos de dominio
   sin una necesidad aprobada.
9. **Reindexación deliberada:** todo cambio que afecte texto, límites o embeddings debe
   declararse y medirse antes de solicitar reindexación.
10. **Compatibilidad de la CLI:** no deben cambiar `--fast`, `--reindex`, `--type`,
    `--top`, `--min-score`, `--verbose` ni `--show-chunks` como efecto lateral.

## 5. Área A — Resolución y carga local del modelo

### 5.1 Corrección propuesta

La carga permanecerá encapsulada en `EmbeddingModel`.

Durante una implementación futura:

1. Resolver una ruta local completa para el identificador solicitado.
2. Validar que el snapshot es reutilizable por Sentence Transformers y Transformers.
3. Si existe una ruta completa, construir `SentenceTransformer` desde esa ruta local.
4. Si no existe una ruta completa:
   - en modo normal, permitir la descarga inicial;
   - en modo offline declarado por el entorno, fallar de forma explícita;
5. después de una descarga nueva, volver a resolver y validar la ruta efectiva antes de
   cargar;
6. conservar el nombre lógico del modelo para catálogo, colección y metadatos;
7. no registrar ni exponer tokens;
8. no convertir el error de carga en un embedding vacío o fallback.

La validación de “completo” no será una lista duplicada y frágil de nombres de archivos si
puede probarse mediante APIs y carga efectiva de las bibliotecas. El plan exige:

- ruta de snapshot asociada al nombre/revisión solicitado;
- ausencia de archivos temporales incompletos;
- carga efectiva del tokenizador y de la configuración;
- dimensión y límite de tokens válidos;
- pesos completos y cargables.

### 5.2 Resolución local

Alternativas:

#### Alternativa A — APIs públicas de caché de Hugging Face Hub

Intentar `snapshot_download` o la API equivalente en modo local-only, obtener la ruta
completa y cargar desde ella. Solo si la resolución local falla se permite la descarga
normal.

Ventajas:

- no reproduce manualmente la estructura de `.cache/huggingface`;
- respeta nombres sanitizados, revisiones y referencias;
- facilita distinguir “no existe” de “incompleto”;
- mantiene una fuente central de verdad.

Desventajas:

- la interfaz exacta depende de la versión efectiva de `huggingface_hub`;
- esa biblioteca debe tratarse como dependencia transitiva o declararse según la
  decisión del mantenedor;
- algunas versiones pueden intentar resolver metadatos si se usa el identificador en
  lugar de la ruta.

#### Alternativa B — Reconocimiento propio de la caché

Inspeccionar `HF_HOME`, el directorio de caché estándar y los snapshots disponibles.

Ventajas:

- control completo;
- compatible con un entorno desconectado.

Desventajas:

- depende del layout interno;
- duplica reglas de refs, nombres sanitizados y revisiones;
- aumenta mantenimiento con cambios de bibliotecas.

#### Alternativa C — Fijar una ruta local entregada por configuración

Permitir que la ruta del modelo esté configurada externamente.

Ventajas:

- funciona en entornos controlados o sin Hub.

Desventajas:

- requiere una decisión de configuración nueva;
- no resuelve por sí sola la caché automática;
- agrega superficie pública no solicitada.

### 5.3 Alternativa recomendada

La **D1 aprueba la alternativa A**: utilizar APIs públicas de Hugging Face Hub para
resolver el snapshot y cargar `SentenceTransformer` desde la ruta local resultante. La
prueba deberá verificar que la carga final recibe una ruta local y no vuelve a pasar el
identificador Hub a Transformers.

B solo conserva valor técnico como alternativa documentada si la API declarada no
permite cubrir un caso verificado; cualquier sustitución requeriría aprobación. C no
forma parte de la implementación autorizable.

### 5.4 Errores y mensajes

Se distinguirán:

- caché ausente y red no disponible;
- caché presente pero incompleta;
- tokenizador o configuración no legible;
- pesos no cargables;
- revisión solicitada ausente;
- modelo cargado con características incompatibles.

Los mensajes externos:

- identificarán el modelo;
- explicarán si la red es necesaria o si la caché debe repararse;
- no expondrán tokens ni variables de entorno;
- no afirmarán que se descargó un modelo cuando solo se encontró una caché.

### 5.5 Configuración y dependencias

No se configura `HF_TOKEN`.

Queda aprobado declarar `huggingface_hub` como dependencia directa cuando el proyecto
importe sus APIs. El rango de versión se ajustará únicamente a partir de la API
verificada; no se instalará ni actualizará durante la planificación.

Ninguna instalación ni modificación de `pyproject.toml` forma parte de este plan.

## 6. Área B — Reutilización del modelo

### 6.1 Objetivo

Una invocación normal que sincroniza y después busca debe cargar como máximo una instancia
de modelo y pesos por identidad efectiva de modelo.

La reutilización no debe mezclar:

- modelos de distinto nombre;
- snapshot/revisión distinta;
- backend o dispositivo distinto;
- índices o colecciones de otros modelos.

### 6.2 Inyección de dependencia

La CLI crea un `EmbeddingModel`, lo inyecta a `IndexSynchronizer` y `SemanticSearch`.

Ventajas:

- ciclo de vida explícito;
- una carga por invocación;
- facilita pruebas y evita singleton global;
- mantiene responsabilidades claras.

Desventajas:

- requiere ampliar ambos constructores;
- cambia el modo de construcción futura de componentes;
- obliga a evitar que un consumidor construya su propio modelo.

Compatibilidad:

- puede mantenerse mediante un parámetro opcional al final;
- la firma pública cambiaría de manera compatible, pero requiere aprobación.

### 6.3 Caché de proceso controlada

`EmbeddingModel` conserva en clase una única instancia de `SentenceTransformer` por
identidad efectiva, con bloqueo de creación.

Ventajas:

- no cambia las firmas públicas de `IndexSynchronizer` ni `SemanticSearch`;
- dos instancias ligeras de `EmbeddingModel` pueden compartir el objeto cargado;
- reutiliza también entre búsquedas realizadas en el mismo proceso.

Desventajas:

- introduce estado global de proceso;
- puede retener mucha memoria para varios modelos;
- requiere estrategia de invalidación para pruebas;
- aumenta el riesgo de concurrencia si el objeto no es seguro para inferencias simultáneas.

La caché controlada deberá ser:

- acotada por modelo;
- segura ante creación concurrente;
- transparente para los metadatos del modelo;
- aislable o invalidable en pruebas;
- no usada para almacenar resultados o embeddings.

### 6.4 Otras alternativas

#### Cachear solo tokenizer/pesos del sistema

No representa una solución suficiente. La carga repetida del objeto podría seguir
ocurriendo y consumir recursos.

#### Reordenar la CLI y crear `SemanticSearch` primero

No resuelve el problema: `IndexSynchronizer` seguiría construyendo otro modelo.

#### Dividir carga e inferencia

Crear un componente compartido nuevo no está justificado sin demostrar que el estado de
`EmbeddingModel` no puede compartirse o inyectarse.

### 6.5 Recomendación

La **D2 aprueba la alternativa A: inyección de dependencia compatible**. La CLI será
responsable del ciclo de vida y compartirá una instancia de `EmbeddingModel` entre los
componentes que la necesiten durante esa invocación.

No se implementarán cachés globales ni singletons. La compatibilidad se preservará mediante
parámetros opcionales o composición compatible para los consumidores existentes; la
forma exacta se confirmará durante la implementación aprobada sin cambiar contratos de
uso innecesariamente.

Se compararon:

- claridad del ciclo de vida: superior con inyección;
- memoria retenida: acotada a la invocación;
- estabilidad de pruebas: mejor al evitar estado global;
- compatibilidad con futuros modelos: cada invocación mantiene identidad explícita;
- concurrencia: se evita compartir una instancia entre invocaciones de procesos
  independientes.

## 7. Área C — Evaluación de calidad de recuperación

### 7.1 Corpus de evaluación

El benchmark utilizará exclusivamente:

- `intfloat/multilingual-e5-small`;
- embeddings reales;
- chunking actual `1000/150`;
- almacenamiento temporal;
- datos generados con contenido explícito;
- consultas en español e inglés;
- documentos relevantes conocidos;
- distribución controlada de longitudes.

El corpus no dependerá de `C:\Temp\semantic-test`, no modificará ese directorio y no usará
sus documentos privados como fixtures de CI.

Los documentos reales de la prueba manual solo podrán servir como evidencia complementaria,
nunca como única fuente de expectativas.

Se mantendrán dos planos de evidencia separados:

1. **evidencia manual real:** resultados, posiciones y puntajes reportados sobre los 35
   archivos de `C:\Temp\semantic-test`; no se vuelven fixtures, no se editan, no se
   inspeccionan ni se reindexan durante esta planificación;
2. **resultados automatizados:** corpus sintético y controlado, generado en almacenamiento
   temporal, cuya pertinencia se conoce porque el texto de cada fixture fue creado para
   ello.

Los casos reales orientarán qué fenómenos debe reproducir el corpus automatizado:
una consulta técnica donde R0 funciona, un término corto donde el esperado aparece pero no
lidera, vocabulario de dominios mezclados con diferencias mínimas de score y una intención
descriptiva en la que los distractores dominan el top 5. La reproducción buscará la forma
del fallo, no una copia del corpus privado ni una victoria prefijada de una estrategia.

#### Grupos del corpus

1. **Términos cortos**
   - `medicina`;
   - `senado`;
   - `Power Automate`;
   - acrónimos y nombre propio;
2. **Consultas descriptivas**
   - pedir una transcripción;
   - describir automatización;
   - formular intención sin usar la palabra exacta;
3. **Longitud**
   - documento breve de una o dos secciones;
   - documento medio;
   - documento extenso con más de 100 chunks;
4. **Idioma**
   - relevante en español;
   - relevante en inglés;
   - consulta y documento en idiomas distintos cuando la semántica sea inequívoca;
5. **Distractores**
   - documentos relacionados superficialmente;
   - documentos con vocabulario similar;
   - duplicados y contenido repetido;
   - documentos de oficina, ciencia de datos, tecnología general y cartas que no
     contengan explícitamente la información solicitada;
   - varios distractores con longitud y número de chunks superiores a los relevantes;
6. **Estructura**
   - texto continuo;
   - títulos;
   - tablas;
   - código y pseudocódigo.
7. **Patrones de dificultad**
   - documento relevante sin el término exacto de la consulta;
   - documento distractor con el término exacto o vocabulario de dominio, pero sin la
     intención solicitada;
   - consulta de una o dos palabras;
   - intención expresada como frase natural;
   - pares relevante/distractor cuyos scores iniciales sean comparables, sin fijar
     puntajes artificiales como objetivo;
   - documentos duplicados y versiones casi idénticas;
   - ausencia deliberada de un documento relevante, para verificar si aparece un ranking
     aparentemente plausible pero no sustentado.

Cada consulta tendrá:

- uno o más documentos esperados;
- orden esperado solo si es inequívoco;
- relevancia binaria o graduada;
- grupo de idioma;
- grupo de longitud;
- tipo de consulta.

### 7.2 Estrategias comparadas

La evaluación debe ejecutar las mismas consultas y embeddings para:

#### Estrategia R0 — Máximo actual

```text
score_documento = max(score_chunk)
```

Es la línea base. No necesita regenerar embeddings.

#### Estrategia R1 — Promedio de los mejores tres

```text
score_documento = mean(top_3_scores)
```

Si un documento tiene menos de tres chunks relevantes, promediar todos sus chunks
elegibles. La regla exacta debe quedar fijada antes de medir.

Hipótesis:

- reduce la influencia de un único chunk afortunado;
- puede perjudicar documentos breves o especializados si se obliga a incluir scores
  irrelevantes.

#### Estrategia R2 — Promedio ponderado

Por ejemplo, asignar pesos decrecientes a los mejores chunks. Los pesos exactos deberán
ser una variable de evaluación, no una constante elegida sin datos.

Hipótesis:

- permite considerar evidencia de varios chunks;
- conserva predominancia del mejor fragmento;
- agrega hiperparámetros que deben justificarse.

#### Estrategia R3 — Alternativa adicional, solo si se justifica

No se diseñará una cuarta estrategia durante la planificación salvo que el benchmark
inicial demuestre una limitación concreta. Cualquier candidata debe aparecer con:

- fórmula;
- problema específico que resuelve;
- costo;
- impacto sobre documentos cortos;
- efecto sobre determinismo.

No se aprobarán búsquedas híbridas, LLM reranking o consultas por nombre como parte
implícita de R3.

### 7.3 Aplicación del umbral

Las estrategias se compararán antes y después de `min_score`:

1. puntajes de chunk por encima del umbral;
2. puntaje agregado de documento;
3. eventual filtrado por puntaje documental, solo si la semántica se conserva.

La implementación futura no podrá cambiar silenciosamente el significado actual de
`--min-score`. Si una estrategia exige compararlo contra el score agregado en vez del
score de chunk, se necesitará una decisión separada.

### 7.4 Métricas

Para cada estrategia se medirán:

- Recall@1;
- Recall@5;
- MRR;
- posición del primer documento relevante;
- número de consultas cuyo esperado queda fuera del top 5;
- media y mediana de scores por rango;
- dispersión entre el primero y el décimo resultado;
- `score_gap`: diferencia entre el primero y el quinto resultado;
- margen entre el esperado y el distractor de mayor puntuación que lo precede;
- diferencia de score entre esperado y distractor más cercano;
- tasa de consultas sin relevante en top 5;
- tasa de falsos positivos antes del primer relevante;
- resultado por grupo de idioma;
- resultado por longitud documental;
- número de chunks y longitud de caracteres por documento;
- tiempo de agrupación y ordenamiento.

El benchmark deberá reportar:

1. métricas globales;
2. métricas por consulta;
3. métricas por idioma;
4. métricas por longitud;
5. diferencias entre R0/R1/R2 sobre cada top 5, incluyendo posición y score de cada
   documento;
6. regresiones respecto de R0;
7. casos donde una métrica mejora y otra empeora;
8. distribución completa de chunks y scores del relevante frente a los distractores que lo
   superan, para explicar si la diferencia proviene del máximo, de la longitud, de
   extracción o del embedding;
9. procedencia e intervalo exacto de los chunks que determinaron el score, sin imprimir
   su texto completo en informes públicos.

No se declarará ganadora una estrategia solo por una consulta favorable.
Tampoco se ajustarán fixtures, relevancias, pesos o `min_score` para que las tres
estrategias alcancen resultados perfectos después de observar una métrica.

### 7.5 Criterio para decidir el ranking

Una estrategia alternativa podrá proponerse para aprobación únicamente si:

- mejora Recall@5 o MRR sin degradaciones críticas;
- reduce el sesgo de longitud de manera medible;
- no rompe los casos obligatorios SEA-001;
- conserva orden determinista;
- conserva todos los fragmentos que pasan `min_score`;
- conserva `top` como límite de documentos;
- no requiere una estrategia de indexación o modelo distinta;
- la mejora se reproduce en más de un grupo de consultas;
- no reduce la capacidad de detectar consultas donde no existe un documento relevante.

Si ninguna estrategia supera R0 de forma estable, el Plan 0010 conservará el ranking
actual y reportará la limitación.

### 7.6 Presentación de puntajes

Los puntajes deben seguir interpretándose como similitud coseno transformada, no como
probabilidad.

Si el benchmark revela una banda estrecha inevitable, la corrección deberá concentrarse
en ordenamiento y no en recalibrar visualmente los números.

## 8. Área D — Recuperación exacta de ChromaDB

### 8.1 Objetivo

Mantener la validación exacta existente y añadir evidencia diagnóstica o recuperación
local sin permitir resultados parciales silenciosos.

El detector actual de:

```text
expected != received
```

no se eliminará.

### 8.2 Pruebas reproducibles

Una futura implementación añadirá pruebas temporales con:

1. 809 o más chunks distribuidos entre varios archivos;
2. filtro `file_paths` que comprenda todo el alcance;
3. índice recién creado;
4. índice reabierto desde disco;
5. actualizaciones recientes sin reiniciar el proceso;
6. secuencias `delete_by_file` + `add_chunks`;
7. varios lotes de escritura;
8. archivos eliminados;
9. operaciones consecutivas de consulta;
10. filtros de una sola extensión y formatos múltiples;
11. índices menores y mayores que la cantidad solicitada;
12. dos procesos no escritores durante una consulta.

Cada prueba deberá inspeccionar, a través de las APIs existentes:

- suma de `FileModel.chunk_count`;
- `count_by_file`;
- total del vector store;
- IDs recuperados;
- duplicados;
- IDs faltantes;
- conteo por ruta;
- documentos y metadatos asociados.

### 8.3 Diagnóstico de IDs faltantes

Si la discrepancia se repite, `VectorStore` deberá producir un diagnóstico interno
encapsulado que permita a `SemanticSearch` informar:

- cantidad esperada;
- cantidad recibida;
- cantidad de IDs únicos;
- archivos afectados;
- faltantes o sobrantes por ruta;
- presencia de filtros;
- total de la colección;
- momento del error.

No se debe incluir texto completo del documento ni embeddings en el error.

El cálculo de IDs faltantes no debe exponer ChromaDB fuera de `VectorStore`.

### 8.4 Conteo por capas

Se distinguirán tres invariantes:

1. **Catálogo:** `sum(chunk_count)` de archivos `ok` elegibles.
2. **Vector store filtrado:** conteo real de IDs que cumplen la misma selección.
3. **Query:** IDs retornados, únicos y válidos.

Si 1 != 2, existe una inconsistencia de persistencia; no se debe atribuir el problema a
la consulta.

Si 1 == 2 pero 3 < 2, el problema corresponde a recuperación/query y podrá investigarse
mediante diagnóstico. La Etapa 1 no aplicará un reintento como política de producto.

Si 1 == 2 == 3 pero los resultados contienen IDs duplicados, metadatos incompletos o
rutas fuera del alcance, el problema corresponde a hidratación/validación.

### 8.5 Reintento controlado

La **D4 no autoriza reintentos en la Etapa 1**. La Etapa 1 mantiene el error explícito y
produce diagnóstico reproducible. La Etapa 2 solo podrá evaluar un reintento si existe
una causa confirmada y si se aprueba una política nueva.

Si una evaluación posterior se autoriza, solo podrá considerarse un reintento cuando:

- los conteos de catálogo y vector store coinciden;
- no existe un diario de sincronización pendiente;
- la primera consulta devolvió menos IDs;
- no se ejecutó una escritura durante el lock de búsqueda;
- el reintento usa una consulta equivalente y la misma selección.

Un reintento no podrá:

- reconstruir toda la colección;
- modificar SQLite;
- insertar o eliminar vectores;
- ignorar IDs faltantes;
- repetir indefinidamente;
- devolver una lista parcial.

Si el segundo intento falla o difiere:

- se lanza un error explícito;
- se incluye diagnóstico suficiente;
- se conserva el índice.

La existencia, cantidad y valor técnico de cualquier reintento futuro permanecen sujetos
a una aprobación posterior de D4, después de confirmar una causa reproducible.

### 8.6 Alternativas de recuperación

#### Alternativa A — Reintentar la query vectorial

Ventajas:

- mínimo impacto;
- puede resolver una condición transitoria.

Desventajas:

- no resuelve un bug determinista;
- duplica el costo de búsqueda;
- podría ocultar inestabilidad si no se registra.

#### Alternativa B — Recuperar por subconjuntos

Dividir filtros grandes en consultas vectoriales y fusionar resultados.

Ventajas:

- puede evitar límites del filtro `$in`;
- reduce el tamaño de cada query.

Desventajas:

- mantiene el problema HNSW;
- exige deduplicación y orden global;
- puede recuperar no-globalmente óptimo si se limita cada subconjunto;
- contradice la recuperación única aprobada por el Plan 0006 si no se demuestra
  equivalencia.

#### Alternativa C — Verificar persistencia y pedir recuperación a la siguiente sincronización

Ventajas:

- preserva el índice y los contratos;
- permite al sincronizador reparar un documento inconsistente.

Desventajas:

- la búsqueda sigue fallando;
- no resuelve una query incompleta con conteos coherentes.

#### Alternativa D — Cálculo de distancia directo sobre IDs elegibles

Obtener documentos/embeddings elegibles y calcular distancias en la aplicación.

Ventajas:

- puede ser exacto si se obtienen todos los embeddings.

Desventajas:

- carga más datos en memoria;
- viola la preferencia de encapsular ChromaDB y no recuperar embeddings;
- costoso y no indicado sin una causa confirmada.

La Etapa 1 implementó únicamente diagnóstico y pruebas; conservó el error explícito.
No seleccionará A como mecanismo de producción. C sigue siendo el tratamiento de una
inconsistencia real entre capas. A, B y D permanecen en la Etapa 2 y requieren evidencia
adicional y decisión específica.

## 9. Área E — Procesamiento documental

### 9.1 Principio de conservación

La limpieza debe:

- conservar significado;
- preservar texto útil;
- mantener páginas, diapositivas y secciones;
- conservar saltos de párrafo;
- no convertir tablas en frases ambiguas;
- no destruir indentación o delimitadores que representen código;
- no borrar caracteres cuyo significado no pueda determinarse.

### 9.2 Inicio de chunks en fronteras

Problema confirmado: `next_start = end - overlap` puede caer dentro de una palabra.

Diseño evaluable:

1. calcular el punto nominal de overlap;
2. si cae dentro de una palabra, probar la frontera anterior y la frontera siguiente;
3. elegir una frontera cercana que maximice overlap sin cortar palabra;
4. permitir que el overlap efectivo sea menor o ligeramente mayor que el objetivo;
5. garantizar progreso;
6. asegurar que no haya pérdida del texto original fuera del overlap;
7. conservar el mismo `chunk_index`, ID determinista y procedencia.

El test de solapamiento no podrá asumir siempre exactamente 150 caracteres. Para datos
sin palabras deberá conservarse la prueba posicional existente.

Alternativas:

#### Ajustar el final del chunk anterior

- Ventaja: conserva un inicio calculado.
- Desventaja: puede hacer chunks más cortos y alterar los límites del modelo.

#### Ajustar el inicio del siguiente chunk

- Ventaja: no toca el chunk ya creado.
- Desventaja: puede reducir overlap y complicar reconstrucción.

#### Guardar offsets y no depender de reconstrucción por longitud fija

- Ventaja: manejo robusto.
- Desventaja: podría ampliar `ChunkModel` y metadatos, no permitido sin decisión.

Se recomienda evaluar primero el ajuste del inicio sin cambios de esquema. La
reconstrucción se verificará por posiciones o por solapamiento real, no por un
`[150:]` fijo.

### 9.3 Caracteres Unicode privados

No se eliminará Unicode de manera indiscriminada.

La implementación futura deberá clasificar:

- caracteres imprimibles y semánticamente válidos;
- caracteres de control ya cubiertos;
- caracteres de formato invisibles;
- Unicode de uso privado;
- símbolos decorativos;
- caracteres de reemplazo o mapeo fallido.

Para caracteres privados:

- evaluar su frecuencia y contexto;
- conservarlos si están rodeados de texto que puede depender de ellos;
- eliminar únicamente cuando puedan identificarse como glifos de icono, viñeta o
  decoración sin significado textual;
- registrar pruebas de no desaparición de contenido significativo.

No se propone eliminar categorías `Co` completas como regla general.

### 9.4 Saltos y párrafos

La limpieza futura deberá distinguir:

- corte visual de línea dentro de un párrafo;
- párrafo real;
- lista;
- celda o fila;
- bloque de código;
- bloque preformateado de Markdown.

Reglas posibles de evaluación:

- colapsar una línea simple solo si no altera mayúsculas, listas, tablas o código;
- conservar doble salto como frontera de párrafo;
- conservar indentación en Markdown/code;
- usar separadores explícitos para tablas si el extractor los identifica;
- no “desenvolver” cualquier texto que contenga saltos.

No se propone unir todas las líneas.

### 9.5 Guiones de final de línea

La estrategia actual se conservará como baseline.

La evaluación podrá ampliar reparaciones solo si:

- el candidato produce dos palabras válidas o una palabra repetible;
- no convierte un guion semántico o código en una palabra falsa;
- no modifica acrónimos ni nombres;
- la heurística está acompañada por casos positivos y negativos.

No se aprobará una regla universal “eliminar guion + salto”.

### 9.6 Tablas y código

Sin añadir OCR ni nuevos formatos:

- PDF: investigar modos de extracción de PyMuPDF que conserven bloques/orden;
- DOCX: conservar delimitadores de fila/celda;
- PPTX: conservar grupos, tablas y orden visual existente;
- Markdown: preservar fences y saltos relevantes;
- TXT: no reinterpretar contenido.

Estas mejoras son de calidad y requieren benchmark de extracción. No todas forman
parte del bloqueo para cumplir RNF-01.

### 9.7 Reindexación

Un cambio exige reindexación cuando altera:

- texto guardado de un chunk;
- número u orden de chunks;
- contenido enviado al modelo;
- límites de token;
- IDs deterministas;
- configuración de chunk size/overlap;
- embeddings ya persistidos.

Cambios puramente de presentación no exigen reindexación.

El Plan 0010 deberá establecer una política explícita:

1. incrementar la versión relevante del procesamiento/indexado;
2. registrarla en metadatos sin reutilizar un esquema incompatible;
3. detectar el cambio al iniciar;
4. informar al usuario;
5. reconstruir con la semántica recuperable ya aprobada, solo después de autorización
   de implementación.

No se añade automáticamente una nueva clave de `meta`; cualquier extensión debe ser
aprobada y entrar en el cambio de esquema planificado.

## 10. Área F — Archivos generados

### 10.1 Opción F1 — Mantener el comportamiento actual y documentarlo

Ventajas:

- no cambia contratos;
- cualquier `.txt` del usuario continúa siendo indexable;
- evita inventar patrones que puedan excluir documentos legítimos.

Desventajas:

- las redirecciones dentro del alcance contaminan el índice;
- el usuario puede indexar la salida de la propia herramienta.

### 10.2 Opción F2 — Patrones configurables en una etapa posterior

Ventajas:

- permite excluir logs, exportaciones y temporales según el usuario;
- separa política de extracción;
- reduce contaminación deliberada.

Desventajas:

- requiere decisión sobre configuración, persistencia y CLI;
- puede ocultar documentos válidos;
- amplía superficie fuera de la corrección inmediata.

### 10.3 Recomendación de Plan 0010

La **D7 aprueba F1**.

Mantener F1 durante Plan 0010 y documentar una recomendación operativa:

- no redirigir stdout a un archivo dentro de la carpeta indexada;
- preferir una carpeta fuera del alcance;
- usar `--fast` únicamente con conocimiento de que no detecta cambios físicos.

F2 queda fuera del Plan 0010. No se implementarán exclusiones automáticas por nombre,
extensión temporal o patrón conocido.

## 11. Archivos y contratos involucrados

### Componentes principales

| Archivo | Responsabilidad potencial |
|---|---|
| [embedding_model.py](../embedding_model.py) | resolver caché/snapshot, carga local, modelo compartido |
| [semantic_search.py](../semantic_search.py) | estrategia experimental de agregación, validación de recuperación |
| [vector_store.py](../vector_store.py) | conteos y diagnóstico de IDs; reintentos solo en Etapa 2 si se aprueba |
| [index_synchronizer.py](../index_synchronizer.py) | recibir/reutilizar modelo, preservar journaling |
| [cli/commands.py](../cli/commands.py) | composición del modelo durante la invocación |
| [document_processing/text_cleaner.py](../document_processing/text_cleaner.py) | Unicode, whitespace, guiones |
| [document_processing/text_chunker.py](../document_processing/text_chunker.py) | fronteras de overlap y reconstrucción |
| [document_processing/pdf_processor.py](../document_processing/pdf_processor.py) | extracción PDF/bloques |
| [document_processing/docx_processor.py](../document_processing/docx_processor.py) | delimitadores de tablas |
| [document_processing/pptx_processor.py](../document_processing/pptx_processor.py) | orden de formas y tablas |
| [document_processing/markdown_processor.py](../document_processing/markdown_processor.py) | párrafos, secciones y código |
| [document_processing/txt_processor.py](../document_processing/txt_processor.py) | encoding sin cambios innecesarios |
| [document_processing/document_processor.py](../document_processing/document_processor.py) | orquestación de unidades y metadata |
| [config.py](../config.py) | valores existentes, sin nuevas opciones salvo aprobación |
| [pyproject.toml](../pyproject.toml) | versiones/dependencias, si el análisis lo justifica |
| [cli/output.py](../cli/output.py) | solo mensajes de error/diagnóstico, sin lógica de ranking |
| [models/metadata_model.py](../models/metadata_model.py) | evaluación de cambio de configuración/esquema |
| [catalog/](../catalog/) | conteo y consistencia, sin SQL fuera de la capa |

### Contratos que deben preservarse

- `EmbeddingModel.encode(text, input_type="query")`.
- `EmbeddingModel.encode_batch(texts, input_type="passage")`.
- prefijos internos no persistidos.
- `VectorStore.search(...) -> list[tuple[ChunkModel, float]]`.
- `SemanticSearch.search(...) -> list[SearchResult]`.
- el score de chunk continúa en `[0, 1]`.
- `FileCatalog` sigue encapsulando SQLite.
- `VectorStore` sigue encapsulando ChromaDB.
- la CLI sigue sin SQL, ChromaDB o extracción directa.
- `--fast` no sincroniza.
- `--reindex` conserva los límites globales aprobados.

### Extensiones que requieren aprobación

1. parámetro compatible de inyección en constructores;
2. nueva metadata de versión de procesamiento, si se necesita;
3. diagnóstico nuevo en una excepción de `VectorStore`;
4. dependencia directa de Hugging Face Hub;
5. selección interna, no pública, de estrategia de ranking únicamente para el benchmark;
6. cualquier modificación de `--min-score`.

La implementación no podrá asumir que estas extensiones están autorizadas.

## 12. Pruebas propuestas

Las pruebas se ejecutarán únicamente en una fase de implementación posterior.

### 12.1 Carga local/offline

- snapshot completo disponible y red deshabilitada;
- identificador Hub presente únicamente en caché;
- snapshot incompleto;
- caché ausente con red deshabilitada;
- descarga inicial simulada/controlada;
- carga posterior sin red;
- dimensiones 384 y límite 512;
- no se usa `HF_TOKEN`;
- no se abre el almacenamiento de índice.

### 12.2 Reutilización

- búsqueda `--fast`: una carga;
- sincronización + búsqueda normal: una carga;
- dos modelos distintos: una carga por identidad;
- dos llamadas del mismo modelo: sin segunda carga;
- fallo de carga: no cachear un objeto parcial;
- pruebas aisladas sin fuga de singleton;
- concurrencia de inicialización del mismo modelo.

### 12.3 Ranking

- reproducir SEA-001;
- corpus de términos cortos;
- corpus descriptivo;
- español e inglés;
- documentos de longitudes muy diferentes;
- duplicados;
- distractores;
- distractor con término exacto y contenido no pertinente frente a relevante sin ese
  término;
- consultas cortas y frases de intención;
- consultas sin documento relevante;
- casos que reproduzcan la forma de las cuatro observaciones manuales, sin copiar ni
  etiquetar contenido de `C:\Temp\semantic-test`;
- comparación R0/R1/R2;
- Recall@1, Recall@5, MRR, posición esperada, dispersión, margen y longitud;
- comparación de la distribución de scores del esperado y de los distractores;
- estabilidad del ranking con orden de llegada distinto.

### 12.4 ChromaDB e integridad

- 809 y más chunks con filtro;
- última escritura y consulta inmediata;
- reapertura del cliente;
- delete + upsert;
- lotes mayores que el batch actual;
- múltiples rutas;
- no correspondencia de catálogo;
- IDs duplicados;
- metadatos incompletos;
- ningún reintento automático en Etapa 1;
- conservación del error después del diagnóstico.

La prueba de un reintento futuro y la conservación del error tras agotarlo pertenecen a
la Etapa 2 y solo se preparan conceptualmente tras la aprobación correspondiente.

### 12.5 Procesamiento documental

- chunk de 3000 caracteres sin palabras, preservando CHK-001;
- inicio nominal dentro de una palabra;
- overlap que termina en símbolo o puntuación;
- Unicode privado decorativo;
- carácter privado cuya eliminación cambiaría contenido;
- cero-width characters;
- saltos simples dentro de párrafos;
- párrafos reales;
- listas;
- tablas DOCX y PPTX;
- fences Markdown;
- pseudocódigo;
- guiones semánticos frente a guiones de línea;
- conservación de página, slide y section.

### 12.6 Archivos generados

- directorio sin `resultado.txt`;
- directorio que ya contiene `resultado.txt`;
- redirección fuera del alcance;
- redirección dentro del alcance;
- verificar comportamiento actual antes de cualquier futuro patrón de exclusión.

### 12.7 Regresión

Suite obligatoria:

- modelos y catálogo;
- procesamiento de los cinco formatos;
- token limits;
- VectorStore;
- sincronización incremental y recuperación;
- SemanticSearch;
- CLI normal, `--fast`, `--reindex`, `--verbose`, `--show-chunks`;
- empaquetado e instalación;
- casos obligatorios de la especificación.

Las expectativas existentes no se modificarán para forzar un PASS.

## 13. Estrategia de evaluación y ejecución

### Etapa 1 — Correcciones confirmadas y evaluación (completada)

Esta etapa fue autorizada, implementada y cerrada. Las fases siguientes describen el
trabajo ejecutado y su secuencia histórica.

#### Fase 1A — Baseline reproducible

1. registrar versiones del paquete, del código y del ejecutable instalado, incluida la
   discrepancia manual `0.1.0` frente a `1.0.0.0`;
2. reproducir carga online/offline en almacenamiento temporal;
3. comparar identificador Hub frente a snapshot local;
4. medir cantidad de construcciones del modelo;
5. registrar el comportamiento actual R0 y el conteo del índice temporal.

#### Fase 1B — Carga local y reutilización

1. resolver el snapshot local mediante APIs públicas de Hugging Face Hub;
2. cargar desde la ruta local cuando la caché esté completa;
3. permitir descarga inicial únicamente cuando sea necesaria;
4. fallar explícitamente ante caché ausente o incompleta en modo offline;
5. inyectar una única instancia compatible en los componentes de la invocación;
6. conservar consumidores existentes sin caché global;
7. validar la CLI instalada offline;
8. verificar que prefijos, normalización, dimensiones y embeddings no cambian.

#### Fase 1C — Benchmark de ranking sin cambio de producción

1. congelar antes de ejecutar un corpus controlado con relevancias explícitas y
   trazabilidad al contenido de cada fixture;
2. indexarlo con la configuración vigente;
3. obtener una vez los scores/chunks reales;
4. evaluar R0, R1 y R2 sobre los mismos embeddings;
5. calcular Recall@1, Recall@5, MRR, tasa sin relevante y márgenes;
6. registrar resultados por consulta, idioma y longitud, incluido el top 5 completo;
7. analizar el efecto del número de chunks, de las consultas cortas y de los falsos
   positivos;
8. preservar un informe separado de la evidencia manual real;
9. conservar R0 como ranking de producción;
10. formular recomendaciones para D3 sin implementarlas.

#### Fase 1D — Diagnóstico de ChromaDB

1. reproducir con índices temporales y filtros;
2. distinguir conteo de catálogo, conteo vectorial y resultados de query;
3. registrar IDs faltantes, duplicados y rutas afectadas;
4. repetir solo como parte de una prueba diagnóstica, no como política del producto;
5. conservar el error explícito y prohibir resultados parciales;
6. no implementar reintentos automáticos;
7. presentar una recomendación posterior únicamente si existe causa reproducible.

#### Fase 1E — Evaluación documental sin modificar extracción

1. crear fixtures representativos en almacenamiento temporal;
2. comparar extracción, limpieza, chunking y contenido persistido;
3. localizar la etapa exacta de cada anomalía;
4. medir palabras cortadas, caracteres privados, whitespace, guiones, tablas y código;
5. evaluar qué cambios requerirían regenerar chunks/embeddings;
6. no modificar extractores, limpiador ni chunker;
7. producir recomendaciones y alternativas para Etapa 2.

#### Fase 1F — Integración, regresión e informe

1. verificar las correcciones de carga e inyección;
2. verificar sincronización, diario, persistencia, búsqueda y CLI;
3. ejecutar regresiones de las correcciones implementadas;
4. repetir la prueba offline instalada;
5. confirmar que la versión ejecutada corresponde al artefacto instalado evaluado;
6. confirmar que R0, `min_score`, extracción y chunking permanecen sin cambios;
7. emitir el informe exigido por la Etapa 1;
8. detenerse antes de cualquier modificación de la Etapa 2.

### Etapa 2 — Mejoras sujetas a revisión y nueva aprobación

La Etapa 1 ya finalizó. La Etapa 2 permanece pendiente y solo podrá implementarse
después de revisar su informe, definir las decisiones abiertas y autorizar cada cambio.

#### Fase 2A — Ranking

- aprobar o rechazar R1/R2 mediante evidencia;
- fijar fórmula, pesos y tratamiento de documentos breves;
- mantener el umbral por chunk según D5;
- comparar no solo métricas agregadas, sino también los casos manuales reproducidos,
  regresiones por consulta y consultas sin relevante;
- incorporar regresiones y migración si la decisión lo requiere.

#### Fase 2B — Procesamiento y reindexación

- aprobar cambios concretos de overlap, limpieza o extractores;
- determinar si cada cambio altera texto, chunks, IDs o embeddings;
- presentar alternativas de versionado y reconstrucción;
- implementar solo después de aprobar D6.

#### Fase 2C — Recuperación controlada

- evaluar reintento, partición o estrategia exacta alternativa;
- exigir reproducción previa del fallo;
- demostrar que no oculta inconsistencias;
- mantener prohibición de resultados parciales.

Las fases 2A–2C son independientes y pueden requerir decisiones separadas.

## 14. Riesgos y compatibilidad

| Riesgo | Impacto | Tratamiento |
|---|---|---|
| La API de caché cambia entre versiones | fallo al resolver snapshot | verificar versiones y mantener resolución encapsulada |
| Cargar una caché incompleta | error tardío o modelo corrupto | validar carga efectiva antes de uso |
| Inyección amplia contratos innecesariamente | regresión de consumidores | parámetros opcionales y preservación de constructores existentes |
| Inferencia concurrente sobre objeto compartido | carrera o fallo de backend | crear lock solo si la librería lo exige; probar |
| Ranking nuevo mejora MRR y empeora casos concretos | regresión de búsqueda | decidir por matriz, no una métrica aislada |
| Promedio penaliza documentos breves | pérdida de relevancia | separar métricas por longitud |
| Cambiar `min_score` al nivel documental | incompatibilidad CLI | mantener semántica actual o aprobar explícitamente |
| Reintento futuro oculta fallo ChromaDB | diagnóstico incompleto | no reintentar en Etapa 1; registrar y fallar |
| Consultas parciales cambian ranking | respuestas incorrectas | prohibir resultados parciales |
| Mover inicios de chunks cambia IDs | requiere reindexación | detectar versión de procesamiento |
| Eliminar `Co` destruye glifos útiles | pérdida semántica | no usar eliminación por categoría global |
| Unir líneas rompe código/tablas | embeddings y visualización peores | reglas conservadoras por estructura |
| `file_paths` grandes exceden límites | búsqueda falla | medir y considerar partición solo con prueba de equivalencia |
| Patrón de exclusión oculta archivos válidos | pérdida funcional | mantener F1 y no incluir exclusiones |
| Usar nombres de archivos reales como ground truth | conclusiones de relevancia falsas | exigir inspección de contenido o etiqueta manual explícita para cada fixture |
| Ajustar el benchmark a los resultados observados | sesgo de confirmación | congelar corpus, relevancias y fórmulas antes de medir |
| Puntajes muy cercanos parecen confianza | interpretación incorrecta | reportar margen y estabilidad, no calibrar `score` como probabilidad |
| El ejecutable instalado no coincide con el código | evidencia atribuida a otra versión | registrar metadatos, versión y ejecutable antes del benchmark |

## 15. Criterios de aceptación

### 15.1 Criterios de aceptación de Etapa 1

La Etapa 1 quedó cerrada al verificarse:

1. un modelo completo en caché carga sin conectividad;
2. una caché ausente o incompleta falla explícitamente;
3. no se solicita `HF_TOKEN`;
4. se preservan dimensión, prefijos, normalización y límite de tokens;
5. una invocación normal carga una sola instancia efectiva del modelo;
6. no se mezclan modelos o snapshots;
7. la evaluación R0/R1/R2 usa el mismo corpus, modelo y embeddings;
8. las métricas Recall@5, MRR, posición y distribución están registradas;
9. R0 permanece vigente en producción después del benchmark;
10. la búsqueda continúa sin resultados parciales silenciosos;
11. se conserva el lock y la detección de diario pendiente;
12. `SQLite chunk_count == Chroma count` al finalizar operaciones completas;
13. el informe identifica qué cambios de procesamiento requerirían reindexación, sin
    modificar todavía esquema, metadatos ni política;
14. no se modifican extractores, limpieza, overlap ni chunking;
15. no desaparece procedencia de página, slide o sección;
16. las pruebas offline, de integridad, semánticas y CLI pasan;
17. no se modifican índices reales durante las pruebas;
18. se entrega el informe de Etapa 1 con recomendaciones justificadas.

### 15.2 Aceptación del benchmark de Etapa 1

El benchmark es aceptable si:

- usa un único corpus y los mismos embeddings;
- reporta Recall@5 y MRR para R0/R1/R2;
- reporta el resultado de cada consulta;
- desagrega por idioma y longitud;
- informa el efecto del número de chunks;
- registra Recall@1, tasa de consultas sin relevante, falso positivo previo y márgenes;
- conserva separados evidencia manual y resultados automatizados;
- congela relevancias y corpus antes de comparar estrategias;
- no cambia la salida ni el ranking de producción;
- conserva R0 cuando la evidencia no sea suficiente.

Una estrategia alternativa podrá llegar a Etapa 2 únicamente con:

- fórmula exacta;
- pesos justificados;
- tratamiento de documentos con uno o dos chunks;
- compatibilidad con `min_score` por chunk;
- efecto en consultas sin relevante y en falsos positivos antes del primer esperado;
- explicación de regresiones observadas con los scores y chunks que determinaron el orden;
- comparación completa sin ocultar regresiones.

### 15.3 Aceptación del diagnóstico ChromaDB

La Etapa 1 se aceptó porque:

- el escenario reproducible queda cubierto por pruebas de diagnóstico; o
- se documenta la imposibilidad de reproducirlo con los datos y límites disponibles;
- distingue catálogo, vector store y query;
- identifica IDs o rutas afectadas cuando la discrepancia ocurre;
- mantiene el error explícito;
- no implementa reintentos ni resultados parciales.

No basta que una prueba aislada deje de fallar.

### 15.4 Criterios de entrada a Etapa 2

Cada modificación de Etapa 2 requiere:

1. recomendación específica derivada del informe;
2. evidencia del problema y de la alternativa;
3. aprobación explícita posterior;
4. pruebas y criterios propios;
5. evaluación de compatibilidad e impacto de reindexación.

## 16. Decisiones D1–D8

### D1 — Estrategia de resolución de caché

**Aprobada la opción A.**

- usar las APIs públicas de Hugging Face Hub para resolver el snapshot local;
- cargar desde la ruta local cuando el modelo esté disponible;
- declarar `huggingface_hub` como dependencia directa si se importa;
- mantener `intfloat/multilingual-e5-small`.

### D2 — Reutilización del modelo

**Aprobada la opción A.**

- utilizar inyección de dependencia compatible;
- mantener el ciclo de vida dentro de la invocación CLI;
- no introducir cachés globales ni singletons;
- preservar consumidores existentes mediante composición o parámetros compatibles.

### D3 — Ranking documental

**Aprobada: mantener R0 como estrategia de ranking de producción.**

- R0 permanece en producción;
- la Etapa 1 evaluó R0, R1 y R2 sobre el mismo corpus y embeddings;
- el benchmark ampliado de Etapa 2 utilizó 20 documentos y 14 consultas;
- R0, R1 y R2 obtuvieron Recall@1 `0.3125`, Recall@5 `0.8472` y MRR `0.7500`;
- no se observaron mejoras de posiciones con R1 o R2;
- R1 y R2 no se seleccionan ni implementan.

### D4 — Recuperación incompleta

**Aprobado diagnóstico primero.**

- mantener el error explícito;
- preparar reproducción y diagnóstico;
- no implementar reintentos automáticos;
- no devolver resultados parciales;
- cualquier cambio de política requiere nueva aprobación.

### D5 — Semántica de `min_score`

**Aprobado mantener la semántica actual.**

- el umbral continúa aplicándose por chunk;
- no se reinterpreta el score;
- no se modifica el filtro en la Etapa 1 ni como consecuencia del benchmark.

### D6 — Reinicio de embeddings por cambios de texto

**Decisión condicionada.**

- no modificar esquema, metadatos ni política de reindexación en Etapa 1;
- evaluar qué cambios de procesamiento requieren reconstrucción;
- presentar alternativas y riesgos;
- autorizar cada cambio en Etapa 2.

### D7 — Archivos generados

**Aprobada F1.**

- mantener el comportamiento actual;
- documentar que un archivo generado dentro del directorio examinado puede indexarse;
- no implementar exclusiones automáticas.

### D8 — Alcance de mejoras de tablas/código

**Aprobado enfoque conservador.**

- Etapa 1 evaluó extracción, limpieza y preservación estructural;
- no se modifican extractores, limpieza ni chunking;
- cualquier cambio requiere evidencia y aprobación posterior.

## 17. Orden recomendado de implementación

### Orden de Etapa 1

1. confirmar autorización independiente de la Etapa 1;
2. fijar baseline offline y cantidad de cargas;
3. incorporar resolución del snapshot local;
4. declarar e integrar `huggingface_hub` como dependencia directa;
5. inyectar una instancia compartida sin caché global;
6. validar CLI instalada offline;
7. construir corpus controlado temporal;
8. evaluar R0/R1/R2 sin cambiar producción;
9. incorporar pruebas de diagnóstico ChromaDB;
10. evaluar extracción, limpieza y overlap sin modificarlos;
11. ejecutar regresión de las correcciones;
12. emitir informe de Etapa 1.

### Gate antes de Etapa 2

La Etapa 1 está completa y su informe ya no constituye un bloqueo. La Etapa 2 sigue
pendiente hasta que:

1. se revise el informe disponible de la Etapa 1;
2. se mantenga D3 en R0 o exista una nueva aprobación específica si se propone
   reemplazarlo;
3. D6 tenga una decisión sobre reindexación, si hay cambios de procesamiento;
4. cualquier política de recuperación se apruebe específicamente;
5. se aprueben pruebas y criterios de aceptación por cambio.

### Dependencias

```text
Autorización de Etapa 1
        |
        v
Baseline offline + implementación D1/D2
        |
        +----------------------+----------------------+
        v                      v                      v
Benchmark R0/R1/R2      Diagnóstico Chroma      Evaluación documental
        |                      |                      |
        +----------------------+----------------------+
                               |
                               v
                       Regresión + informe Etapa 1
                               |
                        Gate de aprobación
                               |
                               v
              Etapa 2 — solo cambios aprobados
```

## 18. Exclusiones explícitas

Este plan no autoriza:

- código de aplicación;
- pruebas ejecutadas o modificadas;
- dependencias instaladas o actualizadas;
- descarga del modelo;
- acceso a `C:\Temp\semantic-test`;
- reindexación;
- reconstrucción automática del índice;
- cambio del modelo predeterminado;
- resultados parciales silenciosos;
- ranking elegido por intuición;
- exclusiones automáticas de archivos;
- búsqueda híbrida o reranking con servicios externos;
- cambios a la especificación;
- commits, pushes o publicación;
- implementación del Plan 0010.

La implementación autorizada de la **Etapa 1** está completada y no debe presentarse como
trabajo pendiente. D3 mantiene R0. El resto de la Etapa 2 permanece pendiente de
revisión y requiere autorización específica antes de implementarse.
