"""
敵図鑑・ストレージ 管理 Cog

追加コマンド:
  /enemy_guide unlock  - 全敵図鑑を解放
  /enemy_guide clear   - 全敵図鑑をリセット
  /storage view        - ストレージ内容を表示
  /storage clear       - ストレージを全てクリア
"""
from __future__ import annotations
import traceback

import discord
from discord import app_commands
from discord.ext import commands

from session_manager import session_manager


# ─── ヘルパー ────────────────────────────────────────────────

def _init():
    from bcsfe import core
    if not hasattr(core.core_data, "config") or core.core_data.config is None:
        core.core_data.init_data()
    return core


def _ok(title: str, desc: str = "") -> discord.Embed:
    e = discord.Embed(title=f"✅ {title}", description=desc, color=0x3B6D11)
    e.set_footer(text="💾 /download でダウンロードしてください")
    return e


def _err(desc: str) -> discord.Embed:
    return discord.Embed(title="❌ エラー", description=str(desc)[:500], color=0xE24B4A)


def _no_session() -> discord.Embed:
    return _err("先に `/upload` でアップロードするか、`/transfer` で引き継ぎコードから取得してください")


# ─── /enemy_guide group ─────────────────────────────────────

enemy_guide_group = app_commands.Group(
    name="enemy_guide",
    description="👾 敵図鑑の管理"
)


@enemy_guide_group.command(name="unlock", description="👾 全ての敵図鑑エントリーを解放する")
async def enemy_guide_unlock(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    s = await session_manager.get(interaction.user.id)
    if not s:
        await interaction.followup.send(embed=_no_session(), ephemeral=True)
        return

    try:
        sv = s.save_obj
        guide = sv.enemy_guide
        total = len(guide)

        for i in range(total):
            guide[i] = 1

        s.modified = True
        await interaction.followup.send(
            embed=_ok(
                "敵図鑑 全解放完了",
                f"👾 **{total}** 体の敵図鑑エントリーを解放しました"
            ),
            ephemeral=True
        )
    except Exception as e:
        print(f"[enemy_guide unlock] {e}")
        traceback.print_exc()
        await interaction.followup.send(embed=_err(str(e)), ephemeral=True)


@enemy_guide_group.command(name="clear", description="👾 全ての敵図鑑エントリーをリセットする")
async def enemy_guide_clear(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    s = await session_manager.get(interaction.user.id)
    if not s:
        await interaction.followup.send(embed=_no_session(), ephemeral=True)
        return

    try:
        sv = s.save_obj
        guide = sv.enemy_guide
        total = len(guide)

        for i in range(total):
            guide[i] = 0

        s.modified = True
        await interaction.followup.send(
            embed=discord.Embed(
                title="🗑️ 敵図鑑 リセット完了",
                description=f"👾 **{total}** 体の敵図鑑エントリーをリセットしました",
                color=0xE24B4A
            ).set_footer(text="💾 /download でダウンロードしてください"),
            ephemeral=True
        )
    except Exception as e:
        print(f"[enemy_guide clear] {e}")
        traceback.print_exc()
        await interaction.followup.send(embed=_err(str(e)), ephemeral=True)


@enemy_guide_group.command(name="status", description="👾 敵図鑑の解放状況を確認する")
async def enemy_guide_status(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    s = await session_manager.get(interaction.user.id)
    if not s:
        await interaction.followup.send(embed=_no_session(), ephemeral=True)
        return

    try:
        sv = s.save_obj
        guide = sv.enemy_guide
        total = len(guide)
        unlocked = sum(1 for v in guide if v == 1)
        pct = (unlocked / total * 100) if total > 0 else 0

        bar_len = 20
        filled = int(bar_len * unlocked / total) if total > 0 else 0
        bar = "█" * filled + "░" * (bar_len - filled)

        e = discord.Embed(title="👾 敵図鑑 解放状況", color=0x5865F2)
        e.add_field(name="解放済み",  value=f"**{unlocked:,}** / {total:,}",  inline=True)
        e.add_field(name="未解放",    value=f"**{total - unlocked:,}**",        inline=True)
        e.add_field(name="達成率",    value=f"**{pct:.1f}%**",                  inline=True)
        e.add_field(name="進捗",      value=f"`{bar}` {pct:.1f}%",              inline=False)
        e.set_footer(text="`/enemy_guide unlock` で全解放 | `/enemy_guide clear` でリセット")
        await interaction.followup.send(embed=e, ephemeral=True)
    except Exception as e:
        print(f"[enemy_guide status] {e}")
        traceback.print_exc()
        await interaction.followup.send(embed=_err(str(e)), ephemeral=True)


# ─── /storage group ─────────────────────────────────────────

storage_group = app_commands.Group(
    name="storage",
    description="🎒 ストレージの管理"
)


def _get_item_type_label(item_type: int) -> str:
    return {1: "🐈 猫", 2: "⚡ スキル", 3: "📦 アイテム"}.get(item_type, f"？ type={item_type}")


def _format_storage_item(item, sv) -> str:
    """StorageItem を人間が読める文字列に変換する"""
    try:
        core = _init()
        itype = item.item_type
        iid   = item.item_id

        if itype == 1:
            # 猫
            names = core.Cat.get_names(iid, sv)
            name = names[0] if names else str(iid)
            return f"🐈 **{name}** (ID: {iid})"

        elif itype == 2:
            # スキル
            skill_names = (
                core.core_data.get_gatya_item_buy(sv)
                    .get_names_by_category(core.GatyaItemCategory.SPECIAL_SKILLS)
                or []
            )
            name = skill_names[iid][1] if 0 <= iid < len(skill_names) else str(iid)
            return f"⚡ **{name}** (ID: {iid})"

        elif itype == 3:
            # アイテム
            name = core.core_data.get_gatya_item_names(sv).get_name(iid) or str(iid)
            return f"📦 **{name}** (ID: {iid})"

        else:
            return f"❓ type={itype}, id={iid}"

    except Exception:
        return f"type={item.item_type}, id={item.item_id}"


@storage_group.command(name="view", description="🎒 ストレージの中身を確認する")
async def storage_view(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    s = await session_manager.get(interaction.user.id)
    if not s:
        await interaction.followup.send(embed=_no_session(), ephemeral=True)
        return

    try:
        sv = s.save_obj
        storage = sv.storage  # list[StorageItem]

        items_in_use = [item for item in storage if item.item_type != 0]
        available_slots = len(storage) - len(items_in_use)

        e = discord.Embed(title="🎒 ストレージ", color=0xF0992B)
        e.add_field(
            name="スロット",
            value=f"使用中: **{len(items_in_use)}** / 合計: **{len(storage)}** (空き: {available_slots})",
            inline=False
        )

        if not items_in_use:
            e.description = "ストレージは空です"
        else:
            # 最大25件表示（Embed field 制限）
            lines = []
            for i, item in enumerate(items_in_use[:25], 1):
                lines.append(f"`{i:>2}.` {_format_storage_item(item, sv)}")
            if len(items_in_use) > 25:
                lines.append(f"…他 {len(items_in_use) - 25} 件")
            e.add_field(name="内容", value="\n".join(lines), inline=False)

        e.set_footer(text="`/storage clear` でストレージをクリア")
        await interaction.followup.send(embed=e, ephemeral=True)

    except AttributeError:
        await interaction.followup.send(
            embed=_err("このセーブデータはストレージに対応していません\n（バージョンが古い可能性があります）"),
            ephemeral=True
        )
    except Exception as e:
        print(f"[storage view] {e}")
        traceback.print_exc()
        await interaction.followup.send(embed=_err(str(e)), ephemeral=True)


@storage_group.command(name="clear", description="🎒 ストレージを全てクリアする")
async def storage_clear(interaction: discord.Interaction):
    """確認ボタン付きのストレージクリア"""
    await interaction.response.defer(ephemeral=True)
    s = await session_manager.get(interaction.user.id)
    if not s:
        await interaction.followup.send(embed=_no_session(), ephemeral=True)
        return

    # 確認 View
    class ConfirmView(discord.ui.View):
        def __init__(self):
            super().__init__(timeout=30)
            self.confirmed = False

        @discord.ui.button(label="✅ クリアする", style=discord.ButtonStyle.danger)
        async def confirm(self, inter: discord.Interaction, button: discord.ui.Button):
            if inter.user.id != interaction.user.id:
                await inter.response.send_message("❌ 他の人は操作できません", ephemeral=True)
                return
            await inter.response.defer(ephemeral=True)
            self.confirmed = True
            self.stop()

            try:
                sv = s.save_obj
                storage = sv.storage
                count = 0
                for item in storage:
                    if item.item_type != 0:
                        item.item_type = 0
                        item.item_id   = 0
                        count += 1
                s.modified = True
                await inter.followup.send(
                    embed=discord.Embed(
                        title="🗑️ ストレージ クリア完了",
                        description=f"📦 **{count}** アイテムを削除しました",
                        color=0xE24B4A
                    ).set_footer(text="💾 /download でダウンロードしてください"),
                    ephemeral=True
                )
            except Exception as e:
                print(f"[storage clear confirm] {e}")
                traceback.print_exc()
                await inter.followup.send(embed=_err(str(e)), ephemeral=True)

        @discord.ui.button(label="キャンセル", style=discord.ButtonStyle.secondary)
        async def cancel(self, inter: discord.Interaction, button: discord.ui.Button):
            await inter.response.send_message("キャンセルしました", ephemeral=True)
            self.stop()

    # ストレージの現在の中身を確認
    try:
        sv = s.save_obj
        storage = sv.storage
        count = sum(1 for item in storage if item.item_type != 0)

        confirm_embed = discord.Embed(
            title="⚠️ 確認",
            description=(
                f"ストレージ内の **{count}** アイテムを全て削除します。\n"
                "この操作は元に戻せません。よろしいですか？"
            ),
            color=0xFFA500
        )
        await interaction.followup.send(embed=confirm_embed, view=ConfirmView(), ephemeral=True)

    except AttributeError:
        await interaction.followup.send(
            embed=_err("このセーブデータはストレージに対応していません"),
            ephemeral=True
        )
    except Exception as e:
        print(f"[storage clear] {e}")
        traceback.print_exc()
        await interaction.followup.send(embed=_err(str(e)), ephemeral=True)


# ─── Cog ─────────────────────────────────────────────────────

class EnemyStorageCog(commands.Cog, name="敵図鑑・ストレージ"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # app_commands.Group をツリーに登録
        bot.tree.add_command(enemy_guide_group)
        bot.tree.add_command(storage_group)


async def setup(bot: commands.Bot):
    await bot.add_cog(EnemyStorageCog(bot))
