# Evidencia de despliegue en AWS EC2

Verificación realizada el 2 de diciembre de 2026 a las 23:00, hora de Colombia (UTC−05).

| Componente | Estado observado |
| --- | --- |
| Amazon EC2 | `running`, `t3.micro`, zona `us-east-1a` |
| Comprobaciones de EC2 | Sistema e instancia en estado `ok` |
| Sistema operativo | Ubuntu 24.04.5 LTS |
| Revisión desplegada | `7f39c6f` |
| Docker Engine | `29.1.3` |
| Docker Compose | `2.40.3+ds1-0ubuntu1~24.04.1` |
| Servicio | `infrabot-bot-1`, en ejecución |
| Integración al iniciar | Telegram autenticado y esperando mensajes privados. Gemini respondió desde la EC2. |

## Registro del servidor

```text
2026-12-02T23:00:38-05:00
Ubuntu 24.04.5 LTS
7f39c6f
29.1.3
Docker Compose version 2.40.3+ds1-0ubuntu1~24.04.1

$ sudo docker compose ps
NAME             IMAGE          COMMAND                  SERVICE   CREATED          STATUS          PORTS
infrabot-bot-1   infrabot-bot   "python -m infra_bot…"   bot       24 seconds ago   Up 22 seconds

$ sudo docker compose logs --tail=8 bot
bot-1  | 2026-12-03 04:00:22,635 INFO Telegram conectado. Esperando mensajes privados.
```

El registro del contenedor usa UTC. Telegram funciona por long polling y el servicio de Docker figura sin puertos publicados.

## Pruebas desde el contenedor desplegado

Consulta de RAG por terminal.

```text
$ sudo docker compose exec -T bot python -m infra_bot preguntar "¿Qué es un SLA?"
Un acuerdo de nivel de servicio (SLA) es un compromiso contractual que puede prever consecuencias cuando se incumple. [slo-sla]

Fuentes
[slo-sla] Google SRE Workbook — Implementing SLOs, Introduction
https://sre.google/workbook/implementing-slos/
```

Consulta a la herramienta por terminal.

```text
$ sudo docker compose exec -T bot python -m infra_bot preguntar "/sla 99.9 30 dias"
Resultado: 43.2 min. Fórmula: período × (100 − meta) / 100 (43200 × (100 − 99.9) / 100).
```

## Prueba en el chat de Telegram

Las siguientes trazas se leyeron del volumen de Docker en la EC2. La hora corresponde a Colombia (UTC−05).

| Hora | Traza | Ruta y tipo | Evidencia |
| --- | --- | --- | --- |
| 23:01:00 | `feff8189cf84` | Directa, directa | Ejemplos `directa-09` y `directa-10`. |
| 23:01:12 | `4ceff7d25290` | RAG, concepto | Fragmento `slo-sla` y ejemplos `concepto-08` y `concepto-11`. |
| 23:01:24 | `332a12d109d1` | Herramienta, presupuesto | Meta de 99,9 % en 43.200 minutos. La herramienta devolvió **43,2 minutos**. Ejemplos `presupuesto-06` y `presupuesto-13`. |
