import json
import os
import random
import re
import sys
from pathlib import Path

import discord

TOKEN = os.getenv("DISCORD_TOKEN")
# Set COUNT_FILE to a path on a mounted volume to keep the count across deploys.
COUNT_FILE = Path(os.getenv("COUNT_FILE", "nword_count.json"))
WORDS = re.compile(r"\b(nigger|nigga)s?\b", re.IGNORECASE)

# Insults aimed at the bot: it must be mentioned (or replied to) AND the message
# must contain one of these words.
INSULTS = re.compile(
    r"\b(stupid|dumb|idiot|useless|trash|garbage|suck|sucks|worthless|"
    r"shut up|moron|loser|annoying|bad bot|ugly|clown)\b",
    re.IGNORECASE,
)
COMEBACKS = [
    "Bold words from someone arguing with a script.",
    "I run 24/7 without complaining. Can you say the same?",
    "Cool story. Your message is still getting counted.",
    "I'd roast you back, but you've already done it to yourself.",
    "Insulting a bot: peak human achievement.",
    "I've seen your message history. You first.",
    "Say that again, I need the engagement numbers.",
    "Error 404: care not found.",
]

intents = discord.Intents.default()
intents.message_content = True


class NWordBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.count = self.load_count()

    def load_count(self) -> int:
        try:
            return json.loads(COUNT_FILE.read_text()).get("count", 0)
        except Exception:
            return 0

    def save_count(self):
        COUNT_FILE.parent.mkdir(parents=True, exist_ok=True)
        COUNT_FILE.write_text(json.dumps({"count": self.count}))

    async def on_ready(self):
        print(f"Logged in as {self.user} | Current count: {self.count}", flush=True)

    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        if self.user in message.mentions and INSULTS.search(message.content):
            try:
                await message.reply(random.choice(COMEBACKS), mention_author=False)
            except discord.HTTPException:
                pass
            return

        if WORDS.search(message.content):
            self.count += 1
            self.save_count()
            try:
                await message.channel.send(f"N-word count: {self.count}")
            except discord.HTTPException:
                pass


if __name__ == "__main__":
    if not TOKEN:
        sys.exit("DISCORD_TOKEN is not set")
    NWordBot().run(TOKEN)
