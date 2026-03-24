"""
BCSFE CLIスタイルエディタ
ボタンなし・全てスラッシュコマンドで操作
"""
import discord
from discord import app_commands
from discord.ext import commands
from session_manager import session_manager


def ok(title, desc=""):
    e = discord.Embed(title=f"✅ {title}", description=desc, color=0x3B6D11)
    e.set_footer(text="💾 /download でダウンロードしてください")
    return e

def err(desc):
    return discord.Embed(title="❌ エラー", description=str(desc), color=0xE24B4A)

def get_cats(save_obj):
    return save_obj.cats.cats  # 確認済みの正しいパス


class CLICog(commands.Cog, name="CLIエディタ"):
    def __init__(self, bot):
        self.bot = bot

    # ─────────────────────────────────────────────────────────
    # アイテム系
    # ─────────────────────────────────────────────────────────

    @app_commands.command(name="set_catfood", description="🐱 猫缶を設定する")
    @app_commands.describe(amount="設定する数量 (最大9999999)")
    async def set_catfood(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        if not 0 <= amount <= 9_999_999: await interaction.followup.send(embed=err("0〜9,999,999 で指定してください"), ephemeral=True); return
        s.save_obj.catfood = amount; s.modified = True
        await interaction.followup.send(embed=ok("猫缶を設定", f"🐱 **{amount:,}**"), ephemeral=True)

    @app_commands.command(name="set_xp", description="⭐ XPを設定する")
    @app_commands.describe(amount="設定する数量")
    async def set_xp(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        s.save_obj.xp = max(0, min(amount, 2_147_483_647)); s.modified = True
        await interaction.followup.send(embed=ok("XPを設定", f"⭐ **{amount:,}**"), ephemeral=True)

    @app_commands.command(name="set_np", description="🔮 NPを設定する")
    @app_commands.describe(amount="設定する数量 (最大9999)")
    async def set_np(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        s.save_obj.np = max(0, min(amount, 9_999)); s.modified = True
        await interaction.followup.send(embed=ok("NPを設定", f"🔮 **{amount:,}**"), ephemeral=True)

    @app_commands.command(name="set_leadership", description="👑 リーダーシップを設定する")
    @app_commands.describe(amount="設定する数量 (最大9999)")
    async def set_leadership(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        s.save_obj.leadership = max(0, min(amount, 9_999)); s.modified = True
        await interaction.followup.send(embed=ok("リーダーシップを設定", f"👑 **{amount:,}**"), ephemeral=True)

    @app_commands.command(name="set_rare_tickets", description="🎫 レアチケットを設定する")
    @app_commands.describe(amount="設定する数量 (最大9999)")
    async def set_rare_tickets(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        s.save_obj.rare_tickets = max(0, min(amount, 9_999)); s.modified = True
        await interaction.followup.send(embed=ok("レアチケットを設定", f"🎫 **{amount:,}**"), ephemeral=True)

    @app_commands.command(name="set_platinum_tickets", description="💎 プラチナチケットを設定する")
    @app_commands.describe(amount="設定する数量 (最大9999)")
    async def set_platinum_tickets(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        s.save_obj.platinum_tickets = max(0, min(amount, 9_999)); s.modified = True
        await interaction.followup.send(embed=ok("プラチナチケットを設定", f"💎 **{amount:,}**"), ephemeral=True)

    @app_commands.command(name="set_legend_tickets", description="🌟 伝説チケットを設定する")
    @app_commands.describe(amount="設定する数量 (最大9999)")
    async def set_legend_tickets(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        s.save_obj.legend_tickets = max(0, min(amount, 9_999)); s.modified = True
        await interaction.followup.send(embed=ok("伝説チケットを設定", f"🌟 **{amount:,}**"), ephemeral=True)

    @app_commands.command(name="set_normal_tickets", description="📄 通常チケットを設定する")
    @app_commands.describe(amount="設定する数量 (最大9999)")
    async def set_normal_tickets(self, interaction: discord.Interaction, amount: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        s.save_obj.normal_tickets = max(0, min(amount, 9_999)); s.modified = True
        await interaction.followup.send(embed=ok("通常チケットを設定", f"📄 **{amount:,}**"), ephemeral=True)

    @app_commands.command(name="max_items", description="🚀 主要アイテムを全て最大値にする")
    async def max_items(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        targets = [
            ("catfood",          9_999_999,     "🐱 猫缶"),
            ("xp",               2_147_483_647, "⭐ XP"),
            ("rare_tickets",     9_999,         "🎫 レアチケット"),
            ("platinum_tickets", 9_999,         "💎 プラチナチケット"),
            ("legend_tickets",   9_999,         "🌟 伝説チケット"),
            ("np",               9_999,         "🔮 NP"),
            ("leadership",       9_999,         "👑 リーダーシップ"),
        ]
        lines = []
        for field, val, label in targets:
            try: setattr(s.save_obj, field, val); lines.append(f"{label}: **{val:,}**")
            except: pass
        s.modified = True
        await interaction.followup.send(embed=ok("全アイテム最大化完了", "\n".join(lines)), ephemeral=True)

    # ─────────────────────────────────────────────────────────
    # 猫系
    # ─────────────────────────────────────────────────────────

    @app_commands.command(name="unlock_cat", description="🐈 指定した猫を解放する")
    @app_commands.describe(cat_id="猫のID (0始まり。例: 0=ネコ)")
    async def unlock_cat(self, interaction: discord.Interaction, cat_id: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            cats = get_cats(s.save_obj)
            if cat_id < 0 or cat_id >= len(cats): await interaction.followup.send(embed=err(f"猫ID {cat_id} は範囲外です (最大: {len(cats)-1})"), ephemeral=True); return
            cats[cat_id].unlocked = 1
            s.modified = True
            await interaction.followup.send(embed=ok("猫を解放", f"🐈 猫ID **{cat_id}** を解放しました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    @app_commands.command(name="set_cat_level", description="📈 猫のレベルを設定する")
    @app_commands.describe(cat_id="猫のID", level="レベル (1〜60)", plus_level="プラスレベル (0〜90)")
    async def set_cat_level(self, interaction: discord.Interaction, cat_id: int, level: int, plus_level: int = 0):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            cats = get_cats(s.save_obj)
            if cat_id < 0 or cat_id >= len(cats): await interaction.followup.send(embed=err(f"猫ID {cat_id} は範囲外です"), ephemeral=True); return
            cat = cats[cat_id]
            cat.upgrade.base = max(0, min(level - 1, 59))
            cat.upgrade.plus = max(0, min(plus_level, 90))
            s.modified = True
            await interaction.followup.send(embed=ok("レベルを設定", f"🐈 猫ID **{cat_id}** → Lv.**{level}** (+{plus_level})"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    @app_commands.command(name="evolve_cat", description="🌟 猫を進化させる")
    @app_commands.describe(cat_id="猫のID", form="形態 (1=基本 2=進化 3=超進化 4=真超進化)")
    async def evolve_cat(self, interaction: discord.Interaction, cat_id: int, form: int):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        if not 1 <= form <= 4: await interaction.followup.send(embed=err("形態は 1〜4 で指定してください"), ephemeral=True); return
        try:
            cats = get_cats(s.save_obj)
            if cat_id < 0 or cat_id >= len(cats): await interaction.followup.send(embed=err(f"猫ID {cat_id} は範囲外です"), ephemeral=True); return
            cat = cats[cat_id]
            cat.unlocked = 1
            cat.current_form = form - 1
            cat.unlocked_forms = max(cat.unlocked_forms, form - 1)
            s.modified = True
            names = {1:"基本形態", 2:"進化形態", 3:"超進化形態", 4:"真超進化形態"}
            await interaction.followup.send(embed=ok("進化完了", f"🌟 猫ID **{cat_id}** → **{names[form]}**"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    @app_commands.command(name="unlock_all_cats", description="🐱 全猫を解放する")
    async def unlock_all_cats(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            cats = get_cats(s.save_obj)
            for c in cats: c.unlocked = 1
            s.modified = True
            await interaction.followup.send(embed=ok("全猫解放完了", f"🐱 {len(cats)} 体を解放しました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    @app_commands.command(name="max_cat_levels", description="⬆️ 全解放済み猫のレベルをLv.30にする")
    async def max_cat_levels(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            cats = get_cats(s.save_obj)
            count = 0
            for c in cats:
                if c.unlocked:
                    c.upgrade.base = 29  # Lv.30
                    count += 1
            s.modified = True
            await interaction.followup.send(embed=ok("全猫Lv最大化", f"⬆️ {count} 体をLv.30にしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    @app_commands.command(name="true_form_all_cats", description="🌟 全解放済み猫を真超進化させる")
    async def true_form_all_cats(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            cats = get_cats(s.save_obj)
            count = 0
            for c in cats:
                if c.unlocked:
                    c.current_form = 3
                    c.unlocked_forms = max(c.unlocked_forms, 3)
                    count += 1
            s.modified = True
            await interaction.followup.send(embed=ok("全猫真超進化完了", f"🌟 {count} 体を真超進化させました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    # ─────────────────────────────────────────────────────────
    # ステージ系
    # ─────────────────────────────────────────────────────────

    @app_commands.command(name="max_treasures", description="💰 全トレジャーを金にする")
    async def max_treasures(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            story = s.save_obj.story
            count = 0
            for chapter in story.chapters:
                for stage in chapter.stages:
                    stage.treasure = 3  # 金
                    count += 1
            s.modified = True
            await interaction.followup.send(embed=ok("全トレジャー金", f"💰 {count} 個を金にしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    @app_commands.command(name="clear_story", description="🗺️ 帝国ステージを全クリアする")
    async def clear_story(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            story = s.save_obj.story
            count = 0
            for chapter in story.chapters:
                chapter.progress = len(chapter.stages)
                for stage in chapter.stages:
                    if stage.clear_times == 0:
                        stage.clear_times = 1
                    count += 1
            s.modified = True
            await interaction.followup.send(embed=ok("帝国ステージ全クリア", f"🗺️ {count} ステージをクリア済みにしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    # ─────────────────────────────────────────────────────────
    # その他
    # ─────────────────────────────────────────────────────────

    @app_commands.command(name="set_energy", description="⚡ エネルギーを満タンにする")
    async def set_energy(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            s.save_obj.current_energy = 50
            s.modified = True
            await interaction.followup.send(embed=ok("エネルギー満タン", "⚡ 50 にしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    @app_commands.command(name="reset_ban", description="🚩 BANフラグをリセットする")
    async def reset_ban(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
            s.save_obj.show_ban_message = False
            s.modified = True
            await interaction.followup.send(embed=ok("BANフラグリセット", "🚩 リセットしました"), ephemeral=True)
        except Exception as e:
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    @app_commands.command(name="save_info", description="🔍 現在のセーブデータの情報を表示する")
    async def save_info(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s: await interaction.followup.send(embed=discord.Embed(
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
        sv = s.save_obj
        def f(v): return f"{int(v):,}" if v is not None else "不明"
        try:
            cats = get_cats(sv)
            unlocked = sum(1 for c in cats if c.unlocked)
            cat_str = f"{unlocked}/{len(cats)}"
        except Exception:
            cat_str = "不明"
        gv = getattr(sv, "game_version", None)
        embed = discord.Embed(title="🔍 セーブデータ情報", color=0x888780)
        embed.add_field(name="バージョン",       value=str(gv.game_version) if gv else "不明", inline=True)
        embed.add_field(name="お問い合わせコード",       value=getattr(sv, "inquiry_code", "不明") or "不明", inline=True)
        embed.add_field(name="引き継ぎコード",   value=getattr(sv, "transfer_code", "不明") or "不明", inline=True)
        embed.add_field(name="🐱 猫缶",   value=f(getattr(sv, "catfood", None)), inline=True)
        embed.add_field(name="⭐ XP",            value=f(getattr(sv, "xp", None)), inline=True)
        embed.add_field(name="🎫 レアチケット", value=f(getattr(sv, "rare_tickets", None)), inline=True)
        embed.add_field(name="💎 プラチナ",      value=f(getattr(sv, "platinum_tickets", None)), inline=True)
        embed.add_field(name="🌟 伝説",          value=f(getattr(sv, "legend_tickets", None)), inline=True)
        embed.add_field(name="🔮 NP",            value=f(getattr(sv, "np", None)), inline=True)
        embed.add_field(name="👑 リーダー",      value=f(getattr(sv, "leadership", None)), inline=True)
        embed.add_field(name="🐈 解放済み猫",   value=cat_str, inline=True)
        embed.set_footer(text=f"ファイル: {s.filename}")
        await interaction.followup.send(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(CLICog(bot))
