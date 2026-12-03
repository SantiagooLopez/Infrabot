"""Calculadora de disponibilidad. Todas las duraciones internas están en minutos."""

import re
from decimal import Decimal, ROUND_HALF_UP

from .routing import TIME, normalize


def _decimal(value):
    return Decimal(value.replace(",", "."))


def _duration(number, unit):
    if unit.startswith("semana"):
        factor = Decimal(10080)
    elif unit.startswith("dia") or unit == "d":
        factor = Decimal(1440)
    elif unit.startswith("hora") or unit == "h":
        factor = Decimal(60)
    elif unit.startswith("segundo") or unit == "s":
        return _decimal(number) / Decimal(60)
    else:
        factor = Decimal(1)
    return _decimal(number) * factor


def _display(value):
    return format(value.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP).normalize(), "f")


def _validated(values, kind):
    first, second = values
    if kind == "presupuesto":
        if not 0 <= first <= 100 or second <= 0:
            raise ValueError("La meta debe estar entre 0 y 100 % y el período debe ser positivo.")
        result = second * (100 - first) / 100
        return {
            "operacion": "presupuesto", "meta_porcentaje": _display(first),
            "periodo_min": _display(second), "resultado": _display(result),
            "unidad": "min", "formula": "período × (100 − meta) / 100",
        }
    if second <= 0 or not 0 <= first <= second:
        raise ValueError("El período debe ser positivo y la caída debe estar entre 0 y el período.")
    result = 100 * (second - first) / second
    return {
        "operacion": "medicion", "caida_min": _display(first),
        "periodo_min": _display(second), "resultado": _display(result),
        "unidad": "%", "formula": "100 × (período − caída) / período",
    }


def calculate(question, kind):
    text = normalize(question).strip()
    help_text = (
        "Indica la meta, el período y sus unidades. Ejemplo: /sla 99.9 30 dias."
        if kind == "presupuesto" else
        "Indica la caída y el período. Ejemplo: /uptime 15 min en 30 dias."
    )
    if (re.search(r"\d{10,}|\d[.,]\d{7,}", text)
            or re.search(r"[+-]?\d+(?:[.,]\d+)?[e]\s*[+-]?\d+", text)):
        return {"error": "Usa hasta nueve dígitos enteros y seis decimales, sin notación científica."}
    if re.search(r"\b\d+(?:[.,]\d+)?\s*(?:mes|meses|ano|anos)\b", text):
        return {"error": "Indica la duración exacta del período en días u otra unidad fija."}

    if kind == "presupuesto":
        matches = list(TIME.finditer(text))
        goal = re.findall(r"(?<![\w.,])-?\d+(?:[.,]\d+)?(?=\s*%)", text)
        if text.startswith("/sla ") and not goal:
            goal = re.findall(r"^/sla\s+(-?\d+(?:[.,]\d+)?)(?=\s)", text)
        if len(goal) != 1 or len(matches) != 1:
            return {"error": help_text}
        values = (_decimal(goal[0]), _duration(*matches[0].groups()))
    else:
        matches = list(TIME.finditer(text))
        if len(matches) != 2:
            return {"error": help_text}
        first, second = matches
        preceding = text[:first.start()]
        between = text[first.end():second.start()]
        if re.search(r"\b(en|durante)\s+(?:un periodo de\s+)?$", preceding) and re.search(
            r"\b(caida|inactividad|fuera de servicio|indisponible|indisponibilidad)\b",
            text[first.end():],
        ):
            first, second = second, first
        elif re.search(r"\b(periodo|ventana)\s+(?:de\s+)?$", preceding) and re.search(
            r"\b(con|y)\b", between
        ):
            first, second = second, first
        elif not text.startswith("/uptime") and not re.search(
            r"\b(en|sobre|de un total de|durante)\b", between
        ):
            return {"error": help_text}
        values = (_duration(*first.groups()), _duration(*second.groups()))
    try:
        return _validated(values, kind)
    except ValueError as error:
        return {"error": str(error)}
