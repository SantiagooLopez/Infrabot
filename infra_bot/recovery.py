"""Verifica el objetivo de punto de recuperación de un incidente."""

import re
from datetime import datetime, timezone
from decimal import Decimal


_COMMAND = re.compile(r"^/rpo(?:@\w+)?\s+(\d{1,6})$", re.IGNORECASE | re.ASCII)
_TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?"
    r"(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)
_USAGE = (
    "Usa /rpo MINUTOS | INCIDENTE | PUNTO1, PUNTO2. "
    "Ejemplo: /rpo 30 | 2026-12-02T10:00-05:00 | 2026-12-02T09:40-05:00. "
    "Incluye solo puntos cuya restauración se haya validado."
)


def _utc(value):
    if not _TIMESTAMP.fullmatch(value):
        raise ValueError("Se requiere una fecha ISO 8601 con zona horaria.")
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def _minutes(seconds):
    value = (Decimal(seconds) / 60).quantize(Decimal("0.000001"))
    return format(value.normalize(), "f")


def verify_recovery(question):
    parts = [value.strip() for value in question.split("|")]
    if len(parts) != 3 or not (command := _COMMAND.fullmatch(parts[0])):
        return {"error": _USAGE}
    goal = int(command[1])
    candidates = [value.strip() for value in parts[2].split(",") if value.strip()]
    if not candidates:
        return {"error": "Ingresa al menos un punto de recuperación validado. " + _USAGE}
    if len(candidates) > 12 or len(candidates) != len(parts[2].split(",")):
        return {"error": "Ingresa entre 1 y 12 puntos separados por comas, sin posiciones vacías."}
    try:
        incident = _utc(parts[1])
        recovery_points = {_utc(value) for value in candidates}
    except (ValueError, OverflowError):
        return {"error": "Revisa las fechas y su zona horaria (Z o ±HH:MM). " + _USAGE}

    eligible = [point for point in recovery_points if point <= incident]
    if not eligible:
        return {"error": "Todos los puntos validados son posteriores al incidente."}

    point = max(eligible)
    seconds = int((incident - point).total_seconds())
    limit = goal * 60
    return {
        "operacion": "verificacion_rpo",
        "cumple": seconds <= limit,
        "objetivo_min": goal,
        "incidente_utc": incident.isoformat(),
        "punto_recuperacion_utc": point.isoformat(),
        "resultado": _minutes(seconds),
        "unidad": "min",
        "exceso_min": _minutes(max(seconds - limit, 0)),
        "puntos_posteriores": len(recovery_points) - len(eligible),
        "formula": "hora del incidente − punto validado más reciente anterior o simultáneo",
    }
