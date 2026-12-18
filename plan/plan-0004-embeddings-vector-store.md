# Plan 0004 — Generación de embeddings y almacenamiento vectorial

## Estado

**Implementado y validado técnicamente por Plan 0008.** El cierre definitivo del proyecto permanece pendiente de la prueba manual posterior y de la conformidad del usuario.

Prompt registrado: [prompt-0004-embeddings-vector-store.prompt.md](../.github/prompts/prompt-0004-embeddings-vector-store.prompt.md)

## 1. Objetivo

Implementar, una vez aprobado este plan, la generación local de embeddings y la persistencia vectorial mediante:

- `EmbeddingModel`, responsable de cargar y reutilizar el modelo, preparar consultas o pasajes, validar tokens y generar embeddings;
- `VectorStore`, responsable de encapsular ChromaDB, persistir chunks y recuperar resultados mediante similitud coseno;
- `ChunkModel` y `TextChunker` como contratos y algoritmos existentes reutilizados;
- índices y colecciones aislados por modelo mediante `Config`;
- pruebas semánticas con `intfloat/multilingual-e5-small`, sin embeddings simulados.

La etapa terminará con la capacidad de embedir, persistir, buscar, contar y eliminar chunks. No incorporará todavía sincronización incremental, `SemanticSearch`, agrupación final por documento ni CLI funcional.

## 2. Alcance

### Incluido

1. Crear `embedding_model.py` con `EmbeddingModel`.
2. Crear `vector_store.py` con `VectorStore`.
3. Incorporar `sentence-transformers` y `chromadb` como dependencias de ejecución.
4. Declarar los nuevos módulos raíz en `pyproject.toml`.
5. Cargar localmente `intfloat/multilingual-e5-small` y reutilizar una instancia cargada durante el proceso.
6. Descubrir del modelo sus dimensiones y longitud máxima de tokenización, sin suponer que otros modelos usan 384 dimensiones o 512 tokens.
7. Aplicar automáticamente los prefijos internos `query:` y `passage:`.
8. Generar embeddings individuales y por lotes, normalizados para similitud coseno.
9. Validar dimensiones y valores finitos antes de devolver o persistir vectores.
10. Medir la entrada tokenizada incluyendo prefijo y tokens especiales, deshabilitando truncamiento silencioso.
11. Subdividir entradas documentales que excedan el límite mediante una extensión compatible de `TextChunker`, conservando texto, orden y metadatos.
12. Crear una colección ChromaDB persistente y aislada dentro de `Config.get_storage_path(model)`.
13. Adaptar `ChunkModel` a los documentos, embeddings e metadatos exigidos por ChromaDB sin acoplar `ChunkModel` al motor.
14. Implementar:
    - `add_chunks(chunks)`;
    - `delete_by_file(path)`;
    - `search(embedding, top, filters)`;
    - `count_by_file(path)`;
    - `clear()`.
15. Interpretar la distancia coseno de ChromaDB y devolver puntajes uniformes entre 0 y 1.
16. Añadir pruebas focalizadas y de integración semántica con almacenamiento temporal.
17. Verificar persistencia entre nuevas instancias y aislamiento entre dos nombres de índice, cargando solo el modelo predeterminado para producir embeddings.

### No incluido

- `IndexSynchronizer`, sincronización incremental o detección de archivos eliminados.
- `SemanticSearch`, agrupación de resultados por documento o presentación CLI.
- Implementación de los flags `--fast`, `--reindex` y `--min-score`.
- Coordinación transaccional completa entre SQLite y ChromaDB.
- Locking entre ejecuciones concurrentes.
- API de servicio, GUI, OCR, búsqueda híbrida o servicios externos de inferencia.
- Soporte o descarga real de un modelo distinto del predeterminado en las pruebas.
- Modificación de documentos originales.
- Creación de factories, interfaces abstractas, paquetes o directorios adicionales.
- Cambios a la especificación, README o planes anteriores.

## 3. Situación inicial y dependencias de etapas anteriores

Los Planes 0001, 0002 y 0003 ya dejaron los componentes necesarios:

- `Config`
  - define `intfloat/multilingual-e5-small`;
  - define chunking de 1000 caracteres y overlap de 150;
  - produce una ruta persistente estable y exclusiva por nombre de modelo;
  - permite `Config(storage_path=...)` para aislar pruebas.
- `ChunkModel`
  - conserva `id`, `file_path`, `text`, `chunk_index`, `page`, `slide`, `section` y `embedding`;
  - permite `embedding = None` antes de embedir;
  - valida vectores no vacíos, numéricos y finitos;
  - serializa metadatos sin conocer ChromaDB;
  - no contiene un puntaje de búsqueda.
- `DocumentProcessor`
  - extrae, limpia y divide documentos;
  - genera chunks con embeddings aún ausentes.
- `TextChunker`
  - centraliza cortes semánticos, overlap, conservación de metadatos e IDs;
  - trabaja en caracteres;
  - no conoce tokenizadores.
- `catalog/`
  - persiste el catálogo en una ruta por modelo;
  - permanece independiente de ChromaDB.
- `pyproject.toml`
  - distribuye módulos y paquetes explícitos;
  - todavía no declara `sentence-transformers`, `chromadb`, `embedding_model` ni `vector_store`.

El Plan 0003 documentó que la validación de 512 tokens y la obligatoriedad del embedding antes del almacenamiento pertenecen a esta etapa.

## 4. Referencias relevantes de la especificación

Las referencias corresponden a [spec/Semantic Search.md](../spec/Semantic%20Search.md).

| Área | Referencias |
|---|---|
| Generación y recuperación semántica | RF-02, RF-06, RF-11, RF-14, RF-16 |
| Persistencia e índices por modelo | RNF-02, RT-08, RT-09, RT-10, RT-11 |
| Encapsulación y procesamiento por lotes | RNF-03, RNF-04, RNF-05, RNF-06, RT-26 |
| Integridad y reconstrucción | RT-18, RT-19, RT-27 |
| Protección del almacenamiento | RT-22, RT-23, RT-24 |
| Configuración centralizada | RT-25 |
| Contratos públicos | “Embeddings”, “Vector Store” |
| Modelo predeterminado y dimensiones | Especificación técnica, secciones 1.1 y 1.2 |
| Límite de tokens | Especificación técnica, secciones 3.1 y 3.2 |
| Generación de embeddings | Especificación técnica, secciones 4.1 y 4.2 |
| Similitud coseno y puntajes | Especificación técnica, secciones 5.1 y 5.2 |
| Librerías requeridas | “Librerías Utilizadas” |
| Integración semántica | Prueba SEA-001 |
| Reglas de aislamiento de pruebas | “Especificación de pruebas automatizadas”, secciones 1 y 7 |

## 5. Archivos y clases involucrados

### Se crearán durante una implementación aprobada

- `embedding_model.py`
  - `EmbeddingModel`;
  - carga del modelo y del tokenizador;
  - control de prefijos;
  - validación de tokens y dimensiones;
  - inferencia individual y por lotes;
  - errores con contexto.
- `vector_store.py`
  - `VectorStore`;
  - adaptación de `ChunkModel`;
  - cliente y colección ChromaDB persistentes;
  - escritura, búsqueda, borrado, conteo y reconstrucción;
  - conversión de distancia a puntaje.
- `tests/test_embedding_model.py`
- `tests/test_vector_store.py`
- `tests/test_embedding_token_limits.py`

### Archivos existentes previstos para modificación

- `pyproject.toml`
  - añadir las dependencias de ejecución aprobadas;
  - distribuir `embedding_model` y `vector_store`.
- `document_processing/text_chunker.py`
  - únicamente si se aprueba la extensión token-aware descrita en la sección 9;
  - conservar la llamada existente en caracteres.
- `models/chunk_model.py`
  - no se prevé modificarlo;
  - solo se reconsideraría para el tipo exacto de vector si la implementación descubre una incompatibilidad material.
- `tests/conftest.py`
  - solo para compartir configuración temporal y datos semánticos sin duplicación real.

### No se modificarán

- `config.py`;
- `document_processing/document_processor.py`, salvo que una decisión aprobada sobre subdivisión lo haga estrictamente necesario;
- `catalog/`;
- `app.py`;
- `cli/`;
- `.github/copilot-instructions.md`;
- `spec/Semantic Search.md`;
- `README.md`;
- los planes y prompts anteriores.

## 6. Estrategia de generación de embeddings

### 6.1. Carga del modelo

`EmbeddingModel` recibirá `model_name` y utilizará por defecto `Config.get_default_model()` cuando el consumidor futuro no proporcione un nombre. La implementación no importará ChromaDB.

La carga utilizará Sentence Transformers y seguirá estas reglas:

1. Reutilizar la caché persistente estándar del ecosistema Hugging Face/Sentence Transformers entre ejecuciones.
2. No ubicar la caché en la carpeta examinada, el repositorio ni el directorio de instalación.
3. Cargar primero desde caché cuando el modelo esté disponible.
4. Permitir la descarga inicial cuando sea necesaria.
5. Si la carga, descarga, caché o arquitectura del modelo falla, lanzar un error explícito que identifique el modelo sin exponer credenciales ni trazas internas al usuario final.
6. No convertir una falla de carga en un vector vacío ni en un resultado válido.
7. Conservar el modelo y el tokenizador ya cargados dentro de la instancia.
8. Añadir, si la biblioteca lo requiere para concurrencia, una caché de proceso por nombre de modelo; no crear un singleton global que impida una configuración temporal distinta en pruebas.

### 6.2. Características dinámicas

Al cargar:

1. consultar la dimensión informada por Sentence Transformers;
2. consultar el máximo real del tokenizador;
3. verificar que ambos valores sean positivos;
4. para el modelo predeterminado, exigir exactamente 384 dimensiones y registrar 512 como máximo;
5. para otros modelos, usar sus valores detectados sin asumir 384 o 512;
6. si una biblioteca no informa el máximo o devuelve un centinela no utilizable, fallar explícitamente antes de inferir, en lugar de suponer un límite.

Cada vector generado deberá:

- conservar el orden de su entrada;
- tener exactamente la dimensión detectada;
- contener únicamente números finitos.

### 6.3. Prefijos y modos de entrada

La especificación exige:

- `query: ` para consultas;
- `passage: ` para documentos.

Los prefijos no formarán parte del texto guardado en `ChunkModel`, no serán exigidos al usuario y permanecerán internos a `EmbeddingModel`.

La API actualmente especificada es:

- `encode(text)`;
- `encode_batch(texts)`.

Estas firmas no permiten indicar de manera inequívoca si `encode(text)` embebe una consulta o un documento, ni si `encode_batch(texts)` se utilizará en ambos contextos.

#### Decisión aprobada

Se mantienen ambos nombres y se añade un argumento opcional de modo de entrada:

- `encode(text, input_type="query")`;
- `encode_batch(texts, input_type="passage")`.

`input_type` aceptará únicamente `query` o `passage`. Los valores predeterminados corresponden al uso natural de cada método:

- individual: consulta;
- lote: chunks documentales.

Esta ampliación conserva llamadas compatibles, añade la distinción necesaria y evita exponer el prefijo textual. Cualquier valor distinto de `query` o `passage` se rechazará explícitamente.

### 6.4. Procesamiento por lotes

`encode_batch`:

1. validará que recibe textos en orden;
2. rechazará entradas no textuales o no útiles de acuerdo con el contrato aprobado;
3. preparará todos los prefijos;
4. medirá cada entrada sin truncamiento;
5. procesará múltiples textos en una sola llamada de Sentence Transformers;
6. solicitará embeddings normalizados;
7. validará que la cantidad de vectores coincide con la cantidad de textos;
8. devolverá una secuencia independiente de la representación de NumPy o Torch al consumidor.

Una lista vacía devolverá una lista vacía sin invocar al modelo. Esto evita una inferencia innecesaria, pero no convierte entradas inválidas en resultados vacíos.

### 6.5. Manejo de errores

Se distinguirán al menos estas familias:

- nombre de modelo vacío o inválido;
- modelo o tokenizador no disponible;
- fallo de inferencia;
- texto por encima del límite;
- dimensión inesperada;
- dimensión no estable entre entradas;
- valores no numéricos o no finitos;
- error de caché o acceso al almacenamiento.

Los detalles de biblioteca se conservarán como causa de la excepción. No habrá capturas generales, reintentos silenciosos, truncamiento automático ni resultados parciales marcados como éxito.

## 7. Estrategia de validación de tokens

### 7.1. Medición correcta

La validación se aplicará al texto efectivo enviado al tokenizador, no al texto original:

1. añadir `query:` o `passage:`;
2. tokenizar sin truncamiento;
3. incluir tokens especiales;
4. comparar la longitud real con el máximo detectado;
5. rechazar la inferencia si alguna entrada no cumple.

No se utilizará una conversión aproximada de caracteres a tokens para decidir la validez.

### 7.2. Consultas demasiado largas

Una consulta no tiene metadatos ni contenido documental que pueda redistribuirse. Para el contrato de esta etapa:

1. se medirá la consulta completa;
2. si supera el límite, se lanzará un error explícito;
3. no se truncará silenciosamente;
4. no se dividirá una consulta en múltiples embeddings, porque una API singular no puede representar esa operación sin definir una semántica de combinación nueva.

La presentación de este error al usuario quedará para una etapa de CLI posterior.

### 7.3. Chunks documentales demasiado largos

No se duplicará el algoritmo de chunking. `TextChunker` se extenderá de manera compatible con:

- un límite opcional medido por una función del tokenizador;
- un criterio de corte que mantenga el orden semántico existente;
- prefijo `passage:` y tokens especiales ya incluidos en la medición;
- overlap limitado por caracteres cuando el resultado sub-dividido lo permita;
- conservación de `file_path`, `page`, `slide`, `section` y orden;
- re-numeración global mediante `chunk_index_start`;
- regeneración de IDs deterministas para la nueva secuencia final.

#### Flujo propuesto

1. `DocumentProcessor` genera los chunks de caracteres como en el Plan 0003.
2. Un paso de preparación token-aware, coordinado antes de `encode_batch`, recibe esos chunks.
3. `TextChunker` comprueba los chunks que caben.
4. Para cada chunk demasiado largo, busca progresivamente el mayor corte semántico cuya entrada completa `passage: ...` no supere el límite.
5. Aplica overlap solo dentro del mismo chunk y conserva sus metadatos.
6. Garantiza progreso incluso si la primera palabra o secuencia resulta demasiado larga.
7. Re-numera todos los chunks resultantes y genera sus IDs deterministas.
8. `EmbeddingModel.encode_batch` vuelve a verificar el límite como defensa final.

Si una unidad mínima ya excede el límite, por ejemplo una palabra indivisible más grande que el presupuesto, la operación falla explícitamente. No se cortará a mitad de bytes ni se eliminará contenido.

### 7.4. Incompatibilidad de contrato

`encode_batch(texts)` solo puede devolver un embedding por texto. Por lo tanto, no puede aceptar un chunk, subdividirlo y devolver además los nuevos chunks y metadatos.

La subdivisión debe ocurrir antes de `encode_batch`. La resolución aprobada es:

1. exponer la preparación token-aware como extensión opcional de `TextChunker.split`;
2. recibir un callback opcional que permita contar los tokens mediante `EmbeddingModel`;
3. conservar el comportamiento actual por caracteres cuando no se proporcione el callback;
4. conservar texto, overlap, metadatos e identificadores deterministas al subdividir;
5. reindexar consecutivamente los chunks resultantes;
6. no crear un coordinador nuevo;
7. dejar la coordinación completa del procesamiento de documentos en `IndexSynchronizer`, en una etapa posterior.

#### Resolución

Se incorporará un callback opcional de conteo de tokens en una extensión compatible de `TextChunker.split`. El tokenizador seguirá perteneciendo a `EmbeddingModel`, el algoritmo de fragmentación seguirá perteneciendo a `TextChunker`, y ninguna de las clases duplicará el algoritmo de la otra. Esta etapa permitirá y probará la extensión sin introducir `IndexSynchronizer`.

## 8. Estrategia de persistencia vectorial

### 8.1. Ubicación y colección

`VectorStore` recibirá `model`, con `config: Config | None = None` como ampliación compatible necesaria para pruebas temporales, siguiendo el patrón aprobado para el catálogo.

1. Resolverá `Config.get_storage_path(model)`.
2. Mantendrá el nombre físico interno del directorio de ChromaDB dentro de esa ruta.
3. Creará una colección estable para chunks.
4. Configurará la métrica como coseno al crear la colección.
5. Reutilizará la colección existente en nuevas instancias.
6. No modificará ni consultará la colección de otro modelo.
7. No expondrá cliente, colección, rutas ni APIs de ChromaDB.

Durante la implementación se verificará que la API de la versión declarada:

- permita persistencia local;
- permita obtener o crear una colección con distancia coseno;
- preserve IDs y metadatos;
- permita eliminar por ID, ruta y colección;
- devuelva distancias junto con documentos y metadatos.

No se copiarán ejemplos de versiones incompatibles de ChromaDB.

### 8.2. Escritura

`add_chunks(chunks)`:

1. materializará el lote de forma progresiva, sin cargar todo el índice;
2. rechazará chunks sin embedding;
3. validará cada `ChunkModel`;
4. comprobará que todos los embeddings tengan la misma dimensión;
5. normalizará rutas para las operaciones, sin modificar `ChunkModel`;
6. usará `chunk.id` como ID de ChromaDB;
7. almacenará:
   - `document = chunk.text`;
   - `embedding = chunk.embedding`;
   - `file_path`;
   - `chunk_index`;
   - `page`, `slide`, `section` cuando existan;
   - extensión del archivo como metadato propio de `VectorStore`, si se aprueba el filtro por formato;
8. rechazará lotes incompletos o dimensiones incompatibles;
9. hará `upsert` para el mismo ID, evitando duplicados por reintento;
10. no guardará prefijos en el documento.

`add_chunks` no decidirá si un documento cambió ni coordinará su reemplazo; ese control pertenece a `IndexSynchronizer` en una etapa futura.

### 8.3. Eliminación y conteo

- `delete_by_file(path)`
  - normalizará la ruta;
  - filtrará exactamente por `file_path`;
  - eliminará todos los chunks asociados;
  - no afectará nombres que solo compartan prefijo.
- `count_by_file(path)`
  - contará únicamente IDs asociados a la ruta exacta.

Ambos métodos no accederán al catálogo ni eliminarán documentos originales.

### 8.4. Reconstrucción

`clear()`:

1. eliminará únicamente la colección del modelo actual;
2. la recreará con la misma configuración coseno;
3. dejará una colección vacía lista para reutilizar;
4. no tocará SQLite ni colecciones de otros modelos.

La sincronización entre `clear()` y `FileCatalog.delete_all()` será responsabilidad futura de `IndexSynchronizer`; esta etapa solo garantiza la semántica local de `VectorStore`.

### 8.5. Filtros

La implementación internamente aceptará filtros de dominio, no filtros propios de ChromaDB. Se admitirán:

- `file_path`: coincidencia exacta;
- `format` o `extension`: extensión normalizada con o sin punto;
- combinaciones mediante lógica AND;
- rechazo de claves desconocidas.

Los filtros de ChromaDB se traducirán solo dentro de `VectorStore`. Los consumidores no pasarán operadores internos como `$and` o `$in`.

Si se aprueba el filtrado por formato, `VectorStore` derivará `format` desde `file_path` al escribir y no lo añadirá a `ChunkModel`.

El filtrado por carpeta con profundidad no está resuelto por un simple filtro de ChromaDB. Esta etapa lo limitará a ruta exacta y formato. `SemanticSearch` o una etapa posterior deberá definir explícitamente el alcance por carpeta sin asumir prefijos de texto inseguros.

### 8.6. Operaciones y transacciones

La implementación:

- validará el lote completo antes de escribir;
- usará operaciones batch soportadas por ChromaDB;
- no reportará éxito si la escritura no terminó;
- propagará errores con contexto;
- conservará la idempotencia del ID;
- no expondrá mecanismos internos de commit o conexión.

El cliente ChromaDB y la colección se mantendrán reutilizables dentro de la instancia; no se abrirán para cada item.

## 9. Similitud vectorial y puntajes

### 9.1. Métrica

La colección utilizará similitud coseno configurada explícitamente. `EmbeddingModel` normalizará consultas y pasajes para que el producto escalar sea consistente con dicha métrica y para reducir variaciones evitables por magnitud.

El motor vectorial seguirá siendo consultado con los embeddings, no con texto, para evitar que ChromaDB cargue un embedding function distinta.

### 9.2. Distancias de ChromaDB

Para una colección coseno, la distancia se interpretará como:

`distancia_coseno = 1 - similitud_coseno`

No se tratará la distancia como porcentaje, confianza o probabilidad.

La conversión aprobada es:

`similitud = 1 - distancia`

El resultado se validará como finito y se limitará al rango de contrato `[0, 1]` para descartar resultados con similitud negativa:

`puntaje = min(1, max(0, similitud))`

Esto conserva la relación de orden, hace compatible el valor con `--min-score` de 0 a 1 y no presenta la similitud como probabilidad.

La alternativa de mapear `[-1, 1]` linealmente a `[0, 1]` convertiría una similitud coseno cero en `0.5`; queda descartada porque haría menos intuitivo el umbral futuro. La distancia deberá ser finita antes de aplicar `max(0, min(1, 1 - distancia))`.

### 9.3. Contrato de resultados de búsqueda

`ChunkModel` no contiene `score`, y devolver las estructuras crudas de ChromaDB violaría RNF-06.

#### Decisión aprobada

`search` devolverá:

- `list[tuple[ChunkModel, float]]`;
- cada tupla contendrá el chunk recuperado y su puntaje.

Cada `ChunkModel` recuperado contendrá el texto, el ID y los metadatos. Los embeddings completos no se recuperarán de ChromaDB cuando no sean necesarios para el consumidor. Si un flujo futuro los necesita, esa inclusión deberá hacerse explícita. El puntaje viajará junto al chunk sin incorporarse al modelo.

No se creará un módulo o una clase de resultado adicional, y `ChunkModel` seguirá sin conocer el concepto de puntaje.

### 9.4. `top`

- `top` será un entero positivo;
- los resultados retornarán ordenados de mayor a menor puntaje;
- `VectorStore` limitará chunks, no documentos;
- la aplicación de `--top` a documentos permanecerá en `SemanticSearch`;
- los filtros se aplicarán antes de recuperar o mediante la capacidad equivalente del motor para no elegir primero resultados fuera de alcance.

## 10. Integración con componentes existentes

### 10.1. `Config`

- `EmbeddingModel` obtendrá el modelo predeterminado de `Config`.
- `VectorStore` obtendrá exclusivamente desde `Config` la ruta del índice del modelo.
- Las pruebas utilizarán `Config(storage_path=tmp_path)` para no tocar `%LOCALAPPDATA%` ni el almacenamiento persistente del usuario.
- No se duplicará la sanitización ni la nomenclatura de rutas por modelo.

### 10.2. `ChunkModel`

- `VectorStore.add_chunks` validará `ChunkModel`.
- `ChunkModel.embedding` seguirá siendo opcional durante procesamiento documental.
- Antes de persistir deberá estar presente.
- `ChunkModel` seguirá serializando metadatos independientes del motor.
- `VectorStore`, no `ChunkModel`, derivará `format` y adaptará estructuras a ChromaDB.
- Al reconstruir resultados, los datos de ChromaDB volverán a un `ChunkModel` validado.

### 10.3. `DocumentProcessor` y `TextChunker`

- `DocumentProcessor` no importará Sentence Transformers ni ChromaDB.
- `TextChunker` conservará su comportamiento de caracteres cuando no se active la validación de tokens.
- La nueva extensión token-aware será opcional y compatible.
- Los metadatos `page`, `slide` y `section` no se perderán al subdividir.
- No se volverá a limpiar ni extraer texto durante esta etapa.

### 10.4. Encapsulación

- Solo `embedding_model.py` importará Sentence Transformers.
- Solo `vector_store.py` importará ChromaDB.
- Los consumidores futuros pedirán embeddings y resultados de dominio.
- `VectorStore` nunca recibirá una conexión, cliente o colección desde el exterior.
- `EmbeddingModel` no recibirá ni conocerá `ChunkModel`; seguirá trabajando con texto.

## 11. Secuencia de implementación propuesta

Se ejecutará únicamente después de una autorización explícita posterior para iniciar la implementación. Las seis decisiones de contrato ya están aprobadas.

### Paso 1: Aplicar los contratos aprobados

1. Implementar `input_type` opcional en `encode` y `encode_batch`.
2. Implementar la extensión token-aware y compatible de `TextChunker`.
3. Devolver `list[tuple[ChunkModel, float]]`.
4. Aplicar `max(0, min(1, 1 - distancia))` y rechazar distancias no finitas.
5. Implementar `VectorStore(model, config=None)`, con `Config()` predeterminado.
6. Admitir filtros combinables de `file_path` exacto y formato, dejando carpeta y profundidad para `SemanticSearch`.

### Paso 2: Actualizar empaquetado

1. Añadir `sentence-transformers` y `chromadb` a dependencias de ejecución.
2. Distribuir `embedding_model` y `vector_store` como módulos raíz.
3. Verificar las restricciones de versiones con Python 3.11 sin modificar la etapa de planificación.

### Paso 3: Implementar `EmbeddingModel`

1. Cargar modelo y tokenizador con caché persistente.
2. Obtener dimensiones y límite real.
3. Aplicar modos y prefijos.
4. Implementar validación de tokens sin truncamiento.
5. Implementar inferencia individual y batch normalizada.
6. Validar conteos, dimensiones y valores finitos.
7. Propagar errores con causas explícitas.

### Paso 4: Extender `TextChunker` para tokens

1. Conservar el comportamiento actual como ruta predeterminada.
2. Incorporar un callback opcional de longitud tokenizada.
3. Conservar cortes naturales, overlap, metadatos e IDs.
4. Reindexar secuencias subdivididas.
5. Fallar si una unidad mínima no puede encajar.
6. Añadir pruebas exactas de contenido y metadatos reconstruidos.

### Paso 5: Implementar `VectorStore`

1. Resolver la ruta persistente mediante `Config`.
2. Crear o reutilizar la colección coseno.
3. Adaptar `ChunkModel` a ChromaDB.
4. Implementar escritura idempotente por lotes.
5. Implementar eliminación y conteo por ruta exacta.
6. Implementar filtros de dominio.
7. Implementar recuperación ordenada y conversión de distancia.
8. Implementar `clear()` y recreación de colección.

### Paso 6: Añadir pruebas

1. Pruebas unitarias de validaciones y errores.
2. Pruebas de carga y dimensiones reales.
3. Pruebas de límite de tokens y subdivisión.
4. Pruebas de persistencia, filtros, eliminación, conteo y reconstrucción.
5. Prueba SEA-001 con los textos exactos de la especificación.
6. Regresión de modelos, catálogo y procesamiento documental.

### Paso 7: Verificar la etapa

La ejecución futura verificará solo el plan aprobado. No se iniciará `IndexSynchronizer` ni `SemanticSearch` aunque estos componentes dependan del resultado de esta etapa.

## 12. Pruebas y criterios de aceptación

Todas las pruebas utilizarán un directorio temporal de `pytest` y una instancia temporal de `Config`. El modelo se cargará una vez por sesión cuando la economía de las pruebas lo permita, pero los índices ChromaDB permanecerán aislados.

### 12.1. Carga correcta del modelo

**Entrada**

- `model_name = "intfloat/multilingual-e5-small"`.

**Operación**

1. Crear una instancia de `EmbeddingModel`.
2. Consultar o verificar sus características mediante la inferencia real.

**Resultados esperados**

- No se produce excepción.
- La dimensión detectada es 384.
- El máximo del modelo es 512 tokens.
- Una segunda instancia o uso posterior dentro del proceso no repite la inferencia inicial de descarga/carga cuando la caché permite reutilizarla.

### 12.2. Embedding de consulta

**Entrada**

- `¿Cómo se protegen las cuentas de accesos no autorizados?`

**Operación**

- Ejecutar `encode(text)`, usando el modo predeterminado `query`.

**Resultados esperados**

- Se devuelve un vector de 384 elementos.
- Todos los elementos son finitos.
- La norma del vector es aproximadamente 1.
- Repetir el mismo texto con la misma instancia devuelve valores iguales o equivalentes dentro de tolerancia numérica.

### 12.3. Diferenciación entre consultas y documentos

**Entrada**

- Texto idéntico: `La autenticación multifactor protege las cuentas.`

**Operaciones**

1. Codificarlo como `query`.
2. Codificarlo como `passage`.

**Resultados esperados**

- Ambos vectores tienen 384 dimensiones.
- Los vectores no son iguales.
- La diferencia no exige que el usuario incluya manualmente `query:` o `passage:`.
- El texto original entregado al consumidor permanece sin prefijo.

### 12.4. Procesamiento por lotes

**Entradas**

1. `El aprendizaje automático identifica patrones en datos.`
2. `La autenticación multifactor agrega una capa de protección.`
3. `Los routers conectan redes diferentes.`

**Operación**

- Ejecutar `encode_batch` con el modo predeterminado `passage`.

**Resultados esperados**

- Se devuelven tres embeddings en el mismo orden.
- Cada embedding tiene 384 dimensiones.
- Cada vector es finito y normalizado.
- Los resultados son coherentes con codificaciones individuales del mismo modo dentro de tolerancia.
- Una entrada vacía en la lista se rechaza explícitamente; una lista vacía completa devuelve cero vectores.

### 12.5. Límite exacto de tokens

**Entradas**

El texto se generará con el tokenizador real del modelo durante la prueba:

- una entrada que mida exactamente 512 tokens incluyendo `passage:` y tokens especiales;
- otra que mida 513 tokens.

**Operaciones**

1. Tokenizar sin truncamiento.
2. Validar e inferir la primera entrada.
3. Validar la segunda entrada.

**Resultados esperados**

- La entrada de 512 tokens se acepta.
- La entrada de 513 tokens falla explícitamente.
- No se observa truncamiento silencioso.
- La inferencia no se ejecuta para la entrada inválida.

### 12.6. Subdivisión de chunk largo

**Entrada**

- Un `ChunkModel` con texto del mismo idioma repetido hasta superar 512 tokens.
- Metadatos:
  - `file_path` absoluto;
  - `chunk_index` inicial conocido;
  - `page = 3`;
  - `section = None`.

**Operación**

1. Ejecutar la extensión token-aware de `TextChunker`.
2. Reconstruir el texto eliminando overlaps.
3. Medir cada fragmento con el prefijo `passage:`.

**Resultados esperados**

- Se producen al menos dos chunks.
- Ningún fragmento supera 512 tokens.
- El texto completo se recupera exactamente sin pérdida ni duplicación fuera del overlap previsto.
- Cada sub-chunk conserva `file_path` y `page = 3`.
- Los `chunk_index` son consecutivos.
- Los IDs son deterministas y únicos.
- Ningún fragmento contiene el prefijo `passage:`.

### 12.7. Persistencia entre ejecuciones

**Entrada**

- Un `ChunkModel` cuyo embedding fue generado realmente para:
  `Las bases de datos vectoriales recuperan documentos mediante similitud semántica.`

**Operación**

1. Crear `VectorStore` con `Config` temporal.
2. Añadir el chunk.
3. Cerrar o abandonar la instancia.
4. Crear una segunda instancia con el mismo modelo y configuración.
5. Contar por archivo y buscar con un embedding de consulta relacionado.

**Resultados esperados**

- El conteo sigue siendo 1.
- La segunda instancia recupera el chunk.
- El texto y los metadatos se conservan.
- No se crea una base dentro del directorio que contiene el documento.

### 12.8. Recuperación semántica, búsqueda y puntaje

**Documentos exactos**

1. `ia.txt`:  
   `El aprendizaje automático permite identificar patrones en conjuntos de datos. Los algoritmos analizan ejemplos para construir modelos capaces de realizar predicciones.`
2. `seguridad.txt`:  
   `La autenticación multifactor agrega una capa adicional de protección a las cuentas. Para ingresar, el usuario debe proporcionar más de una forma de verificación de identidad.`
3. `redes.txt`:  
   `Los routers permiten conectar redes informáticas diferentes. Estos dispositivos encaminan paquetes de datos entre redes utilizando información de direccionamiento.`

**Operación**

1. Crear un chunk por documento con su embedding real.
2. Almacenarlos en un `VectorStore` temporal.
3. Ejecutar separadamente estas consultas:
   - `¿Cómo se puede impedir que una persona ingrese a una cuenta sin demostrar su identidad?`
   - `¿Cómo aprenden los sistemas informáticos a realizar predicciones utilizando ejemplos?`
   - `¿Qué dispositivos permiten enviar información entre distintas redes de computadoras?`

**Resultados esperados**

- La primera consulta recupera `seguridad.txt` en primer lugar.
- La segunda recupera `ia.txt` en primer lugar.
- La tercera recupera `redes.txt` en primer lugar.
- Los resultados están ordenados de mayor a menor puntaje.
- Cada puntaje es finito y pertenece a `[0, 1]`.
- Cada resultado contiene texto y metadatos del chunk.
- La inferencia usa exclusivamente el modelo predeterminado.
- No se simulan embeddings.

### 12.9. Eliminación por archivo

**Entrada**

- Tres chunks: dos asociados a `a.txt` y uno a `ab.txt`.

**Operación**

1. Añadir los tres.
2. Ejecutar `delete_by_file(ruta_de_a_txt)`.
3. Contar ambos archivos.

**Resultados esperados**

- `a.txt` cuenta 0.
- `ab.txt` cuenta 1.
- No se eliminan rutas que solo compartan prefijo textual.

### 12.10. Conteo

**Operaciones**

1. Contar un archivo inexistente.
2. Añadir dos chunks para un archivo.
3. Volver a añadir el mismo ID.
4. Contar nuevamente.

**Resultados esperados**

- El primer conteo es 0.
- Después de insertar dos IDs distintos, el conteo es 2.
- Repetir un ID no crea un duplicado.

### 12.11. Filtrado por metadatos

**Entrada**

- Chunks con rutas que terminan en `.txt`, `.pdf` y `.md`.

**Operaciones**

1. Buscar con filtro `format = "txt"`.
2. Buscar con filtro `file_path` exacto para el PDF.
3. Buscar sin filtros.

**Resultados esperados**

- El primer resultado solo contiene chunks `.txt`.
- El segundo solo contiene la ruta PDF indicada.
- La búsqueda sin filtros puede contener los tres formatos.
- Las claves o extensiones no admitidas producen un error explícito, no un filtro vacío silencioso.

### 12.12. Independencia entre modelos

**Configuración**

- Nombre real de embeddings: `intfloat/multilingual-e5-small`.
- Dos identificadores de índice:
  - el nombre predeterminado;
  - un segundo nombre de almacenamiento usado solo para aislar colecciones, sin cargar otro modelo.

**Operación**

1. Generar embeddings con el modelo predeterminado.
2. Guardar un chunk en el primer índice.
3. Guardar otro chunk en el segundo índice.
4. Buscar, borrar y limpiar cada índice por separado.

**Resultados esperados**

- Cada índice solo ve su propio chunk.
- Limpiar uno no afecta al otro.
- Las colecciones siguen ubicadas bajo rutas distintas calculadas por `Config`.
- No se carga ni descarga otro modelo.

### 12.13. `clear()`

**Operación**

1. Añadir dos chunks.
2. Ejecutar `clear()`.
3. Contar y buscar.
4. Añadir un nuevo chunk.

**Resultados esperados**

- Después de `clear`, el conteo es 0 y la búsqueda no devuelve resultados.
- La colección sigue disponible.
- Un chunk nuevo puede almacenarse y recuperarse.
- El catálogo SQLite no se consulta ni se modifica.

### 12.14. Errores de validación

Se verificarán:

- un modelo vacío;
- un texto con tipo incorrecto;
- un embedding faltante en `add_chunks`;
- un embedding de dimensión inesperada;
- un valor no finito;
- una búsqueda con `top <= 0`;
- filtros desconocidos;
- fallo explícito de carga del modelo;
- fallo explícito de inferencia.

Los dos últimos casos podrán emplear sustitución controlada de la capa de biblioteca solo en pruebas unitarias de error. Ninguna prueba semántica utilizará vectores inventados.

### 12.15. Criterio conjunto

La etapa será aceptable cuando:

- las pruebas nuevas pasen con embeddings reales;
- las pruebas de regresión existentes continúen pasando;
- el modelo predeterminado entregue 384 dimensiones;
- no exista truncamiento silencioso;
- los vectores y colecciones persistan entre instancias;
- borrar o reconstruir una ruta/modelo no afecte a otros;
- los puntajes de búsqueda se mantengan en `[0, 1]` y ordenen de mayor a menor;
- ninguna prueba escriba en índices persistentes reales;
- `EmbeddingModel` no dependa de ChromaDB y `VectorStore` no dependa de Sentence Transformers;
- no se haya implementado sincronización o búsqueda final.

## 13. Dependencias entre pasos

```text
Decisiones de contrato aprobadas
              |
              v
      Dependencias y empaquetado
              |
     +--------+--------+
     v                 v
EmbeddingModel   TextChunker token-aware
     |                 |
     +--------+--------+
              v
         Chunks válidos
              |
              v
         VectorStore
              |
              v
    Pruebas reales y regresión
```

`VectorStore` depende de embeddings ya generados, no de `EmbeddingModel`. La validación token-aware depende del tokenizador accesible desde `EmbeddingModel` y del algoritmo de `TextChunker`. Las pruebas de persistencia requieren ambos componentes.

## 14. Riesgos, incompatibilidades y decisiones aprobadas

### Decisiones aprobadas

1. **Discriminación entre consulta y documento**
   - La firma especificada no contiene el modo.
   - Se utilizará `input_type="query"` en `encode` e `input_type="passage"` en `encode_batch`.
   - Solo se aceptarán `query` y `passage`.

2. **Responsabilidad de la subdivisión por tokens**
   - `encode_batch` no puede devolver chunks subdivididos y mantener la firma descrita.
   - `TextChunker.split` recibirá un callback opcional de conteo y mantendrá su comportamiento por caracteres cuando no se utilice.
   - Se conservarán contenido, overlap, metadatos e IDs deterministas, sin crear un coordinador nuevo.
   - La coordinación completa del procesamiento corresponderá posteriormente a `IndexSynchronizer`.

3. **Contratos de resultados**
   - `ChunkModel` no contiene score.
   - `search` devolverá `list[tuple[ChunkModel, float]]` sin añadir un modelo nuevo.
   - No se recuperarán embeddings completos cuando no sean necesarios.

4. **Conversión de puntajes**
   - Se utilizará `max(0, min(1, 1 - distancia))`.
   - Antes de convertir se exigirá que la distancia sea finita.
   - El puntaje no representa una probabilidad.

5. **Inyección de configuración**
   - Para reutilizar el patrón del catálogo y aislar pruebas se utilizará `VectorStore(model, config=None)`, con `Config()` predeterminado.
   - Esto amplía de forma compatible el constructor especificado.

6. **Filtros admitidos**
   - Se admitirán `file_path` exacto y formato, pudiendo combinarse.
   - El alcance por carpeta y profundidad corresponderá a `SemanticSearch`.

### Riesgos técnicos

- El modelo predeterminado puede no estar disponible localmente durante la primera ejecución; la caché no equivale a una ejecución sin descarga inicial.
- La primera carga puede consumir tiempo y almacenamiento significativos.
- La restricción de 512 tokens depende de cómo la biblioteca incluya prefijos y tokens especiales; las pruebas deberán medir la entrada exacta enviada.
- Cambiar la estrategia de normalización o de puntuación después de indexar puede cambiar rankings aunque se conserve la dimensión.
- Si un chunk se subdivide por tokens, cambian IDs, `chunk_index` y `chunk_count`; el futuro `IndexSynchronizer` debe reemplazar el conjunto completo del archivo.
- ChromaDB puede aplicar sus propias restricciones a metadatos; la adaptación no debe filtrarse a `ChunkModel`.
- Los tipos de NumPy no siempre son `float` de Python; `VectorStore` debe convertirlos antes de volver a validar o persistir.
- Un `clear()` y una escritura posterior deben recrear la métrica coseno; borrar solo documentos dejaría intacta la definición de colección pero no satisface la semántica de reconstrucción.
- La persistencia concurrente entre SQLite y ChromaDB no se resuelve con esta etapa.
- Recuperar primero `top` y filtrar después puede ocultar resultados dentro del alcance; la aplicación de filtros debe ocurrir dentro de la consulta ChromaDB o con una estrategia de sobre-recuperación aprobada.
- La similitud coseno es una métrica de orden, no una probabilidad; el plan prohíbe presentarla como tal.

## 15. Exclusiones explícitas

Este plan no autoriza:

- implementación de `IndexSynchronizer`;
- implementación de `SemanticSearch`;
- agrupación final por archivo;
- comandos o flags funcionales;
- sincronización entre SQLite y ChromaDB;
- locking de índice;
- servicios externos;
- otros modelos en pruebas;
- embeddings simulados en pruebas semánticas;
- truncamiento silencioso;
- acceso a ChromaDB fuera de `VectorStore`;
- uso de Sentence Transformers fuera de `EmbeddingModel`;
- duplicación del algoritmo de chunking;
- nuevos módulos de dominio o abstracciones no especificadas;
- cambios a la especificación, README o planes anteriores;
- instalación de dependencias, descarga de modelos o ejecución de pruebas durante esta planificación;
- modificación de archivos existentes distintos de los expresamente indicados y aprobados.

## 16. Condición para implementar

Las siguientes decisiones quedan aprobadas e incorporadas al plan:

- el modo `query`/`passage`;
- la estrategia token-aware;
- el tipo de retorno de `search`;
- la transformación de distancia a puntaje;
- los filtros iniciales;
- la inyección opcional de `Config`.

La implementación aún requiere una autorización explícita para comenzarla. Hasta recibirla, no se creará código Python, no se modificará otro archivo, no se instalarán dependencias, no se descargarán modelos y no se ejecutarán pruebas.
