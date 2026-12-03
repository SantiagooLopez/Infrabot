import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


class ServiceError(RuntimeError):
    pass


def load_env():
    file = ROOT / ".env"
    if file.exists():
        for line in file.read_text(encoding="utf-8-sig").splitlines():
            name, separator, value = line.strip().partition("=")
            if separator and not name.startswith("#"):
                os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


def post_json(service, url, body, headers=None, timeout=45):
    request = Request(
        url,
        data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", **(headers or {})},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except HTTPError as error:
        raise ServiceError(f"{service} devolvió HTTP {error.code}.") from None
    except (URLError, TimeoutError, ValueError):
        raise ServiceError(f"{service} no respondió correctamente.") from None


class Gemini:
    def __init__(self):
        self.key = os.getenv("GEMINI_API_KEY")
        self.model = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
        if not self.key:
            raise ServiceError("Falta GEMINI_API_KEY en el entorno o en .env.")
        if not all(part.isalnum() for part in self.model.replace(".", "-").split("-")):
            raise ServiceError("GEMINI_MODEL debe ser un identificador de modelo válido.")

    def generate(self, system, prompt):
        result = post_json(
            "Gemini",
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": 1500},
            },
            {"x-goog-api-key": self.key},
        )
        candidates = result.get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            answer = "\n".join(part["text"] for part in parts if part.get("text") and not part.get("thought"))
            if answer.strip():
                return answer.strip(), result.get("usageMetadata", {})
        raise ServiceError("Gemini no devolvió una respuesta de texto.")
