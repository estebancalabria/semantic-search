# Plan 0001 — Fundamentos del proyecto

## Estado

**Implementado y validado técnicamente por Plan 0008.** El cierre definitivo del proyecto permanece pendiente de la prueba manual posterior y de la conformidad del usuario.

Prompt registrado: [prompt-0001-foundation.prompt.md](../.github/prompts/prompt-0001-foundation.prompt.md)

## 1. Objetivo

Preparar una base Python instalable y verificable para Semantic Search, con:

- empaquetado mediante `pyproject.toml`;
- comando de consola `semantic-search` disponible desde cualquier directorio;
- configuración centralizada en `Config`;
- acceso encapsulado y seguro al sistema de archivos mediante `FileSystem`;
- estructura mínima de paquetes y punto de entrada;
- sin implementar procesamiento documental, embeddings, catálogo SQLite, ChromaDB, sincronización ni búsqueda semántica.

## 2. Alcance

### Incluido

1. Configuración de los metadatos, dependencias, paquetes, versión mínima de Python y punto de entrada del proyecto mediante `pyproject.toml`.
2. Registro del ejecutable `semantic-search` mediante el mecanismo de consola de Python.
3. Implementación futura de `config.py` y `Config` con:
   - modelo predeterminado `intfloat/multilingual-e5-small`;
   - `chunk_size = 1000`;
   - `chunk_overlap = 150`;
   - raíz de almacenamiento persistente;
   - ruta de almacenamiento específica por modelo;
   - tamaño máximo de documento;
   - cantidad predeterminada de resultados `5`.
4. Implementación futura de `file_system.py` y `FileSystem` con:
   - resolución de rutas relativas contra el directorio de trabajo actual;
   - normalización de rutas absolutas;
   - recorrido por directorio con filtros de extensión y profundidad;
   - metadatos básicos;
   - hash de contenido calculado sin cargar el archivo completo en memoria;
   - comprobación de existencia;
   - prevención de ciclos y duplicados producidos por enlaces simbólicos;
   - exclusión futura de almacenamiento y caché internos cuando dichos directorios entren en el alcance.
5. Preparación de los paquetes Python mínimos necesarios para que el código instalado sea importable.
6. Punto de entrada mínimo que delegue a `cli/` sin incorporar lógica de negocio en `app.py`.
7. Pruebas unitarias y de empaquetado para los componentes creados en esta etapa.
8. Uso exclusivo de un entorno virtual `.venv/` para desarrollo, dependencias y pruebas.

### Fuera de alcance

- Procesamiento o extracción de PDF, DOCX, PPTX, Markdown o TXT.
- Limpieza o división de texto, generación de chunks o validación de tokens.
- Carga de modelos y generación de embeddings.
- Catálogo SQLite, historial de sincronizaciones o modelos de datos.
- ChromaDB o almacenamiento vectorial.
- `IndexSynchronizer` y detección incremental de cambios.
- `SemanticSearch`, ranking o presentación de resultados.
- Implementación de los flags funcionales, salvo la mínima inicialización de la CLI y su ayuda requerida para verificar la instalación.
- Descarga o caché de modelos de embeddings.
- Ejecución de las cinco pruebas de integración definidas en la especificación, que dependen de componentes posteriores.
- PyInstaller o cualquier ejecutable independiente.
- OCR, GUI, búsqueda híbrida, servicios externos o monitoreo en segundo plano.

## 3. Referencias relevantes de la especificación

Las referencias corresponden a [spec/Semantic Search.md](../spec/Semantic%20Search.md).

| Área | Referencias |
|---|---|
| Ejecución como paquete y consola | RT-01, RT-02, RT-03, RT-29, RT-30 |
| Directorio de trabajo y normalización | RT-04, RT-05, RT-06 |
| Enlaces simbólicos | RT-07 |
| Almacenamiento persistente | RT-08, RT-09, RT-11, RT-22, RT-23 |
| Independencia entre modelos | RT-10 |
| Conservación de documentos originales | RT-24 |
| Configuración centralizada | RT-25 |
| Encapsulación del sistema de archivos | RNF-05, RNF-06, RT-26 |
| Tolerancia ante accesos fallidos | RF-18, RT-21 |
| Exclusión segura de eliminaciones | RF-19, RT-16 |
| Valores iniciales de embeddings y chunking | RT-10, “Especificación técnica: Modelo de embeddings y estrategia de chunking”, sección 8 |
| Ayuda de CLI | RF-21 |
| Uso de pytest | “Especificación de pruebas automatizadas”, secciones 1 y 7 |

## 4. Archivos y componentes involucrados

### Se crearán durante una implementación aprobada

- `pyproject.toml`
  - metadatos PEP 621;
  - versión mínima de Python 3.11;
  - `typer` como dependencia inicial de ejecución;
  - dependencia de desarrollo `pytest`;
  - descubrimiento explícito de paquetes;
  - `semantic-search = app:main`.
- `.gitignore`
  - exclusión de `.venv/`;
  - no se modificarán ni mezclarán reglas no relacionadas.
- `app.py`
  - función `main()`;
  - importación y delegación a la CLI;
  - sin lógica de negocio ni acceso directo a PyMuPDF, sentence-transformers, SQLite o ChromaDB.
- `config.py`
  - clase `Config`;
  - valores predeterminados y resolución de almacenamiento;
  - validaciones mínimas de sus entradas.
- `file_system.py`
  - clase `FileSystem`;
  - operaciones públicas definidas en la especificación y normalización de rutas.
- `cli/__init__.py`
  - convierte `cli` en paquete importable.
- `cli/commands.py`
  - construcción mínima de la aplicación Typer y delegación desde `app.py`;
  - no implementará los comandos de sincronización o búsqueda.
- `tests/test_config.py`
- `tests/test_file_system.py`
- `tests/test_packaging.py`
- `tests/conftest.py`, solo si la compartición de fixtures temporales evita duplicación.

### Archivos existentes que no se modificarán

- `.github/copilot-instructions.md`
- `spec/Semantic Search.md`
- `README.md`

La implementación no creará módulos correspondientes a document processing, embeddings, modelos, catálogo, sincronización, búsqueda o vector store.

## 5. Decisiones técnicas propuestas

### 5.1. Empaquetado explícito

Se utilizará `setuptools` como backend de compilación y se declararán explícitamente los módulos raíz `app`, `config` y `file_system`, además del paquete `cli`.

Motivo: la estructura especificada ubica varios módulos en la raíz y no dentro de un paquete `semantic_search/`. El descubrimiento automático podría importar accidentalmente carpetas no relacionadas o no incluir módulos raíz; una declaración explícita conserva la arquitectura documentada.

El equivalente PEP 621 de `console_scripts` será:

```toml
[project.scripts]
semantic-search = "app:main"
```

### 5.2. Dependencias

En esta etapa, `typer` será la única dependencia específica necesaria en ejecución.

`pytest` se declarará como dependencia opcional de desarrollo. Se incorporarán ChromaDB, Sentence Transformers y las bibliotecas de procesamiento documental cuando se implementen los componentes que las requieran:

- `chromadb`;
- `sentence-transformers`;
- `pymupdf`;
- `python-docx`;
- `python-pptx`;
- `markdown-it-py`.

`tqdm` y `charset-normalizer` permanecerán fuera del conjunto inicial porque la especificación los marca como opcionales y esta etapa no los requiere.

Se utilizarán restricciones de versiones compatibles con Python 3.11 y versiones superiores. Durante la implementación se verificarán las restricciones efectivamente utilizadas y su resolución conjunta antes de considerarlas aprobadas para el código.

### 5.3. `Config`

Se propone que `Config` sea la única fuente de estos valores:

| Propiedad | Valor o regla |
|---|---|
| Modelo predeterminado | `intfloat/multilingual-e5-small` |
| Chunk size | `1000` caracteres |
| Chunk overlap | `150` caracteres |
| Top predeterminado | `5` documentos |
| Formatos admitidos | `.pdf`, `.docx`, `.pptx`, `.md`, `.txt` |
| Máximo de archivo | `100 MB` |
| Almacenamiento base | Directorio persistente del usuario |
| Almacenamiento por modelo | Subdirectorio seguro y determinista bajo la raíz base |

`get_storage_path(model)` no utilizará el directorio de instalación, el directorio de trabajo ni el paquete instalado. Las ubicaciones base aprobadas son:

- Windows: `%LOCALAPPDATA%\semantic-search\`;
- Linux: `$XDG_DATA_HOME/semantic-search/`, o `~/.local/share/semantic-search/` cuando `$XDG_DATA_HOME` no esté definido;
- macOS: `~/Library/Application Support/semantic-search/`.

La sanitización del nombre del modelo debe impedir separadores, secuencias `..` o caracteres no válidos en el sistema operativo, y dos nombres distintos no deben producir la misma ruta. `Config` calculará rutas, pero no iniciará SQLite, ChromaDB ni cachés de modelos.

### 5.4. `FileSystem`

`FileSystem` mantendrá el contrato público de:

- `list_files(path, recursive, max_depth, extensions)`
- `get_file_info(path)`
- `calculate_hash(path)`
- `exists(path)`

Las decisiones de implementación propuestas son:

- capturar el directorio de trabajo en el momento de resolver una ruta relativa, no la ubicación del módulo;
- devolver rutas absolutas, normalizadas y canónicas;
- comparar extensiones sin distinguir mayúsculas;
- aceptar extensiones con o sin punto al ingresar al componente y compararlas de forma uniforme;
- considerar el directorio raíz como profundidad `0`;
- cuando `max_depth` esté presente, usarlo como límite efectivo aunque `recursive` sea falso;
- calcular SHA-256 por bloques;
- no modificar, crear, mover ni eliminar documentos;
- no cargar archivos completos en memoria.

En esta primera versión no se seguirán enlaces simbólicos de archivos ni directorios. Esta política evita ciclos y duplicar la identidad de archivos entre diferentes representaciones de ruta.

`FileSystem` no ejecutará consultas SQL ni operaciones ChromaDB.

### 5.5. Resultado de recorrido

La especificación exige continuar cuando un archivo individual es inaccesible y no tratar errores de recorrido como eliminaciones. El contrato actual describe que `list_files` “devuelve los archivos”, pero no define cómo comunicar:

- errores de acceso;
- directorios no examinados;
- interrupciones;
- si el recorrido fue completo.

`list_files` devolverá un resultado estructurado con:

- lista de archivos encontrados;
- lista de errores asociados a rutas;
- indicador de recorrido completo.

Este contrato permite que `IndexSynchronizer` evite eliminar registros después de una exploración incompleta en una etapa futura.

### 5.6. Versión de Python

La versión mínima soportada será Python 3.11. El entorno de desarrollo podrá usar Python 3.11 o una versión compatible superior.

### 5.7. Entorno virtual de desarrollo

El desarrollo se realizará mediante un entorno virtual ubicado en `.venv/`, dentro de la raíz del proyecto:

- el entorno se creará con Python 3.11 o una versión compatible superior;
- `.venv/` se incorporará a `.gitignore`;
- las dependencias del proyecto y de desarrollo se instalarán exclusivamente dentro de `.venv/`;
- las pruebas se ejecutarán con el intérprete Python de `.venv/`;
- no se instalarán dependencias en el entorno global de Python;
- la instalación final del comando `semantic-search` continuará disponible mediante `pyproject.toml` y será independiente del entorno virtual usado durante el desarrollo.

`pyproject.toml` no contendrá rutas absolutas ni referencias específicas a `.venv/`; este entorno es un mecanismo de desarrollo, no una dependencia del paquete instalado.

## 6. Secuencia de implementación propuesta

La secuencia siguiente solo se ejecutará después de la aprobación explícita.

### Paso 1: Aplicar las decisiones aprobadas

1. Confirmar Python 3.11 como versión mínima.
2. Confirmar `100 MB` como tamaño máximo de archivo.
3. Confirmar el resultado estructurado de `list_files`.
4. Confirmar que no se seguirán enlaces simbólicos.
5. Confirmar las ubicaciones persistentes aprobadas para Windows, Linux y macOS.
6. Confirmar `setuptools`, módulos raíz explícitos y dependencias limitadas a las necesidades de esta etapa.

### Paso 2: Preparar el entorno de desarrollo

1. Incorporar `.venv/` a `.gitignore`.
2. Crear `.venv/` mediante Python 3.11 o una versión compatible superior.
3. Instalar dentro de `.venv/` las dependencias declaradas para ejecución y desarrollo.
4. No realizar instalaciones en el entorno global.

### Paso 3: Crear el empaquetado

1. Crear `pyproject.toml` con `setuptools`, metadatos, `requires-python = ">=3.11"`, Typer, extra de desarrollo con pytest y punto de entrada.
2. Declarar explícitamente los módulos raíz y paquetes distribuidos.
3. Crear la estructura `cli/` necesaria para que la entrada de consola sea importable.
4. Mantener `app.py` como delegador mínimo.

### Paso 4: Implementar `Config`

1. Incorporar los valores definidos por la especificación.
2. Añadir las validaciones necesarias para `chunk_size`, `chunk_overlap`, resultados y tamaño máximo.
3. Resolver la raíz de almacenamiento de forma independiente del directorio de trabajo y de instalación.
4. Derivar una ruta segura, estable y exclusiva para cada modelo.
5. No crear bases de datos ni acceder a librerías de embeddings o almacenamiento.

### Paso 5: Implementar `FileSystem`

1. Implementar resolución y normalización de rutas.
2. Implementar filtros de extensión y profundidad.
3. Aplicar la política aprobada para enlaces simbólicos.
4. Implementar metadatos y SHA-256 por bloques.
5. Implementar el reporte de errores e integridad del recorrido aprobado.
6. Excluir almacenamiento y caché internos si coinciden con el alcance examinado.

### Paso 6: Conectar el punto de entrada mínimo

1. Registrar la función `main()` que delegue a `cli.commands`.
2. Proporcionar ayuda de Typer sin ejecutar búsqueda, indexación o descarga de modelos.
3. Confirmar que el comando instalado puede invocarse desde un directorio distinto del repositorio.

### Paso 7: Añadir y ejecutar pruebas focalizadas

1. Probar valores y validaciones de `Config`.
2. Probar resolución de rutas, formatos, profundidad, metadatos y hash.
3. Probar el contrato de errores y completitud del recorrido.
4. Probar el comando instalado desde un directorio temporal externo.
5. Ejecutar todas las pruebas con el intérprete Python de `.venv/`.
6. Ejecutar solo el conjunto necesario para esta etapa; no ejecutar ni simular todavía las pruebas semánticas de etapas posteriores.
7. Verificar por separado que el paquete instalado puede ejecutar `semantic-search` fuera del repositorio, sin requerir activar el entorno virtual de desarrollo.

## 7. Pruebas y criterios de aceptación

### Empaquetado

- Una instalación editable resuelve el paquete sin depender de la ubicación actual.
- Existe exactamente una entrada `semantic-search` apuntando a `app:main`.
- `semantic-search --help` finaliza correctamente desde el repositorio y desde un directorio temporal externo.
- La CLI mínima no importa ni inicializa componentes de embeddings, documentos, SQLite o ChromaDB.
- El paquete requiere Python 3.11 o superior.
- Las dependencias de esta etapa contienen Typer como dependencia de ejecución y no incorporan todavía ChromaDB, Sentence Transformers ni bibliotecas documentales.
- Las restricciones de versiones declaradas se resuelven y verifican correctamente con Python 3.11.
- `.venv/` está ignorado por Git.
- Las pruebas se ejecutan con el intérprete de `.venv/` y no requieren instalaciones globales.
- El comando instalado no depende de `.venv/` ni de la ruta del repositorio para ejecutarse desde otro directorio.

### Configuración

- Los valores predeterminados son:
  - modelo `intfloat/multilingual-e5-small`;
  - chunk size `1000`;
  - overlap `150`;
  - top `5`;
  - máximo de archivo `100 MB`.
- `0 <= chunk_overlap < chunk_size`.
- Cambiar el directorio de trabajo no cambia la raíz de almacenamiento persistente.
- En Windows, la ruta base se deriva de `%LOCALAPPDATA%\semantic-search`.
- En Linux, la ruta base usa `$XDG_DATA_HOME/semantic-search/` o el fallback `~/.local/share/semantic-search/`.
- En macOS, la ruta base es `~/Library/Application Support/semantic-search/`.
- Modelos distintos producen rutas de almacenamiento distintas, estables y seguras.
- Reinstalar o importar el paquete no enlaza el almacenamiento con la ubicación de instalación.

### Sistema de archivos

- Una ruta relativa se resuelve respecto del directorio de trabajo y no respecto de `file_system.py`.
- Las rutas devueltas son absolutas y normalizadas.
- Funcionan rutas con espacios, acentos, `ñ`, mayúsculas, distintas extensiones admitidas y rutas del sistema operativo.
- El filtro no distingue mayúsculas para las extensiones.
- Sin `recursive`, solo se examina la raíz.
- Con `recursive`, se examinan sus descendientes.
- `max_depth` se impone aunque no se use `recursive`, y el valor `0` limita el recorrido a la raíz.
- `get_file_info` devuelve, como mínimo, ruta normalizada, extensión, tamaño y fecha de modificación.
- `calculate_hash` produce el SHA-256 del contenido.
- Los archivos binarios se leen de forma incremental y no se cargan completos.
- No se siguen enlaces simbólicos de archivos ni directorios, evitando ciclos y duplicados.
- El resultado estructurado incluye archivos, errores y el estado de completitud.
- Un recorrido incompleto se marca explícitamente.
- Un error de acceso individual queda representado y no se confunde con ausencia o eliminación.
- La operación no modifica documentos originales.
- Los directorios internos de almacenamiento y caché se excluyen cuando pertenecen al alcance.

### Criterio conjunto de la etapa

La etapa se considera completa cuando todas las pruebas nuevas pasan, el comando instalado se ejecuta fuera del repositorio y no se creó ni modificó código de componentes excluidos.

## 8. Dependencias entre pasos

```text
Decisiones técnicas aprobadas
        |
        v
Entorno virtual .venv
        |
        v
Empaquetado mínimo
        |
        v
Config --------------
        |             \
        v              v
FileSystem          CLI mínima
        \             /
         v           v
      Pruebas de aceptación
```

La prueba de empaquetado depende de `app.py` y de `cli.commands`. `FileSystem` depende de `Config` para excluir almacenamiento interno. Las pruebas dependen del intérprete y las dependencias instaladas en `.venv/`, pero el paquete y el comando final no dependen de ese entorno concreto. Ningún componente de esta etapa debe depender de procesamiento documental, embeddings, catálogo, sincronización o búsqueda.

## 9. Riesgos, inconsistencias y decisiones pendientes

### Decisiones incorporadas

1. **Tamaño máximo de archivo**
   - Se fija en `100 MB`.

2. **Versión mínima de Python**
   - Se fija en Python 3.11.

3. **Contrato de `list_files`**
   - Se devuelve un resultado estructurado con archivos, errores e indicador de completitud.

4. **Política de enlaces simbólicos**
   - No se siguen enlaces simbólicos de archivos ni directorios.

5. **Almacenamiento en otros sistemas operativos**
   - Windows usa `%LOCALAPPDATA%\semantic-search\`.
   - Linux usa `$XDG_DATA_HOME/semantic-search/` o `~/.local/share/semantic-search/`.
   - macOS usa `~/Library/Application Support/semantic-search/`.

6. **Empaquetado**
   - Se utiliza `setuptools`, con módulos raíz y paquetes declarados explícitamente.

7. **Dependencias**
   - Esta etapa declara Typer para ejecución y pytest para desarrollo.
   - Las dependencias de vectores, embeddings y documentos se incorporarán junto con sus componentes.

8. **Entorno virtual**
   - El desarrollo y las pruebas utilizan `.venv/`, ignorado por Git, sin instalaciones globales.

### No bloqueantes, pero a registrar en la implementación

- La especificación permite SHA-256 o BLAKE2b; se propone SHA-256 por su aceptación explícita y longitud de 64 caracteres.
- Las restricciones concretas de versiones deberán verificarse durante la implementación con Python 3.11.
- `console_scripts` se expondrá mediante `[project.scripts]`, que es la forma declarativa del estándar de empaquetado actual.
- El nombre de modelo contiene `/`; su conversión a directorio no debe provocar anidamiento arbitrario ni traversal.
- La semántica de errores de permisos del recorrido debe quedar estable antes de implementar `IndexSynchronizer`.
- Las pruebas exactas del documento cubren etapas posteriores; la fundación necesita pruebas unitarias propias sin sustituir ni alterar esa batería.

## 10. Aprobación para implementar

El solicitante incorporó y aprobó las decisiones técnicas relativas a Python, límite de archivo, recorrido estructurado, enlaces simbólicos, almacenamiento, empaquetado, dependencias y entorno virtual.

El plan completo permanece **pendiente de aprobación para iniciar la implementación**.

No se creará `.venv/`, no se instalarán dependencias y no se ejecutarán pruebas hasta recibir esa autorización.
