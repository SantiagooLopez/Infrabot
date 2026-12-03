# Agente de Infraestructura de TI · Ruta 2

Asistente en español con recuperación de fuentes, calculadora de disponibilidad y selección dinámica de ejemplos. El bot usa Telegram por long polling y Gemini para redactar. Python ejecuta la decisión, la recuperación y los cálculos.

## Prueba local

Con Python 3.12 o posterior, desde la raíz del repositorio. La aplicación usa la biblioteca estándar de Python.

```powershell
python -X utf8 -m infra_bot validar-datos
python -X utf8 -m infra_bot evaluar-rag
python -X utf8 -m infra_bot demo
python -X utf8 -m infra_bot preguntar --local "¿Qué es un SLA?"
python -X utf8 -m infra_bot preguntar --local "/sla 99.9 30 dias"
python -X utf8 -m unittest discover -s tests -v
```

La opción `--local` muestra el fragmento recuperado o el resultado de la herramienta directamente. Sirve para comprobar los componentes sin servicios externos. El modo con Gemini redacta con el contexto construido por el agente.

## Cuentas y configuración

1. En Telegram, abre [@BotFather](https://t.me/BotFather), envía `/newbot` y guarda el token que te entrega. [Documentación de Telegram](https://core.telegram.org/bots/faq)
2. Crea una clave en [Google AI Studio](https://aistudio.google.com/apikey). Confirma que el modelo configurado esté habilitado para tu proyecto. [Guía de claves](https://aistudio.google.com/docs/api-key)
3. Copia `.env.example` a `.env` y llena `TELEGRAM_BOT_TOKEN` y `GEMINI_API_KEY`. `GEMINI_MODEL` se puede ajustar. Para restringir quién puede usar el bot, configura `TELEGRAM_ALLOWED_USERS` con IDs de usuarios separados por comas. Una lista vacía permite que cualquier usuario que conozca el bot le escriba en privado.

```powershell
Copy-Item .env.example .env
notepad .env
python -X utf8 -m infra_bot verificar-cuentas
python -X utf8 -m infra_bot telegram
```

Prueba `/start`, `¿Qué es un SLA?` y `/sla 99.9 30 dias` en el chat privado del bot. Ejecuta una sola instancia por token. Los mensajes de consulta se envían a Gemini para redactar. Las trazas operativas omiten texto de la consulta, identificadores de Telegram y secretos.

## Arquitectura

```mermaid
flowchart TD
    TG["Usuario en Telegram"] <-->|"Telegram Bot API"| BOT
    subgraph VPS["VPS con Docker Compose"]
        BOT["Adaptador Telegram"] --> CL["Clasificación explícita"]
        CL -->|"Pregunta de contenido"| RAG["Recuperación BM25 · k=3"]
        CL -->|"Solicitud de cálculo"| CALC["Calculadora SLA y disponibilidad"]
        CL -->|"Saludo o ayuda"| PROMPT["Construcción del prompt"]
        CORPUS["Corpus con fuentes"] --> RAG
        EX["Banco de ejemplos versionado"] --> SEL["Selección por tipo"]
        CL --> SEL
        RAG --> PROMPT
        CALC --> PROMPT
        SEL --> PROMPT
        PROMPT --> LOG["Traza de decisión"]
        ANSWER["Control de IDs de cita"] --> BOT
    end
    PROMPT --> GEM["Gemini API"]
    GEM --> ANSWER
```

- [routing.py](infra_bot/routing.py) · Identifica saludos y comandos, reconoce intención de cálculo y clasifica las consultas de contenido como concepto, comparación o procedimiento. Una pregunta definitoria que menciona SLA llega al RAG.
- [retrieval.py](infra_bot/retrieval.py) · Puntúa fragmentos con BM25 sobre términos normalizados y devuelve como máximo tres. Un corpus pequeño permite mantener la búsqueda en memoria. La recuperación léxica puede fallar cuando la pregunta usa sinónimos ausentes en la fuente.
- [agent.py](infra_bot/agent.py) · Primero filtra el banco por el tipo asignado. Dentro del tipo, ordena por coincidencia de términos y desempata mediante una huella de pregunta e ID. Adjunta dos ejemplos y usa la instrucción del tipo correspondiente. El banco orienta las respuestas. Los fragmentos respaldan su contenido técnico.
- [calculator.py](infra_bot/calculator.py) · Convierte segundos, minutos, horas, días o semanas a minutos y calcula con decimales. Acepta coma o punto decimal. Valida metas entre 0 y 100 %, períodos positivos y caídas entre cero y la duración total. Para períodos calendarios, indica su duración exacta.
- [telegram.py](infra_bot/telegram.py) · Consume la API oficial, atiende chats privados y registra trazas. Gemini redacta desde el contexto y la aplicación comprueba que los identificadores de cita pertenezcan a los fragmentos recuperados. Revisar la pertinencia semántica de la cita forma parte de la evaluación manual.

## Corpus y evaluación

El [corpus](data/corpus.jsonl) contiene 16 fichas de síntesis con documento, sección y enlace. Las fuentes son [Google SRE Workbook](https://sre.google/workbook/implementing-slos/), [Example Error Budget Policy](https://sre.google/workbook/error-budget-policy/), [Google SRE Book](https://sre.google/sre-book/monitoring-distributed-systems/), [NIST SP 800-34 Rev. 1](https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final), [RFC 1034](https://www.rfc-editor.org/rfc/rfc1034.html), [RFC 4632](https://www.rfc-editor.org/rfc/rfc4632.html) y [Kubernetes](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/).

Primero se reservaron las [16 consultas de recuperación](data/evaluation/retrieval.jsonl) y las [10 de comparación](data/evaluation/comparison.jsonl). Después se redactó el [banco de 100 ejemplos](data/examples.jsonl) en seis tipos. Para prevenir fuga, compara el sentido y la respuesta esperada de cada candidato con las preguntas reservadas. Para cálculos del mismo tipo, reserva las combinaciones concretas de valores y escenarios. `validar-datos` cruza preguntas normalizadas y señala pares con similitud de Jaccard de términos ≥ 0,60 para revisión. Esa comprobación léxica complementa la revisión semántica.

La [evaluación de recuperación](evidence/retrieval.md) cuenta cuántas preguntas tienen su fragmento esperado en los tres primeros resultados. Las [diez conversaciones locales](evidence/demo-local.json) muestran rutas, IDs de fragmentos y ejemplos, y resultados de herramienta. La conversación 2 reproduce una regla que confundía una consulta conceptual sobre SLA con un cálculo y muestra la corrección. Las conversaciones de archivo son pruebas locales reproducibles.

### Comparación con y sin ejemplos

El [protocolo de comparación](evidence/criterio-comparacion.md) fija la rúbrica antes de llamar al modelo. Ambas variantes reciben el mismo modelo, sistema, pregunta, clasificación, fragmentos y salida de herramienta. Solo cambia el bloque de ejemplos. El script reutiliza la preparación de cada pregunta y comprueba una huella del contexto común. Guarda ambas salidas, latencia y uso de tokens informado por Gemini.

La [corrida con Gemini](evidence/comparacion-gemini.md) compara los diez pares y enlaza el análisis con las salidas de la [evidencia detallada](evidence/comparacion-gemini.json).

```powershell
python -X utf8 -m infra_bot comparar
python -X utf8 -m infra_bot tabla-comparacion runtime/comparacion-ARCHIVO.json
```

Si Gemini limita la cuota temporalmente, reanuda la corrida con `python -X utf8 -m infra_bot comparar --reanudar runtime/comparacion-ARCHIVO.json`. Se conservan las respuestas ya guardadas.

Tras revisar las veinte respuestas con la rúbrica, llena `evaluacion_manual` con 0 o 1 en los criterios aplicables y genera de nuevo la tabla. El JSON y la tabla quedan en `runtime/`. Copia las versiones revisadas a `evidence/` para la entrega.

## Publicación y VPS

La [evidencia del despliegue en AWS EC2](evidence/despliegue-ec2.md) incluye el estado de Docker Compose, las pruebas desde el contenedor y tres trazas del chat de Telegram.

Crea un repositorio vacío en GitHub. Si es privado, comparte el acceso con la profesora. Desde el proyecto local, comprueba que `.env` esté excluido con `git check-ignore .env` y revisa los archivos que vas a confirmar con `git status --short`.

```powershell
git add .gitignore .dockerignore .env.example Dockerfile compose.yaml README.md infra_bot data evidence tests
git diff --cached --check
git commit -m "Implementar agente de Infraestructura TI Ruta 2"
git branch -M main
git remote add origin URL_DEL_REPOSITORIO
git push -u origin main
```

Guía oficial para publicar el repositorio local en [GitHub](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github?platform=windows).

En un VPS Linux accesible por SSH e independiente del equipo local, instala Docker Engine y el plugin de Compose. Clona el repositorio con una cuenta o llave autorizada. Desde la carpeta del proyecto, crea el `.env` en el VPS y completa los valores en el editor.

```bash
umask 077
cp -n .env.example .env
nano .env
docker compose build
docker compose run --rm bot python -m infra_bot verificar-cuentas
docker compose up -d
docker compose ps
docker compose logs --tail=30 bot
```

Detén el bot local antes de levantar el del VPS. El servicio usa conexiones salientes HTTPS y no publica puertos. El volumen de Compose conserva `runtime/traces.jsonl` al recrear el contenedor. Para la entrega, conserva la salida de `docker compose ps`, una prueba en Telegram de cada ruta y las trazas correspondientes. [Instalación oficial de Docker en Ubuntu](https://docs.docker.com/engine/install/ubuntu/)

## Sustentación

Recorre un caso de cada ruta desde Telegram hasta su traza. Lee la clasificación y reproduce el caso que cambió de herramienta a RAG. Explica por qué se eligieron dos ejemplos del tipo correspondiente y qué aporta cada fragmento citado. Compara los pares con la rúbrica. En few-shot dinámico los ejemplos cambian por consulta, añaden tokens de contexto y el banco puede reutilizarse con otro modelo. En fine-tuning cambia el modelo o su adaptador y el comportamiento aprendido queda ligado al modelo base.
