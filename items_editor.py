"""
アイテム編集 Cog
猫缶・XP・チケット類・NP等の編集
"""

import discord
from discord import app_commands
from discord.ext import commands

from session_manager import session_manager
import bcsfe_helper as bh
from config import (
    MAX_CAT_FOOD, MAX_XP, MAX_RARE_TICKETS,
    MAX_PLATINUM_TICKETS, MAX_NP, MAX_LEADERSHIP,
    COOLDOWN_SECONDS,
)


def require_session(func):
    """セッションが必要なコマンドのデコレータ（非同期ラッパー）"""
    import functools

    @functools.wraps(func)
    async def wrapper(self, interaction: discord.Interaction, *args, **kwargs):
        session = await session_manager.get(interaction.user.id)
        if not session:
            await interaction.response.send_message(
                embed=discord.Embed(
                title="📂 セーブデータがありません",
                description=(
                    "セーブデータが読み込まれていません。\n\n"
                    "**ファイルをお持ちの場合**\n"
                    "`/upload` — SAVE_DATAをアップロード\n\n"
                    "**ファイルがない場合**\n"
                    "`/transfer` — 引き継ぎコードから取得"
                ),
                color=0xE24B4A,
            ),
                ephemeral=True,
            )
            return
        return await func(self, interaction, session, *args, **kwargs)

    return wrapper


class ItemsEditorCog(commands.Cog, name="アイテム編集"):
    """猫缶・XP・チケット類などのアイテムを編集する"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # ─── /edit_cat_food ────────────────────────────────────────────────────
    @app_commands.command(
        name="edit_cat_food",
        description="🐱 猫缶の数を編集する",
    )
    @app_commands.describe(amount=f"設定する数量 (1 〜 {MAX_CAT_FOOD:,})")
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def edit_cat_food(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        session = await session_manager.get(interaction.user.id)
        if not session:
            await interaction.followup.send(
                embed=discord.Embed(
                title="📂 セーブデータがありません",
                description=(
                    "セーブデータが読み込まれていません。\n\n"
                    "**ファイルをお持ちの場合**\n"
                    "`/upload` — SAVE_DATAをアップロード\n\n"
                    "**ファイルがない場合**\n"
                    "`/transfer` — 引き継ぎコードから取得"
                ),
                color=0xE24B4A,
            ),
                ephemeral=True,
            )
            return

        if not 0 <= amount <= MAX_CAT_FOOD:
            await interaction.followup.send(
                f"❌ 値が範囲外です。0 〜 {MAX_CAT_FOOD:,} の範囲で指定してください。",
                ephemeral=True,
            )
            return

        try:
            bh.set_cat_food(session.save_obj, amount)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ 猫缶を編集しました",
            description=f"🐱 猫缶: **{amount:,}**",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /edit_xp ──────────────────────────────────────────────────────────
    @app_commands.command(
        name="edit_xp",
        description="⭐ XP（経験値）を編集する",
    )
    @app_commands.describe(amount=f"設定する数量 (1 〜 {MAX_XP:,})")
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def edit_xp(self, interaction: discord.Interaction, amount: int):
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

        if not 0 <= amount <= MAX_XP:
            await interaction.followup.send(
                f"❌ 値が範囲外です。0 〜 {MAX_XP:,} の範囲で指定してください。",
                ephemeral=True,
            )
            return

        try:
            bh.set_xp(session.save_obj, amount)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ XPを編集しました",
            description=f"⭐ XP: **{amount:,}**",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /edit_rare_tickets ────────────────────────────────────────────────
    @app_commands.command(
        name="edit_rare_tickets",
        description="🎫 レアチケットの数を編集する",
    )
    @app_commands.describe(amount=f"設定する数量 (0 〜 {MAX_RARE_TICKETS:,})")
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def edit_rare_tickets(self, interaction: discord.Interaction, amount: int):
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

        if not 0 <= amount <= MAX_RARE_TICKETS:
            await interaction.followup.send(
                f"❌ 値が範囲外です。0 〜 {MAX_RARE_TICKETS:,} で指定してください。", ephemeral=True
            )
            return

        try:
            bh.set_rare_tickets(session.save_obj, amount)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ レアチケットを編集しました",
            description=f"🎫 レアチケット: **{amount:,}**",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /edit_platinum_tickets ────────────────────────────────────────────
    @app_commands.command(
        name="edit_platinum_tickets",
        description="💎 プラチナチケットの数を編集する",
    )
    @app_commands.describe(amount=f"設定する数量 (0 〜 {MAX_PLATINUM_TICKETS:,})")
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def edit_platinum_tickets(self, interaction: discord.Interaction, amount: int):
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

        if not 0 <= amount <= MAX_PLATINUM_TICKETS:
            await interaction.followup.send(
                f"❌ 値が範囲外です。0 〜 {MAX_PLATINUM_TICKETS:,} で指定してください。", ephemeral=True
            )
            return

        try:
            bh.set_platinum_tickets(session.save_obj, amount)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ プラチナチケットを編集しました",
            description=f"💎 プラチナチケット: **{amount:,}**",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /edit_np ──────────────────────────────────────────────────────────
    @app_commands.command(
        name="edit_np",
        description="🔮 NP（ネコービタンP）を編集する",
    )
    @app_commands.describe(amount=f"設定する数量 (0 〜 {MAX_NP:,})")
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def edit_np(self, interaction: discord.Interaction, amount: int):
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

        if not 0 <= amount <= MAX_NP:
            await interaction.followup.send(
                f"❌ 値が範囲外です。0 〜 {MAX_NP:,} で指定してください。", ephemeral=True
            )
            return

        try:
            bh.set_np(session.save_obj, amount)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ NPを編集しました",
            description=f"🔮 NP: **{amount:,}**",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /edit_leadership ──────────────────────────────────────────────────
    @app_commands.command(
        name="edit_leadership",
        description="👑 リーダーシップを編集する",
    )
    @app_commands.describe(amount=f"設定する数量 (0 〜 {MAX_LEADERSHIP:,})")
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def edit_leadership(self, interaction: discord.Interaction, amount: int):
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

        if not 0 <= amount <= MAX_LEADERSHIP:
            await interaction.followup.send(
                f"❌ 値が範囲外です。0 〜 {MAX_LEADERSHIP:,} で指定してください。", ephemeral=True
            )
            return

        try:
            bh.set_leadership(session.save_obj, amount)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        embed = discord.Embed(
            title="✅ リーダーシップを編集しました",
            description=f"👑 リーダーシップ: **{amount:,}**",
            color=discord.Color.green(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)

    # ─── /max_items ────────────────────────────────────────────────────────
    @app_commands.command(
        name="max_items",
        description="🚀 主要アイテムをすべて最大値に設定する",
    )
    @app_commands.checks.cooldown(1, COOLDOWN_SECONDS, key=lambda i: i.user.id)
    async def max_items(self, interaction: discord.Interaction):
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

        # 確認用ビュー
        view = ConfirmView(interaction.user.id)
        await interaction.followup.send(
            "⚠️ **主要アイテムをすべて最大値に設定します。**\n本当に実行しますか？",
            view=view,
            ephemeral=True,
        )
        await view.wait()

        if not view.confirmed:
            await interaction.followup.send("❌ キャンセルしました。", ephemeral=True)
            return

        try:
            results = bh.max_all_items(session.save_obj)
            session.modified = True
        except Exception as e:
            await interaction.followup.send(f"❌ 編集に失敗しました: {e}", ephemeral=True)
            return

        desc_lines = []
        if "cat_food" in results:
            desc_lines.append(f"🐱 猫缶: **{results['cat_food']:,}**")
        if "xp" in results:
            desc_lines.append(f"⭐ XP: **{results['xp']:,}**")
        if "rare_tickets" in results:
            desc_lines.append(f"🎫 レアチケット: **{results['rare_tickets']:,}**")
        if "platinum_tickets" in results:
            desc_lines.append(f"💎 プラチナチケット: **{results['platinum_tickets']:,}**")
        if "np" in results:
            desc_lines.append(f"🔮 NP: **{results['np']:,}**")
        if "leadership" in results:
            desc_lines.append(f"👑 リーダーシップ: **{results['leadership']:,}**")

        embed = discord.Embed(
            title="🚀 全アイテム最大化完了！",
            description="\n".join(desc_lines),
            color=discord.Color.gold(),
        )
        embed.set_footer(text="💾 /download でセーブファイルをダウンロードしてください")
        await interaction.followup.send(embed=embed, ephemeral=True)


class ConfirmView(discord.ui.View):
    """確認ダイアログ"""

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
    await bot.add_cog(ItemsEditorCog(bot))
