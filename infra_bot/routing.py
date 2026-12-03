"""Clasificación explícita de la consulta y del tipo de ejemplo."""

import re
import unicodedata
from dataclasses import dataclass


def normalize(text):
    return "".join(
        char for char in unicodedata.normalize("NFKD", text.casefold())
        if not unicodedata.combining(char)
    )


@dataclass(frozen=True)
class Decision:
    route: str
    kind: str
    reason: str


DIRECT = re.compile(
    r"(?:hola|buen(?:os dias|as tardes|as noches|as)?|gracias|muchas gracias|"
    r"adios|chao|qu[eé] puedes hacer|c[oó]mo te uso|ayuda|ok|listo|"
    r"hasta luego|\/(?:start|help)(?:@\w+)?)\b[ !?¡¿.]*$"
)
CALCULATION = re.compile(
    r"\b(calcul\w*|cuanto\w*|presupuesto|margen|toler\w*|permite|"
    r"admite|equivale|pued\w*|qued\w*|caida|indisponibilidad)\b|\d\s*%"
)
AVAILABILITY = re.compile(
    r"\b(sla|slo|disponibilidad|indisponibilidad|caida|fuera de servicio|"
    r"error budget|presupuesto de error)\b"
)
TIME = re.compile(
    r"(?<![\w.,])(-?\d+(?:[.,]\d+)?)\s*"
    r"(segundos?|s|minutos?|min|horas?|h|dias?|d|semanas?)\b"
)
PERCENT = re.compile(r"(?<![\w.,])-?\d+(?:[.,]\d+)?\s*%")
EXPLANATION = re.compile(
    r"\b(que\b.*\b(significa|es|representa)|diferencia|"
    r"como (se )?(calcul\w*|defin\w*|interpret\w*))\b"
)


def classify(question, *, legacy=False):
    text = normalize(question).strip().lstrip("¡¿")
    if DIRECT.fullmatch(text):
        return Decision("directa", "directa", "Saludo, ayuda o cortesía sin consulta técnica.")

    # La regla anterior confundía cualquier mención de SLA con un cálculo.
    if legacy and re.search(r"\bsla\b", text):
        return Decision("herramienta", "presupuesto", "Regla anterior: detectó SLA sin mirar la intención.")

    if text == "/sla" or text.startswith("/sla "):
        return Decision("herramienta", "presupuesto", "Comando explícito de presupuesto.")
    if text == "/uptime" or text.startswith("/uptime "):
        return Decision("herramienta", "medicion", "Comando explícito de disponibilidad observada.")
    if re.match(r"^/rpo(?:@\w+)?(?:\s|$)", text):
        return Decision("herramienta", "recuperacion", "Comando explícito para verificar el RPO.")

    duration_count = len(TIME.findall(text))
    has_percentage = PERCENT.search(text)
    if AVAILABILITY.search(text) and CALCULATION.search(text):
        if (has_percentage and duration_count) or (
            has_percentage and not EXPLANATION.search(text)
        ):
            return Decision("herramienta", "presupuesto", "Meta de disponibilidad y solicitud de cálculo.")
        if duration_count or not EXPLANATION.search(text):
            return Decision("herramienta", "medicion", "Solicitud de disponibilidad a partir de tiempos.")

    if re.search(r"\b(diferencia|compar\w*|versus|contrasta|vs)\b", text):
        return Decision("rag", "comparacion", "Pide distinguir o comparar conceptos.")
    if re.search(r"\b(como|pasos|procedimiento|configur\w*|diagnostic\w*|"
                 r"que revis\w*|por donde|que har\w*|que comprob\w*)\b", text):
        return Decision("rag", "procedimiento", "Pide pasos, diagnóstico o aplicación.")
    return Decision("rag", "concepto", "Consulta de contenido o solicitud fuera del corpus.")
