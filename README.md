# LangChain Lab

## Aula · Estudio local de cursos

Ejecuta `docker compose up -d --build studio` desde la raíz y abre [Aula](http://127.0.0.1:8501). Selecciona **Cargar ejemplo de RAG**, investiga y aprueba la edición para descargar los archivos.

- [Instalación, prueba, IA local y conexión a producción](docs/estudio.md)
- [Muestra](descargas/demo.pdf) · [Curso completo](descargas/curso.pdf) · [Prácticas](descargas/practicas.zip)

La consola de OpenAI descrita más abajo es independiente del estudio.

Un espacio de aprendizaje para crear un curso práctico sobre LangChain y el desarrollo de aplicaciones con modelos de lenguaje. El contenido del curso se generará con Vinit y se organizará alrededor de ejercicios que permitan aprender construyendo.

## Idea del curso

La propuesta es avanzar desde los conceptos esenciales hasta pequeños proyectos, usando ejemplos ejecutables y práctica guiada. Cada módulo debería ayudar a entender no solo qué hace una herramienta, sino también cuándo usarla y cómo integrarla en una aplicación.

El repositorio funciona como laboratorio del curso: aquí se reunirán notebooks, ejemplos y materiales de apoyo. El primer material de trabajo es una introducción a LangChain en `updatelangchain/1-langchainintro.ipynb`.

## Enfoque práctico

- Aprender con ejercicios y ejemplos que se puedan ejecutar y modificar.
- Construir las ideas paso a paso, desde una introducción hasta aplicaciones pequeñas.
- Registrar el contenido del curso en notebooks y código del repositorio.
- Usar Vinit para generar y desarrollar los materiales del curso.

## Estructura actual

```text
.
├── src/langchain_lab/       # Paquete Python del proyecto
└── updatelangchain/         # Notebooks y materiales del curso
```

## Empezar

Se requiere Python 3.12.16. El proyecto usa `uv` para crear el entorno e instalar las dependencias declaradas en `pyproject.toml`.

```powershell
uv python install 3.12.16
uv sync
uv run python -m ipykernel install --user --name langchain-lab --display-name "Python 3.12.16 (langchain-lab)"
```

En VS Code, abre `updatelangchain/1-langchainintro.ipynb` y elige el kernel **Python 3.12.16 (langchain-lab)**. También puedes seleccionar el intérprete del entorno `.venv` creado por `uv`.

Configura la clave de OpenAI en un archivo `.env` en la raíz del repositorio:

```dotenv
OPENAI_API_KEY=tu_clave
```

No subas ese archivo al repositorio. Luego ejecuta las celdas del notebook en orden. El modelo configurado en el ejemplo debe estar disponible para tu cuenta de OpenAI.

## Estado

En desarrollo. Los módulos, ejercicios e instrucciones de instalación se irán completando a medida que se genere el curso.

## MVP: agente RAG

La consola descrita aquí ya existe. La [guía del asistente del curso](docs/asistente-curso.md) explica cómo ampliarla con búsqueda vectorial, una interfaz y evaluaciones. Esas ampliaciones están en fase de diseño.

El primer agente usa LangGraph para controlar el flujo, SQLite FTS5 para recuperar texto sin embeddings (vectorless RAG) y un modelo de OpenAI para responder con fuentes. Las entradas se validan y el agente responde cuando no encuentra evidencia.

Coloca archivos `.txt` o `.md` en una carpeta, indexa y consulta:

```powershell
uv sync
uv run langchain-lab ingest .\documentos
uv run langchain-lab ask "¿Qué dicen los documentos sobre el tema?"
```

La base local se guarda en `.data/knowledge.db` (ignorada por Git). Configura `OPENAI_API_KEY` en `.env`. Es una base didáctica: la recuperación es léxica y las comprobaciones de respuesta son básicas; no sustituye una evaluación sistemática ni filtros de seguridad especializados.
