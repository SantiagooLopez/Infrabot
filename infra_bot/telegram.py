import logging
import os
import re
from time import sleep

from .agent import write_trace
from .gateway import ServiceError, post_json


class Telegram:
    def __init__(self):
        token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        if not re.fullmatch(r"[0-9]+:[a-zA-Z0-9_-]+", token):
            raise ServiceError("Configura TELEGRAM_BOT_TOKEN en .env.")
        self.base = f"https://api.telegram.org/bot{token}/"
        try:
            self.allowed = {
                int(value) for value in os.getenv("TELEGRAM_ALLOWED_USERS", "").split(",") if value.strip()
            }
        except ValueError:
            raise ServiceError("TELEGRAM_ALLOWED_USERS admite IDs numéricos separados por comas.") from None

    def call(self, method, **body):
        result = post_json("Telegram", self.base + method, body)
        if not result.get("ok"):
            raise ServiceError("Telegram rechazó la operación.")
        return result["result"]

    def poll(self, agent, model):
        self.call("getMe")
        if self.call("getWebhookInfo").get("url"):
            raise ServiceError("El bot tiene un webhook activo. Elimina ese webhook para usar long polling.")
        logging.info("Telegram conectado. Esperando mensajes privados.")
        offset = None
        while True:
            try:
                cursor = {} if offset is None else {"offset": offset}
                updates = self.call("getUpdates", timeout=25, allowed_updates=["message"], **cursor)
            except ServiceError as error:
                if "HTTP 409" in str(error) or "HTTP 401" in str(error):
                    raise
                logging.warning("%s Reintento en 5 segundos.", error)
                sleep(5)
                continue
            for update in updates:
                self.handle(update.get("message", {}), agent, model)
                offset = update["update_id"] + 1

    def handle(self, message, agent, model):
        chat = message.get("chat", {})
        sender = message.get("from", {}).get("id")
        text = message.get("text", "").strip()
        if chat.get("type") != "private" or not text or (self.allowed and sender not in self.allowed):
            return
        chat_id = chat["id"]
        if len(text) > 1200:
            self.call("sendMessage", chat_id=chat_id, text="Envía una consulta de hasta 1.200 caracteres.")
            return
        prepared = agent.prepare(text)
        try:
            self.call("sendChatAction", chat_id=chat_id, action="typing")
            answer, trace, _ = agent.respond(prepared, model=model)
        except ServiceError as error:
            logging.warning("%s", error)
            write_trace({
                "ruta": prepared.decision.route, "tipo": prepared.decision.kind,
                "motivo": prepared.decision.reason, "canal": "telegram", "error": str(error),
            })
            answer = "El servicio encontró un problema temporal. Intenta de nuevo."
        else:
            write_trace({**trace, "canal": "telegram"})
            logging.info("Traza %s | %s | %s", trace["id"], trace["route"], trace["kind"])
        for start in range(0, len(answer), 1800):
            self.call("sendMessage", chat_id=chat_id, text=answer[start:start + 1800])
