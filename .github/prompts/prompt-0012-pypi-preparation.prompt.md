Quiero que elabores el **Plan 0012 — Preparación de Semantic Search v0.0.1 para PyPI**.

## Contexto

El proyecto Semantic Search ya cuenta con una implementación funcional, pruebas de aceptación y benchmarks de recuperación semántica.

El Plan 0011 está finalizado. Sus resultados no justificaron modificar el algoritmo de ranking de producción, por lo que conservaremos R0 para la primera versión.

Ahora queremos preparar una primera versión pública, instalable y documentada.

**Versión objetivo: 0.0.1**

Repositorio:

https://github.com/estebancalabria/semantic-search

Autor:

**Esteban Calabria**

## 1. Preparación

Antes de elaborar el plan:

1. Leé `.github/copilot-instructions.md`.
2. Revisá la arquitectura actual.
3. Revisá `pyproject.toml`.
4. Revisá la implementación de la CLI.
5. Revisá el README existente.
6. Revisá las pruebas automatizadas.
7. Revisá las convenciones de los planes anteriores.

No propongas reconstruir funcionalidades que ya existen.

## 2. Versionado

Planificá establecer `0.0.1` como versión inicial.

Utilizá una única fuente de verdad para el número de versión, preferentemente `pyproject.toml`, respetando el sistema de empaquetado existente.

La versión debe ser consistente entre:

- Metadatos del paquete.
- `semantic-search --version`.
- `semantic-search about`.

No mantener números de versión duplicados manualmente.

## 3. Información del programa

Planificá incorporar:

### semantic-search about

Debe mostrar:

- Nombre: Semantic Search.
- Versión: 0.0.1.
- Descripción breve.
- Autor: Esteban Calabria.
- Repositorio: https://github.com/estebancalabria/semantic-search
- Formatos admitidos.
- Modelo predeterminado.
- Licencia.

### semantic-search --version

Debe mostrar la versión instalada.

### semantic-search sin parámetros

Debe mostrar:

- Nombre del programa.
- Versión.
- Descripción breve.
- Autor.
- Indicación para utilizar `semantic-search --help`.

No debe iniciar una búsqueda ni cargar el modelo de embeddings.

### semantic-search --help

Debe conservar la ayuda completa de los comandos y parámetros existentes.

## 4. Metadatos para PyPI

Revisá y completá los metadatos necesarios en `pyproject.toml`.

Valores propuestos:

- Nombre del paquete: `semantic-search`, sujeto a disponibilidad.
- Versión: `0.0.1`.
- Autor: `Esteban Calabria`.
- Descripción: `Local semantic document search from the command line`.
- Repositorio: https://github.com/estebancalabria/semantic-search
- Documentación: README del repositorio.
- Issues: https://github.com/estebancalabria/semantic-search/issues
- Estado: Alpha.
- Interfaz: Console / CLI.

Revisá también:

- Versión mínima de Python.
- Dependencias.
- Clasificadores de PyPI.
- Punto de entrada `semantic-search`.
- Configuración de construcción del paquete.

No inventes direcciones de correo electrónico ni datos personales.

## 5. Licencia

Evaluá la adopción de MIT como licencia del proyecto.

Revisá las licencias de las dependencias y distinguí claramente el código de producción de los datasets experimentales.

La licencia del proyecto no debe interpretarse como autorización para redistribuir documentos de terceros.

Documentá cualquier incompatibilidad encontrada.

## 6. Documentación

Planificá actualizar `README.md` para reflejar las funcionalidades realmente implementadas.

Debe incluir:

1. Descripción del proyecto.
2. Características principales.
3. Requisitos.
4. Instalación desde PyPI.
5. Ejemplos reales de uso.
6. Comandos y parámetros.
7. Formatos admitidos.
8. Funcionamiento de la indexación local.
9. Modelo predeterminado.
10. Limitaciones conocidas.
11. Autor.
12. Licencia.
13. Enlaces al repositorio.

Incorporá una identificación breve:

**Developed by Esteban Calabria, Microsoft Certified Trainer (MCT).**

No presentar funcionalidades futuras como si estuvieran implementadas.

Planificá también crear `CHANGELOG.md` con la versión 0.0.1.

## 7. Preparación del paquete

Verificá que la distribución incluya todos los módulos necesarios para ejecutar Semantic Search.

Planificá validar:

- Construcción del wheel.
- Construcción de la distribución fuente.
- Metadatos del paquete.
- Dependencias declaradas.
- Punto de entrada de consola.
- Instalación en un entorno Python limpio.
- Ejecución desde un directorio diferente al repositorio.
- Funcionamiento de `about`, `--version` y `--help`.
- Búsqueda e indexación de documentos reales.

No incorporar al paquete:

- Corpus experimentales.
- Índices SQLite/ChromaDB.
- Embeddings generados.
- Cachés.
- Resultados de benchmarks.
- Archivos temporales.
- Documentos privados.

## 8. Alcance y restricciones

Este plan debe constituir **una única unidad de trabajo completa**.

No lo dividas en etapas que requieran autorizaciones independientes.

No incluir:

- Nuevos experimentos de ranking.
- Cambios en R0.
- Nuevos modelos predeterminados.
- Cambios de chunking.
- Búsqueda híbrida.
- Generación mediante LLM.
- Funcionalidades nuevas ajenas a la preparación de la versión.
- Modificaciones de las pruebas de aceptación existentes.

**No publicar todavía en PyPI.**

Tampoco realizar commits, pushes ni crear releases durante esta tarea de planificación.

## 9. Validación posterior a la publicación

Documentá como actividad futura, fuera del alcance del Plan 0012, el siguiente objetivo:

Una vez preparado y aprobado el paquete:

1. Publicar la versión 0.0.1 en PyPI.
2. Instalarla desde PyPI en un entorno limpio, sin utilizar el repositorio local.
3. Ejecutar los comandos informativos.
4. Indexar documentos reales.
5. Ejecutar búsquedas semánticas.
6. Verificar persistencia y reutilización del índice.
7. Confirmar que la instalación funciona como la de un usuario común.

La publicación en LinkedIn se realizará únicamente después de validar satisfactoriamente la instalación pública.

## 10. Entregable

Creá únicamente el documento del Plan 0012 siguiendo las convenciones del repositorio.

El plan debe incluir:

- Objetivo.
- Alcance.
- Estado actual.
- Cambios necesarios.
- Archivos involucrados.
- Criterios de aceptación.
- Pruebas requeridas.
- Riesgos y limitaciones.
- Entregables.

Al finalizar:

1. Indicá dónde quedó creado el plan.
2. Resumí los cambios previstos.
3. Identificá cualquier problema de empaquetado existente.
4. Informá las decisiones pendientes.
5. Confirmá que no se implementó ni publicó nada.

**Quiero revisar el Plan 0012 antes de autorizar su implementación.**
