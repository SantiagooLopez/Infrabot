import hashlib
import json
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

from .agent import ROOT, SYSTEM, TOP_K, read_jsonl
from .retrieval import tokens
from .routing import normalize

DATA = ROOT / "data/evaluation"
EVIDENCE = ROOT / "evidence"


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def split_report(agent):
    sets = {
        "banco": agent.examples,
        "recuperacion": read_jsonl(DATA / "retrieval.jsonl"),
        "comparacion": read_jsonl(DATA / "comparison.jsonl"),
    }
    flagged = []
    exact = []
    for (left_name, left), (right_name, right) in combinations(sets.items(), 2):
        for first in left:
            for second in right:
                a = set(tokens(first["question"]))
                b = set(tokens(second["question"]))
                if normalize(first["question"]) == normalize(second["question"]):
                    exact.append([left_name, first["id"], right_name, second["id"]])
                if a and b and len(a & b) / len(a | b) >= 0.60:
                    flagged.append([left_name, first["id"], right_name, second["id"]])
    print(json.dumps({"tamaños": {name: len(rows) for name, rows in sets.items()},
                      "exactas": exact, "revisar_parecidos": flagged}, ensure_ascii=False, indent=2))
    return not exact


def retrieval_report(agent):
    rows = read_jsonl(DATA / "retrieval.jsonl")
    results = []
    for row in rows:
        hits = agent.corpus.search(row["question"], TOP_K)
        ids = [hit["id"] for hit in hits]
        rank = ids.index(row["source"]) + 1 if row["source"] in ids else None
        results.append({**row, "recuperados": ids, "posicion": rank})
    count = sum(row["posicion"] is not None for row in results)
    save_json(EVIDENCE / "retrieval.json", {"k": TOP_K, "aciertos": count, "total": len(rows), "casos": results})
    table = [
        "# Evaluación de recuperación", "",
        f"Fragmento esperado entre los primeros **{TOP_K}** en **{count} de {len(rows)}** preguntas.", "",
        "| Caso | Fragmento esperado | Recuperados en orden | Posición |",
        "| --- | --- | --- | --- |",
    ]
    table.extend(
        f'| {row["id"]} | {row["source"]} | {", ".join(row["recuperados"])} | {row["posicion"] or "—"} |'
        for row in results
    )
    (EVIDENCE / "retrieval.md").write_text("\n".join(table) + "\n", encoding="utf-8")
    print(f"Recuperación: {count}/{len(rows)} con k={TOP_K}.")


def compare(agent, model, checkpoint=None):
    questions = read_jsonl(DATA / "comparison.jsonl")
    frozen = json.dumps([SYSTEM, TOP_K, agent.corpus.chunks, agent.examples, questions], sort_keys=True)
    fingerprint = hashlib.sha256(frozen.encode()).hexdigest()
    if checkpoint:
        destination = Path(checkpoint)
        record = json.loads(destination.read_text(encoding="utf-8"))
        if record["modelo"] != model.model or record.get("version_datos", fingerprint) != fingerprint:
            raise ValueError("El modelo o los datos cambiaron desde la corrida guardada.")
    else:
        tag = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
        destination = ROOT / "runtime" / f"comparacion-{tag}.json"
        record = {"modelo": model.model, "estado": "en curso", "casos": []}
    record["version_datos"] = fingerprint
    results = record["casos"]
    save_json(destination, record)
    print(f"Archivo de comparación: {destination}", flush=True)
    for index, row in enumerate(questions):
        prepared = agent.prepare(row["question"])
        if index == len(results):
            results.append({**row, "respuestas": {}})
        result = results[index]
        if any(result.get(key) != value for key, value in row.items()):
            raise ValueError(f'El caso {row["id"]} cambió desde la corrida guardada.')
        switches = (False, True) if index % 2 == 0 else (True, False)
        for active in switches:
            mode = "con" if active else "sin"
            if mode in result["respuestas"]:
                continue
            answer, trace, raw = agent.respond(prepared, model=model, with_examples=active)
            result["respuestas"][mode] = {
                "texto": answer, "salida_modelo": raw, "traza": trace,
                "evaluacion_manual": dict.fromkeys(("formato", "estructura", "herramienta", "citas")),
            }
            save_json(destination, record)
        assert (result["respuestas"]["con"]["traza"]["contexto_comun_sha256"]
                == result["respuestas"]["sin"]["traza"]["contexto_comun_sha256"])
        print(f'{row["id"]}: ambos resultados guardados', flush=True)
    record["estado"] = "completo"
    save_json(destination, record)
    print(destination)


def comparison_table(input_path):
    source = Path(input_path)
    data = json.loads(source.read_text(encoding="utf-8"))
    if data["estado"] != "completo" or len(data["casos"]) != 10:
        raise ValueError("Completa los diez pares de la comparación antes de generar la tabla.")
    headers = ["Caso", "Ruta", "Modo", "Formato", "Estructura", "Herramienta", "Citas", "Latencia", "Tokens de entrada"]
    lines = [
        "# Comparación de Ruta 2", "", f'Modelo: `{data["modelo"]}`.', "",
        "La columna de evaluación muestra — cuando la revisión manual sigue pendiente y N/A cuando el criterio no aplica.",
        "", "| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    criteria = ("formato", "estructura", "herramienta", "citas")
    totals = {mode: {criterion: [0, 0, 0] for criterion in criteria} for mode in ("sin", "con")}
    for row in data["casos"]:
        for mode in ("sin", "con"):
            response = row["respuestas"][mode]
            marks = response["evaluacion_manual"]
            trace = response["traza"]
            cells = [row["id"], row["route"], mode]
            for criterion in criteria:
                applies = (criterion != "herramienta" or row["route"] == "herramienta") and (
                    criterion != "citas" or row["route"] == "rag"
                )
                value = marks.get(criterion)
                if applies and value not in (None, 0, 1):
                    raise ValueError(f'{row["id"]}/{mode} admite solo 0, 1 o null para {criterion}.')
                if applies:
                    score = totals[mode][criterion]
                    score[0] += value == 1
                    score[1] += value is not None
                    score[2] += 1
                cells.append("N/A" if not applies else "—" if value is None else str(int(value)))
            cells.extend([f'{trace["latencia_ms"]} ms', str(trace["uso"].get("promptTokenCount", "—"))])
            lines.append("| " + " | ".join(cells) + " |")
    lines.extend(["", "## Totales", "", "| Modo | Criterio | Aprobados / revisados | Aplicables |",
                  "| --- | --- | --- | --- |"])
    for mode, scores in totals.items():
        for criterion, (passed, reviewed, applies) in scores.items():
            lines.append(f"| {mode} | {criterion} | {passed} / {reviewed} | {applies} |")
    output = source.with_suffix(".md")
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(output)


DEMO = (
    "Hola",
    "¿Qué es un SLA?",
    "¿Qué diferencia hay entre RPO y RTO?",
    "¿Cómo revisar los recursos de un Pod que no arranca?",
    "/sla 99.9 30 dias",
    "/uptime 15 min en 30 dias",
    "/sla 110 1 dia",
    "/uptime 17 min en 6 min",
    "¿Qué son las cuatro señales doradas del monitoreo?",
    "¿Por qué sigue en caché el registro DNS anterior?",
)


def demo(agent):
    records = []
    for index, question in enumerate(DEMO, 1):
        prepared = agent.prepare(question)
        answer, trace, _ = agent.respond(prepared)
        item = {"conversacion": index, "pregunta": question, "respuesta": answer, "traza": trace}
        if index == 2:
            old_answer, old_trace, _ = agent.respond(agent.prepare(question, legacy=True))
            item["decision_incorrecta_reproducida"] = {"respuesta": old_answer, "traza": old_trace}
            item["correccion"] = "Una mención de SLA sin intención de cálculo se dirige a RAG."
        records.append(item)
    save_json(EVIDENCE / "demo-local.json", records)
    print(f"{len(records)} conversaciones de demostración local guardadas en evidence/demo-local.json.")
