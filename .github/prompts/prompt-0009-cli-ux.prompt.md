Vamos a preparar el **Plan 0009 — Mejoras de experiencia de usuario de la CLI de Semantic Search**.

Los Planes 0001 a 0008 ya fueron implementados y validados técnicamente. Durante las pruebas manuales con documentos PDF identificamos problemas de presentación y falta de información sobre el progreso de las operaciones.

El objetivo es mejorar la experiencia de uso antes de continuar las pruebas manuales y preparar la futura publicación en PyPI.

## 1. Preparación

Antes de planificar:

1. Leé completamente `.github/copilot-instructions.md`.
2. Leé `spec/Semantic Search.md`.
3. Revisá los Planes 0007 y 0008.
4. Inspeccioná `cli/commands.py`, `cli/output.py`, `config.py`, `pyproject.toml` y los componentes necesarios para conocer los contratos reales.
5. Revisá las pruebas existentes.
6. Utilizá las skills del proyecto correspondientes a planificación.

Respetá la arquitectura y los contratos implementados.

## 2. Objetivo

Diseñar mejoras de presentación, información y seguimiento de operaciones de la CLI, sin modificar el funcionamiento de la búsqueda semántica.

### A. Opción `--version`

Incorporar una opción que muestre:

- Nombre de la aplicación: **Semantic Search**.
- Versión de la aplicación: **1.0.0.0**.
- Versión de SQLite utilizada por Python.
- Versión instalada de ChromaDB.
- Ruta efectiva de almacenamiento de SQLite.
- Ruta efectiva de almacenamiento de ChromaDB.

El nombre **SEMANTIC SEARCH** debe aparecer visualmente destacado, con letras grandes y una presentación profesional en la terminal.

La información debe obtenerse de la configuración y del entorno reales. No inventar rutas ni versiones.

`--version` debe funcionar sin proporcionar una consulta y finalizar sin iniciar indexación, búsqueda ni carga del modelo de embeddings.

### B. Progreso visible de indexación

La aplicación debe informar, por defecto:

- Inicio de la sincronización.
- Cantidad de archivos detectados.
- Archivo que está procesando.
- Avance de la operación mediante una barra de progreso.
- Cantidad de archivos procesados respecto del total.
- Archivos nuevos, modificados, sin cambios, omitidos y fallidos.
- Finalización de la sincronización.
- Inicio de la búsqueda semántica.

El progreso debe actualizarse durante la operación, no solamente al finalizar.

No debe alterar la sincronización incremental ni provocar procesamiento adicional de documentos.

### C. Resultados simplificados

La salida predeterminada debe mostrar únicamente:

- Número de resultado.
- Nombre del archivo.
- Ruta completa.
- Puntaje de similitud.

Presentar los resultados de forma clara, compacta y visualmente agradable.

No mostrar todos los fragmentos recuperados por defecto.

### D. Opción `--verbose`

Agregar una opción para obtener información adicional sobre la ejecución:

- Extracción de documentos.
- Generación de chunks.
- Generación de embeddings.
- Actualización del índice.
- Tiempos de las operaciones.
- Información útil para diagnosticar problemas.

Evitar información técnica innecesaria o trazas internas por defecto.

### E. Opción `--show-chunks`

Agregar una opción independiente de `--verbose` para mostrar:

- Fragmentos recuperados.
- Página, diapositiva o sección de origen.
- Puntaje de cada fragmento.

Mantener la agrupación por documento y el orden de relevancia.

`--verbose` y `--show-chunks` deben poder utilizarse de manera independiente o combinada.

### F. Presentación de consola

Proponer una presentación profesional y consistente para:

- Encabezados.
- Resultados.
- Progreso.
- Advertencias.
- Errores.
- Resúmenes.

Evaluar las capacidades de Rich, ya utilizado por Typer, antes de proponer nuevas dependencias.

Evitar que las advertencias y barras de carga de bibliotecas externas interfieran innecesariamente con la presentación.

Conservar información importante sobre errores reales.

## 3. Restricciones

- Esta etapa es exclusivamente de planificación.
- No implementar código.
- No agregar ni modificar pruebas todavía.
- No instalar dependencias.
- No ejecutar pruebas.
- No modificar la especificación.
- No cambiar el modelo de embeddings.
- No modificar ranking, chunking, persistencia ni sincronización.
- No alterar los contratos públicos de los componentes de negocio.
- No publicar en PyPI.
- No realizar commits ni pushes.
- No incorporar funcionalidades ajenas a las mejoras de CLI solicitadas.

## 4. Entregable

Crear `plan/plan-0009-cli-ux.md`, siguiendo las convenciones de los planes anteriores.

El documento debe incluir:

1. Objetivo y alcance.
2. Estado actual de la implementación.
3. Diseño propuesto para cada mejora.
4. Archivos y componentes involucrados.
5. Estrategia de implementación.
6. Escenarios de prueba y regresión.
7. Compatibilidad con las opciones existentes.
8. Riesgos y limitaciones.
9. Decisiones que requieran aprobación antes de implementar.
10. Criterios de aceptación.

Prestá especial atención a cómo obtener progreso real de indexación sin romper la separación de responsabilidades entre CLI e `IndexSynchronizer`.

Si alguna mejora requiere extender un contrato público existente, identificá exactamente cuál y presentá alternativas antes de decidir.

**No implementes el Plan 0009 todavía.**

Al finalizar, presentá un resumen del diseño, las decisiones pendientes y los riesgos identificados para que podamos revisar y aprobar el plan antes de implementarlo.
