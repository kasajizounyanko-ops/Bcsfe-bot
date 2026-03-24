"""
セーブファイル管理 Cog
BCSFEのServerHandlerを直接使用
"""
import io
import traceback
import discord
from discord import app_commands
from discord.ext import commands

from session_manager import session_manager, SaveSession
import bcsfe_helper as bh
from config import MAX_FILE_SIZE, COOLDOWN_SECONDS


def _fmt(n):
    if n is None: return "不明"
    try: return f"{int(n):,}"
    except: return str(n)


def build_info_embed(info, filename, title="🐱 セーブデータ情報", color=0xF0992B):
    embed = discord.Embed(title=title, description=f"📄 `{filename}`", color=color)
    if info.get("version_str"):
        embed.add_field(name="🎮 バージョン", value=info["version_str"], inline=True)
    if info.get("inquiry_code"):
        embed.add_field(name="🔑 お問い合わせコード", value=f"`{info['inquiry_code']}`", inline=True)
    embed.add_field(name="\u200b", value="\u200b", inline=False)
    embed.add_field(name="📦 所持アイテム", value=(
        f"🐱 猫缶: **{_fmt(info.get('catfood'))}**\n"
        f"⭐ XP: **{_fmt(info.get('xp'))}**\n"
        f"🎫 レアチケット: **{_fmt(info.get('rare_tickets'))}**\n"
        f"💎 プラチナチケット: **{_fmt(info.get('platinum_tickets'))}**\n"
        f"🌟 伝説チケット: **{_fmt(info.get('legend_tickets'))}**\n"
        f"🔮 NP: **{_fmt(info.get('np'))}**\n"
        f"👑 リーダーシップ: **{_fmt(info.get('leadership'))}**"
    ), inline=False)
    if info.get("unlocked_cats") is not None:
        embed.add_field(name="🐈 解放済み猫", value=f"{info['unlocked_cats']}/{info.get('total_cats','?')}", inline=True)
    embed.set_footer(text="/edit で編集 | /download でダウンロード")
    return embed


class CountryView(discord.ui.View):
    """国コード選択ボタン（アップロード失敗時に表示）"""
    def __init__(self, user_id, data, filename):
        super().__init__(timeout=60)
        self.user_id = user_id
        self.data = data
        self.filename = filename
        for cc, label in [("jp","🇯🇵 日本版"), ("en","🌍 英語版"), ("kr","🇰🇷 韓国版"), ("tw","🇹🇼 台湾版")]:
            btn = discord.ui.Button(label=label, style=discord.ButtonStyle.primary)
            async def cb(interaction, code=cc):
                if interaction.user.id != self.user_id:
                    await interaction.response.send_message("❌", ephemeral=True); return
                await interaction.response.defer(ephemeral=True)
                try:
                    save_obj = bh.load_save(self.data, country_code=code)
                except Exception as e:
                    await interaction.followup.send(f"❌ {code} でも失敗\n```{str(e)[:300]}```", ephemeral=True); return
                session = SaveSession(user_id=interaction.user.id, save_data=self.data, save_obj=save_obj, filename=self.filename)
                await session_manager.set(session)
                try: info = bh.get_save_info(save_obj)
                except: info = {}
                embed = build_info_embed(info, self.filename, title=f"✅ 読み込み完了 ({code})！", color=0x3B6D11)
                await interaction.followup.send(embed=embed, ephemeral=True)
                self.stop()
            btn.callback = cb
            self.add_item(btn)


class SaveEditorCog(commands.Cog, name="セーブ管理"):

    def __init__(self, bot):
        self.bot = bot

    # ── /upload ───────────────────────────────────────────────
    @app_commands.command(name="upload", description="📤 SAVE_DATAをアップロードして編集開始（国コード自動判定）")
    @app_commands.describe(file="アップロードするSAVE_DATAファイル（BATTLE_CATSのセーブデータ）")
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def upload(self, interaction: discord.Interaction, file: discord.Attachment):
        await interaction.response.defer(ephemeral=True)
        if file.size > MAX_FILE_SIZE:
            await interaction.followup.send(f"❌ ファイルが大きすぎます（最大 {MAX_FILE_SIZE//1024//1024}MB）", ephemeral=True); return
        try:
            data = await file.read()
        except Exception as e:
            await interaction.followup.send(f"❌ ファイル読み込み失敗\n```{e}```", ephemeral=True); return
        if not data:
            await interaction.followup.send("❌ ファイルが空です", ephemeral=True); return
        try:
            save_obj = bh.load_save(data)
        except ImportError:
            await interaction.followup.send("❌ bcsfe未インストール\n```python -m pip install bcsfe```", ephemeral=True); return
        except Exception as e:
            embed = discord.Embed(title="❌ 読み込み失敗", color=0xE24B4A,
                description=f"```{str(e)[:400]}```\n\n国コードを選んで再試行してください👇")
            view = CountryView(interaction.user.id, data, file.filename)
            await interaction.followup.send(embed=embed, view=view, ephemeral=True); return
        session = SaveSession(user_id=interaction.user.id, save_data=data, save_obj=save_obj, filename=file.filename)
        await session_manager.set(session)
        try: info = bh.get_save_info(save_obj)
        except: info = {}
        embed = build_info_embed(info, file.filename, title="✅ 読み込み完了！", color=0x3B6D11)
        await interaction.followup.send("✅ 読み込みました！`/edit` で編集、`/download` でダウンロードできます。", embed=embed, ephemeral=True)

    @upload.error
    async def upload_error(self, interaction, error):
        if isinstance(error, app_commands.CommandOnCooldown):
            await interaction.response.send_message(f"⏳ あと {error.retry_after:.1f} 秒お待ちください。", ephemeral=True)
        else:
            try: await interaction.response.send_message(f"❌ {error}", ephemeral=True)
            except: pass

    async def _upload_cc(self, interaction, file, cc):
        await interaction.response.defer(ephemeral=True)
        if file.size > MAX_FILE_SIZE:
            await interaction.followup.send("❌ ファイルが大きすぎます", ephemeral=True); return
        data = await file.read()
        if not data:
            await interaction.followup.send("❌ ファイルが空です", ephemeral=True); return
        try:
            save_obj = bh.load_save(data, country_code=cc)
        except Exception as e:
            await interaction.followup.send(f"❌ 読み込み失敗 ({cc})\n```{str(e)[:300]}```", ephemeral=True); return
        session = SaveSession(user_id=interaction.user.id, save_data=data, save_obj=save_obj, filename=file.filename)
        await session_manager.set(session)
        try: info = bh.get_save_info(save_obj)
        except: info = {}
        await interaction.followup.send(embed=build_info_embed(info, file.filename, title=f"✅ 読み込み完了 ({cc})！", color=0x3B6D11), ephemeral=True)

    @app_commands.command(name="upload_jp", description="📤 日本版としてSAVE_DATAをアップロード")
    @app_commands.describe(file="アップロードするSAVE_DATAファイル")
    async def upload_jp(self, i, file: discord.Attachment): await self._upload_cc(i, file, "jp")

    @app_commands.command(name="upload_en", description="📤 英語版としてSAVE_DATAをアップロード")
    @app_commands.describe(file="アップロードするSAVE_DATAファイル")
    async def upload_en(self, i, file: discord.Attachment): await self._upload_cc(i, file, "en")

    @app_commands.command(name="upload_kr", description="📤 韓国版としてSAVE_DATAをアップロード")
    @app_commands.describe(file="アップロードするSAVE_DATAファイル")
    async def upload_kr(self, i, file: discord.Attachment): await self._upload_cc(i, file, "kr")

    @app_commands.command(name="upload_tw", description="📤 台湾版としてSAVE_DATAをアップロード")
    @app_commands.describe(file="アップロードするSAVE_DATAファイル")
    async def upload_tw(self, i, file: discord.Attachment): await self._upload_cc(i, file, "tw")

    # ── /status ───────────────────────────────────────────────
    # /transfer と /get_transfer_code は transfer_cog.py に移管済み
    @app_commands.command(name="status", description="📊 現在読み込んでいるセーブデータの情報を確認する")
    async def status(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        session = await session_manager.get(interaction.user.id)
        if not session:
            await interaction.followup.send(embed=discord.Embed(
                title="📂 セーブデータがありません",
                description=(
                    "セーブデータが読み込まれていません。\n\n"
                    "**ファイルをお持ちの場合**\n"
                    "`/upload` — SAVE_DATAをアップロード\n\n"
                    "**ファイルがない場合**\n"
                    "`/transfer` — 引き継ぎコードから取得"
                ),
                color=0xE24B4A,
            ), ephemeral=True); return
        try: info = bh.get_save_info(session.save_obj)
        except: info = {}
        embed = build_info_embed(info, session.filename)
        if session.modified:
            embed.description += "\n⚠️ **未保存の変更あり** — `/download` でダウンロードしてください"
            embed.color = discord.Color.yellow()
        mins = max(0, int((1800 - session.age_seconds) / 60))
        embed.set_footer(text=f"⏱️ セッション残り約 {mins} 分")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ── /download ─────────────────────────────────────────────
    @app_commands.command(name="download", description="📥 編集したSAVE_DATAをダウンロードする")
    async def download(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        session = await session_manager.get(interaction.user.id)
        if not session:
            await interaction.followup.send(embed=discord.Embed(
                title="📂 セーブデータがありません",
                description=(
                    "セーブデータが読み込まれていません。\n\n"
                    "**ファイルをお持ちの場合**\n"
                    "`/upload` — SAVE_DATAをアップロード\n\n"
                    "**ファイルがない場合**\n"
                    "`/transfer` — 引き継ぎコードから取得"
                ),
                color=0xE24B4A,
            ), ephemeral=True); return
        try:
            out = bh.save_to_bytes(session.save_obj)
        except Exception as e:
            if session.save_data and not session.modified:
                out = session.save_data
            else:
                await interaction.followup.send(f"❌ ファイル生成失敗\n```{e}```", ephemeral=True); return
        file_obj = discord.File(fp=io.BytesIO(out), filename=session.filename)
        embed = discord.Embed(
            title="📥 セーブファイルのダウンロード",
            description="⚠️ BANリスクがあります。自己責任でご利用ください。\n必ず元のバックアップを保管してください。",
            color=0x185FA5,
        )
        await interaction.followup.send(embed=embed, file=file_obj, ephemeral=True)

    # ── /clear_session ────────────────────────────────────────
    @app_commands.command(name="clear_session", description="🗑️ 読み込み中のセーブデータをクリアしてリセットする")
    async def clear_session(self, interaction: discord.Interaction):
        session = await session_manager.get(interaction.user.id)
        if not session:
            await interaction.response.send_message(
                embed=discord.Embed(title="ℹ️ 読み込み中のセーブデータはありません", color=0x888780),
                ephemeral=True,
            )
            return

        class ConfirmView(discord.ui.View):
            def __init__(self):
                super().__init__(timeout=30)

            @discord.ui.button(label="🗑️ クリアする", style=discord.ButtonStyle.danger)
            async def confirm(self2, inter: discord.Interaction, button: discord.ui.Button):
                await inter.response.defer(ephemeral=True)
                await session_manager.delete(inter.user.id)
                await inter.followup.send(
                    embed=discord.Embed(title="✅ セッションをクリアしました", color=0x3B6D11),
                    ephemeral=True,
                )
                self2.stop()

            @discord.ui.button(label="キャンセル", style=discord.ButtonStyle.secondary)
            async def cancel(self2, inter: discord.Interaction, button: discord.ui.Button):
                await inter.response.edit_message(
                    embed=discord.Embed(title="キャンセルしました", color=0x888780),
                    view=None,
                )
                self2.stop()

        embed = discord.Embed(
            title="🗑️ セッションをクリアしますか？",
            description=(
                f"📄 `{session.filename}`\n\n"
                "⚠️ **未保存の編集内容は全て失われます。**\n"
                "ダウンロードが必要な場合は先に `/download` を実行してください。"
            ),
            color=0xE24B4A,
        )
        await interaction.response.send_message(embed=embed, view=ConfirmView(), ephemeral=True)

    # ── /debug_bcsfe ──────────────────────────────────────────
    @app_commands.command(name="debug_bcsfe", description="🔍 bcsfeのインストール状況・バージョンを確認する（デバッグ用）")
    async def debug_bcsfe(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        info = bh.get_bcsfe_info()
        if not info["installed"]:
            await interaction.followup.send(embed=discord.Embed(
                title="❌ bcsfe 未インストール",
                description="```python -m pip install bcsfe```",
                color=0xE24B4A), ephemeral=True); return
        embed = discord.Embed(title="🔍 bcsfe 情報", color=0x185FA5)
        embed.add_field(name="✅ バージョン", value=f"`{info['version']}`", inline=True)
        await interaction.followup.send(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(SaveEditorCog(bot))
