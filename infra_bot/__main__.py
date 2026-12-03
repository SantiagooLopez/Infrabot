import argparse
import logging
import sys

from .agent import Agent, write_trace
from .evaluation import compare, comparison_table, demo, retrieval_report, split_report
from .gateway import Gemini, ServiceError, load_env
from .telegram import Telegram


def main():
    parser = argparse.ArgumentParser(description="Agente de Infraestructura de TI — Ruta 2")
    sub = parser.add_subparsers(dest="command", required=True)
    ask = sub.add_parser("preguntar")
    ask.add_argument("question")
    ask.add_argument("--local", action="store_true", help="Vista previa sin llamadas al modelo.")
    ask.add_argument("--sin-ejemplos", action="store_true")
    table = sub.add_parser("tabla-comparacion")
    table.add_argument("archivo")
    comparison = sub.add_parser("comparar")
    comparison.add_argument("--reanudar", metavar="ARCHIVO")
    for command in ("telegram", "verificar-cuentas", "evaluar-rag", "demo", "validar-datos"):
        sub.add_parser(command)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_env()
    try:
        agent = Agent()
        if args.command == "preguntar":
            answer, trace, _ = agent.respond(
                agent.prepare(args.question), model=None if args.local else Gemini(),
                with_examples=not args.sin_ejemplos,
            )
            write_trace({**trace, "canal": "terminal"})
            print(answer)
        elif args.command == "telegram":
            Telegram().poll(agent, Gemini())
        elif args.command == "verificar-cuentas":
            profile = Telegram().call("getMe")
            print(f'Telegram: @{profile["username"]}')
            model = Gemini()
            model.generate("Responde solamente con OK.", "Verificación de conectividad.")
            print(f"Gemini: {model.model} respondió correctamente.")
        elif args.command == "evaluar-rag":
            retrieval_report(agent)
        elif args.command == "comparar":
            compare(agent, Gemini(), args.reanudar)
        elif args.command == "tabla-comparacion":
            comparison_table(args.archivo)
        elif args.command == "demo":
            demo(agent)
        elif args.command == "validar-datos":
            return 0 if split_report(agent) else 1
    except (ServiceError, ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
