Vamos a comenzar la segunda etapa del proyecto Semantic Search, siguiendo el flujo de Spec-Driven Development definido en `.github/copilot-instructions.md`.

## Objetivo

Planificar la implementación de los modelos de datos y del catálogo SQLite, respetando la arquitectura definida y los componentes implementados durante el Plan 0001.

## Alcance

### 1. Modelos de datos

Planificar la implementación de las clases definidas en `models/`:

- `FileModel`
- `ChunkModel`
- `MetadataModel`

Respetar sus atributos, métodos y validaciones establecidos en la especificación.

### 2. Catálogo SQLite

Planificar la implementación de los componentes definidos en `catalog/`:

- `FileCatalog`
- `ScanRegistry`
- `IndexMetadata`
- `SyncHistory`
- `DatabaseConnection`

Contemplar:

- Creación de las tablas `files`, `meta`, `runs` y `seen`.
- Implementación del DDL definido en la especificación.
- Restricciones de integridad.
- Persistencia de archivos y estados.
- Registro de sincronizaciones.
- Configuración independiente por modelo de embeddings.
- Administración de conexiones y transacciones.
- Conservación de la tabla temporal `seen` durante una sincronización.

### 3. Integración con componentes existentes

- Reutilizar `Config` y `FileSystem` implementados en el Plan 0001.
- Mantener encapsulado el acceso a SQLite.
- Evitar que los consumidores deban conocer conexiones, rutas físicas de bases de datos o detalles internos de persistencia.
- No modificar los contratos existentes sin identificar previamente una incompatibilidad.

### 4. Pruebas

Planificar pruebas automatizadas con `pytest` para verificar:

- Creación de tablas y restricciones del DDL.
- Persistencia y recuperación de objetos `FileModel`.
- Validación de estados `ok`, `skipped` y `error`.
- Actualización de metadatos.
- Registro de sincronizaciones.
- Detección de archivos eliminados dentro de un alcance.
- Conservación de la tabla temporal durante una sincronización.
- Independencia de catálogos entre modelos.
- Manejo de transacciones y errores.

Las pruebas deben utilizar bases SQLite temporales y no modificar datos persistentes del usuario.

## Instrucciones

1. Leé completamente `.github/copilot-instructions.md` y `spec/Semantic Search.md`.
2. Revisá los componentes existentes y los resultados del Plan 0001.
3. Registrá esta solicitud en `.github/prompts/prompt-0002-models-catalog.prompt.md`, conservando el texto original.
4. Analizá los requerimientos y contratos correspondientes.
5. Identificá inconsistencias, dependencias y decisiones técnicas pendientes.
6. Generá `plan/plan-0002-models-catalog.md`.

El plan debe incluir:

- Objetivo y alcance.
- Referencias a la especificación.
- Archivos y clases involucrados.
- Estrategia de implementación.
- Secuencia de trabajo.
- Pruebas y criterios de aceptación.
- Riesgos y decisiones pendientes.
- Exclusiones explícitas.

## Restricciones

- No generes código Python.
- No implementes funcionalidades.
- No instales dependencias.
- No ejecutes pruebas.
- No modifiques archivos existentes.
- No modifiques la especificación ni el README.
- No avances a la implementación.

Creá únicamente los dos documentos solicitados.

Al finalizar, presentá un resumen del plan e identificá las decisiones que requieren mi aprobación.

Esperá mi autorización antes de implementar.
