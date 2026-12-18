import platform
import socket
import subprocess
import time
import uuid
from datetime import datetime, timezone
import discord
import psutil
from discord import app_commands
from discord.ext import commands

NA_Perm_Ver = 00000000000000000
Devys = 880094740509495336

bot_start_time = time.time()


def get_gpu_name():
    try:
        output = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
            stderr=subprocess.DEVNULL
        )
        return output.decode().strip().split("\n")[0]
    except Exception:
        return "N/A"


def get_storage_hardware_name():
    try:
        if platform.system() == "Windows":
            output = subprocess.check_output(["wmic", "diskdrive", "get", "Caption"], stderr=subprocess.DEVNULL)
            lines = [line.strip() for line in output.decode().splitlines() if line.strip() and "Caption" not in line]
            return lines[0] if lines else "N/A"
        elif platform.system() == "Linux":
            output = subprocess.check_output(["lsblk", "-d", "-o", "MODEL"], stderr=subprocess.DEVNULL)
            lines = [line.strip() for line in output.decode().splitlines() if line.strip() and "MODEL" not in line]
            return lines[0] if lines else "N/A"
        else:
            return "N/A"
    except Exception:
        return "N/A"


def get_mac_address():
    mac_num = uuid.getnode()
    mac = ":".join(("%012X" % mac_num)[i:i + 2] for i in range(0, 12, 2))
    return mac


def get_uptime():
    seconds = int(time.time() - bot_start_time)
    days, remainder = divmod(seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{days}d {hours}h {minutes}m {seconds}s"


class Others(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="dm-user", description="Direct message a user.")
    @app_commands.describe(
        user="Enter the user's Discord ID",
        message="Enter your message here"
    )
    @app_commands.default_permissions()
    @app_commands.checks.has_role(Devys)
    async def dm_user(self, interaction: discord.Interaction, user: str, message: str):
        await interaction.response.defer(ephemeral=True)

        target_user = await interaction.client.fetch_user(int(user))

        embed = discord.Embed(
            description=message,
            color=0x4287f5
        )
        try:
            await target_user.send(embed=embed)
        except discord.Forbidden:
            await interaction.followup.send("Could not send DM. This user does not share a server with the bot or has DMs disabled.", ephemeral=True)
            return

        await interaction.followup.send("DM Sent Successfully", ephemeral=True)

    @dm_user.error
    async def dm_user_error(self, interaction: discord.Interaction, error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingRole):
            await interaction.response.send_message("You are not permitted to use this command.", ephemeral=True)
        else:
            raise error

    @commands.command(name="developer-ping")
    async def developer_ping(self, ctx: commands.Context):
        if not any(role.id == Devys for role in ctx.author.roles):
            await ctx.message.delete()
            return

        start = time.perf_counter()
        message = await ctx.send("Pinging...")
        end = time.perf_counter()
        round_trip_ms = round((end - start) * 1000, 2)

        general_latency_ms = round(self.bot.latency * 1000, 2)

        if self.bot.shard_count:
            sharded_ping = ", ".join(f"Shard {shard_id}: {round(latency * 1000, 2)}ms" for shard_id, latency in self.bot.latencies)
        else:
            sharded_ping = "Not Sharded"

        average_latency_ms = round((general_latency_ms + round_trip_ms) / 2, 2)

        message_latency_ms = round((datetime.now(timezone.utc) - ctx.message.created_at).total_seconds() * 1000, 2)

        connection_status = "Connected" if self.bot.is_ready() else "Disconnected"

        hostname = socket.gethostname()
        try:
            host_ip = socket.gethostbyname(hostname)
        except Exception:
            host_ip = "N/A"
        host_mac = get_mac_address()
        host_region = time.tzname[time.daylight] if time.tzname else "N/A"
        host_os = f"{platform.system()} {platform.release()}"

        cpu_name = platform.processor() or "N/A"
        cpu_usage = psutil.cpu_percent(interval=0.5)

        ram = psutil.virtual_memory()
        ram_info = f"{round(ram.used / (1024 ** 3), 2)}GB / {round(ram.total / (1024 ** 3), 2)}GB"

        disk = psutil.disk_usage("/")
        storage_info = f"{round(disk.used / (1024 ** 3), 2)}GB / {round(disk.total / (1024 ** 3), 2)}GB"

        storage_hardware_name = get_storage_hardware_name()
        gpu_name = get_gpu_name()

        python_version = platform.python_version()
        discord_version = discord.__version__

        embed = discord.Embed(
            title="Developer Ping",
            color=0xffea00,
            timestamp=datetime.now(timezone.utc)
        )
        embed.add_field(name="General Latency", value=f"{general_latency_ms}ms", inline=True)
        embed.add_field(name="Sharded Ping", value=sharded_ping, inline=True)
        embed.add_field(name="Round Trip Latency", value=f"{round_trip_ms}ms", inline=True)
        embed.add_field(name="Average Latency", value=f"{average_latency_ms}ms", inline=True)
        embed.add_field(name="Message Latency", value=f"{message_latency_ms}ms", inline=True)
        embed.add_field(name="Connection Status", value=connection_status, inline=True)
        embed.add_field(name="Uptime", value=get_uptime(), inline=True)
        embed.add_field(name="Hostname", value=hostname, inline=True)
        embed.add_field(name="Host IP Address", value=host_ip, inline=True)
        embed.add_field(name="Host MAC Address", value=host_mac, inline=True)
        embed.add_field(name="Host's Region", value=host_region, inline=True)
        embed.add_field(name="Host's OS", value=host_os, inline=True)
        embed.add_field(name="Storage", value=storage_info, inline=True)
        embed.add_field(name="RAM", value=ram_info, inline=True)
        embed.add_field(name="GPU", value=gpu_name, inline=True)
        embed.add_field(name="CPU", value=f"{cpu_name} ({cpu_usage}%)", inline=True)
        embed.add_field(name="Storage Hardware Name", value=storage_hardware_name, inline=True)
        embed.add_field(name="Python Version", value=python_version, inline=True)
        embed.add_field(name="discord.py Version", value=discord_version, inline=True)

        await message.edit(content=None, embed=embed)

    @app_commands.command(name="ping", description="Ping the Bot")
    async def ping(self, interaction: discord.Interaction):
            latency = round(self.bot.latency * 1000)
            embed = discord.Embed(
                title="Pong 🟢!",
                description=f"Total ping: {latency}ms",
                color=discord.Color.blue()
            )
            await interaction.response.send_message(embed=embed)

async def setup(bot: commands.Bot):
    await bot.add_cog(Others(bot))