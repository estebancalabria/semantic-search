# **Semantic Search**

## **Especificación funcional**

### **1\. Descripción general**

**Semantic Search** es una aplicación de línea de comandos (CLI) desarrollada en Python que permite buscar documentos almacenados en el sistema de archivos mediante técnicas de búsqueda semántica.

A diferencia de una búsqueda tradicional, que identifica documentos por la presencia de palabras o expresiones específicas, Semantic Search utiliza modelos de embeddings para encontrar contenido relacionado con el significado de una consulta.

Esto permite localizar información relevante incluso cuando los documentos no contienen exactamente las mismas palabras utilizadas por el usuario.

La aplicación funciona localmente, procesa documentos de diferentes formatos y mantiene un índice vectorial persistente para realizar búsquedas eficientes sin necesidad de volver a procesar todos los archivos en cada ejecución.

El usuario interactúa con el sistema mediante el comando `semantic-search`, proporcionando una consulta en lenguaje natural y, opcionalmente, parámetros para controlar el alcance, los formatos, el modelo de embeddings y la cantidad de resultados.

### **2\. Objetivo general**

Desarrollar una herramienta de búsqueda semántica local que permita encontrar documentos relevantes dentro de una carpeta del sistema de archivos, utilizando modelos de embeddings y un índice vectorial persistente.

La herramienta debe ser sencilla de utilizar, eficiente en el procesamiento de documentos y capaz de mantener su índice actualizado automáticamente.

### **3\. Objetivos específicos**

* Permitir búsquedas en lenguaje natural sobre documentos almacenados localmente.  
* Recuperar documentos por similitud semántica, sin depender exclusivamente de coincidencias literales.  
* Admitir diferentes formatos de documentos mediante mecanismos de extracción específicos.  
* Procesar el contenido textual y dividirlo en fragmentos adecuados para generar embeddings.  
* Conservar información sobre el origen de cada fragmento, incluyendo página o diapositiva cuando corresponda.  
* Mantener un índice vectorial persistente que pueda reutilizarse entre ejecuciones.  
* Implementar sincronización incremental para procesar únicamente documentos nuevos o modificados.  
* Detectar documentos eliminados y actualizar el índice cuando corresponda.  
* Permitir utilizar diferentes modelos de embeddings, manteniendo sus índices independientes.  
* Ofrecer opciones para limitar el alcance de las búsquedas por carpeta, profundidad y formato.  
* Presentar los documentos encontrados ordenados por relevancia, incluyendo sus fragmentos más similares.  
* Encapsular los detalles de almacenamiento, procesamiento y acceso al sistema de archivos para facilitar el mantenimiento y la evolución de la aplicación.

### **4\. Alcance funcional**

La aplicación permite buscar información dentro de documentos ubicados en una carpeta del sistema de archivos.

Por defecto, utiliza el directorio actual, aunque el usuario puede indicar otra ubicación.

El sistema puede recorrer únicamente la carpeta seleccionada o incluir subcarpetas, respetando los límites de profundidad configurados.

#### **4.1. Formatos admitidos**

La primera versión contempla los siguientes formatos:

* **PDF (.pdf):** documentos PDF con texto extraíble.  
* **Word (.docx):** documentos de Microsoft Word.  
* **PowerPoint (.pptx):** presentaciones de Microsoft PowerPoint.  
* **Markdown (.md):** documentos de texto con sintaxis Markdown.  
* **Texto plano (.txt):** archivos de texto sin formato.

Los formatos pueden procesarse individualmente o combinarse en una misma búsqueda.

#### **4.2. Procesamiento de documentos**

Cada documento se procesa mediante las siguientes etapas:

1. Identificación del formato.  
2. Extracción del contenido textual.  
3. Limpieza y normalización del texto.  
4. División del contenido en fragmentos o chunks.  
5. Aplicación de solapamiento entre fragmentos consecutivos.  
6. Generación de embeddings.  
7. Almacenamiento de los fragmentos, vectores y metadatos en el índice.

El procesamiento debe conservar las referencias necesarias para identificar el documento original y la ubicación del contenido recuperado.

#### **4.3. Búsqueda semántica**

El usuario proporciona una consulta en lenguaje natural.

La aplicación genera un embedding de esa consulta y lo compara con los embeddings almacenados en el índice vectorial.

Los fragmentos recuperados se agrupan por documento, de manera que el resultado final presenta archivos relevantes y no simplemente una lista independiente de fragmentos.

Cada resultado incluye:

* Ruta del documento.  
* Puntaje de similitud.  
* Fragmentos relevantes encontrados.  
* Número de página o diapositiva, cuando corresponda.

Los documentos se presentan ordenados de mayor a menor relevancia.

### **5\. Requerimientos funcionales**

#### **RF-01. Ejecución desde línea de comandos**

La aplicación debe permitir ejecutar búsquedas mediante el comando `semantic-search`, seguido de una consulta textual.

La consulta es obligatoria para realizar una búsqueda.

#### **RF-02. Búsqueda por significado**

El sistema debe utilizar embeddings para comparar semánticamente la consulta con el contenido de los documentos indexados.

La recuperación no debe depender exclusivamente de coincidencias exactas de palabras.

#### **RF-03. Selección del directorio**

El sistema debe buscar por defecto en el directorio actual.

Debe permitir especificar otro directorio mediante `--path`.

#### **RF-04. Recorrido de subcarpetas**

El sistema debe permitir incluir subcarpetas mediante `--recursive`.

También debe permitir limitar la profundidad del recorrido mediante `--max-depth`.

Cuando se especifica `--max-depth`, este parámetro tiene prioridad sobre `--recursive`.

#### **RF-05. Filtrado por formato**

El sistema debe permitir limitar la búsqueda a uno o varios formatos mediante `--type`.

Cuando no se especifica este parámetro, deben considerarse todos los formatos admitidos.

#### **RF-06. Selección del modelo de embeddings**

El sistema debe permitir seleccionar el modelo de embeddings mediante `--model`.

Cuando no se especifica, debe utilizarse el modelo predeterminado.

Cada modelo debe mantener su propio almacenamiento vectorial y catálogo de archivos.

#### **RF-07. Indexación automática**

Antes de ejecutar una búsqueda, el sistema debe sincronizar automáticamente el índice correspondiente al modelo seleccionado.

La sincronización debe respetar el alcance y los formatos solicitados.

#### **RF-08. Sincronización incremental**

El sistema debe identificar documentos nuevos, modificados y eliminados.

Los documentos que no cambiaron desde su última indexación no deben procesarse nuevamente.

La detección de cambios debe utilizar información del archivo, como tamaño y fecha de modificación, y verificar su contenido mediante un hash cuando corresponda.

#### **RF-09. Detección de contenido sin cambios**

Cuando un archivo presenta cambios en sus atributos de modificación, pero conserva exactamente el mismo contenido, el sistema debe actualizar sus datos de seguimiento sin regenerar los embeddings.

#### **RF-10. Procesamiento por fragmentos**

Los documentos deben dividirse en chunks utilizando un tamaño configurable.

El sistema debe permitir establecer un solapamiento entre fragmentos consecutivos para reducir la pérdida de contexto.

El tamaño y el overlap deben mantenerse consistentes dentro de un mismo índice.

#### **RF-11. Persistencia del índice**

Los embeddings y metadatos deben almacenarse de forma persistente.

La aplicación debe poder reutilizar el índice entre ejecuciones sin reconstruirlo innecesariamente.

#### **RF-12. Reconstrucción del índice**

El sistema debe permitir reconstruir el índice mediante `--reindex`.

También debe detectar cambios en la configuración de chunking que requieran una reconstrucción.

La reconstrucción debe mantener la coherencia entre el catálogo de archivos y el almacenamiento vectorial.

#### **RF-13. Búsqueda sin sincronización**

El parámetro `--fast` debe permitir realizar una búsqueda utilizando exclusivamente el índice existente.

En este modo, el sistema no debe recorrer archivos ni verificar modificaciones.

#### **RF-14. Filtrado por similitud**

El sistema debe permitir establecer un puntaje mínimo mediante `--min-score`.

Los resultados por debajo de ese valor deben descartarse.

El valor admitido debe encontrarse entre 0 y 1\.

#### **RF-15. Cantidad máxima de resultados**

El sistema debe permitir establecer mediante `--top` la cantidad máxima de documentos que se muestran.

El valor predeterminado debe ser 5\.

Este límite se aplica a documentos, no a chunks individuales.

#### **RF-16. Presentación de resultados**

La aplicación debe mostrar los documentos ordenados por similitud semántica.

Para cada documento debe presentar su ruta, puntaje y fragmentos relevantes.

Cuando la información esté disponible, debe indicar la página o diapositiva de origen.

#### **RF-17. Manejo de documentos sin texto**

El sistema debe identificar documentos vacíos, sin texto extraíble o cuyo contenido no resulte legible.

Estos casos deben registrarse sin interrumpir el procesamiento de los demás documentos.

#### **RF-18. Manejo de errores**

El sistema debe contemplar documentos corruptos, cifrados, bloqueados o inaccesibles.

Los errores deben registrarse con información suficiente para su diagnóstico.

El procesamiento debe continuar con los demás archivos siempre que sea posible.

#### **RF-19. Detección de archivos eliminados**

Cuando un recorrido finaliza correctamente, el sistema debe identificar los archivos previamente indexados que ya no existen dentro del alcance examinado.

Los registros y embeddings correspondientes deben eliminarse.

La detección debe respetar los filtros de carpeta, profundidad y formato para evitar eliminar documentos que simplemente quedaron fuera de la búsqueda actual.

#### **RF-20. Registro de sincronizaciones**

El sistema debe mantener un historial de sincronizaciones con información sobre:

* Fecha y hora de inicio.  
* Fecha y hora de finalización.  
* Cantidad de archivos examinados.  
* Cantidad de archivos indexados.  
* Cantidad de archivos eliminados.  
* Cantidad de archivos que fallaron.

#### **RF-21. Ayuda de línea de comandos**

La aplicación debe proporcionar ayuda mediante `--help`, mostrando las opciones disponibles y su utilización.

### **6\. Requerimientos no funcionales**

#### **RNF-01. Ejecución local**

El procesamiento de documentos, la generación de embeddings y la búsqueda deben poder realizarse localmente.

No debe ser obligatorio utilizar servicios externos para procesar consultas o almacenar documentos.

#### **RNF-02. Persistencia**

El índice y el catálogo deben conservar su información entre ejecuciones.

El cierre de la aplicación no debe provocar la pérdida de los datos indexados correctamente.

#### **RNF-03. Eficiencia**

El sistema debe evitar el procesamiento repetido de documentos cuyo contenido no haya cambiado.

La generación de embeddings debe admitir procesamiento por lotes para aprovechar eficientemente los recursos disponibles.

#### **RNF-04. Uso controlado de memoria**

El procesamiento debe evitar cargar simultáneamente todos los documentos y embeddings en memoria.

Los fragmentos deben poder procesarse progresivamente y almacenarse por lotes.

#### **RNF-05. Modularidad**

La aplicación debe separar las responsabilidades de:

* Acceso al sistema de archivos.  
* Extracción de documentos.  
* Limpieza de texto.  
* Generación de chunks.  
* Generación de embeddings.  
* Gestión del catálogo.  
* Almacenamiento vectorial.  
* Sincronización.  
* Búsqueda.  
* Interfaz de línea de comandos.

#### **RNF-06. Independencia de implementación**

Los componentes consumidores no deben depender directamente de las tecnologías utilizadas para almacenar información.

El acceso a SQLite y ChromaDB debe permanecer encapsulado.

Esto debe permitir modificar la implementación interna sin alterar las operaciones públicas de los componentes.

#### **RNF-07. Tolerancia a errores**

Los errores individuales de procesamiento no deben provocar la interrupción de toda la sincronización cuando sea posible continuar.

Las interrupciones no deben dejar el catálogo y el índice vectorial en un estado que se considere incorrectamente sincronizado.

#### **RNF-08. Extensibilidad**

La arquitectura debe facilitar la incorporación de nuevos formatos documentales y modelos de embeddings sin requerir modificaciones sustanciales en la lógica principal.

#### **RNF-09. Facilidad de uso**

El usuario debe poder realizar una búsqueda básica proporcionando únicamente una consulta.

Las configuraciones adicionales deben ser opcionales y contar con valores predeterminados razonables.

### **7\. Ejemplos de uso**

Los siguientes ejemplos ilustran el comportamiento esperado de la aplicación.

#### **Ejemplo 1\. Búsqueda básica**

`semantic-search "documentos sobre inteligencia artificial"`

Busca documentos relacionados con inteligencia artificial dentro de la carpeta actual.

Antes de ejecutar la búsqueda, sincroniza automáticamente el índice.

Muestra los cinco documentos más relevantes.

#### **Ejemplo 2\. Búsqueda recursiva**

`semantic-search "arquitectura de microservicios" --recursive`

Busca información sobre arquitectura de microservicios en la carpeta actual y todas sus subcarpetas.

#### **Ejemplo 3\. Búsqueda con profundidad limitada**

`semantic-search "seguridad en aplicaciones" --max-depth 2`

Busca documentos en la carpeta actual y en subcarpetas hasta dos niveles de profundidad.

#### **Ejemplo 4\. Búsqueda en otra carpeta**

`semantic-search "estrategias de automatización" --path "./documentos"`

Busca dentro de la carpeta `documentos`, en lugar del directorio actual.

#### **Ejemplo 5\. Búsqueda por formato**

`semantic-search "modelos de machine learning" --type pdf`

Busca únicamente en documentos PDF.

También pueden combinarse formatos:

`semantic-search "modelos de machine learning" --type pdf,docx`

#### **Ejemplo 6\. Búsqueda con un modelo específico**

`semantic-search "procesamiento de lenguaje natural" --model all-MiniLM-L6-v2`

Utiliza el modelo de embeddings indicado y su índice correspondiente.

#### **Ejemplo 7\. Búsqueda rápida**

`semantic-search "arquitectura de software" --fast`

Ejecuta la búsqueda directamente sobre el índice existente.

No verifica si los documentos fueron modificados, agregados o eliminados desde la última sincronización.

#### **Ejemplo 8\. Filtrado por similitud**

`semantic-search "bases de datos vectoriales" --min-score 0.7`

Muestra únicamente documentos cuyos resultados alcanzan el puntaje mínimo de similitud establecido.

#### **Ejemplo 9\. Cantidad de resultados**

`semantic-search "automatización de procesos" --top 10`

Muestra hasta diez documentos relevantes, ordenados por similitud.

#### **Ejemplo 10\. Reconstrucción del índice**

`semantic-search "inteligencia artificial generativa" --reindex`

Reconstruye el índice correspondiente y posteriormente ejecuta la búsqueda.

#### **Ejemplo 11\. Combinación de parámetros**

`semantic-search "arquitecturas RAG" --path "./documentos" --recursive --type pdf,docx --min-score 0.6 --top 10`

Busca información relacionada con arquitecturas RAG:

* Dentro de la carpeta `documentos`.  
* Incluyendo sus subcarpetas.  
* Considerando únicamente archivos PDF y DOCX.  
* Descartando resultados con similitud inferior a 0.6.  
* Mostrando hasta diez documentos relevantes.

### **8\. Comportamiento esperado de los resultados**

Una búsqueda puede devolver varios fragmentos relevantes pertenecientes al mismo documento.

El sistema debe agruparlos y presentar el documento como un único resultado.

Por ejemplo, una consulta sobre inteligencia artificial podría producir una salida conceptual como la siguiente:

**Resultado 1**

* Archivo: `./documentos/introduccion_ia.pdf`  
* Similitud: 0.89  
* Página: 4  
* Fragmento: «Los sistemas de inteligencia artificial permiten identificar patrones y automatizar determinadas tareas…»

**Resultado 2**

* Archivo: `./documentos/machine_learning.docx`  
* Similitud: 0.83  
* Fragmento: «El aprendizaje automático utiliza datos para construir modelos capaces de reconocer relaciones…»

**Resultado 3**

* Archivo: `./presentaciones/ia_generativa.pptx`  
* Similitud: 0.78  
* Diapositiva: 7  
* Fragmento: «Los modelos generativos permiten producir contenido a partir de instrucciones expresadas en lenguaje natural…»

Los resultados anteriores son ilustrativos y no corresponden a documentos reales.

### **9\. Exclusiones de alcance**

La primera versión del proyecto no contempla:

* Generación automática de respuestas mediante un modelo de lenguaje.  
* Implementación de un chatbot conversacional.  
* Consulta de documentos mediante servicios externos o repositorios remotos.  
* Sincronización automática en segundo plano mediante monitoreo permanente de carpetas.  
* Reconocimiento óptico de caracteres (OCR) para documentos escaneados.  
* Modificación del contenido de los documentos originales.  
* Indexación de imágenes, audio o video.  
* Interfaz gráfica de usuario.  
* Búsquedas híbridas que combinen recuperación vectorial con motores tradicionales de búsqueda textual.

La aplicación se concentra en recuperar documentos relevantes mediante búsqueda semántica local.

### **10\. Criterios generales de aceptación**

Se considerará que la primera versión cumple sus objetivos cuando:

1. El usuario pueda ejecutar una búsqueda desde la terminal utilizando una consulta en lenguaje natural.  
2. El sistema pueda procesar los cinco formatos documentales definidos.  
3. Los documentos se indexen automáticamente antes de la búsqueda.  
4. Las ejecuciones posteriores reutilicen los embeddings existentes cuando los documentos no hayan cambiado.  
5. Los documentos nuevos o modificados se incorporen correctamente al índice.  
6. Los documentos eliminados se retiren del índice cuando corresponda.  
7. Los resultados se presenten agrupados por archivo y ordenados por relevancia.  
8. Los fragmentos recuperados permitan identificar el contenido que motivó cada coincidencia.  
9. Los errores de archivos individuales no impidan procesar los demás documentos.  
10. El usuario pueda controlar el alcance, los formatos, el modelo y la cantidad de resultados mediante los flags definidos.  
11. El modo `--fast` permita consultar el índice sin ejecutar la sincronización.  
12. El índice y el catálogo mantengan información consistente entre ejecuciones.  
13. La aplicación pueda funcionar localmente sin depender de servicios externos de embeddings o almacenamiento.  
14. Los componentes internos mantengan separadas las responsabilidades de procesamiento, persistencia, sincronización y búsqueda.

# 

# **Requerimientos técnicos**

## **1\. Instalación y ejecución**

### **RT-01. Instalación como paquete Python**

* La aplicación debe distribuirse inicialmente como un paquete Python instalable.  
* Debe utilizar `pyproject.toml` para definir sus metadatos, dependencias y punto de entrada.  
* Debe registrar el comando `semantic-search` mediante el mecanismo `console_scripts`.  
* La instalación debe permitir ejecutar el comando sin especificar la ubicación de `app.py`.  
* No se requiere generar un ejecutable independiente mediante PyInstaller para la primera versión.

### **RT-02. Ejecución desde cualquier directorio**

* El comando `semantic-search` debe poder ejecutarse desde cualquier directorio del sistema.  
* El directorio de instalación no debe condicionar la ubicación de los documentos examinados.  
* El comando debe estar disponible mediante el `PATH` del entorno donde se instaló.  
* La ejecución no debe requerir modificar manualmente el directorio de trabajo.

### **RT-03. Punto de entrada**

* `app.py` debe actuar exclusivamente como punto de entrada de la aplicación.  
* No debe contener lógica de procesamiento, búsqueda, sincronización ni persistencia.  
* No debe importar directamente bibliotecas externas para realizar estas operaciones.  
* Debe delegar la ejecución en los componentes internos del proyecto.

---

## **2\. Gestión de rutas**

### **RT-04. Directorio de trabajo**

* Cuando el usuario no especifique `--path`, la aplicación debe utilizar el directorio de trabajo actual.  
* No debe utilizar como directorio de búsqueda la ubicación de `app.py`, del paquete instalado o del intérprete de Python.

### **RT-05. Resolución de rutas**

* Las rutas relativas deben resolverse respecto del directorio de trabajo desde el que se ejecuta el comando.  
* Las rutas utilizadas internamente deben convertirse a rutas absolutas normalizadas.  
* La normalización debe realizarse antes de consultar el catálogo o el índice vectorial.  
* Debe utilizarse un criterio consistente para identificar un mismo archivo entre diferentes ejecuciones.

### **RT-06. Compatibilidad de rutas**

El sistema debe admitir:

* Rutas absolutas.  
* Rutas relativas.  
* Directorios con espacios.  
* Nombres con caracteres Unicode, incluyendo acentos y ñ.  
* Diferentes unidades de disco.  
* Rutas UNC de Windows.  
* Separadores de directorios propios del sistema operativo.

### **RT-07. Enlaces simbólicos**

* El sistema debe evitar recorridos circulares provocados por enlaces simbólicos.  
* Debe impedir que un mismo archivo se indexe varias veces debido a diferentes representaciones de su ruta.  
* La política de seguimiento de enlaces simbólicos debe aplicarse de manera consistente durante el recorrido y la identificación de archivos.

---

## **3\. Almacenamiento persistente**

### **RT-08. Almacenamiento centralizado**

* El sistema debe utilizar un directorio centralizado para almacenar SQLite y ChromaDB.  
* El almacenamiento no debe depender del directorio desde el que se ejecuta el comando.  
* No deben crearse bases de datos dentro de cada carpeta examinada.  
* La ubicación del almacenamiento debe determinarse mediante `Config`.

Para Windows, se establece como ubicación predeterminada:

`%LOCALAPPDATA%\semantic-search\`

### **RT-09. Independencia de la instalación**

* La ubicación de las bases de datos no debe depender de la carpeta donde está instalado el paquete Python.  
* Actualizar o reinstalar la aplicación no debe eliminar los índices existentes.  
* El sistema debe reutilizar el almacenamiento persistente entre ejecuciones.

### **RT-10. Separación por modelo**

* Cada modelo de embeddings debe mantener su propio catálogo SQLite y su índice vectorial.  
* Los embeddings generados por modelos diferentes no deben mezclarse.  
* La selección de un modelo no debe modificar los índices pertenecientes a otros modelos.  
* El modelo predeterminado será `intfloat/multilingual-e5-small`.

### **RT-11. Persistencia de modelos descargados**

* Los modelos descargados deben conservarse entre ejecuciones.  
* No debe descargarse nuevamente un modelo que ya esté disponible localmente.  
* La ubicación de la caché debe ser independiente del directorio de búsqueda.  
* Si el modelo no está disponible y no puede descargarse, la aplicación debe informar el error.

---

## **4\. Sincronización entre directorios**

### **RT-12. Índice compartido entre directorios**

* El sistema debe permitir indexar documentos ubicados en diferentes directorios utilizando el mismo índice correspondiente al modelo seleccionado.  
* Cambiar de directorio no debe provocar la creación de un almacenamiento independiente.  
* Los documentos previamente indexados deben permanecer disponibles en el índice.

### **RT-13. Primera sincronización**

* Cuando se ejecute una búsqueda sobre un directorio que nunca fue sincronizado, el sistema debe identificar e indexar sus documentos admitidos.  
* Los nuevos archivos deben incorporarse al catálogo y al almacenamiento vectorial.  
* La sincronización debe realizarse antes de ejecutar la búsqueda, excepto cuando se utilice `--fast`.

### **RT-14. Sincronizaciones posteriores**

* Cuando se vuelva a ejecutar una búsqueda sobre un directorio previamente sincronizado, el sistema debe verificar si existen cambios.  
* Los documentos sin modificaciones deben reutilizar sus embeddings existentes.  
* Los documentos nuevos deben incorporarse.  
* Los documentos modificados deben actualizarse.  
* Los documentos eliminados deben retirarse del índice cuando corresponda.

### **RT-15. Sincronización limitada al alcance**

* Cada sincronización debe afectar únicamente los archivos comprendidos en el directorio, profundidad y formatos solicitados.  
* Los documentos pertenecientes a otros directorios deben conservarse.  
* Los archivos excluidos por los filtros no deben considerarse eliminados.  
* La sincronización de una carpeta no debe modificar innecesariamente documentos ubicados fuera de su alcance.

### **RT-16. Detección segura de eliminaciones**

* Los archivos eliminados deben detectarse comparando el catálogo con los archivos encontrados durante el recorrido.  
* La comparación debe limitarse al alcance de la sincronización.  
* La eliminación de registros y embeddings solo debe ejecutarse cuando el recorrido correspondiente haya finalizado correctamente.  
* Si el recorrido fue incompleto por errores de permisos, lectura o interrupciones, no deben eliminarse documentos basándose en esa exploración.

### **RT-17. Reutilización de documentos entre recorridos**

* Un archivo que aparezca en diferentes recorridos debe identificarse mediante su ruta absoluta normalizada.  
* Si ya fue indexado y no cambió, no deben regenerarse sus embeddings.  
* Los recorridos superpuestos no deben provocar registros ni chunks duplicados.

---

## **5\. Integridad y recuperación**

### **RT-18. Consistencia entre SQLite y ChromaDB**

* El catálogo y el almacenamiento vectorial deben mantener información coherente.  
* Un documento solo debe registrarse como correctamente indexado cuando todos sus chunks hayan sido almacenados.  
* No deben conservarse fragmentos duplicados ni mezclados entre versiones de un documento.

### **RT-19. Recuperación ante interrupciones**

* Una interrupción durante la indexación no debe dejar un documento marcado incorrectamente como procesado.  
* La siguiente sincronización debe poder identificar y recuperar operaciones incompletas.  
* La recuperación no debe requerir reconstruir todo el índice cuando sea posible reparar únicamente los documentos afectados.

### **RT-20. Ejecuciones simultáneas**

* El sistema debe evitar modificaciones concurrentes incompatibles sobre el mismo índice.  
* Debe implementarse un mecanismo de bloqueo para las operaciones de escritura.  
* El bloqueo debe impedir que dos sincronizaciones simultáneas produzcan estados inconsistentes.  
* Los bloqueos deben liberarse correctamente al finalizar o fallar una operación.

### **RT-21. Archivos inaccesibles**

* Los errores de acceso a documentos individuales deben registrarse.  
* El procesamiento debe continuar con los demás archivos cuando sea posible.  
* Un error de lectura no debe interpretarse automáticamente como eliminación del documento.  
* Los documentos bloqueados deben poder reintentarse en sincronizaciones posteriores.

---

## **6\. Protección del almacenamiento**

### **RT-22. Exclusión de archivos internos**

* El sistema no debe indexar sus propias bases SQLite.  
* No debe indexar los archivos internos de ChromaDB.  
* No debe procesar archivos temporales generados por la aplicación.  
* Los directorios de almacenamiento y caché deben excluirse de los recorridos cuando estén comprendidos dentro del alcance de búsqueda.

### **RT-23. Permisos de escritura**

* El sistema debe verificar que dispone de permisos para utilizar el directorio de almacenamiento.  
* Los errores de escritura deben informarse claramente.  
* No debe intentar guardar bases de datos dentro de directorios protegidos de instalación.

### **RT-24. Conservación de documentos originales**

* La aplicación debe tratar los documentos examinados como archivos de solo lectura.  
* No debe modificar, reemplazar ni eliminar documentos originales.  
* Las operaciones de actualización y eliminación deben afectar exclusivamente al catálogo y al almacenamiento vectorial.

---

## **7\. Configuración y mantenimiento**

### **RT-25. Configuración centralizada**

* Los valores predeterminados deben administrarse mediante `Config`.  
* La configuración debe incluir:  
  * Modelo de embeddings predeterminado.  
  * Tamaño de chunk.  
  * Overlap.  
  * Ubicación del almacenamiento persistente.  
  * Tamaño máximo de archivo.  
  * Cantidad predeterminada de resultados.  
* Los componentes internos no deben definir independientemente rutas o valores predeterminados incompatibles.

### **RT-26. Independencia de implementación**

* El acceso al sistema de archivos debe encapsularse mediante `FileSystem`.  
* El acceso a SQLite debe encapsularse dentro de `catalog`.  
* El acceso a ChromaDB debe encapsularse mediante `VectorStore`.  
* La generación de embeddings debe encapsularse mediante `EmbeddingModel`.  
* Los componentes consumidores no deben conocer los detalles internos de estas tecnologías.

### **RT-27. Reconstrucción del índice**

* El sistema debe detectar cambios de configuración que invaliden los chunks existentes.  
* Los cambios de tamaño de chunk u overlap deben provocar la reconstrucción correspondiente.  
* La reconstrucción debe mantener la coherencia entre SQLite y ChromaDB.  
* No deben eliminarse índices pertenecientes a otros modelos.

### **RT-28. Registro de operaciones**

* El sistema debe registrar las sincronizaciones realizadas.  
* Debe conservar información sobre archivos examinados, indexados, eliminados y fallidos.  
* Los errores deben incluir información suficiente para identificar el archivo y el motivo del fallo.  
* Los mensajes presentados al usuario deben ser comprensibles y evitar exponer detalles internos innecesarios.

---

## **8\. Distribución**

### **RT-29. Empaquetado Python**

* El proyecto debe incluir un archivo `pyproject.toml`.  
* Debe declarar las dependencias necesarias para su funcionamiento.  
* Debe registrar el comando `semantic-search` mediante `console_scripts`.  
* La instalación debe permitir ejecutar el comando desde cualquier directorio, siempre que el directorio de scripts del entorno esté disponible en el `PATH`.

### **RT-30. Ejecutable independiente**

* La generación de un ejecutable mediante PyInstaller queda fuera del alcance de la primera versión.  
* La arquitectura no debe depender de que la aplicación se ejecute como archivo `.exe`.  
* Una futura distribución como ejecutable deberá conservar el mismo comportamiento de rutas, configuración y almacenamiento persistente.

## Flags

* `semantic-search "prompt"`  
  * Busca por significado en los documentos de la carpeta actual y lista los archivos más parecidos al prompt, con los fragmentos que coinciden. Antes de buscar sincroniza el índice automáticamente, salvo con `--fast`.

**Flags**

* `--recursive`  
  * Recorre también todas las subcarpetas. Sin valor.  
* `--max-depth N`  
  * Limita cuántos niveles de subcarpetas se recorren. Siempre lleva número. Si se usa, manda sobre `--recursive`.  
* `--model NOMBRE`  
  * Modelo de embeddings a usar (cada modelo tiene su propia colección). Si no se indica, usa el predeterminado.  
* `--type TIPO`  
  * Formato de archivo a buscar (`pdf`, `docx`, `pptx`, `md`, `txt`). Se puede repetir o separar con comas. Sin esta opción, busca en todos los formatos admitidos.  
* `--fast`  
  * No indexa: usa el índice como está, sin revisar cambios.  
* `--min-score N`  
  * Similitud mínima de 0 a 1\. Descarta los resultados por debajo.  
* `--top N`  
  * Cantidad de archivos a mostrar. Por defecto, 5\.  
* `--path DIR`  
  * Carpeta raíz distinta del directorio actual.  
* `--reindex`  
  * Reconstruye todo el índice. Necesario al cambiar de modelo, tamaño de chunk u overlap.  
* `--help`  
  * Muestra la ayuda.

**Flags abreviadas (posibles para una versión futura)**

* `-r`  
  * Equivale a `--recursive`.  
* `-d N`  
  * Equivale a `--max-depth N`.  
* `-m NOMBRE`  
  * Equivale a `--model NOMBRE`.  
* `-t TIPO`  
  * Equivale a `--type TIPO`.  
* `-f`  
  * Equivale a `--fast`.  
* `-n N`  
  * Equivale a `--top N`.  
* `-p DIR`  
  * Equivale a `--path DIR`.  
* `-h`  
  * Equivale a `--help`.  
* Sin abreviatura: `--min-score` y `--reindex`  
  * Son poco frecuentes o destructivas, y es mejor que se escriban completas.

## Pseudocodigo

## Alto nivel

semantic-search(prompt, opciones)

\# 1\. Preparación  
\# el de \--model o, si no se indica, el predeterminado  
cargar el modelo de embeddings

si no existe un índice para este modelo:  
    crearlo  
si el índice fue creado con otro tamaño de chunk u overlap:  
    reconstruirlo desde cero

\# 2\. Actualizar el índice  
si no \--fast:  
    si \--reindex:  
        vaciar el índice

    \# subcarpetas según \--recursive o \--max-depth, formatos según \--type  
    archivos \= listar los archivos de la carpeta

    para cada archivo:  
        si no cambió desde la última vez:  
            seguir con el siguiente  
        si el contenido es igual al de la última vez:  
            anotar que se revisó y seguir

        \# si algo falla, anotar el error y seguir con el siguiente  
        borrar del índice los chunks que había de este archivo  
        texto \= extraer el texto del archivo  
        si no hay texto legible:  
            anotar el motivo y seguir

        \# con overlap, a medida que se necesitan  
        chunks \= calcular los chunks del archivo  
        para cada lote de chunks:  
            calcular el embedding de cada chunk  
            guardar los chunks en el índice

        anotar que el archivo quedó indexado

    si el recorrido terminó completo:  
        para cada archivo del índice que ya no existe en esa carpeta:  
            borrar sus chunks del índice

\# 3\. Buscar  
embedding\_del\_prompt \= calcular el embedding del prompt  
chunks \= buscar los más parecidos dentro de la carpeta y formatos pedidos  
descartar los chunks por debajo de \--min-score  
agrupar los chunks por archivo  
quedarse con los \--top mejores archivos, ordenados por similitud

\# 4\. Mostrar  
para cada archivo:  
    mostrar su ruta y su puntaje  
    mostrar los chunks que coincidieron (con página o diapositiva)

## Librerías Utilizadas

* **typer**  
  * Objetivo: construir la CLI de `semantic-search` con sus flags (`-r`, `--path`, etc.).  
  * Comando: `pip install typer`  
* **chromadb**  
  * Objetivo: almacén de vectores embebido (chunks, embeddings y metadata).  
  * Comando: `pip install chromadb`  
* **sentence-transformers**  
  * Objetivo: generar los embeddings en local con un modelo parametrizable (instala también `torch` y `transformers`).  
  * Comando: `pip install sentence-transformers`  
* **pymupdf**  
  * Objetivo: extraer texto de PDF con número de página.  
  * Comando: `pip install pymupdf`  
* **python-docx**  
  * Objetivo: extraer texto de archivos DOCX.  
  * Comando: `pip install python-docx`  
* **python-pptx**  
  * Objetivo: extraer texto de `.pptx` diapositiva por diapositiva (no lee el formato viejo `.ppt`).  
  * Comando: `pip install python-pptx`  
* **markdown-it-py**  
  * Objetivo: parsear `.md` para quitar la sintaxis y dividir los chunks por encabezados.  
  * Comando: `pip install markdown-it-py`  
* **tqdm** (opcional)  
  * Objetivo: barra de progreso en la primera indexación.  
  * Comando: `pip install tqdm`  
* **charset-normalizer** (opcional)  
  * Objetivo: detectar la codificación de `.txt` y `.md` con codificaciones raras.  
  * Comando: `pip install charset-normalizer`  
* **pytest** (opcional, solo desarrollo)  
  * Objetivo: verificar cada lab con pruebas automáticas.  
  * Comando: `pip install pytest`

Todo junto, sin los opcionales:

```
pip install typer chromadb sentence-transformers pymupdf python-docx python-pptx markdown-it-py
```

## Estructura del proyecto

### Estructura

semantic-search/  
│  
├── app.py  
├── config.py  
├── file\_system.py  
├── embedding\_model.py  
├── index\_synchronizer.py  
├── semantic\_search.py  
├── vector\_store.py  
│  
├── models/  
│   ├── file\_model.py  
│   ├── chunk\_model.py  
│   └── metadata\_model.py  
│  
├── catalog/  
│   ├── tracked\_files.py  
│   ├── scanned\_files.py  
│   ├── index\_metadata.py  
│   ├── sync\_runs.py  
│   └── \_database\_connection.py  
│  
├── document\_processing/  
│   ├── document\_processor.py  
│   ├── pdf\_processor.py  
│   ├── docx\_processor.py  
│   ├── pptx\_processor.py  
│   ├── markdown\_processor.py  
│   ├── txt\_processor.py  
│   ├── text\_cleaner.py  
│   └── text\_chunker.py  
│  
└── cli/  
	├── commands.py  
	└── output.py

## **Aplicación**

* **app.py**  
  * Punto de entrada principal de la aplicación.  
  * `main()`  
  * Inicia la interfaz de línea de comandos sin implementar lógica de negocio ni acceder directamente a librerías externas.

## **Configuración**

* **config.py**  
  * **Config**  
  * Administra los parámetros de configuración y los valores predeterminados del sistema.  
  * `get_default_model()`  
    * Devuelve el nombre del modelo de embeddings predeterminado.  
  * `get_chunk_size()`  
    * Devuelve el tamaño configurado para los chunks.  
  * `get_chunk_overlap()`  
    * Devuelve la cantidad de solapamiento configurada.  
  * `get_storage_path(model)`  
    * Determina la ubicación del almacenamiento correspondiente al modelo indicado.  
  * `get_max_file_size()`  
    * Devuelve el tamaño máximo permitido para procesar un archivo.

## **Sistema de archivos**

* **file\_system.py**  
  * **FileSystem**  
  * Encapsula las operaciones sobre el sistema de archivos, sin exponer las librerías utilizadas.  
  * `list_files(path, recursive, max_depth, extensions)`  
    * Recorre los directorios indicados y devuelve los archivos admitidos, respetando los filtros de profundidad y extensión.  
  * `get_file_info(path)`  
    * Devuelve la ruta, extensión, tamaño y fecha de última modificación de un archivo.  
  * `calculate_hash(path)`  
    * Calcula el hash del contenido del archivo para detectar cambios reales.  
  * `exists(path)`  
    * Comprueba si un archivo existe.

## **Embeddings**

* **embedding\_model.py**  
  * **EmbeddingModel**  
  * Encapsula la carga del modelo de embeddings y la generación de vectores mediante sentence-transformers.  
  * `__init__(model_name)`  
    * Carga el modelo de embeddings indicado.  
  * `encode(text)`  
    * Genera el embedding de un texto individual.  
  * `encode_batch(texts)`  
    * Genera los embeddings de un lote de textos para optimizar el procesamiento.

## **Sincronización**

* **index\_synchronizer.py**  
  * **IndexSynchronizer**  
  * Coordina la sincronización incremental entre los archivos del sistema, el catálogo y el almacenamiento vectorial.  
  * `__init__(model, chunk_size, chunk_overlap)`  
    * Inicializa los componentes necesarios para sincronizar el índice correspondiente al modelo indicado.  
  * `synchronize(path, recursive, max_depth, extensions)`  
    * Recorre los archivos dentro del alcance solicitado, detecta cambios, procesa documentos nuevos o modificados y actualiza el catálogo y el índice vectorial.  
  * `reindex(path, recursive, max_depth, extensions)`  
    * Reconstruye el índice desde cero para el alcance indicado, eliminando previamente los registros y vectores correspondientes.

## **Búsqueda semántica**

* **semantic\_search.py**  
  * **SemanticSearch**  
  * Ejecuta búsquedas semánticas sobre los documentos indexados y organiza los resultados por archivo.  
  * `__init__(model)`  
    * Inicializa los componentes necesarios para buscar utilizando el modelo de embeddings indicado.  
  * `search(prompt, path, recursive, max_depth, extensions, min_score, top)`  
    * Genera el embedding del prompt, recupera los chunks más similares, aplica los filtros, agrupa los resultados por archivo y devuelve los mejores documentos ordenados por similitud.

## Model

* **models/**

  * **file\_model.py** (`FileModel`: representa un archivo conocido por el sistema y su estado de indexación).  
  * **Atributos**

    * `path`: ruta absoluta del archivo.  
    * `dir`: carpeta contenedora.  
    * `ext`: extensión del archivo.  
    * `size`: tamaño en bytes.  
    * `mtime`: fecha de última modificación.  
    * `hash`: hash del contenido.  
    * `chunk_count`: cantidad de chunks indexados.  
    * `status`: estado del procesamiento (`ok`, `skipped`, `error`).  
    * `reason`: motivo del archivo omitido o fallido.  
    * `detail`: información adicional del error.  
    * `indexed_at`: fecha y hora del último procesamiento.  
  * **Métodos**

    * `is_modified(size, mtime)`  
      * Devuelve `True` si el tamaño o la fecha de modificación difieren de los valores registrados.  
    * `has_same_content(hash)`  
      * Devuelve `True` si el hash recibido coincide con el almacenado.  
    * `needs_retry()`  
      * Devuelve `True` si el archivo tiene un estado que requiere reintento, como `error` con motivo `locked`.  
    * `validate()`  
      * Comprueba que los atributos sean válidos y coherentes con las restricciones de la tabla `files`.  
  * **chunk\_model.py** (`ChunkModel`: representa un fragmento de texto extraído de un documento para su almacenamiento en ChromaDB).  
  * **Atributos**

    * `id`: identificador único del chunk.  
    * `file_path`: ruta absoluta del documento de origen.  
    * `text`: contenido textual del fragmento.  
    * `chunk_index`: posición del chunk dentro del documento.  
    * `page`: número de página de origen, si corresponde.  
    * `slide`: número de diapositiva de origen, si corresponde.  
    * `embedding`: vector numérico generado por el modelo de embeddings.  
  * **Métodos**

    * `validate()`  
      * Comprueba que el chunk tenga un identificador, texto válido y metadatos coherentes.  
    * `to_chroma_metadata()`  
      * Devuelve los metadatos del chunk en el formato requerido por ChromaDB.  
    * `to_chroma_document()`  
      * Devuelve el texto del chunk para almacenarlo como documento en ChromaDB.  
  * **metadata\_model.py** (`MetadataModel`: representa la configuración utilizada para construir el índice de un modelo de embeddings).  
  * **Atributos**

    * `model`: nombre del modelo de embeddings.  
    * `schema_version`: versión del esquema de almacenamiento.  
    * `last_run_started_at`: fecha y hora de inicio de la última sincronización.  
    * `chunk_size`: tamaño configurado para los chunks.  
    * `chunk_overlap`: cantidad de solapamiento entre chunks consecutivos.  
  * **Métodos**

    * `validate()`  
      * Comprueba que la configuración sea válida, incluyendo que `chunk_size` sea mayor que cero y `chunk_overlap` sea menor que `chunk_size`.  
    * `requires_reindex(model, chunk_size, chunk_overlap)`  
      * Devuelve `True` si la configuración recibida difiere de la utilizada para construir el índice.  
    * `to_dict()`  
      * Devuelve los atributos como un diccionario para facilitar su almacenamiento en la tabla `meta`.

## 

## **Document Processing**

* **document\_processing/**

  * **document\_processor.py**  
    * **DocumentProcessor**

      * Coordina la extracción, limpieza y división del contenido de los documentos en chunks.  
      * `__init__(chunk_size, chunk_overlap)`  
      * Configura el tamaño máximo de los chunks y el solapamiento entre fragmentos. Valida que `chunk_size > 0` y `0 <= chunk_overlap < chunk_size`.  
      * `process(path)`  
      * Recibe la ruta de un documento, identifica su formato, extrae y limpia el texto, genera los chunks y devuelve los objetos `ChunkModel` correspondientes.  
      * `_get_processor(extension)`  
    * Selecciona el procesador correspondiente según la extensión del archivo.  
  * **pdf\_processor.py**  
    * **PdfProcessor**

      * Extrae texto de documentos PDF utilizando PyMuPDF, conservando la referencia a la página de origen.  
      * `extract(path)`  
      * Lee el documento PDF y devuelve el texto organizado por páginas, junto con sus números de página.  
  * **docx\_processor.py**  
    * **DocxProcessor**

      * Extrae texto de documentos Word utilizando python-docx, conservando el orden de los párrafos y las tablas.  
      * `extract(path)`  
      * Lee el documento DOCX y devuelve su contenido textual, respetando el orden de lectura.  
  * **pptx\_processor.py**  
    * **PptxProcessor**

      * Extrae texto de presentaciones PowerPoint utilizando python-pptx, conservando la referencia a la diapositiva de origen.  
      * `extract(path)`  
      * Lee la presentación PPTX y devuelve el texto organizado por diapositivas, junto con sus números de diapositiva.  
  * **markdown\_processor.py**  
    * **MarkdownProcessor**

      * Extrae texto de archivos Markdown utilizando markdown-it-py, respetando la estructura de encabezados y secciones.  
      * `extract(path)`  
      * Lee el documento Markdown, elimina la sintaxis de formato y devuelve el texto organizado por secciones.  
  * **txt\_processor.py**  
    * **TxtProcessor**

      * Extrae texto de archivos de texto plano, detectando la codificación cuando es necesario.  
      * `extract(path)`  
      * Lee el archivo TXT y devuelve su contenido textual, conservando los saltos de línea útiles.  
  * **text\_cleaner.py**  
    * **TextCleaner**

      * Limpia y normaliza el texto extraído antes de dividirlo en chunks, evitando modificar su significado.  
      * `clean(text)`  
      * Aplica las operaciones de limpieza y devuelve el texto normalizado.  
      * `_normalize_unicode(text)`  
      * Normaliza los caracteres Unicode utilizando NFC.  
      * `_normalize_whitespace(text)`  
      * Elimina espacios redundantes y normaliza los saltos de línea.  
      * `_remove_control_characters(text)`  
      * Elimina caracteres de control innecesarios, conservando los saltos de línea útiles.  
      * `_fix_hyphenation(text)`  
      * Reconstruye palabras divididas por guiones al final de línea cuando pueden identificarse con suficiente seguridad.  
  * **text\_chunker.py**  
    * **TextChunker**

      * Divide el texto limpio en fragmentos aplicando el tamaño máximo y el solapamiento configurados, procurando respetar los límites de párrafos y oraciones.  
      * `__init__(chunk_size, chunk_overlap)`  
      * Configura el tamaño máximo de cada chunk y la cantidad de caracteres compartidos entre fragmentos consecutivos.  
      * `split(text, source_metadata)`  
      * Divide el texto en chunks, aplica el overlap y conserva los metadatos de origen, como página, diapositiva o sección. Devuelve los objetos `ChunkModel` generados.  
      * `_find_split_point(text, start, max_length)`  
      * Busca un punto de corte apropiado dentro del tamaño máximo permitido, priorizando los límites de párrafos y oraciones.  
      * `_calculate_next_start(chunk_end)`  
      * Calcula la posición inicial del siguiente chunk considerando el overlap configurado.

## 

## **Catalog**

* **catalog/**

  * **tracked\_files.py**  
    * **FileCatalog**

      * Administra todos los archivos que el sistema conoce y sus resultados (tabla `files`).  
      * `__init__(model)`  
      * Inicializa el catálogo correspondiente al modelo de embeddings indicado, sin exponer los detalles de almacenamiento.  
      * `find_by_path(path)`  
      * Devuelve el `FileModel` guardado para esa ruta, o nada si el archivo es nuevo. Con esto el sync decide si cambió.  
      * `save_indexed(file)`  
      * Guarda o actualiza un archivo indexado correctamente (`status = ok`, con hash y cantidad de chunks). Se llama al terminar el último lote.  
      * `save_skipped(file)`  
      * Guarda o actualiza un archivo salteado, con su motivo (`no_text`, `empty`, `too_large`, `garbled`).  
      * `save_error(file)`  
      * Guarda o actualiza un archivo que falló, con su código de motivo (`encrypted`, `corrupt`, `locked`, `unexpected`) y el mensaje original.  
      * `update_modification_data(path, size, mtime)`  
      * Actualiza solo tamaño y fecha de modificación cuando el archivo se tocó pero su contenido es igual.  
      * `delete_by_path(path)`  
      * Quita un archivo del catálogo.  
      * `delete_all()`  
      * Vacía el catálogo. Lo usa `--reindex`.  
  * **scanned\_files.py**  
    * **ScanRegistry**

      * Administra los archivos encontrados durante el recorrido actual (tabla temporal `seen`).  
      * `__init__(model)`  
      * Inicializa el registro de exploración correspondiente al modelo de embeddings indicado.  
      * `start_scan()`  
      * Vacía la tabla temporal al empezar una corrida.  
      * `mark_as_scanned(paths)`  
      * Registra por lotes los archivos encontrados durante el recorrido.  
      * `find_deleted_files(folder, max_depth)`  
      * Devuelve las rutas de `files`, dentro del alcance de la corrida, que no aparecen en `seen`. Son los archivos borrados.  
    * **index\_metadata.py**  
    * **IndexMetadata**

      * Administra la configuración con la que se creó el índice (tabla `meta`).  
      * `__init__(model)`  
      * Inicializa el acceso a la configuración del índice correspondiente al modelo indicado.  
      * `get_value(key)`  
      * Devuelve el valor guardado para una clave (`model`, `chunk_size`, `chunk_overlap`, `schema_version`, `last_run_started_at`), o nada si no existe.  
      * `set_value(key, value)`  
      * Guarda o actualiza el valor de una clave.  
  * **sync\_runs.py**  
    * **SyncHistory**

      * Administra el historial de corridas de sincronización (tabla `runs`).  
      * `__init__(model)`  
      * Inicializa el historial de sincronizaciones correspondiente al modelo indicado.  
      * `start()`  
      * Registra el inicio de una corrida y devuelve su identificador.  
      * `finish(run_id, counters)`  
      * Registra el fin de la corrida y sus totales: escaneados, indexados, borrados y fallidos.  
  * ***\_database*****connection.py**  
    * **DatabaseConnection**

      * Componente interno del paquete. Centraliza el acceso a SQLite y la administración de conexiones.  
      * `__init__(model)`  
      * Determina internamente el archivo de base de datos correspondiente al modelo de embeddings y crea las tablas si no existen.  
      * `connect()`  
      * Proporciona una conexión SQLite con las opciones necesarias y administra las transacciones. Las conexiones se comparten cuando es necesario, especialmente para conservar la tabla temporal `seen` durante una sincronización.  
      * 

## Vector Store

* ## **`vector_store.py`** (en la raíz del proyecto).

  * ## **Clase `VectorStore`**

    * ## **Atributos internos**

      * ## `model`: nombre del modelo de embeddings.

      * ## `_client`: cliente de ChromaDB.

      * ## `_collection`: colección correspondiente al modelo.

    * ## **Métodos**

      * ## `__init__(model)`

        * ## Inicializa el almacenamiento vectorial correspondiente al modelo indicado.

      * ## `add_chunks(chunks)`

        * ## Almacena un lote de chunks con sus embeddings y metadatos.

      * ## `delete_by_file(path)`

        * ## Elimina todos los chunks asociados a un archivo.

      * ## `search(embedding, top, filters)`

        * ## Recupera los chunks más similares aplicando los filtros indicados.

      * ## `count_by_file(path)`

        * ## Devuelve la cantidad de chunks almacenados para un archivo.

      * ## `clear()`

        * ## Elimina todos los chunks de la colección actual.

## 

## 

## Modelo de Datos

### Relacional

#### Estructura de Datos

* files  
  * path  
    * Explicación: ruta absoluta del archivo (clave primaria).  
    * Valores posibles: texto libre (ruta única por archivo).  
  * dir  
    * Explicación: carpeta contenedora, para filtrar por alcance (sin \-r igual a la carpeta actual; con \-r empieza con la ruta).  
    * Valores posibles: texto libre (ruta absoluta de la carpeta).  
  * ext  
    * Explicación: extensión del archivo, en minúsculas.  
    * Valores posibles:  
      * .pdf  
      * .docx  
      * .pptx  
      * .txt  
      * .md  
  * size  
    * Explicación: tamaño en bytes al momento de indexar.  
    * Valores posibles: entero mayor o igual a 0\.  
  * mtime  
    * Explicación: fecha de última modificación del archivo según el sistema operativo, al momento de indexar. Se compara con el valor actual para detectar cambios.  
    * Valores posibles: número (timestamp en segundos).  
  * hash  
    * Explicación: hash del contenido del archivo. Si el mtime cambió pero el hash es igual, no se reindexa.  
    * Valores posibles: texto hexadecimal (sha256 o blake2b).  
  * chunk\_count  
    * Explicación: cantidad de chunks que generó el archivo en Chroma.  
    * Valores posibles: entero mayor o igual a 0 (0 si es skipped o error).  
  * status  
    * Explicación: resultado del procesamiento. Evita reprocesar en cada corrida los archivos que fallaron o no tienen texto.  
    * Valores posibles:  
      * ok  
      * skipped  
      * error  
  * reason  
    * Explicación: código fijo que explica un skipped o un error. Define la política de reintento.  
    * Valores posibles:  
      * NULL (cuando status es ok)  
      * no\_text (skipped: PDF solo imagen o sin texto)  
      * empty (skipped: archivo de 0 bytes o sin contenido útil)  
      * too\_large (skipped: supera el tamaño máximo configurado)  
      * garbled (skipped: texto ilegible por fuentes sin mapeo a Unicode)  
      * encrypted (error: PDF o DOCX con contraseña)  
      * corrupt (error: el parser no puede abrirlo)  
      * locked (error: permiso denegado o archivo abierto por otro programa; se reintenta en cada corrida)  
      * unexpected (error: cualquier otra excepción no prevista)  
  * detail  
    * Explicación: mensaje original de la excepción, solo para diagnóstico.  
    * Valores posibles: texto libre o NULL.  
  * indexed\_at  
    * Explicación: momento en que el programa indexó el archivo. Solo informativo.  
    * Valores posibles: fecha y hora (ISO 8601).  
* **meta**  
  * **key**  
    * Explicación: nombre del dato (clave primaria).  
    * Valores posibles:  
      * model  
      * schema\_version  
      * last*run*started\_at  
      * chunk\_size  
      * chunk\_overlap  
  * **value**  
    * Explicación: valor asociado a la clave.  
    * Valores posibles:  
      * model: nombre del modelo de embeddings con que se indexó.  
      * schema\_version: número de versión del esquema.  
      * last*run*started\_at: fecha y hora de inicio de la última corrida (ISO 8601).  
      * chunk\_size: tamaño de los chunks utilizado para indexar los documentos.  
      * chunk\_overlap: cantidad de solapamiento entre chunks consecutivos.  
      *   
* runs  
  * id  
    * Explicación: identificador de la corrida (clave primaria, autoincremental).  
    * Valores posibles: entero.  
  * started\_at  
    * Explicación: inicio de la corrida.  
    * Valores posibles: fecha y hora (ISO 8601).  
  * finished\_at  
    * Explicación: fin de la corrida. Queda vacío si se interrumpió.  
    * Valores posibles: fecha y hora (ISO 8601\) o NULL.  
  * files\_scanned  
    * Explicación: archivos recorridos en el alcance de la corrida.  
    * Valores posibles: entero mayor o igual a 0\.  
  * files\_indexed  
    * Explicación: archivos nuevos o modificados que se indexaron.  
    * Valores posibles: entero mayor o igual a 0\.  
  * files\_deleted  
    * Explicación: archivos que ya no existen y se quitaron del índice.  
    * Valores posibles: entero mayor o igual a 0\.  
  * files\_failed  
    * Explicación: archivos que terminaron con status error.  
    * Valores posibles: entero mayor o igual a 0\.  
* seen (temporal, solo vive durante la corrida)  
  * path  
    * Explicación: ruta de cada archivo encontrado en el recorrido actual. Los paths de files que no están en seen (dentro del alcance) son los borrados.  
    * Valores posibles: texto libre (ruta absoluta).

#### 

#### DDL

PRAGMA foreign\_keys \= ON;  
PRAGMA journal\_mode \= WAL;

\-- \============================================================  
\-- files: una fila por archivo conocido  
\-- \============================================================  
CREATE TABLE IF NOT EXISTS files (  
    path         TEXT    NOT NULL PRIMARY KEY  
                         CHECK (length(path) \> 0),  
    dir          TEXT    NOT NULL  
                         CHECK (length(dir) \> 0),  
    ext          TEXT    NOT NULL  
                         CHECK (ext IN ('.pdf', '.docx', '.pptx', '.txt', '.md')),  
    size         INTEGER NOT NULL  
                         CHECK (size \>= 0),  
    mtime        REAL    NOT NULL  
                         CHECK (mtime \>= 0),  
    hash         TEXT  
                         CHECK (hash IS NULL  
                                OR (length(hash) IN (64, 128\)  
                                    AND hash NOT GLOB '\*\[^0-9a-f\]\*')),  
    chunk\_count  INTEGER NOT NULL DEFAULT 0  
                         CHECK (chunk\_count \>= 0),  
    status       TEXT    NOT NULL  
                         CHECK (status IN ('ok', 'skipped', 'error')),  
    reason       TEXT  
                         CHECK (reason IS NULL  
                                OR reason IN ('no\_text', 'empty', 'too\_large', 'garbled',  
                                              'encrypted', 'corrupt', 'locked', 'unexpected')),  
    detail       TEXT,  
    indexed\_at   TEXT    NOT NULL  
                         CHECK (datetime(indexed\_at) IS NOT NULL  
                                AND indexed\_at GLOB '????-??-??T??:??:??\*'),

    \-- status y reason deben ser coherentes  
    CHECK (  
        (status \= 'ok'      AND reason IS NULL)  
     OR (status \= 'skipped' AND reason IN ('no\_text', 'empty', 'too\_large', 'garbled'))  
     OR (status \= 'error'   AND reason IN ('encrypted', 'corrupt', 'locked', 'unexpected'))  
    ),  
    \-- ok implica chunks y hash; skipped/error implican 0 chunks  
    CHECK (  
        (status \= 'ok'  AND chunk\_count \> 0 AND hash IS NOT NULL)  
     OR (status \<\> 'ok' AND chunk\_count \= 0\)  
    ),  
    \-- detail solo tiene sentido si hubo skipped o error  
    CHECK (status \<\> 'ok' OR detail IS NULL),  
    \-- dir debe ser el prefijo de path  
    CHECK (substr(path, 1, length(dir)) \= dir)  
) STRICT;

CREATE INDEX IF NOT EXISTS idx\_files\_dir    ON files (dir);  
CREATE INDEX IF NOT EXISTS idx\_files\_status ON files (status, reason);

\-- \============================================================  
\-- meta: clave/valor  
\-- \============================================================  
\-- \================  
\-- meta: clave/valor  
\-- \================  
CREATE TABLE IF NOT EXISTS meta (  
    key TEXT NOT NULL PRIMARY KEY  
                CHECK (key IN ('model', 'schema\_version', 'last\_run\_started\_at',  
                               'chunk\_size', 'chunk\_overlap')),  
    value TEXT NOT NULL  
                CHECK (length(value) \> 0),

    CHECK (key \<\> 'schema\_version'  
           OR (value NOT GLOB '\*\[^0-9\]\*')),  
    CHECK (key \<\> 'last\_run\_started\_at'  
           OR (datetime(value) IS NOT NULL  
               AND value GLOB '????-??-??T??:??:??\*')),  
    CHECK (key NOT IN ('chunk\_size', 'chunk\_overlap')  
           OR (value NOT GLOB '\*\[^0-9\]\*' AND length(value) \> 0)),  
    CHECK (key \<\> 'chunk\_size' OR CAST(value AS INTEGER) \> 0),  
    CHECK (key \<\> 'chunk\_overlap' OR CAST(value AS INTEGER) \>= 0\)  
) STRICT;

INSERT OR IGNORE INTO meta (key, value) VALUES ('schema\_version', '1');

\-- \============================================================  
\-- runs: historial de corridas  
\-- \============================================================  
CREATE TABLE IF NOT EXISTS runs (  
    id             INTEGER PRIMARY KEY AUTOINCREMENT,  
    started\_at     TEXT    NOT NULL  
                           CHECK (datetime(started\_at) IS NOT NULL  
                                  AND started\_at GLOB '????-??-??T??:??:??\*'),  
    finished\_at    TEXT  
                           CHECK (finished\_at IS NULL  
                                  OR (datetime(finished\_at) IS NOT NULL  
                                      AND finished\_at GLOB '????-??-??T??:??:??\*'  
                                      AND finished\_at \>= started\_at)),  
    files\_scanned  INTEGER NOT NULL DEFAULT 0 CHECK (files\_scanned \>= 0),  
    files\_indexed  INTEGER NOT NULL DEFAULT 0 CHECK (files\_indexed \>= 0),  
    files\_deleted  INTEGER NOT NULL DEFAULT 0 CHECK (files\_deleted \>= 0),  
    files\_failed   INTEGER NOT NULL DEFAULT 0 CHECK (files\_failed \>= 0),

    CHECK (files\_indexed \+ files\_failed \<= files\_scanned)  
) STRICT;

\-- \============================================================  
\-- seen: temporal, se crea al empezar la corrida  
\-- \============================================================  
CREATE TEMP TABLE IF NOT EXISTS seen (  
    path TEXT NOT NULL PRIMARY KEY  
              CHECK (length(path) \> 0\)  
) STRICT;

### 

# **Especificación técnica: Modelo de embeddings y estrategia de chunking**

## **1\. Modelo de embeddings predeterminado**

El sistema utilizará por defecto el modelo **`intfloat/multilingual-e5-small`**, ejecutado localmente mediante la librería `sentence-transformers`.

Este modelo fue seleccionado por su compatibilidad con múltiples idiomas, incluyendo español e inglés, y por estar diseñado para tareas de recuperación semántica de información.

### **1.1. Características del modelo**

| Característica | Valor |
| ----- | ----- |
| Identificador | `intfloat/multilingual-e5-small` |
| Tipo | Modelo de embeddings multilingüe |
| Idiomas | Multilingüe, incluyendo español e inglés |
| Dimensiones del embedding | 384 |
| Longitud máxima de entrada | 512 tokens |
| Ejecución | Local |
| Librería | `sentence-transformers` |
| Licencia | MIT |
| Aplicación principal | Recuperación y búsqueda semántica |

El modelo transforma textos en vectores numéricos de 384 dimensiones, que posteriormente se utilizan para calcular similitudes semánticas.

### **1.2. Preparación de consultas y documentos**

El modelo E5 requiere distinguir entre consultas y documentos mediante prefijos específicos:

* **Consultas:** `query:`  
* **Documentos:** `passage:`

Por ejemplo:

* Consulta original: `arquitectura de microservicios`  
* Entrada al modelo: `query: arquitectura de microservicios`

Para un fragmento documental:

* Texto original: `Los microservicios permiten dividir una aplicación en servicios independientes.`  
* Entrada al modelo: `passage: Los microservicios permiten dividir una aplicación en servicios independientes.`

Esta transformación será responsabilidad de `EmbeddingModel`.

Los prefijos no deberán ser proporcionados manualmente por el usuario ni incorporados al contenido original almacenado.

### **1.3. Selección de otros modelos**

El parámetro `--model` permitirá utilizar un modelo diferente del predeterminado.

Cada modelo tendrá su propio índice vectorial y catálogo de archivos.

El componente `EmbeddingModel` deberá obtener las características del modelo cargado, especialmente:

* Dimensiones de los embeddings.  
* Longitud máxima de entrada.  
* Tokenizador utilizado.

El sistema no deberá asumir que todos los modelos generan vectores de 384 dimensiones o admiten entradas de 512 tokens.

---

## **2\. Estrategia de chunking**

Los documentos serán divididos en fragmentos de texto denominados *chunks* antes de generar sus embeddings.

El objetivo es representar porciones de contenido suficientemente pequeñas para recuperar información específica, pero suficientemente grandes para conservar el contexto semántico.

### **2.1. Configuración inicial**

| Parámetro | Valor |
| ----- | ----- |
| `chunk_size` | 1000 |
| `chunk_overlap` | 150 |
| Unidad | Caracteres |
| Porcentaje de overlap | 15 % |

Estos valores constituyen la configuración inicial del proyecto y podrán ajustarse posteriormente mediante evaluaciones de calidad.

### **2.2. Tamaño de los chunks**

El parámetro `chunk_size` representa la cantidad máxima de caracteres que puede contener un fragmento.

Se utilizará inicialmente un valor de **1000 caracteres**.

Este tamaño permite representar párrafos o grupos de oraciones sin generar fragmentos excesivamente pequeños.

Sin embargo, el algoritmo deberá procurar respetar límites naturales del texto:

1. Párrafos.  
2. Oraciones.  
3. Palabras.  
4. Caracteres, únicamente cuando no exista otra alternativa.

Por lo tanto, los chunks podrán contener menos caracteres que el máximo configurado.

### **2.3. Overlap entre chunks**

El parámetro `chunk_overlap` representa la cantidad de texto compartida entre fragmentos consecutivos.

Se utilizará inicialmente un valor de **150 caracteres**.

El objetivo es reducir la pérdida de contexto cuando una explicación queda dividida entre dos fragmentos.

Ejemplo con cortes por posición:

| Chunk | Posiciones del texto |
| ----- | ----- |
| 1 | 0–999 |
| 2 | 850–1849 |
| 3 | 1700–2699 |
| 4 | 2550–3549 |
| 5 | 3400–4399 |

Cada fragmento comparte 150 caracteres con el anterior.

Cuando se respeten límites de párrafos u oraciones, el solapamiento efectivo podrá variar ligeramente.

### **2.4. Cálculo del desplazamiento**

El desplazamiento entre fragmentos se calcula mediante:

**Desplazamiento \= chunk*size − chunk*overlap**

Con la configuración inicial:

**Desplazamiento \= 1000 − 150 \= 850 caracteres**

Esto significa que, en un algoritmo basado en posiciones, cada nuevo fragmento comienza 850 caracteres después del anterior.

### **2.5. Estimación de la cantidad de chunks**

Para un documento de longitud `L`, tamaño de chunk `C` y overlap `O`, la cantidad aproximada de fragmentos puede calcularse mediante:

**N \= 1 \+ ceil(max(0, L − C) / (C − O))**

Donde:

* `N`: cantidad de chunks.  
* `L`: longitud del texto limpio en caracteres.  
* `C`: tamaño máximo de cada chunk.  
* `O`: cantidad de caracteres de overlap.  
* `ceil`: redondeo hacia arriba al entero siguiente.

Para un documento de 10.000 caracteres:

* `L = 10000`  
* `C = 1000`  
* `O = 150`

El cálculo es:

**N \= 1 \+ ceil((10000 − 1000\) / 850\)**

**N \= 12 chunks**

Esta fórmula supone un texto continuo y cortes por posición. La cantidad real puede variar cuando se respetan límites semánticos o estructurales.

Para documentos vacíos, la cantidad de chunks será cero.

---

## **3\. Validación del límite de tokens**

Aunque el chunking se configure en caracteres, los modelos de embeddings procesan tokens.

La relación entre caracteres y tokens no es fija y depende del idioma, las palabras utilizadas, la puntuación y el tokenizador.

Por este motivo, un chunk de 1000 caracteres no garantiza una cantidad específica de tokens.

### **3.1. Restricción del modelo**

El modelo predeterminado admite entradas de hasta 512 tokens.

Antes de generar un embedding, el sistema deberá verificar que el texto completo enviado al modelo no supere su longitud máxima.

Esta validación deberá considerar:

* El texto del chunk.  
* El prefijo requerido por el modelo.  
* Los tokens especiales incorporados por el tokenizador.

### **3.2. Manejo de chunks demasiado largos**

Si un chunk supera el límite de tokens:

1. Se identificará la longitud real utilizando el tokenizador del modelo.  
2. Se dividirá el fragmento en unidades más pequeñas.  
3. Se conservarán los metadatos del documento original.  
4. Se aplicará el overlap cuando corresponda.  
5. Se generarán embeddings únicamente para fragmentos compatibles con el modelo.

El sistema deberá evitar el truncamiento silencioso de contenido relevante.

---

## **4\. Generación de embeddings**

Cada chunk será convertido en un vector numérico mediante `EmbeddingModel`.

Para el modelo predeterminado, cada vector tendrá 384 dimensiones.

### **4.1. Procesamiento de documentos**

El flujo de generación será:

1. Extraer el texto del documento.  
2. Limpiar y normalizar el contenido.  
3. Dividir el texto en chunks.  
4. Validar el tamaño de cada chunk.  
5. Incorporar el prefijo correspondiente al modelo.  
6. Generar los embeddings por lotes.  
7. Almacenar los chunks, embeddings y metadatos en `VectorStore`.

La generación por lotes permitirá reducir la sobrecarga del procesamiento individual.

### **4.2. Procesamiento de consultas**

Cuando el usuario ejecute una búsqueda:

1. Se recibirá el prompt.  
2. Se aplicará el prefijo de consulta correspondiente.  
3. Se generará su embedding.  
4. Se ejecutará la búsqueda vectorial.  
5. Se recuperarán los fragmentos más similares.  
6. Se agruparán los resultados por documento.

Los embeddings de las consultas y de los documentos deberán generarse utilizando el mismo modelo.

---

## **5\. Cálculo de similitud**

La búsqueda vectorial utilizará una medida de similitud entre el embedding de la consulta y los embeddings de los documentos.

Para la configuración inicial se propone utilizar **similitud coseno**.

### **5.1. Similitud coseno**

La similitud coseno mide la orientación relativa entre dos vectores.

Su fórmula es:

**sim(A, B) \= (A · B) / (\|\|A\|\| × \|\|B\|\|)**

Donde:

* `A`: embedding de la consulta.  
* `B`: embedding del chunk.  
* `A · B`: producto escalar.  
* `||A||` y `||B||`: normas de los vectores.

La similitud coseno puede tomar valores entre \-1 y 1\.

Valores mayores indican una mayor similitud vectorial.

### **5.2. Puntaje de similitud**

El sistema deberá transformar los resultados del motor vectorial a una representación consistente para su presentación.

El parámetro `--min-score` utilizará un puntaje comprendido entre 0 y 1\.

La transformación deberá definirse explícitamente y aplicarse de manera uniforme.

Este puntaje representa una medida de similitud, no una probabilidad de relevancia.

Por ejemplo, un puntaje de 0.85 no significa que exista un 85 % de probabilidad de que el documento sea relevante.

### **5.3. Agrupación por documento**

Los resultados recuperados inicialmente corresponden a chunks individuales.

Posteriormente, `SemanticSearch` agrupará los fragmentos pertenecientes al mismo documento.

Cada archivo aparecerá una sola vez en los resultados finales, acompañado por sus fragmentos relevantes.

El parámetro `--top` limitará la cantidad de documentos presentados, no la cantidad de chunks recuperados.

---

## **6\. Persistencia y reconstrucción del índice**

La configuración utilizada para generar los chunks deberá registrarse junto con los metadatos del índice.

Se almacenarán:

* Modelo de embeddings.  
* Tamaño de chunk.  
* Overlap.  
* Versión del esquema.

### **6.1. Cambios de configuración**

Si cambia el tamaño de chunk o el overlap, los fragmentos previamente generados dejarán de corresponder con la nueva configuración.

En ese caso, será necesario reconstruir el índice afectado.

Si se selecciona otro modelo de embeddings, se utilizará su índice independiente.

No deberán mezclarse embeddings generados por modelos diferentes dentro de una misma colección.

### **6.2. Sincronización incremental**

Cuando un documento no haya cambiado, se reutilizarán sus chunks y embeddings existentes.

Cuando su contenido cambie, deberán regenerarse los fragmentos y embeddings correspondientes.

La actualización deberá mantener la consistencia entre el catálogo de archivos y el almacenamiento vectorial.

---

## **7\. Evaluación de la configuración**

Los valores iniciales de chunking deberán considerarse parámetros de partida.

La configuración definitiva podrá determinarse mediante pruebas sobre documentos y consultas representativas.

### **7.1. Configuraciones propuestas**

| Configuración | Chunk size | Overlap |
| ----- | ----: | ----: |
| A | 500 | 75 |
| B | 1000 | 150 |
| C | 1500 | 225 |

Todas las configuraciones utilizan un overlap equivalente al 15 % del tamaño máximo del chunk.

Los fragmentos deberán validarse siempre contra el límite de tokens del modelo.

### **7.2. Metodología de evaluación**

Se propone preparar inicialmente un conjunto de aproximadamente 20 consultas para las cuales se conozcan los documentos relevantes.

Cada configuración deberá evaluarse utilizando los mismos documentos y consultas.

Las métricas recomendadas son:

* **Recall@5:** proporción de documentos relevantes recuperados entre los primeros cinco resultados.  
* **MRR (Mean Reciprocal Rank):** mide la posición del primer resultado relevante.  
* **Tiempo de indexación:** duración del procesamiento inicial.  
* **Cantidad de chunks:** número total de fragmentos generados.  
* **Espacio de almacenamiento:** tamaño del índice vectorial resultante.

La selección final deberá priorizar la calidad de recuperación, considerando también el costo computacional y el almacenamiento.

---

## **8\. Configuración técnica inicial**

La configuración propuesta para la primera versión es:

| Parámetro | Valor |
| ----- | ----- |
| Modelo predeterminado | `intfloat/multilingual-e5-small` |
| Librería de embeddings | `sentence-transformers` |
| Dimensiones del embedding | 384 |
| Longitud máxima del modelo | 512 tokens |
| Chunk size | 1000 caracteres |
| Chunk overlap | 150 caracteres |
| Porcentaje de overlap | 15 % |
| Similitud vectorial | Coseno |
| Almacenamiento vectorial | ChromaDB |
| Cantidad predeterminada de resultados | 5 documentos |
| Ejecución | Local |

Estos valores constituyen la configuración inicial de referencia para el desarrollo.

La arquitectura deberá permitir utilizar otros modelos y ajustar los parámetros de chunking sin modificar la lógica principal de la aplicación.

# **Especificación de pruebas automatizadas**

## **1\. Objetivo**

Verificar el funcionamiento de `semantic-search` mediante cinco casos de prueba reproducibles, utilizando documentos con contenido conocido y resultados esperados explícitos.

Las pruebas deben implementarse utilizando `pytest`.

### **Configuración común**

* **Modelo:** `intfloat/multilingual-e5-small`.  
* **Chunk size:** 1000 caracteres.  
* **Chunk overlap:** 150 caracteres.  
* **Base de datos relacional:** SQLite.  
* **Almacenamiento vectorial:** ChromaDB.  
* **Directorio de pruebas:** `tests/`.  
* **Directorio de documentos:** `tests/fixtures/`.

### **Reglas generales**

1. Todos los documentos generados deben utilizar exactamente el contenido especificado.  
2. Las pruebas deben ejecutarse automáticamente, sin intervención manual.  
3. Cada prueba debe utilizar un directorio temporal independiente.  
4. No deben modificarse los índices ni los documentos reales del usuario.  
5. Las verificaciones deben implementarse mediante aserciones de `pytest`.  
6. No deben utilizarse embeddings simulados en las pruebas de búsqueda semántica.  
7. Las pruebas deben ejecutarse utilizando únicamente el modelo predeterminado.  
8. Una prueba se considera aprobada solamente cuando todas sus aserciones se cumplen.

---

## **2\. DOC-001: Extracción de contenido de un PDF**

### **Objetivo**

Verificar que `PdfProcessor` extraiga correctamente el texto de un documento PDF y conserve el número de página de origen.

### **Documento**

**Nombre:** `documento_prueba.pdf`

**Ubicación:** `tests/fixtures/documento_prueba.pdf`

### **Generación**

Utilizar `reportlab` para generar un PDF de exactamente tres páginas.

Cada página debe contener únicamente el siguiente texto, sin encabezados ni pies de página adicionales.

**Página 1:**

La inteligencia artificial permite desarrollar sistemas capaces de realizar tareas que normalmente requieren inteligencia humana.

**Página 2:**

El aprendizaje automático utiliza algoritmos para identificar patrones y relaciones en conjuntos de datos.

**Página 3:**

Las bases de datos vectoriales permiten recuperar información mediante comparaciones de similitud semántica.

Guardar el documento con el nombre indicado.

### **Ejecución**

1. Generar el PDF.  
2. Crear una instancia de `PdfProcessor`.  
3. Ejecutar `extract(path)` utilizando la ruta absoluta del documento.  
4. Obtener el texto y los metadatos de las páginas.

### **Verificaciones**

* **DOC-001-A:** el PDF contiene exactamente tres páginas.  
* **DOC-001-B:** se recuperan exactamente tres unidades de contenido.  
* **DOC-001-C:** la primera unidad contiene exactamente el texto de la página 1\.  
* **DOC-001-D:** la segunda unidad contiene exactamente el texto de la página 2\.  
* **DOC-001-E:** la tercera unidad contiene exactamente el texto de la página 3\.  
* **DOC-001-F:** los números de página recuperados son 1, 2 y 3, respectivamente.  
* **DOC-001-G:** no se producen excepciones durante la extracción.

### **Resultado esperado**

Las siete verificaciones deben cumplirse.

### **Implementación**

Archivo: `tests/test_pdf_processor.py`

Función: `test_pdf_extraction_preserves_pages`

---

## **3\. DOC-002: Extracción de párrafos y tablas de un DOCX**

### **Objetivo**

Verificar que `DocxProcessor` extraiga párrafos y tablas conservando el orden del contenido.

### **Documento**

**Nombre:** `documento_prueba.docx`

**Ubicación:** `tests/fixtures/documento_prueba.docx`

### **Generación**

Utilizar `python-docx` para crear un documento nuevo.

Insertar los siguientes elementos en el orden indicado.

**Elemento 1: Párrafo**

El aprendizaje automático permite identificar patrones en conjuntos de datos y construir modelos predictivos.

**Elemento 2: Tabla**

Crear una tabla de dos columnas y dos filas.

| Concepto | Descripción |
| ----- | ----- |
| Embeddings | Representaciones vectoriales de información textual. |

**Elemento 3: Párrafo**

Las bases de datos vectoriales permiten recuperar documentos mediante búsquedas por similitud semántica.

Guardar el documento como `documento_prueba.docx`.

No agregar títulos, encabezados, pies de página ni párrafos adicionales.

### **Ejecución**

1. Generar el documento.  
2. Crear una instancia de `DocxProcessor`.  
3. Ejecutar `extract(path)`.  
4. Recuperar el contenido textual extraído.

### **Verificaciones**

* **DOC-002-A:** aparece exactamente una vez el primer párrafo.  
* **DOC-002-B:** aparece exactamente una vez el segundo párrafo.  
* **DOC-002-C:** aparecen los cuatro valores de las celdas.  
* **DOC-002-D:** el orden del contenido es:  
  1. Primer párrafo.  
  2. Concepto.  
  3. Descripción.  
  4. Embeddings.  
  5. Representaciones vectoriales de información textual.  
  6. Segundo párrafo.  
* **DOC-002-E:** no se omite ningún elemento.  
* **DOC-002-F:** no se duplica ningún elemento.

### **Resultado esperado**

Las seis verificaciones deben cumplirse.

### **Implementación**

Archivo: `tests/test_docx_processor.py`

Función: `test_docx_extraction_preserves_content_order`

---

## **4\. CHK-001: División de texto y aplicación de overlap**

### **Objetivo**

Verificar que `TextChunker` divida correctamente el contenido respetando el tamaño máximo y el solapamiento configurado.

### **Documento**

**Nombre:** `chunk_test.txt`

**Ubicación:** `tests/fixtures/chunk_test.txt`

### **Generación**

Crear un archivo de texto UTF-8 con exactamente 3000 caracteres.

El contenido debe generarse repitiendo la secuencia:

`ABCDEFGHIJKLMNOPQRSTUVWXYZ`

hasta alcanzar exactamente 3000 caracteres.

No agregar saltos de línea ni espacios.

### **Configuración**

* `chunk_size = 1000`  
* `chunk_overlap = 150`

Para esta prueba se utilizará fragmentación por posiciones, sin aplicar cortes por párrafos u oraciones.

### **Ejecución**

1. Generar el archivo.  
2. Leer su contenido.  
3. Crear una instancia de `TextChunker(1000, 150)`.  
4. Ejecutar `split(text, source_metadata)`.  
5. Recuperar los chunks generados.

### **Verificaciones**

* **CHK-001-A:** el archivo original contiene exactamente 3000 caracteres.  
* **CHK-001-B:** se generan exactamente cuatro chunks.  
* **CHK-001-C:** los primeros tres chunks contienen exactamente 1000 caracteres.  
* **CHK-001-D:** el cuarto chunk contiene exactamente 450 caracteres.  
* **CHK-001-E:** el primer chunk corresponde a las posiciones 0 a 999\.  
* **CHK-001-F:** el segundo chunk corresponde a las posiciones 850 a 1849\.  
* **CHK-001-G:** el tercer chunk corresponde a las posiciones 1700 a 2699\.  
* **CHK-001-H:** el cuarto chunk corresponde a las posiciones 2550 a 2999\.  
* **CHK-001-I:** los últimos 150 caracteres de cada chunk completo coinciden con los primeros 150 caracteres del siguiente.  
* **CHK-001-J:** la reconstrucción del texto eliminando los solapamientos produce exactamente el contenido original.

### **Resultado esperado**

Las diez verificaciones deben cumplirse.

### **Implementación**

Archivo: `tests/test_text_chunker.py`

Función: `test_chunking_with_overlap`

---

## **5\. SYN-001: Sincronización incremental**

### **Objetivo**

Verificar que el sistema indexe documentos nuevos, evite reprocesar archivos sin cambios y actualice correctamente documentos modificados.

### **Documentos**

Crear una carpeta temporal llamada `sync_test`.

Dentro de ella generar tres archivos UTF-8.

**Archivo 1: `ia.txt`**

El aprendizaje automático permite identificar patrones en conjuntos de datos y construir modelos predictivos.

**Archivo 2: `seguridad.txt`**

La autenticación multifactor protege las cuentas contra accesos no autorizados.

**Archivo 3: `redes.txt`**

Los routers permiten comunicar dispositivos entre diferentes redes.

### **Primera ejecución**

1. Crear los tres documentos.  
2. Inicializar `IndexSynchronizer` con el modelo predeterminado.  
3. Ejecutar `synchronize()` sobre la carpeta temporal.

### **Verificaciones de la primera ejecución**

* **SYN-001-A:** SQLite contiene exactamente tres registros correspondientes a los documentos.  
* **SYN-001-B:** los tres registros tienen `status = ok`.  
* **SYN-001-C:** los tres registros tienen `chunk_count > 0`.  
* **SYN-001-D:** ChromaDB contiene los chunks correspondientes a los tres documentos.  
* **SYN-001-E:** `files_indexed = 3`.

### **Segunda ejecución**

Ejecutar nuevamente la sincronización sin modificar los documentos.

### **Verificaciones de la segunda ejecución**

* **SYN-001-F:** `files_indexed = 0`.  
* **SYN-001-G:** la cantidad de chunks permanece igual.  
* **SYN-001-H:** los hashes registrados no cambian.  
* **SYN-001-I:** no se generan nuevos embeddings.

### **Tercera ejecución**

Reemplazar completamente el contenido de `ia.txt` por el siguiente texto:

Los sistemas de inteligencia artificial generativa pueden producir texto, imágenes y otros contenidos a partir de instrucciones.

Ejecutar nuevamente la sincronización.

### **Verificaciones de la tercera ejecución**

* **SYN-001-J:** `files_indexed = 1`.  
* **SYN-001-K:** cambia el hash registrado de `ia.txt`.  
* **SYN-001-L:** los hashes de `seguridad.txt` y `redes.txt` permanecen iguales.  
* **SYN-001-M:** los chunks de `ia.txt` contienen el texto actualizado.  
* **SYN-001-N:** no permanecen chunks con el contenido anterior de `ia.txt`.  
* **SYN-001-O:** no se generan embeddings nuevos para `seguridad.txt` ni `redes.txt`.

### **Resultado esperado**

Las quince verificaciones deben cumplirse.

### **Implementación**

Archivo: `tests/test_index_synchronizer.py`

Función: `test_incremental_synchronization`

---

## **6\. SEA-001: Búsqueda semántica con el modelo predeterminado**

### **Objetivo**

Verificar que el sistema recupere documentos relacionados semánticamente con una consulta, incluso cuando no se utilizan exactamente las mismas palabras.

### **Modelo**

Utilizar exclusivamente:

`intfloat/multilingual-e5-small`

No utilizar embeddings simulados.

### **Documentos**

Crear una carpeta temporal llamada `semantic_test`.

Generar los siguientes archivos UTF-8.

**Archivo 1: `ia.txt`**

El aprendizaje automático permite identificar patrones en conjuntos de datos. Los algoritmos analizan ejemplos para construir modelos capaces de realizar predicciones.

**Archivo 2: `seguridad.txt`**

La autenticación multifactor agrega una capa adicional de protección a las cuentas. Para ingresar, el usuario debe proporcionar más de una forma de verificación de identidad.

**Archivo 3: `redes.txt`**

Los routers permiten conectar redes informáticas diferentes. Estos dispositivos encaminan paquetes de datos entre redes utilizando información de direccionamiento.

### **Preparación**

1. Crear los tres documentos.  
2. Inicializar el modelo predeterminado.  
3. Generar los chunks utilizando la configuración inicial.  
4. Generar los embeddings reales.  
5. Almacenar los resultados en ChromaDB.  
6. Confirmar que los tres documentos están indexados correctamente.

### **Consulta 1**

**Prompt:**

¿Cómo se puede impedir que una persona ingrese a una cuenta sin demostrar su identidad?

**Documento esperado:**

`seguridad.txt`

**Verificación SEA-001-A:**

`seguridad.txt` debe ocupar la primera posición del ranking.

### **Consulta 2**

**Prompt:**

¿Cómo aprenden los sistemas informáticos a realizar predicciones utilizando ejemplos?

**Documento esperado:**

`ia.txt`

**Verificación SEA-001-B:**

`ia.txt` debe ocupar la primera posición del ranking.

### **Consulta 3**

**Prompt:**

¿Qué dispositivos permiten enviar información entre distintas redes de computadoras?

**Documento esperado:**

`redes.txt`

**Verificación SEA-001-C:**

`redes.txt` debe ocupar la primera posición del ranking.

### **Verificaciones adicionales**

* **SEA-001-D:** cada documento aparece una sola vez en los resultados.  
* **SEA-001-E:** los resultados se presentan ordenados de mayor a menor similitud.  
* **SEA-001-F:** cada resultado incluye la ruta del documento.  
* **SEA-001-G:** cada resultado incluye al menos un fragmento recuperado.  
* **SEA-001-H:** el sistema utiliza el modelo `intfloat/multilingual-e5-small`.

### **Resultado esperado**

Las ocho verificaciones deben cumplirse.

### **Implementación**

Archivo: `tests/test_semantic_search.py`

Función: `test_semantic_search_with_default_model`

---

## **7\. Ejecución de las pruebas**

Las pruebas deben implementarse mediante `pytest` y ejecutarse automáticamente.

### **Estructura**

* `tests/`  
  * `conftest.py`  
  * `test_pdf_processor.py`  
  * `test_docx_processor.py`  
  * `test_text_chunker.py`  
  * `test_index_synchronizer.py`  
  * `test_semantic_search.py`  
  * `fixtures/`

### **Criterios generales de aprobación**

* Las cinco pruebas deben finalizar correctamente.  
* Todas las aserciones deben cumplirse.  
* Ninguna prueba debe modificar documentos reales del usuario.  
* Los archivos temporales deben eliminarse al finalizar.  
* Las pruebas deben poder repetirse sin depender de resultados de ejecuciones anteriores.  
* Los errores deben informar el identificador de la verificación fallida y los valores obtenidos.  
* No deben modificarse los resultados esperados para hacer pasar una prueba que falla.

### **Resultado esperado de la batería**

| ID | Prueba | Estado esperado |
| ----- | ----- | ----- |
| DOC-001 | Extracción PDF | PASS |
| DOC-002 | Extracción DOCX | PASS |
| CHK-001 | Chunking y overlap | PASS |
| SYN-001 | Sincronización incremental | PASS |
| SEA-001 | Búsqueda semántica | PASS |

La batería se considera aprobada únicamente cuando los cinco casos finalizan con estado `PASS`.

