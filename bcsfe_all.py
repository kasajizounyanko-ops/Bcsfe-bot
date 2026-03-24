"""
BCSFE 全機能 Cog
BCSFEのすべての編集機能をDiscordコマンドとして提供する
"""

import discord
from discord import app_commands
from discord.ext import commands
from typing import Optional

from session_manager import session_manager
from config import COOLDOWN_SECONDS


# ────────────────────────────────────────────────────────────
# 共通ユーティリティ
# ────────────────────────────────────────────────────────────

def fmt(n) -> str:
    if n is None:
        return "不明"
    try:
        return f"{int(n):,}"
    except Exception:
        return str(n)


async def get_session_or_error(interaction: discord.Interaction):
    """セッションを取得。なければエラーメッセージを送信してNoneを返す"""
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
    return session


def get_attr_value(obj, *keys):
    """ネストされた属性を安全に取得"""
    cur = obj
    for k in keys:
        if cur is None:
            return None
        cur = getattr(cur, k, None)
    return cur


def set_attr_value(obj, key, value):
    """属性のvalueを安全にセット"""
    attr = getattr(obj, key, None)
    if attr is None:
        raise AttributeError(f"'{key}' が見つかりません")
    if hasattr(attr, "value"):
        attr.value = value
    else:
        setattr(obj, key, value)


class ConfirmView(discord.ui.View):
    def __init__(self, user_id: int, timeout: int = 30):
        super().__init__(timeout=timeout)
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


def ok_embed(title: str, desc: str) -> discord.Embed:
    e = discord.Embed(title=f"✅ {title}", description=desc, color=discord.Color.green())
    e.set_footer(text="💾 /download でファイルをダウンロードしてください")
    return e


def err_embed(desc: str) -> discord.Embed:
    return discord.Embed(title="❌ エラー", description=desc, color=discord.Color.red())


# ────────────────────────────────────────────────────────────
# アイテム系
# ────────────────────────────────────────────────────────────

class ItemsCog(commands.Cog, name="アイテム"):
    def __init__(self, bot):
        self.bot = bot

    async def _edit(self, interaction, key, amount, label, emoji, max_val):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        if not 0 <= amount <= max_val:
            await interaction.followup.send(embed=err_embed(f"0 〜 {max_val:,} の範囲で指定してください"), ephemeral=True)
            return
        try:
            set_attr_value(session.save_obj, key, amount)
            session.modified = True
            await interaction.followup.send(embed=ok_embed(f"{label}を設定", f"{emoji} {label}: **{amount:,}**"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="set_catfood", description="🐱 猫缶を設定する")
    @app_commands.describe(amount="設定する数量 (最大 9,999,999)")
    async def set_catfood(self, interaction, amount: int):
        await self._edit(interaction, "cat_food", amount, "猫缶", "🐱", 9_999_999)

    @app_commands.command(name="set_xp", description="⭐ XPを設定する")
    @app_commands.describe(amount="設定する数量")
    async def set_xp(self, interaction, amount: int):
        await self._edit(interaction, "xp", amount, "XP", "⭐", 2_147_483_647)

    @app_commands.command(name="set_np", description="🔮 NPを設定する")
    @app_commands.describe(amount="設定する数量 (最大 9,999)")
    async def set_np(self, interaction, amount: int):
        await self._edit(interaction, "np", amount, "NP", "🔮", 9_999)

    @app_commands.command(name="set_leadership", description="👑 リーダーシップを設定する")
    @app_commands.describe(amount="設定する数量 (最大 9,999)")
    async def set_leadership(self, interaction, amount: int):
        await self._edit(interaction, "leadership", amount, "リーダーシップ", "👑", 9_999)

    @app_commands.command(name="set_tickets", description="🎫 チケット類をまとめて設定する")
    @app_commands.describe(
        rare="レアチケット (最大9,999)",
        platinum="プラチナチケット (最大9,999)",
        legend="伝説チケット (最大9,999)",
    )
    async def set_tickets(self, interaction, rare: int = 0, platinum: int = 0, legend: int = 0):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        results = []
        errors = []
        for key, val, label in [
            ("rare_tickets", rare, "レアチケット"),
            ("platinum_tickets", platinum, "プラチナチケット"),
            ("legend_tickets", legend, "伝説チケット"),
        ]:
            if val > 0:
                try:
                    set_attr_value(session.save_obj, key, min(val, 9999))
                    results.append(f"🎫 {label}: **{val:,}**")
                except Exception as e:
                    errors.append(f"{label}: {e}")
        if results:
            session.modified = True
        desc = "\n".join(results)
        if errors:
            desc += "\n⚠️ " + "\n".join(errors)
        await interaction.followup.send(embed=ok_embed("チケットを設定", desc or "変更なし"), ephemeral=True)

    @app_commands.command(name="set_catseye", description="👁️ ネコの目（各色）を設定する")
    @app_commands.describe(
        red="赤 (最大999)",
        blue="青 (最大999)",
        yellow="黄 (最大999)",
        green="緑 (最大999)",
        purple="紫 (最大999)",
    )
    async def set_catseye(self, interaction, red: int = 0, blue: int = 0, yellow: int = 0, green: int = 0, purple: int = 0):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            catseye = getattr(session.save_obj, "catseye", None)
            if catseye is None:
                await interaction.followup.send(embed=err_embed("catseye フィールドが見つかりません"), ephemeral=True)
                return
            colors = [red, blue, yellow, green, purple]
            labels = ["赤", "青", "黄", "緑", "紫"]
            results = []
            for i, (val, label) in enumerate(zip(colors, labels)):
                if val > 0 and i < len(catseye):
                    eye = catseye[i]
                    if hasattr(eye, "value"):
                        eye.value = min(val, 999)
                    results.append(f"{label}: **{val}**")
            session.modified = True
            await interaction.followup.send(embed=ok_embed("ネコの目を設定", "\n".join(results) or "変更なし"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="set_catamins", description="💊 ネコアミノ（各種）を設定する")
    @app_commands.describe(
        a="ネコアミノA (最大99)",
        b="ネコアミノB (最大99)",
        c="ネコアミノC (最大99)",
    )
    async def set_catamins(self, interaction, a: int = 0, b: int = 0, c: int = 0):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            catamins = getattr(session.save_obj, "catamins", None)
            if catamins is None:
                await interaction.followup.send(embed=err_embed("catamins フィールドが見つかりません"), ephemeral=True)
                return
            vals = [a, b, c]
            labels = ["A", "B", "C"]
            results = []
            for i, (val, label) in enumerate(zip(vals, labels)):
                if val > 0 and i < len(catamins):
                    am = catamins[i]
                    if hasattr(am, "value"):
                        am.value = min(val, 99)
                    results.append(f"ネコアミノ{label}: **{val}**")
            session.modified = True
            await interaction.followup.send(embed=ok_embed("ネコアミノを設定", "\n".join(results) or "変更なし"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="max_all_items", description="🚀 全アイテムを最大値にする")
    async def max_all_items(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        view = ConfirmView(interaction.user.id)
        await interaction.followup.send("⚠️ **全アイテムを最大化します。** 実行しますか？", view=view, ephemeral=True)
        await view.wait()
        if not view.confirmed:
            await interaction.followup.send("キャンセルしました。", ephemeral=True)
            return
        results = []
        targets = [
            ("cat_food", 9_999_999, "🐱 猫缶"),
            ("xp", 2_147_483_647, "⭐ XP"),
            ("rare_tickets", 9_999, "🎫 レアチケット"),
            ("platinum_tickets", 9_999, "💎 プラチナチケット"),
            ("np", 9_999, "🔮 NP"),
            ("leadership", 9_999, "👑 リーダーシップ"),
        ]
        for key, val, label in targets:
            try:
                set_attr_value(session.save_obj, key, val)
                results.append(f"{label}: **{val:,}**")
            except Exception:
                pass
        session.modified = True
        await interaction.followup.send(embed=ok_embed("全アイテム最大化完了", "\n".join(results)), ephemeral=True)


# ────────────────────────────────────────────────────────────
# 猫系
# ────────────────────────────────────────────────────────────

class CatsCog(commands.Cog, name="猫"):
    def __init__(self, bot):
        self.bot = bot

    def _get_cats(self, save_obj):
        cats = getattr(save_obj, "cats", None)
        if cats is None:
            raise AttributeError("cats フィールドが見つかりません")
        return cats

    def _get_cat(self, save_obj, cat_id: int):
        cats = self._get_cats(save_obj)
        if cat_id < 0 or cat_id >= len(cats):
            raise IndexError(f"猫ID {cat_id} は範囲外です (0〜{len(cats)-1})")
        return cats[cat_id]

    @app_commands.command(name="cat_unlock", description="🐈 指定した猫を解放する")
    @app_commands.describe(cat_id="猫のID (0始まり)")
    async def cat_unlock(self, interaction, cat_id: int):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            cat = self._get_cat(session.save_obj, cat_id)
            cat.unlocked = True
            session.modified = True
            await interaction.followup.send(embed=ok_embed("猫を解放", f"🐈 猫ID **{cat_id}** を解放しました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="cat_level", description="📈 猫のレベルを設定する")
    @app_commands.describe(cat_id="猫のID", level="レベル (1〜60)", plus_level="プラスレベル (0〜90)")
    async def cat_level(self, interaction, cat_id: int, level: int, plus_level: int = 0):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            cat = self._get_cat(session.save_obj, cat_id)
            lv = getattr(cat, "level", None)
            if lv and hasattr(lv, "value"):
                lv.value = max(1, min(level, 60))
            plus = getattr(cat, "plus_level", None)
            if plus and hasattr(plus, "value") and plus_level > 0:
                plus.value = max(0, min(plus_level, 90))
            session.modified = True
            desc = f"🐈 猫ID **{cat_id}** → Lv.**{level}**"
            if plus_level > 0:
                desc += f" (+{plus_level})"
            await interaction.followup.send(embed=ok_embed("猫レベルを設定", desc), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="cat_evolve", description="🌟 猫を進化させる")
    @app_commands.describe(
        cat_id="猫のID",
        form="進化形態 (1=基本, 2=進化, 3=超進化, 4=真超進化)"
    )
    async def cat_evolve(self, interaction, cat_id: int, form: int):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        if not 1 <= form <= 4:
            await interaction.followup.send(embed=err_embed("形態は 1〜4 で指定してください"), ephemeral=True)
            return
        try:
            cat = self._get_cat(session.save_obj, cat_id)
            # formフィールド（BCSFEではevolution/formで管理）
            for attr_name in ["form", "evolution", "current_form"]:
                attr = getattr(cat, attr_name, None)
                if attr is not None:
                    if hasattr(attr, "value"):
                        attr.value = form - 1  # 0始まり
                    else:
                        setattr(cat, attr_name, form - 1)
                    break
            session.modified = True
            form_names = {1: "基本形態", 2: "進化形態", 3: "超進化形態", 4: "真超進化形態"}
            await interaction.followup.send(
                embed=ok_embed("猫を進化", f"🌟 猫ID **{cat_id}** → **{form_names.get(form, form)}**"),
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="cat_unlock_all", description="🐱 全猫を解放する")
    async def cat_unlock_all(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        view = ConfirmView(interaction.user.id)
        await interaction.followup.send("⚠️ **全猫を解放します。** 実行しますか？", view=view, ephemeral=True)
        await view.wait()
        if not view.confirmed:
            await interaction.followup.send("キャンセルしました。", ephemeral=True)
            return
        try:
            cats = self._get_cats(session.save_obj)
            count = sum(1 for c in cats if not getattr(c, "unlocked", True))
            for c in cats:
                c.unlocked = True
            session.modified = True
            await interaction.followup.send(
                embed=ok_embed("全猫解放完了", f"🐱 **{count}** 体を解放しました"),
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="cat_max_levels", description="⬆️ 全猫のレベルを最大にする")
    @app_commands.describe(level="最大レベル (デフォルト30)", plus_level="プラスレベル (デフォルト0)")
    async def cat_max_levels(self, interaction, level: int = 30, plus_level: int = 0):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        view = ConfirmView(interaction.user.id)
        await interaction.followup.send(
            f"⚠️ 全解放済み猫をLv.**{level}** (+{plus_level}) にします。実行しますか？",
            view=view, ephemeral=True
        )
        await view.wait()
        if not view.confirmed:
            await interaction.followup.send("キャンセルしました。", ephemeral=True)
            return
        try:
            cats = self._get_cats(session.save_obj)
            count = 0
            for c in cats:
                if getattr(c, "unlocked", False):
                    lv = getattr(c, "level", None)
                    if lv and hasattr(lv, "value"):
                        lv.value = level
                    plus = getattr(c, "plus_level", None)
                    if plus and hasattr(plus, "value"):
                        plus.value = plus_level
                    count += 1
            session.modified = True
            await interaction.followup.send(
                embed=ok_embed("全猫レベル設定完了", f"⬆️ **{count}** 体をLv.{level} (+{plus_level}) にしました"),
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="cat_talents", description="✨ 猫の才能を全て最大にする")
    @app_commands.describe(cat_id="猫のID (-1で全猫対象)")
    async def cat_talents(self, interaction, cat_id: int = -1):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            cats = self._get_cats(session.save_obj)
            target_cats = cats if cat_id == -1 else [self._get_cat(session.save_obj, cat_id)]
            count = 0
            for c in target_cats:
                talents = getattr(c, "talents", None)
                if talents:
                    for t in talents:
                        max_lv = getattr(t, "max_level", None) or getattr(t, "max_lvl", 5)
                        lv = getattr(t, "level", None)
                        if lv and hasattr(lv, "value"):
                            lv.value = max_lv if hasattr(max_lv, "__int__") else 5
                    count += 1
            session.modified = True
            label = f"猫ID {cat_id}" if cat_id >= 0 else "全猫"
            await interaction.followup.send(
                embed=ok_embed("才能を最大化", f"✨ {label} の才能を最大化しました ({count}体)"),
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)


# ────────────────────────────────────────────────────────────
# トレジャー・ステージ系
# ────────────────────────────────────────────────────────────

class StageCog(commands.Cog, name="ステージ・トレジャー"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="treasure_max", description="💰 全トレジャーを最大にする")
    async def treasure_max(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        view = ConfirmView(interaction.user.id)
        await interaction.followup.send("⚠️ **全トレジャーを最大化します。** 実行しますか？", view=view, ephemeral=True)
        await view.wait()
        if not view.confirmed:
            await interaction.followup.send("キャンセルしました。", ephemeral=True)
            return
        try:
            treasures = getattr(session.save_obj, "treasures", None)
            if treasures is None:
                await interaction.followup.send(embed=err_embed("treasures フィールドが見つかりません"), ephemeral=True)
                return
            count = 0
            for chapter in treasures:
                items = getattr(chapter, "treasures", chapter) if hasattr(chapter, "treasures") else chapter
                try:
                    for t in items:
                        if hasattr(t, "value"):
                            t.value = 400  # トレジャー最大値
                        count += 1
                except TypeError:
                    if hasattr(items, "value"):
                        items.value = 400
                        count += 1
            session.modified = True
            await interaction.followup.send(
                embed=ok_embed("全トレジャー最大化完了", f"💰 {count} 個のトレジャーを最大化しました"),
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="clear_all_stages", description="🗺️ 全ステージをクリア済みにする")
    async def clear_all_stages(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        view = ConfirmView(interaction.user.id)
        await interaction.followup.send("⚠️ **全ステージをクリア済みにします。** 実行しますか？", view=view, ephemeral=True)
        await view.wait()
        if not view.confirmed:
            await interaction.followup.send("キャンセルしました。", ephemeral=True)
            return
        try:
            count = 0
            for chapter_attr in ["story_chapters", "event_stages", "uncanny_stages", "aku_stages"]:
                chapters = getattr(session.save_obj, chapter_attr, None)
                if chapters is None:
                    continue
                for chapter in chapters:
                    stages = getattr(chapter, "stages", chapter) if hasattr(chapter, "stages") else []
                    for stage in stages:
                        cleared = getattr(stage, "cleared", None)
                        if cleared is not None:
                            if hasattr(cleared, "value"):
                                cleared.value = True
                            else:
                                stage.cleared = True
                            count += 1
            session.modified = True
            await interaction.followup.send(
                embed=ok_embed("全ステージクリア完了", f"🗺️ {count} ステージをクリア済みにしました"),
                ephemeral=True
            )
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)


# ────────────────────────────────────────────────────────────
# ガチャ・メダル系
# ────────────────────────────────────────────────────────────

class GachaCog(commands.Cog, name="ガチャ・メダル"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="set_gacha_seed", description="🎲 ガチャのシードを設定する")
    @app_commands.describe(seed="ガチャシード値")
    async def set_gacha_seed(self, interaction, seed: int):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["gacha_seed", "seed", "rare_seed"]:
                s = getattr(session.save_obj, attr, None)
                if s is not None:
                    if hasattr(s, "value"):
                        s.value = seed
                    else:
                        setattr(session.save_obj, attr, seed)
                    break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("ガチャシードを設定", f"🎲 シード: **{seed}**"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="unlock_all_medals", description="🏅 全メダルを解除する")
    async def unlock_all_medals(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            medals = getattr(session.save_obj, "medals", None)
            if medals is None:
                await interaction.followup.send(embed=err_embed("medals フィールドが見つかりません"), ephemeral=True)
                return
            count = 0
            for m in medals:
                if hasattr(m, "unlocked"):
                    m.unlocked = True
                    count += 1
                elif hasattr(m, "value"):
                    m.value = True
                    count += 1
            session.modified = True
            await interaction.followup.send(embed=ok_embed("全メダル解除完了", f"🏅 {count} 個のメダルを解除しました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="set_user_rank", description="🎖️ ユーザーランクポイントを設定する")
    @app_commands.describe(points="設定するポイント数")
    async def set_user_rank(self, interaction, points: int):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["user_rank", "rank_points", "battle_rank"]:
                r = getattr(session.save_obj, attr, None)
                if r is not None:
                    if hasattr(r, "value"):
                        r.value = points
                    else:
                        setattr(session.save_obj, attr, points)
                    break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("ユーザーランクを設定", f"🎖️ ランクポイント: **{points:,}**"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)


# ────────────────────────────────────────────────────────────
# 基地（ガマトト）系
# ────────────────────────────────────────────────────────────

class GamototoCog(commands.Cog, name="ガマトト基地"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ototo_max", description="🏰 ガマトト基地を全て最大にする")
    async def ototo_max(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["ototo", "gamototo", "ototo_research"]:
                base = getattr(session.save_obj, attr, None)
                if base is not None:
                    cannon = getattr(base, "cannon", None)
                    if cannon:
                        for part in cannon:
                            lv = getattr(part, "level", None)
                            if lv and hasattr(lv, "value"):
                                lv.value = 30
                    break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("ガマトト基地を最大化", "🏰 基地施設を全て最大レベルにしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="cannon_max", description="💣 ネコ砲台を全て最大にする")
    async def cannon_max(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["cannon", "cat_cannon", "base_cannon"]:
                cannon = getattr(session.save_obj, attr, None)
                if cannon is not None:
                    if hasattr(cannon, "__iter__"):
                        for part in cannon:
                            lv = getattr(part, "level", None)
                            if lv and hasattr(lv, "value"):
                                lv.value = 10
                    break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("ネコ砲台を最大化", "💣 ネコ砲台を全てLv.10にしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)


# ────────────────────────────────────────────────────────────
# ミッション・スキーム系
# ────────────────────────────────────────────────────────────

class MissionCog(commands.Cog, name="ミッション"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="complete_missions", description="📋 全ミッションを達成済みにする")
    async def complete_missions(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        view = ConfirmView(interaction.user.id)
        await interaction.followup.send("⚠️ **全ミッションを達成済みにします。** 実行しますか？", view=view, ephemeral=True)
        await view.wait()
        if not view.confirmed:
            await interaction.followup.send("キャンセルしました。", ephemeral=True)
            return
        try:
            missions = getattr(session.save_obj, "missions", None)
            if missions is None:
                await interaction.followup.send(embed=err_embed("missions フィールドが見つかりません"), ephemeral=True)
                return
            count = 0
            for m in missions:
                for attr in ["completed", "cleared", "claimed"]:
                    a = getattr(m, attr, None)
                    if a is not None:
                        if hasattr(a, "value"):
                            a.value = True
                        else:
                            setattr(m, attr, True)
                        count += 1
                        break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("ミッション達成完了", f"📋 {count} 個のミッションを達成済みにしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="set_scheme_items", description="🔧 スキームアイテムを設定する")
    @app_commands.describe(amount="設定する数量 (最大99)")
    async def set_scheme_items(self, interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["scheme_items", "base_materials", "cat_base_materials"]:
                items = getattr(session.save_obj, attr, None)
                if items is not None:
                    for item in items:
                        if hasattr(item, "value"):
                            item.value = min(amount, 99)
                    break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("スキームアイテムを設定", f"🔧 全スキームアイテム: **{amount}**"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)


# ────────────────────────────────────────────────────────────
# 特殊スキル・タレントオーブ系
# ────────────────────────────────────────────────────────────

class SpecialCog(commands.Cog, name="特殊スキル・タレントオーブ"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="max_special_skills", description="⚡ ネコ砲等の特殊スキルを全て最大にする")
    async def max_special_skills(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["special_skills", "cat_special_skills"]:
                skills = getattr(session.save_obj, attr, None)
                if skills is not None:
                    for s in skills:
                        lv = getattr(s, "level", None)
                        if lv and hasattr(lv, "value"):
                            lv.value = 10
                    break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("特殊スキル最大化完了", "⚡ 全特殊スキルをLv.10にしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="max_talent_orbs", description="🔮 全タレントオーブを最大にする")
    async def max_talent_orbs(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["talent_orbs", "orbs"]:
                orbs = getattr(session.save_obj, attr, None)
                if orbs is not None:
                    for o in orbs:
                        lv = getattr(o, "level", None)
                        if lv and hasattr(lv, "value"):
                            lv.value = 10
                    break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("タレントオーブ最大化完了", "🔮 全タレントオーブをLv.10にしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="set_playtime", description="⏱️ プレイ時間を設定する")
    @app_commands.describe(seconds="秒数で指定")
    async def set_playtime(self, interaction, seconds: int):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["play_time", "playtime", "total_play_time"]:
                pt = getattr(session.save_obj, attr, None)
                if pt is not None:
                    if hasattr(pt, "value"):
                        pt.value = seconds
                    else:
                        setattr(session.save_obj, attr, seconds)
                    break
            session.modified = True
            await interaction.followup.send(embed=ok_embed("プレイ時間を設定", f"⏱️ {seconds:,} 秒 ({seconds//3600} 時間)"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="set_gold_pass", description="🥇 ゴールドパスの状態を設定する")
    @app_commands.describe(active="有効にするか (true/false)")
    async def set_gold_pass(self, interaction, active: bool):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            for attr in ["gold_pass", "catpass", "cat_pass"]:
                gp = getattr(session.save_obj, attr, None)
                if gp is not None:
                    if hasattr(gp, "active"):
                        gp.active = active
                    elif hasattr(gp, "value"):
                        gp.value = active
                    else:
                        setattr(session.save_obj, attr, active)
                    break
            session.modified = True
            status = "有効" if active else "無効"
            await interaction.followup.send(embed=ok_embed("ゴールドパスを設定", f"🥇 ゴールドパス: **{status}**"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)


# ────────────────────────────────────────────────────────────
# フィックス系
# ────────────────────────────────────────────────────────────

class FixesCog(commands.Cog, name="フィックス"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="fix_save", description="🔧 セーブデータの一般的な問題を修正する")
    async def fix_save(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        try:
            save = session.save_obj
            fixes = []

            # ハッキング検知フラグのリセット
            for attr in ["hacking_detected", "cheating_detected", "ban_flag"]:
                flag = getattr(save, attr, None)
                if flag is not None:
                    if hasattr(flag, "value"):
                        flag.value = False
                    else:
                        setattr(save, attr, False)
                    fixes.append(f"• {attr} をリセット")

            # エネルギー満タン
            for attr in ["catfood_energy", "energy", "battle_energy"]:
                en = getattr(save, attr, None)
                if en is not None:
                    max_en = getattr(en, "max", 50)
                    if hasattr(en, "value"):
                        en.value = max_en if isinstance(max_en, int) else 50
                    fixes.append("• エネルギーを満タンにリセット")
                    break

            session.modified = True
            desc = "\n".join(fixes) if fixes else "修正項目なし（またはフィールドが見つかりません）"
            await interaction.followup.send(embed=ok_embed("セーブデータを修正", desc), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err_embed(str(e)), ephemeral=True)

    @app_commands.command(name="dump_fields", description="🔍 セーブデータのフィールド一覧を表示する（デバッグ用）")
    async def dump_fields(self, interaction):
        await interaction.response.defer(ephemeral=True)
        session = await get_session_or_error(interaction)
        if not session:
            return
        attrs = [a for a in dir(session.save_obj) if not a.startswith("_")]
        # 50個ずつ表示
        chunks = [attrs[i:i+50] for i in range(0, min(len(attrs), 150), 50)]
        embed = discord.Embed(
            title="🔍 フィールド一覧",
            description=f"合計 {len(attrs)} フィールド",
            color=discord.Color.blue()
        )
        for i, chunk in enumerate(chunks):
            embed.add_field(name=f"フィールド ({i*50+1}〜{i*50+len(chunk)})", value="```\n" + "\n".join(chunk) + "\n```", inline=False)
        await interaction.followup.send(embed=embed, ephemeral=True)


# ────────────────────────────────────────────────────────────
# セットアップ
# ────────────────────────────────────────────────────────────

async def setup(bot: commands.Bot):
    await bot.add_cog(ItemsCog(bot))
    await bot.add_cog(CatsCog(bot))
    await bot.add_cog(StageCog(bot))
    await bot.add_cog(GachaCog(bot))
    await bot.add_cog(GamototoCog(bot))
    await bot.add_cog(MissionCog(bot))
    await bot.add_cog(SpecialCog(bot))
    await bot.add_cog(FixesCog(bot))
