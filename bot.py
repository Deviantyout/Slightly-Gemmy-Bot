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
SMOOV = re.compile(r"\bsmoovs?\b", re.IGNORECASE)

SPAM_THRESHOLD = 2  # more than this many in one message triggers the gif
SPAM_GIF = "https://cdn.discordapp.com/attachments/514995805590126622/1572377023236800582/1794948413927j.gif?ex=6b1f1b37&is=6b1dc9b7&hm=53f1c13b079b276158ce9382359af0f5d4cf587abfde88dc5a2e841f2599094d&"

MILESTONE_EVERY = 10
MILESTONE_IMAGE = Path(__file__).parent / "assets" / "milestone.jpg"
MILESTONE_TEXT = "TO MANY N WORDS GUYS!!!"
CLEAR_DEFAULT = 100  # recent messages scanned for bot messages
CLEAR_MAX = 1000
HISTORY_SHOWN = 10
HISTORY_KEPT = 1000

intents = discord.Intents.default()
intents.message_content = True


class NWordBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.count, self.history = self.load_state()
        self.smoov = self.load_smoov()

    def load_state(self):
        try:
            data = json.loads(COUNT_FILE.read_text())
            return data.get("count", 0), data.get("history", [])
        except Exception:
            return 0, []

    def load_smoov(self):
        try:
            return json.loads(COUNT_FILE.read_text()).get("smoov", 0)
        except Exception:
            return 0

    def save_count(self):
        COUNT_FILE.parent.mkdir(parents=True, exist_ok=True)
        COUNT_FILE.write_text(json.dumps(
                {"count": self.count, "history": self.history, "smoov": self.smoov}
            ))

    async def on_ready(self):
        print(f"Logged in as {self.user} | Current count: {self.count}", flush=True)

    async def clear_own_messages(self, message: discord.Message):
        perms = message.channel.permissions_for(message.author)
        if not perms.manage_messages:
            await message.channel.send("You need Manage Messages to use !clear.")
            return
        parts = message.content.split()
        try:
            limit = max(1, min(int(parts[1]), CLEAR_MAX)) if len(parts) > 1 else CLEAR_DEFAULT
        except ValueError:
            limit = CLEAR_DEFAULT
        try:
            deleted = await message.channel.purge(
                limit=limit, check=lambda m: m.author == self.user
            )
            await message.channel.send(f"Cleared {len(deleted)} bot message(s).", delete_after=5)
        except discord.HTTPException:
            await message.channel.send("Couldn't clear messages here.")

    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        if message.content.strip().lower().startswith("!clear"):
            await self.clear_own_messages(message)
            return
        if message.content.strip().lower() == "!smoov":
            await message.channel.send(f"Smoov count: {self.smoov}")
            return
        smoov_hits = len(SMOOV.findall(message.content))
        if smoov_hits:
            self.smoov += smoov_hits
            self.save_count()
        if message.content.strip().lower() == "!nword":
            recent = self.history[-HISTORY_SHOWN:]
            if not recent:
                text = f"N-word count: {self.count}\nNo previous counts yet."
            else:
                text = f"N-word count: {self.count}\nPrevious counts:\n" + "\n".join(
                    f"#{h['count']} - <t:{h['ts']}:f>" for h in reversed(recent)
                )
            await message.channel.send(text)
            return
        hits = len(WORDS.findall(message.content))
        if hits > SPAM_THRESHOLD:
            try:
                await message.channel.send(SPAM_GIF)
            except discord.HTTPException:
                pass
        if hits:
            before = self.count
            now = int(time.time())
            for _ in range(hits):
                self.count += 1
                self.history.append({"count": self.count, "ts": now})
            self.history = self.history[-HISTORY_KEPT:]
            self.save_count()
            try:
                if self.count // MILESTONE_EVERY > before // MILESTONE_EVERY:
                    await message.channel.send(
                        MILESTONE_TEXT, file=discord.File(MILESTONE_IMAGE)
                    )
            except (discord.HTTPException, OSError):
                pass


if __name__ == "__main__":
    if not TOKEN:
        sys.exit("DISCORD_TOKEN is not set")
    NWordBot().run(TOKEN)
