Vamos a comenzar la primera etapa de desarrollo del proyecto Semantic Search, siguiendo el flujo de Spec-Driven Development definido en `.github/copilot-instructions.md`.

## Objetivo

Planificar la implementación de los fundamentos del proyecto, sin generar código todavía.

## Alcance

La planificación debe contemplar:

1. **Empaquetado Python**

- Configuración de `pyproject.toml`.
- Declaración de dependencias.
- Registro del comando `semantic-search` mediante `console_scripts`.
- Instalación del paquete para poder ejecutar el comando desde cualquier directorio.
2. **Configuración**

- Implementación de `config.py` y la clase `Config`.
- Modelo de embeddings predeterminado.
- Tamaño de chunk y overlap.
- Ubicación del almacenamiento persistente.
- Tamaño máximo permitido para documentos.
3. **Sistema de archivos**

- Implementación de `file_system.py` y la clase `FileSystem`.
- Recorrido de directorios.
- Filtrado por extensión y profundidad.
- Obtención de metadatos de archivos.
- Cálculo de hashes.
- Normalización y resolución de rutas.
4. **Estructura inicial**

- Preparación de la estructura de paquetes Python necesaria para la instalación.
- Definición del punto de entrada mínimo de la aplicación.
- Sin implementar todavía procesamiento documental, embeddings, catálogo, sincronización ni búsqueda semántica.

## Instrucciones

1. Leé completamente `.github/copilot-instructions.md` y la especificación disponible en `spec/`.
2. Registrá esta solicitud en `.github/prompts/prompt-0001-foundation.prompt.md`, conservando el texto original.
3. Analizá los requerimientos funcionales y técnicos relacionados con esta etapa.
4. Identificá dependencias, riesgos e inconsistencias que deban resolverse antes de implementar.
5. Generá el plan de implementación en `plan/plan-0001-foundation.md`.

El plan debe incluir:

- Objetivo y alcance.
- Referencias a los requerimientos de la especificación.
- Archivos involucrados.
- Decisiones técnicas propuestas.
- Secuencia de implementación.
- Pruebas y criterios de aceptación.
- Riesgos y cuestiones pendientes.
- Exclusiones explícitas.

## Restricciones

- No generes código Python.
- No implementes funcionalidades.
- No instales dependencias.
- No ejecutes pruebas.
- No modifiques la especificación ni el README.
- No crees archivos adicionales a los dos documentos solicitados.
- No avances a la implementación.

Cuando termines, presentá un resumen del plan y señalá las decisiones que requieren mi aprobación.

Esperá mi autorización antes de implementar.
