import json
import os
import re
import sys
import time
from pathlib import Path

import discord

TOKEN = os.getenv("DISCORD_TOKEN")
# Set COUNT_FILE to a path on a mounted volume to keep the count across deploys.
COUNT_FILE = Path(os.getenv("COUNT_FILE", "nword_count.json"))
WORDS = re.compile(r"\b(nigger|nigga)s?\b", re.IGNORECASE)

MILESTONE_EVERY = 10
MILESTONE_IMAGE = Path(__file__).parent / "assets" / "milestone.jpg"
MILESTONE_TEXT = "TO MANY N WORDS GUYS!!!"
HISTORY_SHOWN = 10
HISTORY_KEPT = 1000

intents = discord.Intents.default()
intents.message_content = True


class NWordBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.count, self.history = self.load_state()

    def load_state(self):
        try:
            data = json.loads(COUNT_FILE.read_text())
            return data.get("count", 0), data.get("history", [])
        except Exception:
            return 0, []

    def save_count(self):
        COUNT_FILE.parent.mkdir(parents=True, exist_ok=True)
        COUNT_FILE.write_text(json.dumps({"count": self.count, "history": self.history}))

    async def on_ready(self):
        print(f"Logged in as {self.user} | Current count: {self.count}", flush=True)

    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        if message.content.strip().lower() == "!history":
            recent = self.history[-HISTORY_SHOWN:]
            if not recent:
                text = "No previous counts yet."
            else:
                text = "Previous counts:\n" + "\n".join(
                    f"#{h['count']} - <t:{h['ts']}:f>" for h in reversed(recent)
                )
            await message.channel.send(text)
            return
        if WORDS.search(message.content):
            self.count += 1
            self.history.append({"count": self.count, "ts": int(time.time())})
            self.history = self.history[-HISTORY_KEPT:]
            self.save_count()
            try:
                await message.channel.send(f"N-word count: {self.count}")
                if self.count % MILESTONE_EVERY == 0:
                    await message.channel.send(
                        MILESTONE_TEXT, file=discord.File(MILESTONE_IMAGE)
                    )
            except (discord.HTTPException, OSError):
                pass


if __name__ == "__main__":
    if not TOKEN:
        sys.exit("DISCORD_TOKEN is not set")
    NWordBot().run(TOKEN)
