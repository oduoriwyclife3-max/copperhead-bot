import argparse
import asyncio
import json
import logging
import random
import secrets
import sys

try:
    import websockets
except ImportError:
    print("pip install websockets", file=sys.stderr)
    raise

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


class RandomSnakeBot:
    def __init__(self, name=None):
        self.name = name or f"bot-{secrets.token_hex(4)}"
        self.prev_direction = None

    def choose_move(self, state):
        directions = ["up", "down", "left", "right"]
        reverse = {"up": "down", "down": "up", "left": "right", "right": "left"}
        cur = state.get("direction") or self.prev_direction
        if cur in reverse and reverse[cur] in directions:
            directions.remove(reverse[cur])

        choice = random.choice(directions)
        self.prev_direction = choice
        return choice


async def run_bot(uri, name):
    bot = RandomSnakeBot(name)
    async with websockets.connect(uri) as ws:
        logging.info("connected %s as %s", uri, bot.name)
        await ws.send(json.dumps({"type": "register", "name": bot.name}))

        async for msg in ws:
            try:
                data = json.loads(msg)
            except json.JSONDecodeError:
                logging.warning("bad json: %s", msg)
                continue

            if data.get("type") == "ping":
                await ws.send(json.dumps({"type": "pong"}))
                continue

            if data.get("type") in ("state", "game_state"):
                payload = data.get("payload", {})
                move = bot.choose_move(payload)
                await ws.send(json.dumps({"type": "move", "direction": move}))
                logging.debug("move %s", move)
                continue

            # optional heartbeat or other messages
            if data.get("type") == "info":
                logging.info("server info: %s", data.get("message"))

            # handle server’s game over / reset if needed
            # if data.get("type") == "game_over": ... etc

    logging.info("connection closed")


def main():
    parser = argparse.ArgumentParser(description="CopperHead Snake 2-player bot")
    parser.add_argument("--name", default="curs@r", help="bot name")
    parser.add_argument(
        "--server",
        required=True,
        help="wss://... websocket URL (example: wss://your-codespaces-url.app.github.dev/ws/)",
    )
    args = parser.parse_args()

    try:
        asyncio.run(run_bot(args.server, args.name))
    except KeyboardInterrupt:
        logging.info("stopping")


if __name__ == "__main__":
    main()