Vamos a preparar el **Plan 0010 — Calidad de recuperación y robustez operativa de Semantic Search**.

Los Planes 0001 a 0009 ya fueron implementados. Durante las pruebas manuales y una auditoría técnica posterior identificamos problemas de calidad semántica, carga del modelo, recuperación vectorial y procesamiento documental.

El objetivo es planificar correcciones fundamentadas en evidencia, sin modificar componentes innecesariamente.

**Esta etapa es exclusivamente de planificación. No implementes código.**

## 1. Preparación

Antes de elaborar el plan:

1. Leé completamente `.github/copilot-instructions.md`.
2. Leé `spec/Semantic Search.md`.
3. Revisá los Planes 0004, 0005, 0006, 0008 y 0009.
4. Inspeccioná los componentes involucrados:
- `embedding_model.py`
- `semantic_search.py`
- `vector_store.py`
- `index_synchronizer.py`
- `cli/commands.py`
- `document_processing/`
- `config.py`
- `pyproject.toml`
5. Revisá las pruebas existentes y los resultados de la auditoría técnica.
6. Utilizá las skills del proyecto correspondientes a planificación y análisis técnico.

No presupongas que todas las recomendaciones de la auditoría deben implementarse.

## 2. Objetivo

Diseñar un plan de mejoras que permita:

- Garantizar el funcionamiento local y offline después de descargar el modelo.
- Evitar cargas duplicadas innecesarias del modelo de embeddings.
- Mejorar la relevancia de los documentos recuperados.
- Evaluar objetivamente el ranking mediante consultas conocidas.
- Investigar y robustecer la recuperación exacta de ChromaDB.
- Reducir defectos de limpieza y fragmentación documental.
- Preservar la integridad del índice y la compatibilidad con la CLI existente.

## 3. Áreas de trabajo

### A. Carga local del modelo

La auditoría confirmó que, con las versiones actuales, el modelo almacenado en caché puede intentar consultar Hugging Face Hub.

Planificá:

1. Resolución segura del snapshot local completo.
2. Carga offline cuando el modelo ya está disponible.
3. Descarga inicial únicamente cuando sea necesaria.
4. Manejo explícito de caché ausente o incompleta.
5. Pruebas sin conectividad.
6. Compatibilidad con `intfloat/multilingual-e5-small`.

No propongas configurar `HF_TOKEN` como solución obligatoria.

No cambies el modelo predeterminado.

### B. Reutilización del modelo

Actualmente una búsqueda normal puede crear dos instancias de `EmbeddingModel`:

- Una desde `IndexSynchronizer`.
- Otra desde `SemanticSearch`.

Evaluá alternativas para compartir una única instancia durante la ejecución.

Compará:

- Inyección de dependencia.
- Caché de proceso controlada.
- Otras alternativas compatibles con la arquitectura existente.

Considerá:

- Ciclo de vida.
- Separación entre modelos.
- Concurrencia.
- Memoria.
- Compatibilidad con pruebas y contratos públicos.

No cambies todavía las firmas públicas.

### C. Calidad de recuperación semántica

La auditoría encontró que el score de documento utiliza el máximo de todos sus chunks.

Esto puede favorecer documentos extensos frente a documentos cortos.

Planificá una evaluación comparativa entre:

1. Ranking actual por máximo chunk.
2. Promedio de los mejores tres chunks.
3. Promedio ponderado de los mejores chunks.
4. Otras alternativas solo si existe una justificación técnica concreta.

Utilizá un corpus controlado con consultas y documentos relevantes conocidos.

Incorporá casos como:

- `medicina`
- `senado`
- `Power Automate`
- Consultas descriptivas.
- Consultas cortas.
- Documentos extensos frente a documentos breves.
- Contenido en español e inglés.

Definí cómo medir:

- Recall@5.
- MRR.
- Posición del documento esperado.
- Distribución de puntajes.
- Efecto de la longitud documental.

**No elijas una nueva estrategia de ranking sin evidencia comparativa.**

Mantené el modelo predeterminado durante esta evaluación.

### D. Recuperación exacta de ChromaDB

Durante las pruebas manuales apareció:

`Vector store returned an incomplete search result: expected 809 chunks, received 808`

El problema fue intermitente y no se reprodujo durante la auditoría.

Planificá:

1. Pruebas reproducibles con filtros y actualizaciones recientes.
2. Verificación de conteos entre SQLite y ChromaDB.
3. Evaluación de reintentos controlados.
4. Diagnóstico de chunks faltantes.
5. Preservación de las garantías de integridad.

No autorices resultados parciales silenciosos.

No propongas reconstruir automáticamente todo el índice como primera respuesta.

Si la causa sigue sin confirmarse, documentá la incertidumbre y evitá introducir correcciones especulativas.

### E. Procesamiento documental

La auditoría identificó:

- Palabras cortadas por overlap posicional.
- Caracteres Unicode privados.
- Saltos de línea y espacios excesivos.
- Guiones de final de línea.
- Pérdida de estructura en tablas y código.

Planificá mejoras conservadoras:

1. Alinear el inicio de chunks con fronteras de palabras cuando sea posible.
2. Evaluar eliminación de caracteres privados no significativos.
3. Mejorar la normalización de texto sin destruir párrafos, tablas o código.
4. Conservar referencias a páginas, diapositivas y secciones.
5. Determinar cuándo una modificación requiere reindexación.
6. Incorporar pruebas de regresión con documentos representativos.

No propongas eliminar indiscriminadamente caracteres ni unir todas las líneas.

### F. Archivos generados durante las pruebas

La auditoría confirmó que `resultado.txt`, generado mediante redirección, fue indexado porque estaba dentro del directorio examinado.

Evaluá si corresponde:

- Mantener el comportamiento actual y documentarlo.
- Incorporar patrones de exclusión configurables en una etapa posterior.

No implementes exclusiones automáticas sin una decisión explícita.

## 4. Restricciones

- No implementar código.
- No modificar pruebas existentes.
- No ejecutar pruebas durante la planificación.
- No instalar ni actualizar dependencias.
- No modificar la especificación.
- No cambiar el modelo predeterminado.
- No modificar el índice real ni los documentos de `C:\Temp\semantic-test`.
- No ejecutar reindexaciones.
- No modificar ranking, chunking o persistencia durante esta etapa.
- No realizar commits ni pushes.
- No publicar en PyPI.
- No agregar funcionalidades ajenas a los problemas identificados.

## 5. Entregable

Creá `plan/plan-0010-retrieval-quality.md`, siguiendo las convenciones de los planes anteriores.

El documento debe incluir:

1. Objetivo y alcance.
2. Estado actual y problemas confirmados.
3. Causas raíz y evidencias.
4. Diseño propuesto por área.
5. Alternativas técnicas y sus ventajas/desventajas.
6. Estrategia de evaluación de calidad.
7. Archivos y contratos involucrados.
8. Pruebas propuestas.
9. Riesgos y compatibilidad.
10. Criterios de aceptación.
11. Decisiones que requieren aprobación.
12. Orden recomendado de implementación.

Separá claramente:

- Correcciones necesarias para cumplir la especificación.
- Mejoras de calidad que requieren evaluación.
- Problemas cuya causa todavía no está confirmada.

No conviertas hipótesis en requisitos ni modifiques el comportamiento aprobado sin una decisión explícita.

**No implementes el Plan 0010 todavía.**

Al finalizar, presentá un resumen ejecutivo, las decisiones pendientes y los riesgos identificados para que podamos revisar y aprobar el plan antes de autorizar su implementación.
