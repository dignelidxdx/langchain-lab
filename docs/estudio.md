# Aula · Guía de operación

## Probar en cinco pasos

Desde la raíz, con Docker Desktop en ejecución y contenedores Linux, ejecuta `docker compose up -d --build studio`. El primer montaje descarga la imagen y los paquetes. Abre [el estudio](http://127.0.0.1:8501). No requiere claves ni el entorno Python de los notebooks.

1. Pulsa **Cargar ejemplo de RAG** en la barra lateral. Si hay varios documentos, selecciona solo Biblioteca.md. Importarlo dos veces no debe duplicar fragmentos.
2. Elige **Completa**, deja desactivada la redacción con Ollama y pulsa **Investigar y preparar borrador**. Deben aparecer tres pasajes y tres lecciones. Este modo copia el texto y propone ejercicios genéricos.
3. Cambia el número de lección para revisar la referencia y editar título, explicación, práctica y solución. El informe Markdown reúne el contenido y las evidencias. Tras cambiar fuentes o instrucciones, vuelve a investigar para sustituir el borrador.
4. Pulsa **Aprobar y generar descargas**. Abre la [muestra de una página](../descargas/demo.pdf), el [manual de tres páginas](../descargas/curso.pdf) y el [kit](../descargas/practicas.zip). La muestra contiene solo la primera lección sin solución. La edición completa incluye todas las lecciones del borrador aprobado y sus soluciones. Las páginas se ajustan al contenido, sin reproducir la paginación ni las ilustraciones del libro.
5. Descomprime el ZIP. Abre practica.md, responde y compara con soluciones.md. Para el repaso interactivo ejecuta `python repaso.py` con Python 3 desde esa carpeta. No instala paquetes ni califica automáticamente.

Para regenerar el ejemplo con comprobaciones de páginas, citas, duplicados, aislamiento y ZIP, ejecuta `docker compose exec studio python demo.py` y luego `docker compose cp studio:/studio/descargas/. ./descargas/`. El segundo comando reemplaza los ejemplos locales del mismo nombre. La prueba usa una biblioteca temporal.

## Trabajar con fuentes propias

Sube PDF con texto seleccionable, TXT o Markdown en UTF-8, o pega texto con un título. Límite de subida de 32 MB por archivo. Revisa los avisos de páginas vacías. Digitaliza previamente los escaneos con OCR. La extracción usa pypdf y no conserva la maquetación. Los párrafos largos se cortan en bloques de hasta 1400 caracteres. Cada versión tiene una huella de contenido. Selecciona las versiones que quieres consultar.

| Lectura | Alcance |
| --- | --- |
| Completa | Todos los fragmentos seleccionados en orden de importación. Para libros grandes empieza con un capítulo. |
| Léxica | Hasta cinco coincidencias de palabras en SQLite FTS5. Prueba «renovar» y luego «astronomía». |
| Vectorial | Hasta cinco vecinos por similitud de coseno en Qdrant integrado, filtrados por fuente. |
| Híbrida | Combina los dos rankings por reciprocidad de posición y conserva hasta cinco pasajes. |

En lectura completa sin modelo el objetivo se incluye en el informe y no filtra el material. Con redacción asistida, el modelo recibe el objetivo y un pasaje por llamada. Puede descartar bloques irrelevantes. El flujo valida que la cita sea literal. Revisa manualmente que respalde la explicación. La cercanía vectorial no garantiza relevancia. El estudio todavía no sintetiza capítulos entre sí ni compara autores de forma automática.

## Activar IA local

Con el estudio iniciado, ejecuta en la raíz los siguientes comandos. Reserva espacio para varios GB de imágenes y modelos. Las descargas requieren conexión.

```powershell
docker compose --profile ia up -d ollama
docker compose exec ollama ollama pull bge-m3
docker compose exec ollama ollama pull qwen2.5:3b
docker compose exec ollama ollama list
```

Prueba **Vectorial** con «¿Cómo alargar un préstamo?» y comprueba las referencias. Activa **Redactar con Ollama** para generar lecciones y soluciones. La primera consulta vectorial calcula los embeddings de las fuentes seleccionadas. Las siguientes reutilizan el índice. Si una cita falla, vuelve a investigar. Se reutilizan los resultados válidos para el mismo modelo, objetivo y pasaje. Si el equipo tiene poca memoria, usa lectura léxica sin modelo. El estudio no recurre a OpenAI.

## Operación y persistencia

- `docker compose ps` muestra el estado. Consulta errores con `docker compose logs --tail 50 studio`. Si el puerto está ocupado cambia solo el puerto del host en compose.yaml.
- `docker compose --profile ia stop` detiene los servicios. Para reiniciar usa `docker compose --profile ia up -d` o inicia únicamente studio.
- El volumen library conserva SQLite, Qdrant y la última aprobación. El volumen models guarda los modelos. Los borradores sin aprobar viven en la sesión. Descarga cada edición antes de aprobar otra. Para respaldar, detén las escrituras y copia el volumen library completo. SQLite y los vectores deben restaurarse juntos.
- En Python local, instala `uv pip install -r studio/requirements.txt` en un entorno 3.12 y ejecuta `.venv/Scripts/python.exe -m streamlit run studio/app.py --server.address 127.0.0.1` en Windows. Este proceso usa otra biblioteca en .data y espera Ollama en localhost:11434. La instalación del estudio es independiente de uv sync.

## Integración con una tienda o campus

La opción más sencilla es mantener el estudio privado en el equipo del autor. Entrega a la tienda únicamente los archivos aprobados para los que tengas derechos de distribución. Comprueba también los nombres de fuentes impresos en los PDF y en el kit.

1. Crea un producto y una edición, por ejemplo rag-inicial/v1. Asocia demo.pdf a la ficha pública. Guarda curso.pdf y practicas.zip en almacenamiento privado bajo esa edición. El informe y los originales quedan en el estudio.
2. En un campus con productos digitales, configura ambos archivos privados como recursos del producto y exige matrícula activa. Verifica con una cuenta sin matrícula que la descarga directa se rechace.
3. Para una tienda propia, vincula el identificador de precio del proveedor al producto en el servidor. Valida la firma del webhook, el estado del pago, el importe y la moneda. Registra cada evento una sola vez y crea el permiso sobre usuario, producto y edición. Revoca el permiso para nuevas descargas al recibir un reembolso confirmado.
4. Implementa una ruta autenticada como GET /cursos/{id}/descargas/{recurso}. Valida el permiso en cada solicitud, traduce el recurso permitido a una clave privada y devuelve una URL firmada de corta duración. Nunca aceptes una ruta arbitraria del navegador. Los pagos y esta ruta no forman parte del MVP.
5. En pruebas del proveedor, verifica compra, evento repetido, usuario ajeno, enlace vencido y reembolso. Un archivo ya descargado sigue en poder del comprador.

## Si alojas el estudio en un servidor privado

El Compose actual está orientado a un autor y enlaza el puerto a localhost. No tiene cuentas ni separación de bibliotecas. Antes de instalarlo en un servidor, fija las versiones e imágenes probadas y prepara un respaldo. Copia studio/ y compose.yaml al host Linux con Docker y ejecuta los mismos comandos de arranque. Para un autor, accede por túnel SSH con `ssh -L 8501:127.0.0.1:8501 usuario@servidor`. Abre el puerto local del túnel con el estudio local detenido. Comprueba la salud en /_stcore/health y repite la prueba de ejemplo. Mantén privados Ollama, el panel y los volúmenes.

Para varios autores, agrega autenticación, autorización por proyecto, trabajos en segundo plano y almacenamiento por usuario antes de habilitar el acceso. Migra los índices a un servicio Qdrant compartido con filtros de propietario obligatorios y los registros a una base transaccional. El archivo de última aprobación y el índice embebido actuales están diseñados para una sola instancia.
