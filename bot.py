import discord
from discord.ext import commands
import asyncio
import traceback
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from config import BOT_TOKEN, ALLOWED_GUILD_IDS


# ── Koyeb ヘルスチェック用 HTTP サーバー ──────────────────
class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"BCSFE Bot OK")
    def log_message(self, *args):
        pass  # アクセスログを抑制

def run_health_server():
    server = HTTPServer(("0.0.0.0", 8080), HealthHandler)
    server.serve_forever()

# バックグラウンドスレッドで起動
threading.Thread(target=run_health_server, daemon=True).start()


# ── Discord Bot ───────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

COGS = [
    "cogs.save_editor",      # /upload /download /status /clear_session
    "cogs.transfer_cog",     # /transfer /get_transfer_code
    "cogs.editor_ui",        # /edit 選択式UI
    "cogs.quick_actions",    # /quick ワンタッチ操作
    "cogs.enemy_storage",    # /enemy_guide /storage
    "cogs.clone_account",    # /アカウント複製 [Beta]
    "cogs.admin",            # /help
]

@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error):
    print(f"[APP COMMAND ERROR] {error}")
    traceback.print_exc()
    try:
        msg = f"❌ エラー: {error}"
        if not interaction.response.is_done():
            await interaction.response.send_message(msg, ephemeral=True)
        else:
            await interaction.followup.send(msg, ephemeral=True)
    except Exception as e:
        print(f"[ERROR HANDLER FAILED] {e}")

@bot.event
async def on_ready():
    print(f"✅ {bot.user} としてログイン完了！")
    print(f"📡 接続サーバー数: {len(bot.guilds)}")
    try:
        if ALLOWED_GUILD_IDS:
            for gid in ALLOWED_GUILD_IDS:
                guild = discord.Object(id=gid)
                bot.tree.copy_global_to(guild=guild)
                await bot.tree.sync(guild=guild)
            print(f"✅ {len(ALLOWED_GUILD_IDS)} サーバーに同期しました")
        else:
            await bot.tree.sync()
            print("✅ グローバル同期しました")
    except Exception as e:
        print(f"❌ 同期エラー: {e}")

async def main():
    for cog in COGS:
        try:
            await bot.load_extension(cog)
            print(f"✅ Cog読み込み: {cog}")
        except Exception as e:
            print(f"❌ Cog読み込み失敗 {cog}: {e}")
            traceback.print_exc()
    await bot.start(BOT_TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
