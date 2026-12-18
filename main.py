import os
import logging
from itertools import cycle
from pathlib import Path
import discord
from discord.ext import commands, tasks
from dotenv import load_dotenv
from keep_alive import keep_alive

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("GUILD_ID")

EXTENSIONS_DIR = "extensions"
BASE_DIR = Path(__file__).resolve().parent

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger("Mathematica") # edit the name if i forgot according to particular

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="+=", intents=intents)
"""
i suggest we use app commands this is just for the our testing purposes
and also dont do hybrids
"""
statuses = cycle([
    discord.Activity(type=discord.ActivityType.listening, name="To the gossips of lecturers"),
    discord.Activity(type=discord.ActivityType.watching, name="Sons of Archimedes")
])


@tasks.loop(minutes=10)
async def rotate_status():
    await bot.change_presence(activity=next(statuses))


async def load_extensions():
    folder = BASE_DIR / EXTENSIONS_DIR
    if not folder.is_dir():
        logger.error(f"Extensions folder not found: {folder}")
        return
    for file in sorted(folder.rglob("*.py")):
        if file.name.startswith("__") or "__pycache__" in file.parts:
            continue
        module = ".".join(file.relative_to(BASE_DIR).with_suffix("").parts)
        try:
            await bot.load_extension(module)
            logger.info(f"Loaded extension: {module}")
        except commands.ExtensionAlreadyLoaded:
            pass
        except Exception as e:
            logger.error(f"Failed to load extension {module}: {e}", exc_info=True)

"""I am not a commenty person but dont touch anything unless yk what ur doing"""
async def force_sync():
    try:
        if GUILD_ID:
            guild = discord.Object(id=int(GUILD_ID))
            bot.tree.copy_global_to(guild=guild)
            synced = await bot.tree.sync(guild=guild)
        else:
            synced = await bot.tree.sync()
        logger.info(f"Synced {len(synced)} slash command(s): {[c.name for c in synced]}")
    except Exception as e:
        logger.error(f"Failed to sync slash commands: {e}", exc_info=True)


@bot.event
async def setup_hook():
    
    await load_extensions()
    await force_sync()


@bot.event
async def on_ready():
    logger.info(f"Connected to Discord as {bot.user} (ID: {bot.user.id})")
    logger.info(f"Loaded extensions: {list(bot.extensions)}")
    if not rotate_status.is_running():
        rotate_status.start()


@bot.event
async def on_disconnect():
    logger.warning("Bot has disconnected from Discord")


@bot.event
async def on_app_command_completion(interaction: discord.Interaction, command: discord.app_commands.Command):
    logger.info(f"Command '{command.name}' used by {interaction.user} (ID: {interaction.user.id}) in guild {interaction.guild_id}")


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
    logger.error(f"Error in command '{interaction.command.name if interaction.command else 'unknown'}': {error}")
    try:
        if interaction.response.is_done():
            await interaction.followup.send("An error occurred while executing this command.", ephemeral=True)
        else:
            await interaction.response.send_message("An error occurred while executing this command.", ephemeral=True)
    except discord.HTTPException as e:
        logger.error(f"Failed to report error to user for command '{interaction.command.name if interaction.command else 'unknown'}': {e}")


@bot.event
async def on_error(event_method, *args, **kwargs):
    logger.error(f"Error in event '{event_method}'", exc_info=True)
if __name__ == "__main__":
    if not TOKEN:
        logger.error("DISCORD_TOKEN not found in .env file")
    else:
        keep_alive()
        bot.run(TOKEN, log_handler=None)
