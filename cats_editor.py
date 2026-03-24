"""
猫編集 Cog
猫の解放・レベル設定・全猫最大化
"""

import discord
from discord import app_commands
from discord.ext import commands

from session_manager import session_manager
import bcsfe_helper as bh
from config import COOLDOWN_SECONDS


class CatsEditorCog(commands.Cog, name="猫編集"):
    """猫の解放・レベル編集"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ─── /unlock_cat ───────────────────────────────────────────────────────
    @app_commands.command(
        name="unlock_cat",
        description="🐈 指定したIDの猫を解放する",
    )
    @app_commands.describe(
        cat_id="猫のID (0始まり。例: 0=ネコ, 1=ネコ戦士 など)",
    )
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def unlock_cat(self, interaction: discord.Interaction, cat_id: int):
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
            ), ephemeral=True)
            return

        if cat_id < 0:
            await interaction.followup.send("❌ 猫IDは0以上を指定してください。", ephemeral=True)
            return

        try:
            bh.unlock_cat(session.save_obj, cat_id)
            session.modified = True
        except IndexError as e:
            await interaction.followup.send(f"❌ {e}", ephemeral=True)
            return
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ 猫を解放しました",
            description=f"🐈 猫ID **{cat_id}** を解放しました",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /set_cat_level ────────────────────────────────────────────────────
    @app_commands.command(
        name="set_cat_level",
        description="📈 指定した猫のレベルを設定する",
    )
    @app_commands.describe(
        cat_id="猫のID (0始まり)",
        level="設定するレベル (1〜30 基本、上限解放後は最大60)",
    )
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def set_cat_level(
        self,
        interaction: discord.Interaction,
        cat_id: int,
        level: int,
    ):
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
            ), ephemeral=True)
            return

        if cat_id < 0:
            await interaction.followup.send("❌ 猫IDは0以上を指定してください。", ephemeral=True)
            return

        if not 1 <= level <= 60:
            await interaction.followup.send("❌ レベルは 1〜60 の範囲で指定してください。", ephemeral=True)
            return

        try:
            bh.set_cat_level(session.save_obj, cat_id, level)
            session.modified = True
        except (IndexError, AttributeError) as e:
            await interaction.followup.send(f"❌ {e}", ephemeral=True)
            return
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ 猫のレベルを設定しました",
            description=f"🐈 猫ID **{cat_id}** → レベル **{level}**",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /unlock_all_cats ──────────────────────────────────────────────────
    @app_commands.command(
        name="unlock_all_cats",
        description="🐱 すべての猫を解放する（⚠️ BANリスク注意）",
    )
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def unlock_all_cats(self, interaction: discord.Interaction):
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
            ), ephemeral=True)
            return

        # 確認ダイアログ
        view = ConfirmView(interaction.user.id)
        await interaction.followup.send(
            "⚠️ **全猫を解放します。**\n"
            "これはBANリスクが高い操作です。本当に実行しますか？",
            view=view,
            ephemeral=True,
        )
        await view.wait()
        if not view.confirmed:
            await interaction.followup.send("❌ キャンセルしました。", ephemeral=True)
            return

        try:
            count = bh.unlock_all_cats(session.save_obj)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ 全猫解放完了！",
            description=f"🐱 **{count}** 体の猫を新たに解放しました",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /max_cat_levels ───────────────────────────────────────────────────
    @app_commands.command(
        name="max_cat_levels",
        description="⬆️ 解放済みの全猫のレベルを30（基本最大）にする",
    )
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def max_cat_levels(self, interaction: discord.Interaction):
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
            ), ephemeral=True)
            return

        view = ConfirmView(interaction.user.id)
        await interaction.followup.send(
            "⚠️ **解放済みの全猫のレベルをLv.30にします。**\n本当に実行しますか？",
            view=view,
            ephemeral=True,
        )
        await view.wait()
        if not view.confirmed:
            await interaction.followup.send("❌ キャンセルしました。", ephemeral=True)
            return

        try:
            count = bh.max_cat_levels(session.save_obj)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ 全猫レベル最大化完了！",
            description=f"⬆️ **{count}** 体の猫をLv.30にしました",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)


class ConfirmView(discord.ui.View):
    def __init__(self, user_id: int):
        super().__init__(timeout=30)
        self.user_id = user_id
        self.confirmed = False

    @discord.ui.button(label="✅ 実行", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ あなたのコマンドではありません。", ephemeral=True)
            return
        self.confirmed = True
        await interaction.response.defer()
        self.stop()

    @discord.ui.button(label="❌ キャンセル", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ あなたのコマンドではありません。", ephemeral=True)
            return
        await interaction.response.defer()
        self.stop()


async def setup(bot: commands.Bot):
    await bot.add_cog(CatsEditorCog(bot))
