# Plan 0013 — Publicación y validación de Semantic Search v0.0.1 en PyPI

## Estado

**Pendiente de revisión y aprobación. No implementado, no publicado, sin commits,
sin pushes y sin operaciones sobre PyPI.**

Este documento constituye una única unidad de trabajo completa. La aprobación
autoriza, como una sola secuencia, preparar el workflow, configurar su entorno
protegido, obtener la confirmación explícita del mantenedor, publicar y validar.
No autoriza publicaciones automáticas ante pushes ni cambios de código.

Prompt registrado:
[prompt-0013-pypi-publication.prompt.md](../.github/prompts/prompt-0013-pypi-publication.prompt.md)

## 1. Objetivo

Publicar la primera versión pública de Semantic Search en PyPI mediante GitHub
Actions y PyPI Trusted Publishing, sin guardar tokens permanentes, y verificar desde
un entorno Python limpio que un usuario puede instalar
`semantic-search-cli==0.0.1`, ejecutar la CLI, indexar documentos, buscar resultados
relevantes y reutilizar el índice persistente.

El resultado esperado es:

1. un workflow de publicación exclusivamente manual;
2. un GitHub environment `pypi` con aprobación explícita;
3. un Trusted Publisher de tipo GitHub asociado al repositorio y al workflow;
4. una publicación de exactamente los artefactos `0.0.1`;
5. validación posterior instalada exclusivamente desde PyPI;
6. evidencia verificable de artefactos, instalación, búsquedas y persistencia.

## 2. Estado actual

### 2.1 Resultado del Plan 0012

El Plan 0012 está considerado completado. El estado observado del repositorio
confirma:

- versión de distribución: `0.0.1`;
- nombre de distribución: `semantic-search-cli`;
- comando de consola: `semantic-search`;
- autor: Esteban Calabria;
- licencia MIT para código y documentación originales;
- README y CHANGELOG presentes;
- wheel y sdist construidos e inspeccionados durante la preparación;
- 244 pruebas aprobadas;
- instalación y búsqueda real validadas desde entornos limpios usando artefactos
  locales.

Las evidencias locales del Plan 0012 no cuentan como instalación desde PyPI para
los fines de este plan.

### 2.2 Configuración de empaquetado

`pyproject.toml` utiliza `setuptools.build_meta`, declara
`semantic-search-cli==0.0.1`, el punto de entrada `semantic-search = "app:main"`,
las dependencias de ejecución, los metadatos de autor/licencia y Python `>=3.11`.
No se prevén cambios en sus dependencias, nombre o versión durante este plan.

`MANIFEST.in` incluye README, LICENSE y CHANGELOG, y excluye `experiments/` y
`tests/`. La preparación actual no duplica dependencias de desarrollo en las
dependencias de ejecución.

### 2.3 GitHub Actions

El repositorio no contiene actualmente `.github/workflows/`. No existe una
convención de publicación automatizada que deba conservarse o ampliarse. Por ello,
se creará un único workflow dedicado, separado de cualquier CI futuro.

El repositorio usa actualmente `main` como rama principal. La referencia histórica
`v1.0.0.0-before-plan-0010` pertenece a un estado previo y no es una release de
PyPI.

### 2.4 PyPI

Durante la elaboración de este plan, la consulta oficial a
`https://pypi.org/pypi/semantic-search-cli/json` respondió 404. Por tanto, el
proyecto aún no existe en PyPI y corresponde usar un *pending publisher*.

Un pending publisher:

- no crea ni reserva el nombre hasta su primer uso;
- puede quedar invalidado si otra cuenta registra antes ese nombre;
- se convierte automáticamente en un publisher normal cuando publica por primera
  vez.

La disponibilidad debe comprobarse nuevamente en el momento inmediatamente
anterior a configurar y ejecutar la publicación.

### 2.5 Licencia de PyMuPDF

La cuestión pendiente de compatibilidad/licencia de PyMuPDF permanece documentada
en README y CHANGELOG. Este plan:

- no la investiga;
- no la resuelve;
- no reemplaza PyMuPDF;
- no presenta la licencia MIT del proyecto como licencia sustituta de las
  dependencias;
- no agrega una conclusión jurídica.

## 3. Alcance

### Incluido

- Crear y probar un workflow manual en `.github/workflows/publish-to-pypi.yml`.
- Construir wheel y sdist de `0.0.1` dentro del workflow.
- Validar metadatos, inventario esperado y consistencia de artefactos.
- Subir temporalmente los artefactos como artefactos internos de GitHub Actions.
- Configurar un environment GitHub `pypi` con aprobación requerida.
- Configurar el pending publisher de PyPI con OIDC.
- Conceder `id-token: write` únicamente al job de publicación.
- Obtener confirmación explícita antes de permitir el upload.
- Publicar exactamente `semantic-search-cli==0.0.1`.
- Registrar URL, nombres, tamaños, hashes e identificadores de los artefactos.
- Validar después desde un virtualenv limpio instalado desde PyPI.
- Ejecutar comandos informativos y búsquedas reales con documentos controlados.
- Verificar instalación, indexación, relevancia, persistencia y reutilización.
- Crear un informe con resultados reales, errores y limitaciones.

### Excluido

- Publicar automáticamente por `push`, pull request o cualquier cambio de código.
- Usar TestPyPI.
- Guardar tokens, contraseñas o credenciales de PyPI en el repositorio o en GitHub.
- Modificar R0, ranking, recuperación o agrupación.
- Modificar el modelo `intfloat/multilingual-e5-small`.
- Modificar chunking de 1.000 caracteres y overlap de 150.
- Agregar comandos, formatos, servicios o funcionalidades.
- Cambiar dependencias sin una justificación concreta aprobada.
- Modificar pruebas de aceptación.
- Ejecutar nuevos benchmarks.
- Incorporar datasets, modelos, embeddings, índices o datos privados.
- Crear o publicar una release social, LinkedIn o promoción pública.
- Reemplazar o investigar adicionalmente PyMuPDF.

## 4. Referencias relevantes

### Repositorio y especificación

- `.github/copilot-instructions.md`: método SDD, arquitectura, packaging, pruebas y
  control de alcance.
- `plan/plan-0012-pypi-preparation.md`: preparación completada de la versión.
- `pyproject.toml`: nombre, versión, metadatos, dependencias y punto de entrada.
- `README.md`, `LICENSE` y `CHANGELOG.md`: identidad, uso y limitaciones públicas.
- `MANIFEST.in`: exclusión de pruebas y experimentos de la distribución.
- RT-01 a RT-03: paquete Python, ejecución desde cualquier directorio y entry point.
- RT-04 a RT-11: CWD, rutas, almacenamiento centralizado, independencia y
  persistencia.
- RT-29: empaquetado Python y comando instalado mediante `console_scripts`.
- RF de CLI y ayuda relevantes a los comandos informativos ya aprobados.

### Documentación oficial vigente consultada

- PyPI Trusted Publishing:
  https://docs.pypi.org/trusted-publishers/
- Crear un proyecto con un publisher pendiente:
  https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/
- Usar un Trusted Publisher:
  https://docs.pypi.org/trusted-publishers/using-a-publisher/
- Añadir un publisher:
  https://docs.pypi.org/trusted-publishers/adding-a-publisher/
- Modelo de seguridad:
  https://docs.pypi.org/trusted-publishers/security-model/
- Guía PyPA para publicar desde GitHub Actions:
  https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/
- Environments y revisores requeridos en GitHub:
  https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments

La guía oficial de PyPI indica que `pypa/gh-action-pypi-publish@release/v1` usa
OIDC, requiere `id-token: write` y no necesita usuario, contraseña ni token en el
workflow. La versión actual de esa acción genera attestations PEP 740 para los
artefactos publicados.

## 5. Arquitectura de publicación

La publicación se dividirá por responsabilidad dentro de un único workflow, no en
planes independientes.

### 5.1 Disparador manual

El único disparador será `workflow_dispatch`. No habrá `push`, `pull_request`,
`release` ni disparadores por tags.

El formulario de ejecución tendrá:

- `version`, requerido, con valor exacto `0.0.1`;
- `confirm_publish`, booleano requerido, con valor inicial falso.

El workflow fallará antes de construir o publicar si:

- `version` no es `0.0.1`;
- la versión declarada en `pyproject.toml` no es `0.0.1`;
- `confirm_publish` no está confirmado;
- el ref seleccionado no pertenece a `main`.

La restricción a `main` se comprobará tanto en el workflow como en las deployment
rules del environment.

### 5.2 Job de preparación y construcción

Job propuesto: `build`.

Permisos:

- `contents: read`;
- no tendrá `id-token: write`.

Responsabilidades:

1. hacer checkout del commit seleccionado con `persist-credentials: false`;
2. configurar Python 3.11;
3. instalar temporalmente las herramientas de construcción y validación en el
   runner, sin modificar `pyproject.toml`;
4. confirmar la versión de `pyproject.toml`;
5. ejecutar la construcción con `python -m build`;
6. ejecutar `python -m twine check dist/*`;
7. comprobar que existen exactamente un wheel y un sdist;
8. comprobar que los nombres contienen exactamente la versión `0.0.1`;
9. calcular SHA-256 de ambos;
10. conservar los artefactos como un único `python-package-distributions` para los
    jobs siguientes.

El job de construcción no solicitará ni recibirá credenciales capaces de publicar.

### 5.3 Control de aprobación

Job propuesto: `publish-to-pypi`.

Condiciones:

- depende de `build`;
- sólo procede después de que la construcción y validación terminen correctamente;
- usa `environment: pypi`;
- queda detenido por el required reviewer del environment;
- requiere que el mantenedor revise el run, el commit, los artefactos, sus hashes y
  la versión;
- no continúa hasta que el revisor apruebe el deployment.

Esta aprobación del environment es el punto de confirmación inmediatamente anterior
a la subida. El click de `workflow_dispatch` con `confirm_publish=true` autoriza
construir; no sustituye la aprobación del environment que habilita el upload.

### 5.4 Job de publicación

`publish-to-pypi` tendrá únicamente lo necesario para:

1. descargar `python-package-distributions`;
2. publicar el contenido mediante
   `pypa/gh-action-pypi-publish@release/v1`.

Permisos del job:

- `id-token: write` para OIDC.

No se configurarán `username`, `password`, API token, `PYPI_TOKEN` ni secretos
equivalentes. GitHub emitirá un token OIDC de corta duración; PyPI lo intercambiará
por una credencial temporal. La acción generará y asociará las attestations
soportadas por el servicio.

El job tendrá como URL declarada:
`https://pypi.org/p/semantic-search-cli`.

### 5.5 Job de validación posterior

Job propuesto: `validate-from-pypi`.

Características:

- depende de que `publish-to-pypi` termine correctamente;
- no usa el `contents` del repositorio;
- no ejecuta checkout;
- no descarga el artefacto interno de construcción;
- no instala wheel o sdist locales;
- crea un virtualenv limpio bajo el directorio temporal del runner;
- instala únicamente desde PyPI con caché deshabilitada:
  `python -m pip install --index-url https://pypi.org/simple --no-cache-dir
  semantic-search-cli==0.0.1`;
- ejecuta las pruebas desde directorios temporales externos al repositorio;
- genera un resumen estructurado y un artefacto de evidencia.

Si PyPI todavía está propagando los metadatos tras la subida, el job esperará por
una ventana limitada y acotada. Si el paquete no aparece tras esa espera, fallará
con error explícito y no afirmará una instalación correcta.

## 6. Archivos y componentes involucrados

### Creación prevista

| Archivo | Propósito |
|---|---|
| `.github/workflows/publish-to-pypi.yml` | Workflow manual, construcción, approval gate, publicación y validación |
| `.github/publication-validation-0013.md` | Informe final basado en la ejecución real, sin datos privados |

El informe se crea después de disponer de resultados reales. No forma parte de los
artefactos Python publicados.

### Lectura y verificación, sin modificación prevista

| Archivo/componente | Verificación |
|---|---|
| `pyproject.toml` | nombre, `0.0.1`, entry point, Python, dependencias y metadatos |
| `MANIFEST.in` | exclusión de tests/experiments y presencia de documentación/licencia |
| `README.md` | nombre de distribución, uso y limitación PyMuPDF |
| `LICENSE` | licencia MIT del código original |
| `CHANGELOG.md` | contenido de `0.0.1` y limitaciones |
| `tests/test_packaging.py` | punto de entrada y contratos de metadatos existentes |
| `app.py`, `cli/`, configuración, catálogo, indexación y búsqueda | no se modifican; se verifican mediante instalación |
| `.github/copilot-instructions.md` | restricciones SDD y de distribución |
| `spec/Semantic Search.md` | comportamiento de instalación, rutas y persistencia |

Si la implementación requiere tocar código de aplicación, dependencias, pruebas de
aceptación o metadatos de `pyproject.toml`, se detendrá el trabajo y se informará
al mantenedor. Ese cambio sería una desviación material del Plan 0013.

## 7. Configuración requerida en GitHub

El mantenedor realizará manualmente las siguientes acciones antes de ejecutar la
publicación:

1. Ir a `Settings > Environments` del repositorio
   `estebancalabria/semantic-search`.
2. Crear el environment exacto `pypi`.
3. En `Required reviewers`, agregar a Esteban Calabria como revisor autorizado.
4. Confirmar que haya al menos una aprobación antes de que el job de publicación
   continúe.
5. En `Deployment branches and tags`, limitar el environment a la rama `main`.
6. Mantener bloqueado el bypass para proteger la revisión del deployment.
7. No crear secretos de PyPI ni API tokens.
8. Si no existe otro revisor independiente, no habilitar `Prevent self-review` para
   esta primera publicación desde un repositorio personal; hacerlo impediría que
   el único administrador aprobara su propio run.
9. Una vez creado el workflow, verificar que su nombre de archivo sea exactamente
   `publish-to-pypi.yml`, porque ese nombre formará parte de la identidad del
   Trusted Publisher.

El repository visibility y los permisos de environments deben permitir required
reviewers. Si GitHub no ofrece esa protección para el plan o tipo de repositorio,
la publicación quedará bloqueada hasta definir un repositorio/plan o mecanismo con
una aprobación equivalente.

## 8. Configuración requerida en PyPI

### 8.1 Configuración inicial recomendada

Como el proyecto no existe todavía, el mantenedor configurará un **pending
publisher**:

1. Iniciar sesión en la cuenta existente de PyPI.
2. Ir a `https://pypi.org/manage/account/publishing/`.
3. En la sección GitHub, elegir agregar un nuevo pending publisher.
4. Completar exactamente:

| Campo | Valor exacto |
|---|---|
| PyPI Project Name | `semantic-search-cli` |
| Owner | `estebancalabria` |
| Repository name | `semantic-search` |
| Workflow name | `publish-to-pypi.yml` |
| Environment name | `pypi` |

5. Confirmar que los cinco valores coinciden y guardar.
6. No ingresar ni generar API tokens.
7. No crear secretos `PYPI_API_TOKEN` en GitHub.
8. Verificar nuevamente, inmediatamente antes de publicar, que
   `semantic-search-cli` sigue sin existir.

`environment name` se configura como `pypi` para enlazar el publisher con el
approval gate de GitHub. Omitirlo reduciría la protección y no cumple este plan.

### 8.2 Qué ocurrirá en el primer uso

La primera ejecución aprobada del workflow:

1. presentará a PyPI un token OIDC vinculado a `estebancalabria/semantic-search`,
   `publish-to-pypi.yml` y el environment `pypi`;
2. hará coincidir ese token con el pending publisher;
3. creará el proyecto `semantic-search-cli`;
4. convertirá el pending publisher en un publisher normal.

Un pending publisher no reserva el nombre. Si otra persona crea
`semantic-search-cli` antes del primer upload, el gate de publicación fallará y el
trabajo quedará bloqueado sin reutilizar otro nombre no aprobado.

### 8.3 Si el proyecto ya existiera

Si el nombre aparece entre la configuración y la ejecución:

1. detener la publicación;
2. no registrar ni usar otro nombre;
3. revisar la propiedad del proyecto;
4. continuar sólo si pertenece al mantenedor y la configuración normal del
   publisher de ese proyecto coincide;
5. de lo contrario, reportar el bloqueo y solicitar una nueva decisión.

## 9. Procedimiento de publicación

### 9.1 Preparación

1. Aprobar explícitamente el Plan 0013.
2. Implementar el workflow sin modificar la aplicación ni sus dependencias.
3. Revisar el workflow: disparador, versión, permisos, environment y acción de
   publicación.
4. Llevar el workflow al estado de `main` de forma autorizada.
5. Crear/proteger el environment `pypi`.
6. Registrar el pending publisher en PyPI con los valores exactos de la sección 8.
7. Confirmar que el nombre sigue disponible.

### 9.2 Construcción y revisión

8. Abrir GitHub Actions > `Publish Python distribution to PyPI`.
9. Elegir `Run workflow`, confirmar la rama `main`, establecer `version=0.0.1` y
   marcar `confirm_publish=true`.
10. Permitir que `build` construya y valide el wheel y sdist.
11. Revisar el resumen y descargar, si es necesario para inspección humana, el artefacto
    interno de construcción.
12. Confirmar:
    - versión `0.0.1`;
    - nombre normalizado `semantic-search-cli`;
    - exactamente wheel y sdist;
    - `twine check` correcto;
    - hashes SHA-256;
    - commit de `main`;
    - ausencia de cambios no autorizados.

### 9.3 Confirmación final y publicación

13. En el deployment pendiente del environment `pypi`, aprobar explícitamente el
    job de publicación.
14. El job descarga únicamente los artefactos construidos en la misma ejecución.
15. PyPI intercambia OIDC por una credencial temporal.
16. `pypa/gh-action-pypi-publish` sube wheel y sdist.
17. No se repite el upload ni se vuelve a construir dentro del job de publicación.
18. Si PyPI rechaza la subida, detenerse, conservar logs sanitizados y diagnosticar
    la causa. No introducir tokens permanentes como workaround.

PyPI no permite reemplazar archivos ya publicados con el mismo nombre. Por ello,
la aprobación del environment es irreversible respecto de `0.0.1`; si la ejecución
publica parcialmente, no se debe improvisar una segunda versión ni borrar evidencia.

### 9.4 Validación automática

19. `validate-from-pypi` espera a que el índice sirva la versión.
20. Crea un virtualenv independiente, sin `--system-site-packages`.
21. Instala `semantic-search-cli==0.0.1` desde el índice público y registra la
    versión resuelta.
22. Ejecuta las comprobaciones descritas en la sección 10.
23. Sube el informe técnico como artefacto del run y lo muestra en el job summary.
24. Después de revisar la evidencia, copiar únicamente resultados reales y
    sanitizados a `.github/publication-validation-0013.md`.

## 10. Validación posterior desde PyPI

### 10.1 Aislamiento

La validación será válida únicamente si:

- se ejecuta sin checkout del repositorio;
- el virtualenv es nuevo;
- no hay instalación editable;
- no se usan archivos `dist/` locales;
- `pip` usa `https://pypi.org/simple`;
- `--no-cache-dir` impide reutilizar una instalación descargada anteriormente;
- el CWD está bajo un directorio temporal del runner;
- el ejecutable pertenece al virtualenv nuevo;
- no existe `direct_url.json` señalando un checkout o wheel local;
- `python -c` confirma que el package metadata corresponde a
  `semantic-search-cli 0.0.1`;
- `python -m pip check` termina sin conflictos.

La ausencia de checkout y de editable en el job es evidencia más directa que su
simple presencia en un `pip freeze`; por ello ambas condiciones quedarán registradas.

### 10.2 Comandos informativos

Desde un CWD externo al repositorio:

1. `semantic-search --version`
   - código 0;
   - salida exacta compatible con `0.0.1`.
2. `semantic-search about`
   - código 0;
   - nombre, versión, autor, repositorio, formatos, modelo y licencia.
3. `semantic-search --help`
   - código 0;
   - todas las opciones existentes.
4. `semantic-search`
   - código 0;
   - información de identidad y referencia a ayuda;
   - sin indexación, descarga de modelo ni creación de almacenamiento.

Ninguno de estos pasos reemplaza una prueba funcional.

### 10.3 Corpus de validación

Se crearán en una carpeta temporal, fuera de checkout, tres documentos reales de
texto con contenido controlado y no privado, por ejemplo:

- `seguridad.txt`: autenticación multifactor y protección de cuentas;
- `redes.md`: routers, conmutadores y encaminamiento;
- `modelado.txt`: bases de datos relacionales y consultas.

Estos archivos:

- no son un dataset experimental;
- no se distribuyen;
- no se versionan como corpus;
- existen únicamente durante el run;
- permiten fijar una expectativa de relevancia antes de observar los resultados.

La expectativa se define independientemente:

- consulta `protección de cuentas` debe situar `seguridad.txt` como documento
  relevante;
- consulta sobre `encaminamiento de paquetes` debe situar `redes.md` como relevante.

No se ajustará la expectativa después de ver los scores.

### 10.4 Primera búsqueda e indexación

Desde la carpeta temporal:

1. ejecutar una búsqueda sobre los documentos con el modelo predeterminado;
2. exigir que la sincronización termine sin fallos;
3. verificar que los tres archivos admitidos quedan indexados;
4. verificar que el documento esperado aparece entre los resultados relevantes;
5. confirmar que se produjeron fragmentos y metadata válidos;
6. comprobar que el almacenamiento se creó en la ubicación central de usuario y no
   dentro de la carpeta con documentos;
7. comprobar que los documentos originales no fueron modificados ni eliminados.

### 10.5 Persistencia y reutilización

En una nueva invocación:

1. ejecutar el mismo tipo de búsqueda desde un directorio diferente;
2. usar `--path` absoluto o relativo hacia el corpus temporal;
3. comprobar que los documentos sin cambios no se reindexan;
4. observar el progreso/diagnóstico equivalente a `Sin cambios` o counters que
   indiquen cero archivos reindexados;
5. ejecutar otra búsqueda con `--fast`;
6. exigir que `--fast` recupere resultados del índice persistido sin sincronización;
7. confirmar que la ubicación de persistencia es la misma entre procesos;
8. confirmar relevancia equivalente sin regenerar embeddings de contenido estable.

### 10.6 Dependencias

Después de instalar:

1. ejecutar `python -m pip check`;
2. registrar versión de Python, SO y arquitectura;
3. registrar `pip` y las dependencias resueltas pertinentes;
4. verificar que la instalación no depende de `PYTHONPATH`, checkout, editable o
   extras de desarrollo;
5. confirmar que pytest, build, herramientas de benchmark y demás utilidades de
   desarrollo no fueron instaladas como requisitos de ejecución por el paquete.

`pytest` puede existir fuera del virtualenv del runner; sólo el entorno activo
cuenta como evidencia y se registrará el inventario de ese entorno.

## 11. Evidencia e informe

Se generará `.github/publication-validation-0013.md` con información obtenida de la
ejecución real:

- plan y workflow utilizados;
- commit exacto de `main`;
- GitHub Actions run ID y URL;
- fecha y hora de publicación;
- versión publicada;
- URL del proyecto:
  `https://pypi.org/project/semantic-search-cli/`;
- URL de versión:
  `https://pypi.org/project/semantic-search-cli/0.0.1/`;
- para cada artefacto:
  - nombre;
  - tamaño;
  - URL del archivo;
  - SHA-256 publicado por PyPI;
  - digests adicionales disponibles;
  - identificador/attestation mostrado por PyPI cuando esté disponible;
- coincidencia de hashes entre el job de construcción y PyPI;
- entorno: sistema operativo, Python, pip y arquitectura;
- comando exacto de instalación;
- confirmación del índice público utilizado;
- código y salida sanitizada de comandos informativos;
- comandos de búsqueda;
- resultados esperados y observados;
- evidencia de indexación;
- evidencia de cero cambios/reutilización;
- evidencia de `--fast`;
- ubicación abstracta o relativa del almacenamiento, sin revelar rutas privadas;
- resultado de `pip check`;
- errores, advertencias, retardos de propagación y limitaciones;
- conclusión explícita: aprobado, fallido o bloqueado.

El informe no incluirá tokens OIDC, tokens temporales, credenciales, documentos
privados, índices, embeddings, cachés ni logs voluminosos.

No se reutilizarán resultados del Plan 0012 ni se modificará el informe para
presentarlos como prueba de instalación pública.

## 12. Pasos ordenados de implementación

1. Registrar el prompt 0013.
2. Obtener aprobación explícita del plan.
3. Crear el workflow manual y separar los jobs de construcción, publicación y
   validación.
4. Implementar validaciones tempranas de versión, confirmación y ref.
5. Añadir construcción, `twine check`, inventario y hashes.
6. Configurar el job protegido con `environment: pypi`.
7. Limitar `id-token: write` únicamente al job de publicación.
8. Añadir la validación aislada posterior desde PyPI, sin checkout ni artefacto
   local.
9. Llevar los cambios a `main` de forma autorizada.
10. Configurar manualmente el environment GitHub.
11. Configurar manualmente el pending publisher PyPI.
12. Confirmar disponibilidad del nombre y valores exactos.
13. Ejecutar manualmente el workflow con confirmación explícita.
14. Revisar y aprobar el environment deployment.
15. Verificar creación del proyecto y publicación de los dos artefactos.
16. Ejecutar la validación de usuario común.
17. Consultar PyPI para capturar metadatos, URLs, digests y attestations.
18. Crear `.github/publication-validation-0013.md` con resultados reales.
19. Informar éxito, fallos, limitaciones o bloqueos; no iniciar otro plan.

Todos los pasos forman una sola secuencia aprobable. Los jobs separados son
controles técnicos dentro de esa secuencia, no autorizaciones de desarrollo
independientes.

## 13. Criterios de aceptación

El Plan 0013 se considera completado únicamente cuando:

1. el workflow sólo tiene `workflow_dispatch`;
2. un push a `main` no inicia publicación;
3. la ejecución exige versión `0.0.1` y confirmación explícita;
4. el build pasa sin modificar `pyproject.toml`, algoritmo, modelo, chunking ni
   dependencias;
5. sólo se producen un wheel y un sdist de `0.0.1`;
6. `twine check` acepta ambos;
7. el job de publicación tiene `id-token: write` y el build no;
8. sólo el job protegido puede contactar PyPI con OIDC;
9. no existe token permanente ni secreto de PyPI;
10. el pending publisher usa owner, repo, workflow y environment exactos;
11. el environment requiere aprobación y restringe la publicación a `main`;
12. PyPI crea/publica `semantic-search-cli` versión `0.0.1`;
13. los dos archivos están visibles en la página de la versión;
14. los hashes del informe coinciden con los digests publicados por PyPI;
15. la instalación desde PyPI sucede en virtualenv nuevo, sin checkout, editable o
    wheel local;
16. `pip check` no encuentra errores;
17. `--version`, `about`, `--help` y la invocación sin parámetros terminan con
    código 0;
18. la primera búsqueda real indexa documentos fuera del repositorio y devuelve el
    documento esperado;
19. los documentos originales permanecen intactos;
20. no se crea SQLite o ChromaDB dentro de la carpeta de documentos;
21. una segunda búsqueda recupera el índice y no vuelve a indexar contenido sin
    cambios;
22. `--fast` recupera resultados sin sincronizar;
23. el entorno instalado no depende accidentalmente del repositorio o de extras de
    desarrollo;
24. existe un informe con evidencia real y trazable;
25. la cuestión de PyMuPDF permanece documentada como limitación;
26. no hay release social ni publicación en LinkedIn;
27. un fallo posterior no se oculta ni se presenta como validación exitosa.

Si `0.0.1` se publica pero alguna validación posterior falla, la versión se
considerará publicada con validación fallida, no como un Plan 0013 aprobado.

## 14. Riesgos y limitaciones

1. **Nombre no reservado.** El pending publisher no reserva `semantic-search-cli`;
   otra cuenta podría registrarlo antes del primer uso.
2. **Inmutabilidad de PyPI.** Un archivo publicado para una versión no puede
   reemplazarse. La revisión previa a la aprobación es obligatoria.
3. **Publicación parcial o total.** Si una subida falla después de publicar un
   artefacto, corregir metadatos y volver a subir la misma versión puede no ser
   posible.
4. **Propagación del índice.** La instalación inmediata puede observar el índice
   antes de propagar la versión. Se usará un retry acotado; no se confundirá esa
   espera con una instalación local.
5. **Primera descarga del modelo.** La validación real requiere red para descargar
   `intfloat/multilingual-e5-small` si no está en caché del runner.
6. **Volumen de dependencias.** ChromaDB, Torch y Sentence Transformers hacen que la
   instalación y búsqueda sean más lentas que los comandos informativos.
7. **Environment no disponible.** Si GitHub no permite required reviewers para el
   tipo de repositorio, el gate queda bloqueado hasta disponer de esa capacidad.
8. **Aprobación personal.** En un repositorio personal con un único mantenedor,
   `Prevent self-review` puede impedir completar la primera publicación y debe
   evitarse salvo que exista otro revisor.
9. **Cambios en el workflow.** Quien pueda modificar el workflow puede cambiar la
   identidad autorizada; las modificaciones futuras deben revisarse como cambios
   de seguridad.
10. **Scope de PyPI OIDC.** OIDC elimina tokens permanentes, pero el workflow sigue
    siendo una superficie sensible. El job de publicación se mantiene mínimo.
11. **Licencia PyMuPDF.** La limitación heredada permanece y puede afectar usos o
    redistribuciones comerciales; no se afirma compatibilidad jurídica.
12. **Versión Alpha.** `0.0.1` no promete estabilidad de API.
13. **Scores semánticos.** El criterio de relevancia se basa en el documento
    correcto, no en exigir una puntuación fija sensible al entorno o versión de
    dependencias.
14. **Evidencia temporal de GitHub.** Los artefactos internos tienen retención
    limitada; el informe final en el repositorio debe conservar la evidencia
    esencial sanitizada.

## 15. Entregables

1. Workflow manual `.github/workflows/publish-to-pypi.yml`.
2. Environment GitHub `pypi` protegido y documentado.
3. Pending publisher PyPI configurado para `semantic-search-cli`.
4. Wheel y sdist `0.0.1` publicados.
5. Attestations asociadas cuando las genere la acción oficial.
6. Evidencia de instalación exclusivamente desde PyPI.
7. Evidencia de CLI, indexación, búsqueda, persistencia y `--fast`.
8. Informe `.github/publication-validation-0013.md`.
9. Registro final del estado: éxito, bloqueo o validación fallida.
10. Ninguna publicación automática, token permanente ni promoción social.

## 16. Exclusión explícita de implementación

Este plan no crea todavía el workflow, no configura GitHub ni PyPI, no modifica el
repositorio de aplicación, no ejecuta publicaciones, no realiza commits ni pushes y
no crea releases.

La implementación sólo puede comenzar después de que el mantenedor revise y apruebe
este documento de forma explícita. Si durante la ejecución aparece una necesidad de
cambiar código, dependencias, modelo, chunking, ranking o pruebas de aceptación, el
trabajo se detendrá y solicitará una revisión del plan.
