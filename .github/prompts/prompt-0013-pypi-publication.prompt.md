Quiero que elabores el **Plan 0013 — Publicación y validación de Semantic Search v0.0.1 en PyPI**.

## Contexto

El Plan 0012 está completado.

El proyecto Semantic Search ya cuenta con:

- Versión `0.0.1`.
- Distribución Python `semantic-search-cli`.
- Comando de consola `semantic-search`.
- Metadatos de autor: Esteban Calabria.
- Licencia MIT para el código original.
- README y CHANGELOG.
- Wheel y sdist construidos correctamente.
- 244 pruebas automatizadas aprobadas.
- Instalación y búsqueda real validadas desde entornos Python limpios.

Repositorio:

https://github.com/estebancalabria/semantic-search

Ya dispongo de una cuenta en PyPI.

El objetivo ahora es publicar la primera versión y comprobar que cualquier usuario pueda instalarla y utilizarla.

## 1. Preparación

Antes de elaborar el plan:

1. Leé `.github/copilot-instructions.md`.
2. Revisá el Plan 0012.
3. Revisá `pyproject.toml`.
4. Revisá README, LICENSE y CHANGELOG.
5. Revisá la configuración de GitHub Actions existente.
6. Revisá las convenciones de publicación del repositorio.
7. Consultá la documentación oficial vigente de PyPI sobre Trusted Publishing.

No dupliques funcionalidades existentes.

## 2. Publicación mediante Trusted Publishing

Planificá utilizar GitHub Actions y PyPI Trusted Publishing.

El objetivo es evitar almacenar tokens permanentes de PyPI.

El plan debe contemplar:

- Configuración del workflow de publicación.
- Permisos mínimos necesarios.
- Autenticación mediante OpenID Connect.
- Configuración del Trusted Publisher en mi cuenta de PyPI.
- Construcción del wheel y sdist.
- Validación de los artefactos.
- Publicación de la versión `0.0.1`.

Documentá exactamente qué configuración debo realizar manualmente en PyPI.

No inventes credenciales ni solicites contraseñas o tokens en archivos del repositorio.

## 3. Control de publicación

La publicación debe ser una operación explícita.

No quiero que un push ordinario a `main` publique automáticamente una nueva versión.

Preferentemente, utilizá un workflow con ejecución manual mediante GitHub Actions.

El plan debe establecer un punto de confirmación antes de publicar.

No autorices publicaciones automáticas por cambios de código.

## 4. Validación posterior a la publicación

Después de publicar en PyPI, debemos probar el paquete como lo haría un usuario común.

La validación debe realizarse desde un entorno Python limpio, fuera del repositorio y sin instalación editable.

Instalar desde PyPI:

`semantic-search-cli==0.0.1`

Verificar:

1. Instalación correcta de dependencias.
2. `semantic-search --version`.
3. `semantic-search about`.
4. `semantic-search --help`.
5. `semantic-search` sin parámetros.
6. Primera búsqueda con documentos reales.
7. Indexación correcta.
8. Resultados relevantes.
9. Persistencia del índice.
10. Reutilización del índice en búsquedas posteriores.
11. Funcionamiento desde un directorio diferente al repositorio.
12. Ausencia de dependencias accidentales del entorno de desarrollo.

La prueba debe instalar la distribución publicada desde PyPI, no un wheel local.

## 5. Evidencia de validación

El plan debe contemplar un informe que registre:

- Versión publicada.
- URL del proyecto en PyPI.
- Identificadores de los artefactos publicados.
- Entorno de prueba.
- Resultado de instalación.
- Comandos ejecutados.
- Resultados de las búsquedas.
- Errores o limitaciones encontrados.

No presentar una prueba local como si fuera una instalación desde PyPI.

## 6. Restricciones

- No modificar el algoritmo R0.
- No modificar el modelo predeterminado.
- No cambiar el chunking.
- No agregar funcionalidades nuevas.
- No ejecutar nuevos benchmarks.
- No modificar pruebas de aceptación.
- No incorporar datasets experimentales a la distribución.
- No publicar modelos, embeddings, índices ni datos privados.
- No crear una publicación automática ante cada push.
- No publicar en LinkedIn.
- No cambiar dependencias sin una justificación concreta.

La cuestión pendiente de licencia de PyMuPDF debe permanecer documentada. No incluir en este plan un reemplazo de la biblioteca ni una investigación adicional sobre ella.

## 7. Alcance del Plan 0013

El plan debe constituir una única unidad de trabajo completa.

No dividirlo en múltiples planes ni etapas de desarrollo independientes.

Debe contemplar toda la secuencia:

1. Preparar la publicación.
2. Configurar Trusted Publishing.
3. Obtener mi autorización explícita.
4. Publicar en PyPI.
5. Instalar desde PyPI.
6. Ejecutar las pruebas como usuario común.
7. Documentar los resultados.

## 8. Entregable de esta solicitud

**Por ahora, creá únicamente el documento del Plan 0013.**

El documento debe incluir:

- Objetivo.
- Estado actual.
- Alcance.
- Arquitectura de publicación.
- Archivos involucrados.
- Configuración requerida en GitHub.
- Configuración requerida en PyPI.
- Procedimiento de publicación.
- Validación posterior.
- Criterios de aceptación.
- Riesgos y limitaciones.
- Entregables.

Al finalizar:

1. Indicá dónde quedó creado el plan.
2. Resumí el procedimiento de publicación.
3. Identificá las acciones manuales que deberé realizar.
4. Informá cualquier bloqueo técnico detectado.
5. Confirmá que no se publicó nada.

**No implementes todavía el workflow, no realices commits ni pushes y no publiques en PyPI. Quiero revisar el plan antes de autorizar su ejecución.**
