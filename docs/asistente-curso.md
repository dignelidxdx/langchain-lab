# Asistente del curso de IA generativa

**Documento de diseño.** Consulta la [guía del estudio implementado](estudio.md) para conocer el alcance actual, las pruebas y los pasos de ejecución. Las funciones de revisión por capítulo y comparación entre autores siguen siendo objetivos de diseño.

El primer MVP será un investigador local para autores de cursos y manuales. Su entregable será un informe con referencias revisables. La consulta de pasajes y la comparación de buscadores servirán para comprobar cómo selecciona las fuentes.

**Estado actual.** La [consola](../README.md#mvp-agente-rag) indexa archivos Markdown y TXT por párrafos. El [flujo en Python](../src/langchain_lab/__init__.py) valida la pregunta, recupera hasta cinco coincidencias con SQLite FTS5 y pide una respuesta a OpenAI cuando hay resultados. La consulta actual no ordena por relevancia. El resto de esta guía describe la aplicación propuesta.

## Del libro al informe de investigación

La aplicación tendrá tres vistas. En **Biblioteca** se podrá pegar texto o importar un PDF con texto seleccionable, TXT o Markdown. En **Proyecto** se elegirán las fuentes, el objetivo, la audiencia y las preguntas que debe resolver el investigador. En **Informe** se podrá abrir cada referencia, pedir correcciones y aprobar una versión.

Por ejemplo, una autora selecciona dos libros y sus apuntes para preparar un taller de tres horas sobre memoria en agentes. Pide comparar la persistencia del estado con el historial de mensajes y encontrar un ejercicio para principiantes. La duración y el nivel son instrucciones del proyecto. Los libros aportan evidencia y los apuntes pueden aportar preferencias editoriales si la autora los marca como tales.

### Al incorporar una fuente

1. Guardar una copia local y calcular una huella del contenido para reconocer duplicados. Si el texto se pega directamente, solicitar un título y numerar sus párrafos.
2. Extraer el texto por página y reconstruir el índice de capítulos y secciones. Mostrar las páginas sin texto para revisión. Un PDF escaneado necesitará reconocimiento óptico de caracteres antes de incluirlo.
3. Guardar en SQLite la versión, el índice, los pasajes originales y su ubicación. Distinguir la página del archivo de la numeración impresa. Conservar los párrafos como referencia cuando no haya páginas.
4. Crear un resumen por sección y otro por capítulo. Usarlos para orientar la lectura y volver siempre al texto original para citar.
5. Calcular embeddings locales de los fragmentos y guardar en Qdrant sus vectores con identificadores de fuente, versión y pasaje. Marcar la versión como disponible cuando ambos índices estén completos.

### Al solicitar una investigación

El investigador trabajará por etapas para que un libro pueda superar la capacidad de lectura del modelo en una sola llamada.

```mermaid
flowchart TD
    A[Objetivo y fuentes elegidas] --> B[Revisar índices y planificar preguntas]
    B --> C[Buscar pasajes y leer secciones]
    C --> D[Registrar evidencias por pregunta]
    D --> E{¿Falta cobertura?}
    E -->|Sí, quedan intentos| C
    E -->|No o se alcanzó el límite| F[Redactar informe y señalar vacíos]
    F --> G[Validar referencias]
    G --> H[Revisión del autor]
```

Para una pregunta puntual, combinar coincidencias léxicas y semánticas, limitar ambas búsquedas a las versiones elegidas y ampliar la lectura a los párrafos vecinos. Para revisar un libro entero, recorrer cada capítulo en orden y registrar qué secciones se leyeron, se omitieron o quedaron pendientes. Una búsqueda de cinco pasajes no acredita cobertura completa.

El estado del grafo guardará el proyecto, las versiones seleccionadas, las preguntas pendientes, las secciones revisadas, las evidencias y el borrador. Persistir el progreso después de cada sección permitirá reanudar una investigación interrumpida. Como límite inicial, realizar hasta dos búsquedas adicionales por pregunta sin evidencia suficiente.

### Qué recibe el autor

El informe en Markdown incluirá objetivos, hallazgos por pregunta, diferencias entre fuentes, vacíos, cobertura y propuestas didácticas. Cada hallazgo enlazará con su evidencia. Ejemplo ficticio de una ficha del informe:

| Campo | Ejemplo |
| --- | --- |
| Hallazgo | El punto de control permite retomar el estado de una ejecución. |
| Referencia | Libro A, versión 1, capítulo 3, página 42 del PDF, párrafo 2. |
| Evidencia original | «Al reanudar el hilo se recupera el estado guardado». |
| Propuesta del investigador | Interrumpir un flujo y comparar su estado antes y después de reanudarlo. |
| Pendiente | La fuente no especifica cuánto tiempo se conserva el estado. |

El sistema comprobará que cada referencia pertenezca al proyecto y que el extracto exista en la versión citada. El autor revisará si el fragmento sustenta la conclusión. Tras la aprobación, el diseñador instruccional recibirá el informe, las instrucciones editoriales y los identificadores de las fuentes para consultar los originales. La generación del curso y la exportación a PDF quedan para la siguiente etapa.

## Una pregunta de principio a fin

Supongamos que una clase contiene este fragmento inventado para el ejemplo.

> Un checkpoint guarda el estado del grafo en cada paso. Al reanudar el hilo, se puede recuperar el último estado guardado.

El estudiante pregunta **«¿Cómo continúo mi flujo después de una interrupción?»**

1. Al importar la clase, el sistema convierte el fragmento en una lista de números que representa su significado, llamada *embedding*. Guarda ese vector en Qdrant junto con el texto, el módulo, el archivo y la sección.
2. Al consultar, convierte la pregunta en otro vector con el mismo modelo. Busca los cinco vectores más cercanos por similitud de coseno. Así puede encontrar el pasaje aunque el estudiante desconozca la palabra «checkpoint».
3. El modelo de lenguaje recibe la pregunta y los textos recuperados con sus identificadores. Una respuesta esperada sería «Reanuda el mismo hilo para recuperar el último estado guardado en un checkpoint [1]».
4. Al abrir **[1]**, el estudiante ve el pasaje original y su ubicación en la clase. Si la evidencia es insuficiente, la aplicación debe indicarlo.

La base vectorial selecciona candidatos. La similitud por sí sola no demuestra que un pasaje responda la pregunta.

## Cómo encaja en el proyecto

| Componente | Función propuesta |
| --- | --- |
| Interfaz en Streamlit | Elegir módulo y modo de búsqueda, preguntar y desplegar pasajes y fuentes. |
| LangGraph | Mantener el flujo controlado y elegir el buscador dentro de `retrieve` según el modo seleccionado. |
| LangChain | Conectar el modelo de embeddings y el modelo de respuesta con el flujo. |
| SQLite FTS5 | Buscar términos como `StateGraph` y ordenar por BM25. Es la variante sin vectores de este laboratorio. |
| Qdrant local | Guardar la colección del curso en `.data/qdrant/` y buscar por significado. |

Para una primera versión de un solo usuario, la interfaz llamaría directamente al grafo en Python. El [modo local del cliente de Qdrant](https://github.com/qdrant/qdrant-client#local-mode) permite persistir los datos en disco sin levantar un servidor. El diseño propone Ollama para la generación y BGE-M3 para los embeddings locales. La elección final del modelo generativo dependerá de la memoria disponible. Si un modelo local falla, la aplicación deberá informar el problema sin enviar el material a un proveedor externo.

## Preparar el material

El punto de partida es [el notebook de introducción](../updatelangchain/1-langchainintro.ipynb). Para usarlo con la consola actual, copia las explicaciones relevantes a un archivo Markdown dentro de `documentos/` y separa los párrafos con líneas en blanco. La ingesta actual agrega filas en cada ejecución y puede duplicarlas.

Para el MVP, el importador leería celdas Markdown y ejemplos de código sin ejecutar notebooks ni incluir salidas. Los enlaces abreviados del curso requieren las URL completas o copias locales antes de incorporar los demás módulos.

- Dividir por sección y conservar juntos cada ejemplo y su explicación cuando sea posible.
- Usar el mismo identificador en ambos índices, derivado de la ruta relativa, la sección y la posición del fragmento. Guardar también la celda de origen para navegar al notebook.
- Al reimportar, actualizar los fragmentos modificados y retirar del índice los que ya no existan en esa fuente. Si cambia el modelo de embeddings, reconstruir los vectores de la colección.

## Cómo evaluar la primera versión

Ejecutar las mismas preguntas con ambos buscadores. Mantener fijos los documentos, el modelo de respuesta y las instrucciones. Registrar los pasajes recuperados antes de juzgar la respuesta.

| Caso de evaluación | Resultado esperado |
| --- | --- |
| ¿Qué guarda un checkpoint? | El pasaje de checkpoints aparece entre los primeros cinco. |
| ¿Cómo continúo mi flujo después de una interrupción? | Comparar la posición del mismo pasaje en ambos modos. |
| ¿Cuál es el precio del curso? | Si el material omite el precio, el asistente se abstiene incluso si encontró la palabra «curso». |
| Una respuesta cita [9] y solo se entregaron [1] y [2] | El control de salida bloquea la respuesta y explica que no pudo validar la cita. |

Para medir la recuperación, calcular el porcentaje de preguntas con respuesta cuyo pasaje esperado aparece entre los primeros cinco. Medir por separado los aciertos de abstención y revisar si cada cita respalda la afirmación. Hoy el flujo agrega una lista de fuentes cuando faltan citas o son inválidas. El bloqueo propuesto requiere cambiar ese comportamiento.

Para aceptar el MVP, preparar los modelos y desconectar la red. Importar dos libros, reimportar uno sin duplicarlo y crear un proyecto que solo incluya el primero. Pedir una revisión completa, interrumpirla y reanudarla. Comprobar que el informe registre todos los capítulos, que cada cita abra el pasaje correcto y que una pregunta respondida únicamente por el segundo libro quede marcada como pendiente. Aprobar y guardar el informe en Markdown.
