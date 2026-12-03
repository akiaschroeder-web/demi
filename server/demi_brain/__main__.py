"""Run Demi's brain:  python -m demi_brain [--host H] [--port P] [--mock] [--config DIR]"""
import argparse
import asyncio
import logging

from . import config
from .llm import MockAdapter, Router
from .server import serve


def main() -> None:
    ap = argparse.ArgumentParser(prog="demi_brain", description="Demi's brain server")
    ap.add_argument("--host")
    ap.add_argument("--port", type=int)
    ap.add_argument("--config", help="folder with the .toml files (default: server/config)")
    ap.add_argument("--mock", action="store_true", help="use the stand-in model (no Ollama or API key needed)")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    cfg = config.load(a.config)
    router = Router(cfg.brain, local=MockAdapter("mock")) if a.mock else None
    try:
        asyncio.run(serve(cfg, a.host, a.port, router))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
