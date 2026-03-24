"""
BCSFE 全機能エディタ
BCSFEのコードを直接使用・細かい数値も設定可能
"""
import asyncio
import discord
from discord import app_commands
from discord.ext import commands
from session_manager import session_manager
import traceback


def _init():
    from bcsfe import core
    if not hasattr(core.core_data, 'config') or core.core_data.config is None:
        core.core_data.init_data()
    return core


async def _in_thread(fn):
    """同期処理をスレッドで実行（イベントループのブロッキングを防ぐ）"""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, fn)

def get_max(key):
    try:
        core = _init()
        return core.core_data.max_value_manager.get(key)
    except Exception:
        return 0

def ok(title, desc=""):
    e = discord.Embed(title=f"✅ {title}", description=desc, color=0x3B6D11)
    e.set_footer(text="💾 /download でダウンロードしてください")
    return e

def err(desc):
    return discord.Embed(title="❌ エラー", description=str(desc)[:500], color=0xE24B4A)

def fmt(n):
    if n is None: return "不明"
    try: return f"{int(n):,}"
    except: return str(n)


# ── モーダル ─────────────────────────────────────────────────

class IntModal(discord.ui.Modal):
    def __init__(self, title, label, placeholder, fn, min_val=0, max_val=None):
        super().__init__(title=title)
        self.val = discord.ui.TextInput(
            label=label[:45],
            placeholder=placeholder[:100],
        )
        self.add_item(self.val)
        self._fn = fn
        self._min = min_val
        self._max = max_val

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            n = int(self.val.value.strip().replace(",", "").replace("_", ""))
            if self._min is not None and n < self._min:
                await interaction.followup.send(embed=err(f"{self._min:,} 以上を入力してください"), ephemeral=True); return
            if self._max is not None and n > self._max:
                await interaction.followup.send(embed=err(f"最大値は {self._max:,} です"), ephemeral=True); return
            await self._fn(interaction, n)
        except ValueError:
            await interaction.followup.send(embed=err("数値を入力してください"), ephemeral=True)
        except Exception as e:
            print(f"[IntModal] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    async def on_error(self, interaction, error):
        print(f"[IntModal.on_error] {error}")
        try:
            if not interaction.response.is_done(): await interaction.response.defer(ephemeral=True)
            await interaction.followup.send(embed=err(str(error)), ephemeral=True)
        except Exception: pass


# ══════════════════════════════════════════════════════════════
# メインメニュー
# ══════════════════════════════════════════════════════════════

class MainMenuView(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=300)
        self.user_id = user_id
        sel = discord.ui.Select(placeholder="カテゴリを選んでください...", options=[
            discord.SelectOption(label="📦 アイテム",          value="items",    emoji="📦"),
            discord.SelectOption(label="🐈 猫",                value="cats",     emoji="🐈"),
            discord.SelectOption(label="🗺️ ステージ・マップ",  value="stages",   emoji="🗺️"),
            discord.SelectOption(label="⚡ スキル・装備",      value="skills",   emoji="⚡"),
            discord.SelectOption(label="🏯 ガマトト・神社",    value="gamatoto", emoji="🏯"),
            discord.SelectOption(label="🎰 ガチャ・イベント",  value="gacha",    emoji="🎰"),
            discord.SelectOption(label="🔧 修正・Fix",          value="fixes",    emoji="🔧"),
            discord.SelectOption(label="📋 その他",             value="misc",     emoji="📋"),
            discord.SelectOption(label="🚀 全アイテム最大化",   value="maxall",   emoji="🚀"),
            discord.SelectOption(label="🔍 セーブ情報",         value="info",     emoji="🔍"),
            discord.SelectOption(label="☑️ 一括操作",           value="batch",    emoji="☑️"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    def build_embed(self):
        return discord.Embed(
            title="🐱 BCSFEエディタ（全機能）",
            description="カテゴリを選んでください\n\n📤 `/upload` → 選択して編集 → `/download`",
            color=0xF0992B,
        )

    async def on_select(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s:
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
        val = interaction.data["values"][0]

        view_map = {
            "items":    (ItemsView,    "📦 アイテム編集"),
            "cats":     (CatsView,     "🐈 猫の編集"),
            "stages":   (StagesView,   "🗺️ ステージ・マップ (1/2)"),
            "skills":   (SkillsView,   "⚡ スキル・装備"),
            "gamatoto": (GamatotoView, "🏯 ガマトト・ネコ神社"),
            "gacha":    (GachaView,    "🎰 ガチャ・イベント"),
            "fixes":    (FixesView,    "🔧 修正・Fix"),
            "misc":     (MiscView,     "📋 その他"),
        }
        if val in view_map:
            cls, title = view_map[val]
            v = cls(interaction.user.id, s.save_obj)
            await interaction.followup.send(
                embed=discord.Embed(title=title, description="操作を選んでください", color=0x888780),
                view=v, ephemeral=True)
        elif val == "maxall":
            await self._max_all(interaction, s)
        elif val == "info":
            await self._show_info(interaction, s)
        elif val == "batch":
            v = BatchActionView(interaction.user.id, s, page=0)
            await interaction.followup.send(embed=v.build_embed(), view=v, ephemeral=True)

    async def _max_all(self, interaction, s):
        try:
            core = await _in_thread(_init)
            from bcsfe.cli.edits import max_all as ma
            sv = s.save_obj
            funcs = [
                (ma.max_catfood,           "🐱 猫缶"),
                (ma.max_xp,               "⭐ XP"),
                (ma.max_rare_tickets,     "🎫 レアチケット"),
                (ma.max_plat_tickets,     "💎 プラチナチケット"),
                (ma.max_legend_tickets,   "🌟 伝説チケット"),
                (ma.max_np,               "🔮 NP"),
                (ma.max_leadership,       "👑 リーダーシップ"),
                (ma.max_normal_tickets,   "📄 通常チケット"),
                (ma.max_battle_items,     "⚔️ バトルアイテム"),
                (ma.max_catseyes,         "👁️ ネコの目"),
                (ma.max_catamins,         "💊 ネコアミノ"),
                (ma.max_labyrinth_medals, "🏅 迷宮メダル"),
                (ma.max_treasure_chests,  "📦 宝箱"),
                (ma.max_plat_shards,      "💠 プラチナシャード"),
                (ma.max_100_million_ticket,"🎟️ 1億チケット"),
            ]
            lines = []
            for fn, label in funcs:
                try: fn(sv); lines.append(f"✓ {label}")
                except Exception as e: lines.append(f"✗ {label}: {e}")
            s.modified = True
            await interaction.followup.send(embed=ok("全アイテム最大化完了", "\n".join(lines)), ephemeral=True)
        except Exception as e:
            print(f"[max_all] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)

    async def _show_info(self, interaction, s):
        sv = s.save_obj
        try:
            cats = sv.cats.cats
            cat_str = f"{sum(1 for c in cats if c.unlocked)}/{len(cats)}"
        except Exception: cat_str = "不明"
        gv = getattr(sv, "game_version", None)
        e2 = discord.Embed(title="🔍 セーブデータ情報", color=0x888780)
        e2.add_field(name="バージョン",     value=str(gv.game_version) if gv else "不明", inline=True)
        e2.add_field(name="お問い合わせコード",     value=getattr(sv, "inquiry_code", "不明") or "不明", inline=True)
        e2.add_field(name="引き継ぎコード", value=getattr(sv, "transfer_code", "不明") or "不明", inline=True)
        e2.add_field(name="🐱 猫缶",  value=fmt(getattr(sv, "catfood", None)), inline=True)
        e2.add_field(name="⭐ XP",          value=fmt(getattr(sv, "xp", None)), inline=True)
        e2.add_field(name="🎫 レアチケット",value=fmt(getattr(sv, "rare_tickets", None)), inline=True)
        e2.add_field(name="💎 プラチナ",    value=fmt(getattr(sv, "platinum_tickets", None)), inline=True)
        e2.add_field(name="🌟 伝説",        value=fmt(getattr(sv, "legend_tickets", None)), inline=True)
        e2.add_field(name="🔮 NP",          value=fmt(getattr(sv, "np", None)), inline=True)
        e2.add_field(name="👑 リーダー",    value=fmt(getattr(sv, "leadership", None)), inline=True)
        e2.add_field(name="💠 プラチナシャード", value=fmt(getattr(sv, "platinum_shards", None)), inline=True)
        e2.add_field(name="🐈 猫",          value=cat_str, inline=True)
        e2.set_footer(text=f"ファイル: {s.filename}")
        await interaction.followup.send(embed=e2, ephemeral=True)


# ══════════════════════════════════════════════════════════════
# 📦 アイテム（細かい数値設定）
# ══════════════════════════════════════════════════════════════

class ItemsView(discord.ui.View):
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="編集するアイテムを選んでください...", options=[
            discord.SelectOption(label="🐱 猫缶",            value="catfood"),
            discord.SelectOption(label="⭐ XP",                    value="xp"),
            discord.SelectOption(label="🔮 NP",                    value="np"),
            discord.SelectOption(label="👑 リーダーシップ",        value="leadership"),
            discord.SelectOption(label="🎫 レアチケット",          value="rare_tickets"),
            discord.SelectOption(label="💎 プラチナチケット",      value="platinum_tickets"),
            discord.SelectOption(label="🌟 伝説チケット",          value="legend_tickets"),
            discord.SelectOption(label="📄 通常チケット",          value="normal_tickets"),
            discord.SelectOption(label="💠 プラチナシャード",      value="platinum_shards"),
            discord.SelectOption(label="🎟️ 1億チケット",           value="hundred_million_ticket"),
            discord.SelectOption(label="⚔️ バトルアイテム全最大",  value="battle_items"),
            discord.SelectOption(label="👁️ ネコの目全最大",        value="catseyes"),
            discord.SelectOption(label="💊 ネコアミノ全最大",      value="catamins"),
            discord.SelectOption(label="🍎 ネコ缶を設定",          value="catfruit"),
            discord.SelectOption(label="📦 宝箱全最大",            value="treasure_chests"),
            discord.SelectOption(label="🔢 ネコの目を個別編集",      value="catseyes_edit"),
            discord.SelectOption(label="🔢 ネコアミノを個別編集",    value="catamins_edit"),
            discord.SelectOption(label="🔢 ネコ缶を個別編集",        value="catfruit_edit"),
            discord.SelectOption(label="🔢 宝箱を個別編集",          value="treasure_chests_edit"),
            discord.SelectOption(label="🔢 バトルアイテムを個別編集",value="battle_items_edit"),
            discord.SelectOption(label="🔢 イベントチケットを個別編集",value="event_capsules_edit"),
            discord.SelectOption(label="🔢 ラッキーチケットを個別編集",value="lucky_tickets_edit"),
            discord.SelectOption(label="🔮 本能玉を編集",              value="talent_orbs"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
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
            ), ephemeral=True); return

        # ── モーダル系（defer前に処理）─────────────────────────
        MODAL_FIELDS = {
            "catfood":                ("猫缶",           "cat_food",              9_999_999),
            "xp":                     ("XP",              "xp",                    2_147_483_647),
            "np":                     ("NP",              "np",                    9_999),
            "leadership":             ("リーダーシップ",  "leadership",            9_999),
            "rare_tickets":           ("レアチケット",    "rare_tickets",          9_999),
            "platinum_tickets":       ("プラチナチケット","platinum_tickets",       9_999),
            "legend_tickets":         ("伝説チケット",    "legend_tickets",        9_999),
            "normal_tickets":         ("通常チケット",    "normal_tickets",        9_999),
            "platinum_shards":        ("プラチナシャード","platinum_shards",        99_990),
            "hundred_million_ticket": ("1億チケット",     "hundred_million_ticket", 9_999),
        }
        if val in MODAL_FIELDS:
            label, field, max_val = MODAL_FIELDS[val]
            _s = s
            async def fn(inter, n, _f=field, _l=label, _m=max_val):
                setattr(_s.save_obj, _f, n)
                _s.modified = True
                await inter.followup.send(
                    embed=ok(f"{_l}を設定", f"**{n:,}** / 最大: **{_m:,}**"), ephemeral=True)
            await interaction.response.send_modal(
                IntModal(f"{label}を設定", label, f"最大: {max_val:,}", fn, 0, max_val))
            return

        # ── defer → スレッドで重い処理 ─────────────────────────
        await interaction.response.defer(ephemeral=True)
        sv = s.save_obj
        loop = asyncio.get_running_loop()

        try:
            # バルク最大化系（スレッドで実行）
            BULK_MAX = {
                "battle_items":    ("⚔️ バトルアイテム",  lambda: [setattr(item, "amount", 99) for item in sv.battle_items.items]),
                "catseyes":        ("👁️ ネコの目",         lambda: [sv.catseyes.__setitem__(i, 999) for i in range(len(sv.catseyes))]),
                "catamins":        ("💊 ネコアミノ",        lambda: [sv.catamins.__setitem__(i, 9999) for i in range(len(sv.catamins))]),
                "treasure_chests": ("📦 宝箱",              lambda: [sv.treasure_chests.__setitem__(i, 9999) for i in range(len(sv.treasure_chests))]),
                "catfruit":        ("🍎 マタタビ",          lambda: [sv.catfruit.__setitem__(i, 99) for i in range(len(sv.catfruit))]),
            }
            if val in BULK_MAX:
                label, fn = BULK_MAX[val]
                await loop.run_in_executor(None, fn)
                s.modified = True
                await interaction.followup.send(embed=ok(f"{label}を最大化"), ephemeral=True)
                return

            # 個別編集系（セレクト一覧を表示）
            INDIVIDUAL = {
                "catseyes_edit":        ("ネコの目",           "catseyes",        999),
                "catamins_edit":        ("ネコアミノ",          "catamins",        9999),
                "catfruit_edit":        ("マタタビ",            "catfruit",        99),
                "treasure_chests_edit": ("宝箱",               "treasure_chests", 9999),
                "event_capsules_edit":  ("イベントチケット",    "event_capsules",  999),
                "lucky_tickets_edit":   ("ラッキーチケット",    "lucky_tickets",   999),
            }
            if val in INDIVIDUAL:
                title, field, mx = INDIVIDUAL[val]
                items_list = getattr(sv, field, [])
                if not items_list:
                    await interaction.followup.send(embed=err(f"{title} のデータがありません"), ephemeral=True); return
                names = [f"{title}#{i+1}" for i in range(len(items_list))]
                v = ListEditView(interaction.user.id, items_list, names, mx, title, field, sv, s)
                await interaction.followup.send(embed=v.build_embed(), view=v, ephemeral=True)
                return

            if val == "battle_items_edit":
                items_obj = sv.battle_items.items
                values = [item.amount for item in items_obj]
                names = [f"バトルアイテム#{i+1}" for i in range(len(values))]

                class BIList(list):
                    def __setitem__(self2, idx, v):
                        super().__setitem__(idx, v)
                        if idx < len(items_obj): items_obj[idx].amount = v

                bi_list = BIList(values)

                class BIEditView(ListEditView):
                    async def on_select(self2, inter2):
                        idx = int(inter2.data["values"][0])
                        name = self2.names[idx] if idx < len(self2.names) else f"#{idx}"
                        cur = self2.items[idx] if idx < len(self2.items) else 0
                        async def fn2(inter3, n, _idx=idx):
                            bi_list[_idx] = n
                            s.modified = True
                            await inter3.followup.send(embed=ok(f"{name}を設定", f"**{n:,}**"), ephemeral=True)
                        await inter2.response.send_modal(IntModal(f"{name}を設定", name, f"現在:{cur:,}/最大:99", fn2, 0, 99))

                v = BIEditView(interaction.user.id, bi_list, names, 99, "バトルアイテム", "battle_items", sv, s)
                await interaction.followup.send(embed=v.build_embed(), view=v, ephemeral=True)
                return

            if val == "talent_orbs":
                v = TalentOrbsView(interaction.user.id, sv, s)
                await interaction.followup.send(
                    embed=discord.Embed(title="🔮 本能玉編集", description="操作を選んでください", color=0x7B2FBE),
                    view=v, ephemeral=True)
                return

            await interaction.followup.send(embed=err(f"未対応の操作: {val}"), ephemeral=True)

        except Exception as e:
            print(f"[ItemsView:{val}] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)



# ══════════════════════════════════════════════════════════════
# 🔮 本能玉（タレントオーブ）
# ══════════════════════════════════════════════════════════════

# グレードID → 表示名（BCSFEソース: color_from_grade の順序に対応）
_ORB_GRADE_LABELS = {0: "S", 1: "A", 2: "B", 3: "C", 4: "D"}
_ORB_GRADE_COLORS = {0: "🔴", 1: "🟠", 2: "🟡", 3: "🟢", 4: "🔵"}
_ORB_MAX_COUNT = 9999  # short型上限は32767だがゲーム内実用上限


async def _load_orb_info(save_obj):
    """OrbInfoList をスレッドで非同期ロード（ゲームデータダウンロードを含む）"""
    import asyncio
    from bcsfe.core.game.catbase.talent_orbs import OrbInfoList
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, lambda: OrbInfoList.create(save_obj))


class TalentOrbsView(discord.ui.View):
    def __init__(self, user_id, save_obj, session, page: int = 0):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        self.session = session
        self.page = page

        sel = discord.ui.Select(placeholder="操作を選んでください...", options=[
            discord.SelectOption(label="🔮 全オーブを最大化 (全種類9999)",      value="max_all"),
            discord.SelectOption(label="🔴 S級オーブのみ最大化",                 value="max_s"),
            discord.SelectOption(label="🟠 A級オーブのみ最大化",                 value="max_a"),
            discord.SelectOption(label="🟡 B級オーブのみ最大化",                 value="max_b"),
            discord.SelectOption(label="🟢 C級オーブのみ最大化",                 value="max_c"),
            discord.SelectOption(label="🔵 D級オーブのみ最大化",                 value="max_d"),
            discord.SelectOption(label="📋 現在の所持オーブ一覧",               value="list"),
            discord.SelectOption(label="✏️ ID指定で個別に数を設定",             value="set_by_id"),
            discord.SelectOption(label="🗑️ 全オーブをリセット",                 value="reset_all"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = self.session

        # ── ID指定モーダル ──────────────────────────────────────
        if val == "set_by_id":
            class OrbSetModal(discord.ui.Modal, title="本能玉を個別設定"):
                orb_id_input = discord.ui.TextInput(
                    label="オーブID (0〜)",
                    placeholder="例: 0",
                )
                count_input = discord.ui.TextInput(
                    label=f"個数 (0〜{_ORB_MAX_COUNT})",
                    placeholder=f"例: {_ORB_MAX_COUNT}",
                )
                async def on_submit(self2, inter):
                    await inter.response.defer(ephemeral=True)
                    try:
                        orb_id = int(self2.orb_id_input.value.strip())
                        count  = max(0, min(int(self2.count_input.value.strip()), _ORB_MAX_COUNT))
                        from bcsfe.core.game.catbase.talent_orbs import TalentOrb
                        s.save_obj.talent_orbs.orbs[orb_id] = TalentOrb(orb_id, count)
                        s.modified = True

                        # 名前を取得（失敗しても続行）
                        name_str = f"ID:{orb_id}"
                        try:
                            orb_info_list = await _load_orb_info(s.save_obj)
                            if orb_info_list:
                                info = orb_info_list.get_orb_info(orb_id)
                                if info:
                                    grade = _ORB_GRADE_LABELS.get(info.raw_orb_info.rank_id, "?")
                                    effect = info.effect.replace("%@", "").strip()
                                    target = info.target or "全対応"
                                    name_str = f"{_ORB_GRADE_COLORS.get(info.raw_orb_info.rank_id,'🔮')}{grade}級 {effect}({target})"
                        except Exception:
                            pass

                        await inter.followup.send(
                            embed=ok("本能玉を設定", f"🔮 {name_str}\n個数: **{count:,}**"),
                            ephemeral=True)
                    except ValueError:
                        await inter.followup.send(embed=err("入力エラー", "IDと個数は整数で入力してください"), ephemeral=True)
                    except Exception as e:
                        await inter.followup.send(embed=err("エラー", str(e)[:400]), ephemeral=True)

                async def on_error(self2, inter, error):
                    try:
                        if not inter.response.is_done(): await inter.response.defer(ephemeral=True)
                        await inter.followup.send(embed=err(str(error)), ephemeral=True)
                    except Exception: pass

            await interaction.response.send_modal(OrbSetModal())
            return

        await interaction.response.defer(ephemeral=True)

        # ── 全リセット ─────────────────────────────────────────
        if val == "reset_all":
            count = len(s.save_obj.talent_orbs.orbs)
            s.save_obj.talent_orbs.orbs.clear()
            s.modified = True
            await interaction.followup.send(
                embed=ok("全オーブリセット", f"🗑️ {count} 種類のオーブをリセットしました"),
                ephemeral=True)
            return

        # ── 所持一覧 ───────────────────────────────────────────
        if val == "list":
            orbs = s.save_obj.talent_orbs.orbs
            if not orbs:
                await interaction.followup.send(
                    embed=discord.Embed(title="🔮 所持オーブ一覧", description="現在オーブを所持していません", color=0x7B2FBE),
                    ephemeral=True)
                return

            # 名前を非同期で取得
            try:
                orb_info_list = await _load_orb_info(s.save_obj)
            except Exception:
                orb_info_list = None

            per_page = 20
            items = sorted(orbs.items())
            total_pages = max(1, (len(items) + per_page - 1) // per_page)
            page = min(self.page, total_pages - 1)
            start = page * per_page
            chunk = items[start:start + per_page]

            lines = []
            for orb_id, orb in chunk:
                name = f"ID:{orb_id}"
                if orb_info_list:
                    info = orb_info_list.get_orb_info(int(orb_id))
                    if info:
                        grade_emoji = _ORB_GRADE_COLORS.get(info.raw_orb_info.rank_id, "🔮")
                        grade = _ORB_GRADE_LABELS.get(info.raw_orb_info.rank_id, "?")
                        effect = info.effect.replace("%@", "").strip()[:20]
                        target = (info.target or "全")[:8]
                        name = f"{grade_emoji}{grade} {effect}({target})"
                lines.append(f"`{name}` × **{orb.value:,}**")

            embed = discord.Embed(
                title=f"🔮 所持オーブ一覧 (page {page+1}/{total_pages})",
                description="\n".join(lines),
                color=0x7B2FBE,
            )
            embed.set_footer(text=f"合計 {len(orbs)} 種類 / {sum(o.value for o in orbs.values()):,} 個")

            # ページネーションボタン
            view = discord.ui.View(timeout=120)
            if page > 0:
                btn_prev = discord.ui.Button(label="◀ 前へ", style=discord.ButtonStyle.secondary)
                async def prev_cb(inter):
                    await inter.response.defer(ephemeral=True)
                    v2 = TalentOrbsView(self.user_id, self.save_obj, self.session, page - 1)
                    await inter.followup.send(embed=discord.Embed(title="🔮 本能玉編集", description="操作を選んでください", color=0x7B2FBE), view=v2, ephemeral=True)
                btn_prev.callback = prev_cb
                view.add_item(btn_prev)
            if page < total_pages - 1:
                btn_next = discord.ui.Button(label="次へ ▶", style=discord.ButtonStyle.primary)
                async def next_cb(inter):
                    await inter.response.defer(ephemeral=True)
                    v2 = TalentOrbsView(self.user_id, self.save_obj, self.session, page + 1)
                    await inter.followup.send(embed=discord.Embed(title="🔮 本能玉編集", description="操作を選んでください", color=0x7B2FBE), view=v2, ephemeral=True)
                btn_next.callback = next_cb
                view.add_item(btn_next)

            await interaction.followup.send(embed=embed, view=view if view.children else None, ephemeral=True)
            return

        # ── 最大化系 ───────────────────────────────────────────
        # grade_idフィルター: Noneなら全て
        grade_filter = {
            "max_all": None,
            "max_s":   0,
            "max_a":   1,
            "max_b":   2,
            "max_c":   3,
            "max_d":   4,
        }.get(val)
        grade_label = {
            "max_all": "全グレード",
            "max_s": "🔴 S級",
            "max_a": "🟠 A級",
            "max_b": "🟡 B級",
            "max_c": "🟢 C級",
            "max_d": "🔵 D級",
        }.get(val, "")

        try:
            from bcsfe.core.game.catbase.talent_orbs import TalentOrb as _TalentOrb

            # ゲームデータから全オーブIDを取得（失敗時は既存のものだけ最大化）
            orb_info_list = await _load_orb_info(s.save_obj)

            if orb_info_list:
                count = 0
                for orb_info in orb_info_list.orb_info_list:
                    orb_id = orb_info.raw_orb_info.orb_id
                    rank_id = orb_info.raw_orb_info.rank_id
                    if grade_filter is None or rank_id == grade_filter:
                        s.save_obj.talent_orbs.orbs[orb_id] = _TalentOrb(orb_id, _ORB_MAX_COUNT)
                        count += 1
                s.modified = True
                await interaction.followup.send(
                    embed=ok(
                        f"本能玉最大化完了",
                        f"🔮 {grade_label}: **{count}** 種類を **{_ORB_MAX_COUNT:,}** 個にしました"
                    ),
                    ephemeral=True)
            else:
                # ゲームデータ取得失敗 → 既存オーブだけ最大化
                count = 0
                for orb_id, orb in s.save_obj.talent_orbs.orbs.items():
                    if grade_filter is None:
                        orb.value = _ORB_MAX_COUNT
                        count += 1
                s.modified = True
                await interaction.followup.send(
                    embed=ok(
                        "本能玉最大化（既存のみ）",
                        f"⚠️ ゲームデータの取得に失敗したため、既存の {count} 種類のみ最大化しました\n"
                        f"全種類を追加するにはインターネット接続が必要です"
                    ),
                    ephemeral=True)

        except Exception as e:
            traceback.print_exc()
            await interaction.followup.send(embed=err("本能玉編集エラー", str(e)[:600]), ephemeral=True)

class CatsView(discord.ui.View):
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="操作を選んでください...", options=[
            discord.SelectOption(label="🔓 全猫を解放",               value="unlock_all"),
            discord.SelectOption(label="🗑️ 全猫を削除",               value="remove_all"),
            discord.SelectOption(label="🌟 全猫を真超進化",           value="true_form_all"),
            discord.SelectOption(label="🌈 全猫を第4形態",            value="fourth_form_all"),
            discord.SelectOption(label="⬆️ 全猫Lv最大",               value="max_levels"),
            discord.SelectOption(label="✨ 全猫の才能を最大化",       value="max_talents"),
            discord.SelectOption(label="📖 全猫図鑑を解放",           value="cat_guide"),
            discord.SelectOption(label="🏆 ランクアップセールMAX",   value="rank_sale"),
            discord.SelectOption(label="🔓 1体の猫を解放",            value="unlock_one"),
            discord.SelectOption(label="📈 1体の猫のレベルを設定",   value="set_level"),
            discord.SelectOption(label="🌟 1体の猫を進化",            value="evolve_one"),
            discord.SelectOption(label="✨ 1体の猫の才能を最大化",   value="max_talent_one"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.response.send_message(embed=discord.Embed(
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

        # モーダルが必要な操作
        if val == "unlock_one":
            async def fn(inter, cat_id):
                cats = s.save_obj.cats.cats
                if cat_id >= len(cats): await inter.followup.send(embed=err(f"猫ID {cat_id} は範囲外 (最大:{len(cats)-1})"), ephemeral=True); return
                core = await _in_thread(_init)
                cats[cat_id].unlock(s.save_obj)
                s.modified = True
                await inter.followup.send(embed=ok("猫を解放", f"🐈 猫ID **{cat_id}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("猫を解放", "猫ID", "例: 0 (ネコ)", fn, 0))
            return

        if val == "set_level":
            class LvModal(discord.ui.Modal, title="猫のレベルを設定"):
                cat_id  = discord.ui.TextInput(label="猫ID", placeholder="例: 0")
                level   = discord.ui.TextInput(label="レベル (1〜60)", placeholder="例: 30")
                plus_lv = discord.ui.TextInput(label="プラスレベル (0〜90)", placeholder="例: 0", required=False)
                async def on_submit(self2, inter):
                    await inter.response.defer(ephemeral=True)
                    try:
                        cats = s.save_obj.cats.cats
                        cid = int(self2.cat_id.value.strip())
                        lv  = int(self2.level.value.strip())
                        if cid >= len(cats): await inter.followup.send(embed=err(f"猫ID {cid} は範囲外"), ephemeral=True); return
                        cats[cid].upgrade.base = max(0, min(lv - 1, 59))
                        if self2.plus_lv.value.strip():
                            cats[cid].upgrade.plus = max(0, min(int(self2.plus_lv.value.strip()), 90))
                        s.modified = True
                        await inter.followup.send(embed=ok("レベルを設定", f"🐈 猫ID **{cid}** → Lv.**{lv}** (+{cats[cid].upgrade.plus})"), ephemeral=True)
                    except Exception as e:
                        await inter.followup.send(embed=err(str(e)), ephemeral=True)
                async def on_error(self2, inter, error):
                    try:
                        if not inter.response.is_done(): await inter.response.defer(ephemeral=True)
                        await inter.followup.send(embed=err(str(error)), ephemeral=True)
                    except Exception: pass
            await interaction.response.send_modal(LvModal())
            return

        if val == "evolve_one":
            class EvoModal(discord.ui.Modal, title="猫を進化させる"):
                cat_id = discord.ui.TextInput(label="猫ID", placeholder="例: 0")
                form   = discord.ui.TextInput(label="形態 (1=基本 2=進化 3=超 4=真超)", placeholder="1〜4")
                async def on_submit(self2, inter):
                    await inter.response.defer(ephemeral=True)
                    try:
                        cats = s.save_obj.cats.cats
                        cid = int(self2.cat_id.value.strip())
                        frm = int(self2.form.value.strip())
                        if cid >= len(cats): await inter.followup.send(embed=err(f"猫ID {cid} は範囲外"), ephemeral=True); return
                        if not 1 <= frm <= 4: await inter.followup.send(embed=err("形態は1〜4で指定"), ephemeral=True); return
                        cat = cats[cid]
                        cat.unlocked = 1
                        cat.current_form = frm - 1
                        cat.unlocked_forms = max(cat.unlocked_forms, frm - 1)
                        s.modified = True
                        names = {1:"基本", 2:"進化", 3:"超進化", 4:"真超進化"}
                        await inter.followup.send(embed=ok("進化完了", f"🌟 猫ID **{cid}** → **{names[frm]}**"), ephemeral=True)
                    except Exception as e:
                        await inter.followup.send(embed=err(str(e)), ephemeral=True)
                async def on_error(self2, inter, error):
                    try:
                        if not inter.response.is_done(): await inter.response.defer(ephemeral=True)
                        await inter.followup.send(embed=err(str(error)), ephemeral=True)
                    except Exception: pass
            await interaction.response.send_modal(EvoModal())
            return

        if val == "max_talent_one":
            async def fn(inter, cat_id):
                cats = s.save_obj.cats.cats
                if cat_id >= len(cats): await inter.followup.send(embed=err(f"猫ID {cat_id} は範囲外"), ephemeral=True); return
                core = await _in_thread(_init)
                cat = cats[cat_id]
                if cat.talents is None: await inter.followup.send(embed=err(f"猫ID {cat_id} に才能がありません"), ephemeral=True); return
                talent_data = await _in_thread(lambda: s.save_obj.cats.read_talent_data(s.save_obj))
                if talent_data:
                    data = talent_data.get_cat_talents(cat)
                    if data:
                        _, max_levels, _, ids = data
                        for i, tid in enumerate(ids):
                            t = cat.get_talent_from_id(tid)
                            if t: t.level = max_levels[i]
                s.modified = True
                await inter.followup.send(embed=ok("才能を最大化", f"✨ 猫ID **{cat_id}** の才能を最大化しました"), ephemeral=True)
            await interaction.response.send_modal(IntModal("才能を最大化", "猫ID", "例: 0", fn, 0))
            return

        # 一括操作
        # (defer済み)
        try:
            core = await _in_thread(_init)
            sv = s.save_obj
            cats = sv.cats.cats

            if val == "unlock_all":
                await _in_thread(lambda: [c.unlock(sv) for c in cats])
                s.modified = True
                await interaction.followup.send(embed=ok("全猫解放完了", f"🐱 {len(cats)} 体を解放しました"), ephemeral=True)

            elif val == "remove_all":
                reset = core.core_data.config.get_bool(core.ConfigKey.RESET_CAT_DATA)
                for c in cats: c.remove(reset=reset, save_file=sv)
                s.modified = True
                await interaction.followup.send(embed=ok("全猫削除完了", f"🗑️ {len(cats)} 体を削除しました"), ephemeral=True)

            elif val == "true_form_all":
                set_current = core.core_data.config.get_bool(core.ConfigKey.SET_CAT_CURRENT_FORMS)
                await _in_thread(lambda: sv.cats.true_form_cats(sv, cats, force=True, set_current_forms=set_current))
                s.modified = True
                await interaction.followup.send(embed=ok("全猫真超進化完了", f"🌟 全猫を真超進化させました"), ephemeral=True)

            elif val == "fourth_form_all":
                set_current = core.core_data.config.get_bool(core.ConfigKey.SET_CAT_CURRENT_FORMS)
                await _in_thread(lambda: sv.cats.fourth_form_cats(sv, cats, force=True, set_current_forms=set_current))
                s.modified = True
                await interaction.followup.send(embed=ok("全猫第4形態完了", f"🌈 全猫を第4形態にしました"), ephemeral=True)

            elif val == "max_levels":
                count = 0
                for c in cats:
                    if c.unlocked: c.upgrade.base = 29; count += 1
                s.modified = True
                await interaction.followup.send(embed=ok("全猫Lv.30", f"⬆️ {count} 体をLv.30にしました"), ephemeral=True)

            elif val == "max_talents":
                talent_data = await _in_thread(lambda: sv.cats.read_talent_data(sv))
                count = 0
                for c in cats:
                    if c.talents is None: continue
                    if talent_data:
                        data = talent_data.get_cat_talents(c)
                        if data:
                            _, max_levels, _, ids = data
                            for i, tid in enumerate(ids):
                                t = c.get_talent_from_id(tid)
                                if t: t.level = max_levels[i]
                            count += 1
                s.modified = True
                await interaction.followup.send(embed=ok("全猫才能最大化完了", f"✨ {count} 体の才能を最大化しました"), ephemeral=True)

            elif val == "cat_guide":
                for c in cats: c.catguide_collected = True
                s.modified = True
                await interaction.followup.send(embed=ok("全猫図鑑解放完了", f"📖 {len(cats)} 体の図鑑を解放しました"), ephemeral=True)

            elif val == "rank_sale":
                sv.max_rank_up_sale()
                s.modified = True
                await interaction.followup.send(embed=ok("ランクアップセール最大化", "🏆 設定しました"), ephemeral=True)

        except Exception as e:
            print(f"[CatsView] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


# ══════════════════════════════════════════════════════════════
# 🗺️ ステージ・マップ
# ══════════════════════════════════════════════════════════════

def _clear_chapters_generic(chapters_obj, count_ref=None):
    """chapters/stages を持つオブジェクトを全クリアする汎用ヘルパー"""
    count = 0
    if chapters_obj is None:
        return count
    # EventChapters 構造: chapters[type].chapters[map].chapters[star].stages
    if hasattr(chapters_obj, "chapters"):
        top = chapters_obj.chapters
        if isinstance(top, list):
            for item in top:
                count += _clear_chapters_generic(item)
    # ChaptersStars / Chapter 構造
    if hasattr(chapters_obj, "stages"):
        for stage in (chapters_obj.stages or []):
            for attr in ("clear_amount", "clear_times"):
                if hasattr(stage, attr) and getattr(stage, attr) == 0:
                    setattr(stage, attr, 1)
                    count += 1
                    break
        if hasattr(chapters_obj, "clear_progress"):
            chapters_obj.clear_progress = max(
                getattr(chapters_obj, "clear_progress", 0),
                len(chapters_obj.stages)
            )
    return count


class StagesView(discord.ui.View):
    """ステージ・マップ (ページ1)"""
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="操作を選んでください (1/2)...", options=[
            discord.SelectOption(label="💰 全トレジャーを金にする",      value="treasure_gold"),
            discord.SelectOption(label="🗺️ 帝国ステージ(EoC)全クリア",  value="clear_eoc"),
            discord.SelectOption(label="🌍 ITFステージ全クリア",         value="clear_itf"),
            discord.SelectOption(label="🌌 COTCステージ全クリア",        value="clear_cotc"),
            discord.SelectOption(label="⚡ アク界を解放",                value="aku_realm"),
            discord.SelectOption(label="👹 アク帝国ステージ全クリア",    value="clear_aku"),
            discord.SelectOption(label="🌑 零レジェンドステージ全クリア",value="clear_zero_legends"),
            discord.SelectOption(label="🏆 ネコクロー選手権全クリア",    value="clear_catclaw"),
            discord.SelectOption(label="🌟 SOLステージ全クリア",         value="clear_sol"),
            discord.SelectOption(label="🎪 コラボステージ全クリア",      value="clear_collab"),
            discord.SelectOption(label="📊 イベントステージ全クリア",    value="clear_events"),
            discord.SelectOption(label="⚔️ ガントレット全クリア",        value="clear_gauntlets"),
            discord.SelectOption(label="🤝 コラボガントレット全クリア",  value="clear_collab_gauntlets"),
            discord.SelectOption(label="🌀 不思議なステージ全クリア",    value="clear_uncanny"),
            discord.SelectOption(label="💊 ネコアミノステージ全クリア",  value="clear_catamin"),
            discord.SelectOption(label="🐉 大狂乱ステージ全クリア",     value="clear_behemoth"),
            discord.SelectOption(label="🏰 伝説のステージ全クリア",     value="clear_legend_quest"),
            discord.SelectOption(label="🗼 タワーステージ全クリア",      value="clear_tower"),
            discord.SelectOption(label="🌊 アウトブレイク全クリア",     value="clear_outbreaks"),
            discord.SelectOption(label="🧩 エニグマクリア",             value="clear_enigma"),
            discord.SelectOption(label="⏱️ ITFタイムドスコア最大",      value="itf_timed"),
            discord.SelectOption(label="🎯 チャレンジスコアを設定",     value="challenge_score"),
            discord.SelectOption(label="🥋 道場スコアを設定",           value="dojo_score"),
            discord.SelectOption(label="📖 ページ2へ →",               value="page2"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.response.send_message(embed=discord.Embed(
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

        if val == "page2":
            await interaction.response.defer(ephemeral=True)
            v = StagesView2(interaction.user.id, s.save_obj)
            await interaction.followup.send(
                embed=discord.Embed(title="🗺️ ステージ・マップ (2/2)", description="操作を選んでください", color=0x888780),
                view=v, ephemeral=True)
            return

        if val == "challenge_score":
            async def fn(inter, n):
                sv = s.save_obj
                try:
                    for ch in sv.challenge.chapters:
                        if hasattr(ch, "scores"):
                            for i in range(len(ch.scores)): ch.scores[i] = n
                        if hasattr(ch, "score"): ch.score = n
                except Exception: pass
                s.modified = True
                await inter.followup.send(embed=ok("チャレンジスコアを設定", f"🎯 **{n:,}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("チャレンジスコアを設定", "スコア", "例: 9999", fn, 0, 2_147_483_647))
            return

        if val == "dojo_score":
            async def fn(inter, n):
                sv = s.save_obj
                try:
                    dojo = sv.dojo
                    for ch in getattr(dojo, "chapters", {}).values():
                        for stage in getattr(ch, "stages", {}).values():
                            stage.score = n
                except Exception: pass
                s.modified = True
                await inter.followup.send(embed=ok("道場スコアを設定", f"🥋 **{n:,}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("道場スコアを設定", "スコア", "例: 999999", fn, 0, 2_147_483_647))
            return

        # (defer済み)
        try:
            sv = s.save_obj

            if val == "treasure_gold":
                count = 0
                for chapter in sv.story.chapters:
                    for stage in chapter.stages:
                        stage.treasure = 3; count += 1
                s.modified = True
                await interaction.followup.send(embed=ok("全トレジャー金", f"💰 {count} 個を金にしました"), ephemeral=True)

            elif val in ("clear_eoc", "clear_itf", "clear_cotc"):
                ranges = {"clear_eoc": (0, 3), "clear_itf": (3, 6), "clear_cotc": (6, 9)}
                labels = {"clear_eoc": "帝国(EoC)", "clear_itf": "ITF", "clear_cotc": "COTC"}
                start, end = ranges[val]
                count = 0
                chapters = sv.story.chapters[start:end] if len(sv.story.chapters) > start else sv.story.chapters
                for chapter in chapters:
                    chapter.progress = len(chapter.stages)
                    for stage in chapter.stages:
                        if stage.clear_times == 0: stage.clear_times = 1
                        count += 1
                s.modified = True
                await interaction.followup.send(embed=ok(f"{labels[val]}ステージ全クリア", f"🗺️ {count} ステージ"), ephemeral=True)

            elif val == "aku_realm":
                from bcsfe.cli.edits.aku_realm import unlock_aku_realm
                await _in_thread(lambda: unlock_aku_realm(sv))
                s.modified = True
                await interaction.followup.send(embed=ok("アク界解放完了", "⚡ アク界ステージを解放しました"), ephemeral=True)

            elif val == "clear_aku":
                count = 0
                aku = getattr(sv, "aku", None)
                if aku:
                    for ch_stars in getattr(aku, "chapters", []):
                        for ch in getattr(ch_stars, "chapters", []):
                            for stage in getattr(ch, "stages", []):
                                stage.clear_times = max(stage.clear_times, 1); count += 1
                            if hasattr(ch, "current_stage"):
                                ch.current_stage = len(getattr(ch, "stages", []))
                s.modified = True
                await interaction.followup.send(embed=ok("アク帝国全クリア", f"👹 {count} ステージ"), ephemeral=True)

            elif val == "clear_zero_legends":
                count = _clear_chapters_generic(getattr(sv, "zero_legends", None))
                s.modified = True
                await interaction.followup.send(embed=ok("零レジェンド全クリア", f"🌑 {count} ステージ"), ephemeral=True)

            elif val == "clear_catclaw":
                count = _clear_chapters_generic(getattr(sv, "dojo_chapters", None))
                s.modified = True
                await interaction.followup.send(embed=ok("ネコクロー選手権全クリア", f"🏆 {count} ステージ"), ephemeral=True)

            elif val in ("clear_sol", "clear_events", "clear_collab"):
                # EventChapters: chapters[0]=SOL, [1]=イベント, [2]=コラボ
                type_map = {"clear_sol": (0, "SOL"), "clear_events": (1, "イベント"), "clear_collab": (2, "コラボ")}
                type_idx, label = type_map[val]
                event_stages = getattr(sv, "event_stages", None)
                count = 0
                if event_stages:
                    groups = getattr(event_stages, "chapters", [])
                    if type_idx < len(groups):
                        count = _clear_chapters_generic(groups[type_idx])
                s.modified = True
                await interaction.followup.send(embed=ok(f"{label}ステージ全クリア", f"📊 {count} ステージ"), ephemeral=True)

            elif val in ("clear_gauntlets", "clear_collab_gauntlets"):
                attr = "gauntlets" if val == "clear_gauntlets" else "collab_gauntlets"
                label = "ガントレット" if val == "clear_gauntlets" else "コラボガントレット"
                count = _clear_chapters_generic(getattr(sv, attr, None))
                s.modified = True
                await interaction.followup.send(embed=ok(f"{label}全クリア", f"⚔️ {count} ステージ"), ephemeral=True)

            elif val == "clear_uncanny":
                count = _clear_chapters_generic(getattr(sv, "uncanny", None))
                s.modified = True
                await interaction.followup.send(embed=ok("不思議なステージ全クリア", f"🌀 {count} ステージ"), ephemeral=True)

            elif val == "clear_catamin":
                count = _clear_chapters_generic(getattr(sv, "catamin_stages", None))
                s.modified = True
                await interaction.followup.send(embed=ok("ネコアミノステージ全クリア", f"💊 {count} ステージ"), ephemeral=True)

            elif val == "clear_behemoth":
                count = _clear_chapters_generic(getattr(sv, "behemoth_culling", None))
                s.modified = True
                await interaction.followup.send(embed=ok("大狂乱ステージ全クリア", f"🐉 {count} ステージ"), ephemeral=True)

            elif val == "clear_legend_quest":
                count = _clear_chapters_generic(getattr(sv, "legend_quest", None))
                s.modified = True
                await interaction.followup.send(embed=ok("伝説のステージ全クリア", f"🏰 {count} ステージ"), ephemeral=True)

            elif val == "clear_tower":
                count = _clear_chapters_generic(getattr(sv, "tower", None))
                s.modified = True
                await interaction.followup.send(embed=ok("タワーステージ全クリア", f"🗼 {count} ステージ"), ephemeral=True)

            elif val == "clear_outbreaks":
                count = 0
                outbreaks = getattr(sv, "outbreaks", None)
                if outbreaks:
                    for chapter in getattr(outbreaks, "chapters", {}).values():
                        for outbreak in getattr(chapter, "outbreaks", {}).values():
                            if not outbreak.cleared:
                                outbreak.cleared = True; count += 1
                s.modified = True
                await interaction.followup.send(embed=ok("アウトブレイク全クリア", f"🌊 {count} 件"), ephemeral=True)

            elif val == "clear_enigma":
                count = 0
                enigma = getattr(sv, "enigma_clears", None)
                if enigma:
                    count = _clear_chapters_generic(enigma)
                s.modified = True
                await interaction.followup.send(embed=ok("エニグマクリア", f"🧩 {count} ステージ"), ephemeral=True)

            elif val == "itf_timed":
                core = await _in_thread(_init)
                max_score = core.core_data.max_value_manager.get("itf_timed_score") or 99999
                count = 0
                for chapter in sv.story.chapters:
                    for stage in chapter.stages:
                        if hasattr(stage, "itf_timed_score"):
                            stage.itf_timed_score = max_score; count += 1
                s.modified = True
                await interaction.followup.send(embed=ok("ITFタイムドスコア最大", f"⏱️ {count} ステージ (最大: {max_score:,})"), ephemeral=True)

        except Exception as e:
            print(f"[StagesView] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


class StagesView2(discord.ui.View):
    """ステージ・マップ (ページ2): ストーリートレジャー個別・その他"""
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="操作を選んでください (2/2)...", options=[
            discord.SelectOption(label="🌟 ストーリートレジャーを全金にする",  value="story_treasures_gold"),
            discord.SelectOption(label="🔓 フィリバスター再クリア許可",        value="filibuster"),
            discord.SelectOption(label="◀ ページ1へ戻る",                     value="page1"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.response.send_message(embed=discord.Embed(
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

        if val == "page1":
            await interaction.response.defer(ephemeral=True)
            v = StagesView(interaction.user.id, s.save_obj)
            await interaction.followup.send(
                embed=discord.Embed(title="🗺️ ステージ・マップ (1/2)", description="操作を選んでください", color=0x888780),
                view=v, ephemeral=True)
            return

        # (defer済み)
        try:
            sv = s.save_obj

            if val == "story_treasures_gold":
                count = 0
                for chapter in sv.story.chapters:
                    for stage in chapter.stages:
                        if hasattr(stage, "treasure"):
                            stage.treasure = 3; count += 1
                s.modified = True
                await interaction.followup.send(embed=ok("ストーリートレジャー全金", f"🌟 {count} 個"), ephemeral=True)

            elif val == "filibuster":
                from bcsfe.cli.edits.basic_items import BasicItems
                BasicItems.allow_filibuster_stage_reclearing(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("フィリバスター設定", "🔓 再クリア可能にしました"), ephemeral=True)

        except Exception as e:
            print(f"[StagesView2] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


# ══════════════════════════════════════════════════════════════
# 🏯 ガマトト・ネコ神社
# ══════════════════════════════════════════════════════════════

class GamatotoView(discord.ui.View):
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="操作を選んでください...", options=[
            discord.SelectOption(label="🏗️ 基地素材を全て最大化",         value="base_materials_max"),
            discord.SelectOption(label="👷 エンジニア数を設定",            value="engineers"),
            discord.SelectOption(label="📊 ガマトトXPを設定",              value="gamatoto_xp"),
            discord.SelectOption(label="🤝 ガマトトヘルパーを設定",        value="gamatoto_helpers"),
            discord.SelectOption(label="⛩️ ネコ神社XPを設定",              value="catshrine_xp"),
            discord.SelectOption(label="💣 ネコ砲台を個別編集",            value="cannon_edit"),
            discord.SelectOption(label="🏗️ 施設を個別編集",               value="facility_edit"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.response.send_message(embed=discord.Embed(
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

        # モーダル系を先に処理（defer前）
        if val == "engineers":
            async def fn(inter, n):
                s.save_obj.ototo.engineers = n
                s.modified = True
                await inter.followup.send(embed=ok("エンジニア数を設定", f"👷 **{n}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("エンジニア数を設定", "エンジニア数", "例: 5", fn, 0, 100))
            return

        if val == "gamatoto_xp":
            async def fn(inter, n):
                try:
                    s.save_obj.gamatoto.xp = n
                    s.modified = True
                except Exception as e:
                    pass
                await inter.followup.send(embed=ok("ガマトトXPを設定", f"📊 **{n:,}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("ガマトトXPを設定", "XP", "例: 999999", fn, 0, 2_147_483_647))
            return

        if val == "gamatoto_helpers":
            async def fn(inter, n):
                try:
                    helpers = s.save_obj.gamatoto.helpers
                    for i in range(len(helpers)):
                        helpers[i] = n
                    s.modified = True
                except Exception as e:
                    pass
                await inter.followup.send(embed=ok("ガマトトヘルパーを設定", f"🤝 **{n}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("ガマトトヘルパーを設定", "ヘルパー数", "例: 10", fn, 0, 99))
            return

        if val == "catshrine_xp":
            async def fn(inter, n):
                try:
                    from bcsfe.core.game.gamoto.cat_shrine import CatShrine
                    shrine = s.save_obj.cat_shrine
                    shrine.xp = n
                    s.modified = True
                except Exception as e:
                    pass
                await inter.followup.send(embed=ok("ネコ神社XPを設定", f"⛩️ **{n:,}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("ネコ神社XPを設定", "XP", "例: 9999999", fn, 0, 2_147_483_647))
            return

        # (defer済み)
        try:
            core = await _in_thread(_init)
            sv = s.save_obj

            if val == "base_materials_max":
                from bcsfe.cli.edits.basic_items import BasicItems
                BasicItems.edit_base_materials(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("基地素材最大化", "🏗️ 全素材を最大化しました"), ephemeral=True)

            elif val == "cannon_edit":
                from bcsfe.core.game.gamoto.ototo import CannonDescriptions, CastleRecipeUnlock
                ototo = sv.ototo
                if ototo.cannons is None:
                    await interaction.followup.send(embed=err("砲台データがありません"), ephemeral=True); return
                descriptions = CannonDescriptions(sv)
                recipe = CastleRecipeUnlock(sv)
                view = CannonEditView(interaction.user.id, sv, ototo, descriptions, recipe, s)
                await interaction.followup.send(embed=view.build_embed(), view=view, ephemeral=True)

            elif val == "facility_edit":
                base_mats = sv.ototo.base_materials
                if not base_mats.materials:
                    await interaction.followup.send(embed=err("施設データがありません"), ephemeral=True); return
                try:
                    item_buy = core.core_data.get_gatya_item_buy(sv)
                    item_names_obj = core.core_data.get_gatya_item_names(sv)
                    items = item_buy.get_by_category(7)
                    names = []
                    if items:
                        for item in items[:len(base_mats.materials)]:
                            n = item_names_obj.get_name(item.id)
                            names.append(n if n else f"施設#{len(names)+1}")
                    while len(names) < len(base_mats.materials):
                        names.append(f"施設#{len(names)+1}")
                except Exception:
                    names = [f"施設#{i+1}" for i in range(len(base_mats.materials))]
                mx = core.core_data.max_value_manager.get("base_materials") or 9999
                class FacilityList(list):
                    def __setitem__(self2, idx, val):
                        super().__setitem__(idx, val)
                        if idx < len(base_mats.materials):
                            base_mats.materials[idx].amount = val
                flist = FacilityList([m.amount for m in base_mats.materials])
                class FacilityEditView(ListEditView):
                    async def on_select(self2, interaction2):
                        idx = int(interaction2.data["values"][0])
                        name = self2.names[idx] if idx < len(self2.names) else f"#{idx}"
                        current = self2.items[idx] if idx < len(self2.items) else 0
                        async def fn(inter, n, _idx=idx, _name=name):
                            self2.items[_idx] = n
                            base_mats.materials[_idx].amount = n
                            s.modified = True
                            await inter.followup.send(embed=ok(f"{_name} を設定", f"**{n:,}** / 最大: **{self2.max_val:,}**"), ephemeral=True)
                        await interaction2.response.send_modal(
                            IntModal(f"{name} を設定", name, f"現在: {current:,} / 最大: {mx:,}", fn, 0, mx))
                v = FacilityEditView(interaction.user.id, flist, names, mx, "施設", "base_materials", sv, s)
                await interaction.followup.send(embed=v.build_embed(), view=v, ephemeral=True)

        except Exception as e:
            print(f"[GamatotoView] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


# ══════════════════════════════════════════════════════════════
# ⚡ スキル・装備
# ══════════════════════════════════════════════════════════════

class SkillsView(discord.ui.View):
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="操作を選んでください...", options=[
            discord.SelectOption(label="💣 特殊スキル全Lv.10",       value="special_skills"),
            discord.SelectOption(label="⚡ エネルギーを設定",         value="energy"),
            discord.SelectOption(label="🔓 装備メニュー解放",        value="equip_menu"),
            discord.SelectOption(label="🎰 スロットを解放",           value="slots"),
            discord.SelectOption(label="🎪 フィリバスターステージ再クリア", value="filibuster"),
            discord.SelectOption(label="🏰 ガマトトクラッシュ修正",  value="fix_gamatoto"),
            discord.SelectOption(label="🛡️ オートトクラッシュ修正",    value="fix_ototo"),
            discord.SelectOption(label="🔧 砲台レベルを個別編集",    value="cannon_edit"),
            discord.SelectOption(label="👷 エンジニア数を設定",       value="engineers"),
            discord.SelectOption(label="🏗️ 施設レベルを個別編集",     value="facility_edit"),
            discord.SelectOption(label="🏯 城レベル(特殊スキル)を個別編集", value="special_skill_edit"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.response.send_message(embed=discord.Embed(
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

        if val == "energy":
            async def fn(inter, n):
                s.save_obj.current_energy = n
                s.modified = True
                await inter.followup.send(embed=ok("エネルギーを設定", f"⚡ **{n}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("エネルギーを設定", "エネルギー", "例: 50", fn, 0, 9999))
            return

        if val == "engineers":
            async def fn(inter, n):
                s.save_obj.ototo.engineers = n
                s.modified = True
                await inter.followup.send(embed=ok("エンジニア数を設定", f"👷 **{n}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal("エンジニア数を設定", "エンジニア数", "例: 5", fn, 0, 100))
            return

        if val == "special_skill_edit":
            await interaction.response.defer(ephemeral=True)
            try:
                sv = s.save_obj
                if not sv.special_skills.skills:
                    await interaction.followup.send(embed=err("特殊スキルデータがありません"), ephemeral=True); return
                view = SpecialSkillEditView(interaction.user.id, sv, s)
                await interaction.followup.send(embed=view.build_embed(), view=view, ephemeral=True)
            except Exception as e:
                print(f"[special_skill_edit] {e}"); traceback.print_exc()
                await interaction.followup.send(embed=err(str(e)), ephemeral=True)
            return

        if val == "facility_edit":
            await interaction.response.defer(ephemeral=True)
            try:
                core = await _in_thread(_init)
                sv = s.save_obj
                base_mats = sv.ototo.base_materials
                if not base_mats.materials:
                    await interaction.followup.send(embed=err("施設データがありません"), ephemeral=True); return

                # 施設名をgatya_item_namesから取得（カテゴリ7=BASE_MATERIALS）
                try:
                    item_buy = core.core_data.get_gatya_item_buy(sv)
                    item_names_obj = core.core_data.get_gatya_item_names(sv)
                    items = item_buy.get_by_category(7)  # BASE_MATERIALS = 7
                    names = []
                    if items:
                        for item in items[:len(base_mats.materials)]:
                            n = item_names_obj.get_name(item.id)
                            names.append(n if n else f"施設#{len(names)+1}")
                    while len(names) < len(base_mats.materials):
                        names.append(f"施設#{len(names)+1}")
                except Exception:
                    names = [f"施設#{i+1}" for i in range(len(base_mats.materials))]

                mx = core.core_data.max_value_manager.get("base_materials") or 9999

                # base_mats.materialsはMaterialオブジェクトのリストなのでラッパーを作る
                class FacilityList(list):
                    def __setitem__(self2, idx, val):
                        super().__setitem__(idx, val)
                        if idx < len(base_mats.materials):
                            base_mats.materials[idx].amount = val

                flist = FacilityList([m.amount for m in base_mats.materials])

                class FacilityEditView(ListEditView):
                    async def on_select(self2, interaction2):
                        idx = int(interaction2.data["values"][0])
                        name = self2.names[idx] if idx < len(self2.names) else f"#{idx}"
                        current = self2.items[idx] if idx < len(self2.items) else 0
                        async def fn(inter, n, _idx=idx, _name=name):
                            self2.items[_idx] = n
                            base_mats.materials[_idx].amount = n
                            s.modified = True
                            v = FacilityEditView(self2.user_id, flist, self2.names, self2.max_val, self2.title, self2.field_name, sv, s, self2.page)
                            await inter.followup.send(embed=ok(f"{_name} を設定", f"**{n:,}** / 最大: **{self2.max_val:,}**"), ephemeral=True)
                        await interaction2.response.send_modal(
                            IntModal(f"{name} を設定", name, f"現在: {current:,} / 最大: {mx:,}", fn, 0, mx))

                v = FacilityEditView(interaction.user.id, flist, names, mx, "施設", "base_materials", sv, s)
                await interaction.followup.send(embed=v.build_embed(), view=v, ephemeral=True)
            except Exception as e:
                print(f"[facility_edit] {e}"); import traceback; traceback.print_exc()
                await interaction.followup.send(embed=err(str(e)), ephemeral=True)
            return

        if val == "cannon_edit":
            await interaction.response.defer(ephemeral=True)
            try:
                core = await _in_thread(_init)
                sv = s.save_obj
                ototo = sv.ototo
                if ototo.cannons is None:
                    await interaction.followup.send(embed=err("砲台データがありません"), ephemeral=True); return

                from bcsfe.core.game.gamoto.ototo import CannonDescriptions, CastleRecipeUnlock
                descriptions = CannonDescriptions(sv)
                recipe = CastleRecipeUnlock(sv)

                view = CannonEditView(interaction.user.id, sv, ototo, descriptions, recipe, s)
                await interaction.followup.send(embed=view.build_embed(), view=view, ephemeral=True)
            except Exception as e:
                print(f"[cannon_edit] {e}"); import traceback; traceback.print_exc()
                await interaction.followup.send(embed=err(str(e)), ephemeral=True)
            return

        # (defer済み)
        try:
            from bcsfe.cli.edits.basic_items import BasicItems
            from bcsfe.cli.edits.fixes import Fixes
            core = await _in_thread(_init)
            sv = s.save_obj

            if val == "special_skills":
                for sk in sv.special_skills.skills:
                    sk.upgrade.base = 9
                s.modified = True
                await interaction.followup.send(embed=ok("特殊スキル全Lv.10", f"💣 全スキルをLv.10にしました"), ephemeral=True)

            elif val == "equip_menu":
                BasicItems.unlock_equip_menu(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("装備メニュー解放", "🔓 解放しました"), ephemeral=True)

            elif val == "slots":
                BasicItems.edit_unlocked_slots(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("スロット解放", "🎰 解放しました"), ephemeral=True)

            elif val == "filibuster":
                BasicItems.allow_filibuster_stage_reclearing(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("フィリバスター設定", "🎪 再クリア可能にしました"), ephemeral=True)

            elif val == "fix_gamatoto":
                Fixes.fix_gamatoto_crash(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("ガマトトクラッシュ修正", "🏰 gamatoto.skin = 2 にしました"), ephemeral=True)

            elif val == "fix_ototo":
                Fixes.fix_ototo_crash(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("オートトクラッシュ修正", "🛡️ cannons を初期化しました"), ephemeral=True)

        except Exception as e:
            print(f"[SkillsView] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


# ══════════════════════════════════════════════════════════════
# 🎰 ガチャ・イベント
# ══════════════════════════════════════════════════════════════

class GachaView(discord.ui.View):
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="操作を選んでください...", options=[
            discord.SelectOption(label="🎲 レアガチャシードを設定",     value="rare_seed"),
            discord.SelectOption(label="🎲 通常ガチャシードを設定",     value="normal_seed"),
            discord.SelectOption(label="🎲 イベントガチャシードを設定", value="event_seed"),
            discord.SelectOption(label="🏅 迷宮メダル全最大",           value="labyrinth_medals"),
            discord.SelectOption(label="🔄 レアチケット→プラチナシャード", value="ticket_trade"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.response.send_message(embed=discord.Embed(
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

        if val in ("rare_seed", "normal_seed", "event_seed"):
            labels = {"rare_seed": "レアガチャシード", "normal_seed": "通常ガチャシード", "event_seed": "イベントガチャシード"}
            label = labels[val]
            async def fn(inter, n, _val=val, _label=label):
                sv = s.save_obj
                if _val == "rare_seed":
                    sv.gatya.rare_seed = n
                elif _val == "normal_seed":
                    sv.gatya.normal_seed = n
                elif _val == "event_seed":
                    if hasattr(sv.gatya, 'event_seed'): sv.gatya.event_seed = n
                s.modified = True
                await inter.followup.send(embed=ok(f"{_label}を設定", f"🎲 **{n}**"), ephemeral=True)
            await interaction.response.send_modal(IntModal(f"{label}を設定", label, "例: 12345", fn, 0, 2_147_483_647))
            return

        # (defer済み)
        try:
            core = await _in_thread(_init)
            sv = s.save_obj

            if val == "labyrinth_medals":
                mx = core.core_data.max_value_manager.get("labyrinth_medals")
                for i in range(len(sv.labyrinth_medals)):
                    sv.labyrinth_medals[i] = mx
                s.modified = True
                await interaction.followup.send(embed=ok("迷宮メダル最大化", f"🏅 {len(sv.labyrinth_medals)} 個を最大 ({mx:,}) にしました"), ephemeral=True)

            elif val == "ticket_trade":
                gained = sv.rare_tickets * 10
                sv.platinum_shards += gained
                sv.rare_tickets = 0
                s.modified = True
                await interaction.followup.send(embed=ok("チケット交換完了", f"🔄 レアチケット → プラチナシャード **{gained:,}** 追加"), ephemeral=True)

        except Exception as e:
            print(f"[GachaView] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


# ══════════════════════════════════════════════════════════════
# 🔧 修正・Fix
# ══════════════════════════════════════════════════════════════

class FixesView(discord.ui.View):
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="操作を選んでください...", options=[
            discord.SelectOption(label="⏰ 時間エラーを修正",           value="fix_time"),
            discord.SelectOption(label="🚩 BANフラグをリセット",        value="reset_ban"),
            discord.SelectOption(label="🎓 チュートリアルをクリア",    value="clear_tutorial"),
            discord.SelectOption(label="🔑 ゴールデンCPUリセット",     value="reset_cpu"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.response.send_message(embed=discord.Embed(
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
            from bcsfe.cli.edits.fixes import Fixes
            from bcsfe.cli.edits.clear_tutorial import clear_tutorial
            from bcsfe.cli.edits.basic_items import BasicItems
            sv = s.save_obj

            if val == "fix_time":
                Fixes.fix_time_errors(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("時間エラー修正完了", "⏰ date_3・timestamp・energy_penalty_timestamp を現在時刻に修正しました"), ephemeral=True)

            elif val == "reset_ban":
                sv.show_ban_message = False
                s.modified = True
                await interaction.followup.send(embed=ok("BANフラグリセット完了", "🚩 show_ban_message = False にしました"), ephemeral=True)

            elif val == "clear_tutorial":
                clear_tutorial(sv, display_already_cleared=False)
                s.modified = True
                await interaction.followup.send(embed=ok("チュートリアルクリア完了", "🎓 チュートリアルをクリア済みにしました"), ephemeral=True)

            elif val == "reset_cpu":
                BasicItems.reset_golden_cat_cpus(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("ゴールデンCPUリセット完了", "🔑 golden_cpu_count = 0 にしました"), ephemeral=True)

        except Exception as e:
            print(f"[FixesView] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


# ══════════════════════════════════════════════════════════════
# 📋 その他
# ══════════════════════════════════════════════════════════════

class MiscView(discord.ui.View):
    def __init__(self, user_id, save_obj):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.save_obj = save_obj
        sel = discord.ui.Select(placeholder="操作を選んでください...", options=[
            discord.SelectOption(label="🏅 全メダルを獲得",               value="medals_all"),
            discord.SelectOption(label="📋 全ミッションを達成済みに",     value="missions_all"),
            discord.SelectOption(label="🥇 ゴールドパスを有効化",         value="gold_pass"),
            discord.SelectOption(label="🎖️ ユーザーランク報酬を全解放",  value="user_rank_rewards"),
            discord.SelectOption(label="🔧 スキームアイテム最大化",       value="scheme_items"),
            discord.SelectOption(label="📦 リスタートパック設定",          value="restart_pack"),
            discord.SelectOption(label="🆔 お問い合わせコードを変更",              value="inquiry_code"),
            discord.SelectOption(label="🔑 パスワードリフレッシュトークン変更", value="password_token"),
        ])
        sel.callback = self.on_select
        self.add_item(sel)

    async def on_select(self, interaction: discord.Interaction):
        val = interaction.data["values"][0]
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.response.send_message(embed=discord.Embed(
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

        if val == "inquiry_code":
            class IqModal(discord.ui.Modal, title="お問い合わせコードを変更"):
                new_code = discord.ui.TextInput(label="新しいお問い合わせコード", placeholder="例: ABCDE12345")
                async def on_submit(self2, inter):
                    await inter.response.defer(ephemeral=True)
                    s.save_obj.inquiry_code = self2.new_code.value.strip()
                    s.modified = True
                    await inter.followup.send(embed=ok("お問い合わせコードを変更", f"🆔 `{self2.new_code.value.strip()}`"), ephemeral=True)
                async def on_error(self2, inter, error):
                    try:
                        if not inter.response.is_done(): await inter.response.defer(ephemeral=True)
                        await inter.followup.send(embed=err(str(error)), ephemeral=True)
                    except Exception: pass
            await interaction.response.send_modal(IqModal())
            return

        if val == "password_token":
            class PwModal(discord.ui.Modal, title="パスワードリフレッシュトークン"):
                new_token = discord.ui.TextInput(label="新しいトークン", placeholder="トークンを入力")
                async def on_submit(self2, inter):
                    await inter.response.defer(ephemeral=True)
                    s.save_obj.password_refresh_token = self2.new_token.value.strip()
                    s.modified = True
                    await inter.followup.send(embed=ok("トークンを変更", "🔑 password_refresh_token を変更しました"), ephemeral=True)
                async def on_error(self2, inter, error):
                    try:
                        if not inter.response.is_done(): await inter.response.defer(ephemeral=True)
                        await inter.followup.send(embed=err(str(error)), ephemeral=True)
                    except Exception: pass
            await interaction.response.send_modal(PwModal())
            return

        # (defer済み)
        try:
            from bcsfe.cli.edits.basic_items import BasicItems
            sv = s.save_obj

            if val == "medals_all":
                try:
                    core = await _in_thread(_init)
                    medal_names = core.core_data.get_medal_names(sv)
                    count = 0
                    if medal_names and medal_names.medal_names:
                        for i in range(len(medal_names.medal_names)):
                            sv.medals.add_medal(i)
                            count += 1
                    s.modified = True
                    await interaction.followup.send(embed=ok("全メダル獲得", f"🏅 {count} 個のメダルを獲得しました"), ephemeral=True)
                except Exception as e:
                    await interaction.followup.send(embed=err(f"全メダル獲得失敗: {e}"), ephemeral=True)

            elif val == "missions_all":
                try:
                    count = 0
                    for mission_id in list(sv.missions.clear_states.keys()):
                        sv.missions.clear_states[mission_id] = 2
                        count += 1
                    s.modified = True
                    await interaction.followup.send(embed=ok("全ミッション達成", f"📋 {count} 件を達成済みにしました"), ephemeral=True)
                except Exception as e:
                    await interaction.followup.send(embed=err(f"ミッション達成失敗: {e}"), ephemeral=True)

            elif val == "gold_pass":
                try:
                    from bcsfe.core.game.catbase.nyanko_club import NyankoClub
                    officer_id = NyankoClub.get_random_officer_id()
                    sv.officer_pass.gold_pass.get_gold_pass(officer_id, 30, sv)
                    s.modified = True
                    await interaction.followup.send(embed=ok("ゴールドパス有効化", f"🥇 officer_id: `{officer_id}` で30日間有効化しました"), ephemeral=True)
                except Exception as e:
                    await interaction.followup.send(embed=err(f"ゴールドパス有効化失敗: {e}"), ephemeral=True)

            elif val == "user_rank_rewards":
                try:
                    from bcsfe.core.game.catbase.user_rank_rewards import edit_user_rank_rewards
                    count = 0
                    for reward_id in list(sv.user_rank_rewards.clear_states.keys()):
                        sv.user_rank_rewards.clear_states[reward_id] = 1
                        count += 1
                    s.modified = True
                    await interaction.followup.send(embed=ok("ユーザーランク報酬全解放", f"🎖️ {count} 件を解放しました"), ephemeral=True)
                except Exception as e:
                    await interaction.followup.send(embed=err(f"ユーザーランク報酬失敗: {e}"), ephemeral=True)

            elif val == "scheme_items":
                for item in sv.scheme_items.items:
                    if hasattr(item, 'count'): item.count = 99
                s.modified = True
                await interaction.followup.send(embed=ok("スキームアイテム最大化", "🔧 全アイテムを99にしました"), ephemeral=True)

            elif val == "restart_pack":
                BasicItems.set_restart_pack(sv)
                s.modified = True
                await interaction.followup.send(embed=ok("リスタートパック設定", "📦 restart_pack = 1 にしました"), ephemeral=True)

        except Exception as e:
            print(f"[MiscView] {e}"); traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


# ══════════════════════════════════════════════════════════════
# Cog
# ══════════════════════════════════════════════════════════════


# ══════════════════════════════════════════════════════════════
# ページ1の操作リスト（最大25件）
_BATCH_P1 = [
    ("🏯 ガマトトLvMAX",                        "gamatoto_max"),
    ("🤝 ガマトト助手全員レジェンド化",           "gamatoto_legend"),
    ("🏰 オトート全城強化LvMAX",                 "ototo_max"),
    ("⛩️ にゃんこ神社LvMAX",                    "catshrine_max"),
    ("⏱️ プレイ時間カンスト",                    "playtime_max"),
    ("🥇 ゴールド会員化",                        "gold_pass"),
    ("🎰 編成スロット数最大拡張",                "slots_max"),
    ("🏅 にゃんこメダル全開放",                  "medals_all"),
    ("👾 敵キャラ図鑑全開放",                    "enemy_guide"),
    ("🎖️ ユーザーランク報酬全受取",             "rank_rewards"),
    ("🗑️ エラーキャラ削除",                      "delete_error"),
    ("⬆️ 全キャラ/施設LvMAX",                   "cats_lv_max"),
    ("🌈 全キャラ最高形態",                      "cats_max_form"),
    ("✨ 全キャラ本能全開放",                     "cats_talents"),
    ("🔓 全キャラ解放",                          "cats_unlock_all"),
    ("🗺️ メインステージ全クリア＋金お宝",        "main_clear"),
    ("🧟 メインゾンビ全クリア",                  "zombie_clear"),
    ("📜 旧レジェンド全クリア",                  "sol_clear"),
    ("✨ 真レジェンド全クリア",                  "uncanny_clear"),
    ("🌑 零レジェンド全クリア",                  "zero_clear"),
    ("👹 魔界編全クリア",                        "aku_clear"),
    ("🎪 イベントステージ全クリア",              "event_clear"),
]

# ページ2の操作リスト
_BATCH_P2 = [
    ("💊 ネコビタン全種 9999",                   "catamins_9999"),
    ("🏗️ 城素材全種 9999",                      "base_mats_9999"),
    ("👁️ キャッツアイ全種 999",                  "catseyes_999"),
    ("🍎 マタタビ全種 99",                       "catfruit_99"),
    ("🔮 本能玉全種 99",                         "talent_orbs_99"),
    ("🎫 にゃんチケ＆レアチケ 999",             "normal_rare_999"),
    ("💎 プラチケ 29",                           "plat_29"),
    ("🌟 レジェチケ 9",                          "legend_9"),
    ("🎟️ イベチケ＆福チケ 999",                  "event_lucky_999"),
    ("👑 リーダーシップ 9999",                   "leadership_9999"),
    ("🏅 地底迷宮メダル全種 9999",               "labyrinth_9999"),
    ("⭐ XP 99999999",                           "xp_99999999"),
    ("🔮 NP 9999",                               "np_9999"),
    ("🐱 猫缶 50000",                            "catfood_50000"),
    ("⚔️ バトルアイテム全種 9999",               "battle_items_9999"),
]


def _safe_set(obj, key, value):
    """BCFSEのフィールドを安全にセット（.valueプロパティ対応）"""
    attr = getattr(obj, key, None)
    if attr is None:
        return False
    if hasattr(attr, "value"):
        attr.value = value
    else:
        setattr(obj, key, value)
    return True


def _safe_set_multi(obj, keys, value):
    """複数のキー候補を試してセット"""
    for key in keys:
        if _safe_set(obj, key, value):
            return True
    return False


def _run_batch_action(val: str, sv) -> str:
    """同期バッチ処理（スレッド内で実行）。結果メッセージを返す。"""
    try:
        # ── 施設・ゲーム設定 ──────────────────────────────
        if val == "gamatoto_max":
            _safe_set_multi(sv.gamatoto, ["xp", "exp"], 9_999_999)
            _safe_set_multi(sv.gamatoto, ["level", "lv"], 99)
            return "🏯 ガマトトLvMAX"

        elif val == "gamatoto_legend":
            helpers = getattr(sv.gamatoto, "helpers", [])
            for i in range(len(helpers)):
                helpers[i] = 3
            return f"🤝 ガマトト助手 {len(helpers)} 人レジェンド化"

        elif val == "ototo_max":
            from bcsfe.core.game.gamoto.ototo import CastleRecipeUnlock
            recipe = CastleRecipeUnlock(sv)
            for cid, cannon in sv.ototo.cannons.cannons.items():
                cannon.development = 3
                for pid in range(len(cannon.levels)):
                    mx = recipe.get_max_level(cid, pid)
                    if mx is not None:
                        cannon.levels[pid] = mx if pid > 0 else mx - 1
            try:
                from bcsfe.cli.edits.basic_items import BasicItems
                BasicItems.edit_base_materials(sv)
            except Exception: pass
            return "🏰 オトート全城強化LvMAX"

        elif val == "catshrine_max":
            _safe_set_multi(sv.cat_shrine, ["xp", "exp", "experience"], 9_999_999)
            return "⛩️ にゃんこ神社LvMAX"

        elif val == "playtime_max":
            _safe_set_multi(sv, ["play_time", "playtime", "total_play_time"], 2_147_483_647)
            return "⏱️ プレイ時間カンスト"

        elif val == "gold_pass":
            try:
                from bcsfe.core.game.catbase.nyanko_club import NyankoClub
                oid = NyankoClub.get_random_officer_id()
                sv.officer_pass.gold_pass.get_gold_pass(oid, 30, sv)
            except Exception:
                # フォールバック
                for attr in ["gold_pass", "catpass", "cat_pass"]:
                    gp = getattr(sv, attr, None)
                    if gp is not None:
                        if hasattr(gp, "active"): gp.active = True
                        elif hasattr(gp, "value"): gp.value = True
                        break
            return "🥇 ゴールド会員化"

        elif val == "slots_max":
            from bcsfe.cli.edits.basic_items import BasicItems
            BasicItems.edit_unlocked_slots(sv)
            return "🎰 編成スロット数最大拡張"

        elif val == "medals_all":
            core = await _in_thread(_init)
            mn = core.core_data.get_medal_names(sv)
            cnt = 0
            if mn and mn.medal_names:
                for i in range(len(mn.medal_names)):
                    sv.medals.add_medal(i); cnt += 1
            return f"🏅 メダル {cnt} 個解放"

        elif val == "enemy_guide":
            try:
                from bcsfe.cli.edits.enemy_guide import EnemyGuide
                EnemyGuide.unlock_all(sv)
            except Exception:
                eg = getattr(sv, "enemy_guide", None)
                if eg and hasattr(eg, "enemies"):
                    for e in eg.enemies:
                        if hasattr(e, "unlocked"): e.unlocked = True
            return "👾 敵キャラ図鑑全開放"

        elif val == "rank_rewards":
            cnt = 0
            rr = getattr(sv, "user_rank_rewards", None)
            if rr and hasattr(rr, "clear_states"):
                for rid in list(rr.clear_states.keys()):
                    rr.clear_states[rid] = 1; cnt += 1
            return f"🎖️ ランク報酬 {cnt} 件受取"

        elif val == "delete_error":
            core = await _in_thread(_init)
            reset = core.core_data.config.get_bool(core.ConfigKey.RESET_CAT_DATA)
            cnt = 0
            for c in sv.cats.cats:
                if c.unlocked and getattr(c, "is_error", False):
                    try: c.remove(reset=reset, save_file=sv); cnt += 1
                    except Exception: pass
            return f"🗑️ エラーキャラ {cnt} 体削除"

        # ── キャラ ────────────────────────────────────────
        elif val == "cats_lv_max":
            cnt = 0
            for c in sv.cats.cats:
                if c.unlocked:
                    c.upgrade.base = 29; cnt += 1
            try:
                from bcsfe.cli.edits.basic_items import BasicItems
                BasicItems.edit_base_materials(sv)
            except Exception: pass
            return f"⬆️ 猫 {cnt} 体Lv.30＋施設最大化"

        elif val == "cats_max_form":
            core = await _in_thread(_init)
            cats = sv.cats.cats
            sc = core.core_data.config.get_bool(core.ConfigKey.SET_CAT_CURRENT_FORMS)
            try: sv.cats.fourth_form_cats(sv, cats, force=True, set_current_forms=sc)
            except Exception:
                try: sv.cats.true_form_cats(sv, cats, force=True, set_current_forms=sc)
                except Exception: pass
            return f"🌈 全 {len(cats)} 体最高形態"

        elif val == "cats_talents":
            td = sv.cats.read_talent_data(sv); cnt = 0
            for c in sv.cats.cats:
                if c.talents is None: continue
                if td:
                    data = td.get_cat_talents(c)
                    if data:
                        _, maxlvs, _, ids = data
                        for i, tid in enumerate(ids):
                            t = c.get_talent_from_id(tid)
                            if t: t.level = maxlvs[i]
                        cnt += 1
            return f"✨ {cnt} 体の本能最大化"

        elif val == "cats_unlock_all":
            cats = sv.cats.cats
            for c in cats: c.unlock(sv)
            return f"🔓 全 {len(cats)} 体解放"

        # ── ステージ ──────────────────────────────────────
        elif val == "main_clear":
            cnt = 0
            for ch in sv.story.chapters:
                ch.progress = len(ch.stages)
                for st in ch.stages:
                    if getattr(st, "clear_times", 0) == 0: st.clear_times = 1
                    st.treasure = 3; cnt += 1
            return f"🗺️ メイン {cnt} ステージ全クリア＋金お宝"

        elif val == "zombie_clear":
            cnt = 0
            ob = getattr(sv, "outbreaks", None)
            if ob:
                for ch in getattr(ob, "chapters", {}).values():
                    for o in getattr(ch, "outbreaks", {}).values():
                        if not o.cleared: o.cleared = True; cnt += 1
            return f"🧟 ゾンビ {cnt} 件クリア"

        elif val == "sol_clear":
            es = getattr(sv, "event_stages", None); cnt = 0
            if es:
                groups = getattr(es, "chapters", [])
                if groups: cnt = _clear_chapters_generic(groups[0])
            return f"📜 旧レジェンド {cnt} ステージ"

        elif val == "uncanny_clear":
            cnt = _clear_chapters_generic(getattr(sv, "uncanny", None))
            return f"✨ 真レジェンド {cnt} ステージ"

        elif val == "zero_clear":
            cnt = _clear_chapters_generic(getattr(sv, "zero_legends", None))
            return f"🌑 零レジェンド {cnt} ステージ"

        elif val == "aku_clear":
            try:
                from bcsfe.cli.edits.aku_realm import unlock_aku_realm
                unlock_aku_realm(sv)
            except Exception: pass
            cnt = 0
            aku = getattr(sv, "aku", None)
            if aku:
                for chs in getattr(aku, "chapters", []):
                    for ch in getattr(chs, "chapters", []):
                        for st in getattr(ch, "stages", []):
                            if getattr(st, "clear_times", 0) == 0: st.clear_times = 1
                            cnt += 1
                        if hasattr(ch, "current_stage"):
                            ch.current_stage = len(getattr(ch, "stages", []))
            return f"👹 魔界編 {cnt} ステージ"

        elif val == "event_clear":
            es = getattr(sv, "event_stages", None); cnt = 0
            if es:
                for g in getattr(es, "chapters", []):
                    cnt += _clear_chapters_generic(g)
            return f"🎪 イベント {cnt} ステージ"

        # ── アイテム系 ────────────────────────────────────
        elif val == "catamins_9999":
            cnt = len(sv.catamins)
            for i in range(cnt): sv.catamins[i] = 9999
            return f"💊 ネコビタン {cnt} 種→9999"

        elif val == "base_mats_9999":
            mats = sv.ototo.base_materials.materials
            for m in mats: m.amount = 9999
            return f"🏗️ 城素材 {len(mats)} 種→9999"

        elif val == "catseyes_999":
            cnt = len(sv.catseyes)
            for i in range(cnt): sv.catseyes[i] = 999
            return f"👁️ キャッツアイ {cnt} 種→999"

        elif val == "catfruit_99":
            cnt = len(sv.catfruit)
            for i in range(cnt): sv.catfruit[i] = 99
            return f"🍎 マタタビ {cnt} 種→99"

        elif val == "talent_orbs_99":
            try:
                from bcsfe.core.game.catbase.talent_orbs import TalentOrb, OrbInfoList
                olist = OrbInfoList.create(sv)
                cnt = 0
                for oi in olist.orb_info_list:
                    sv.talent_orbs.orbs[oi.raw_orb_info.orb_id] = TalentOrb(oi.raw_orb_info.orb_id, 99)
                    cnt += 1
            except Exception:
                cnt = 0
                for oid, orb in sv.talent_orbs.orbs.items():
                    orb.value = 99; cnt += 1
            return f"🔮 本能玉 {cnt} 種→99"

        elif val == "normal_rare_999":
            _safe_set(sv, "normal_tickets", 999)
            _safe_set(sv, "rare_tickets", 999)
            return "🎫 にゃんチケ＆レアチケ→999"

        elif val == "plat_29":
            _safe_set(sv, "platinum_tickets", 29)
            return "💎 プラチケ→29"

        elif val == "legend_9":
            _safe_set(sv, "legend_tickets", 9)
            return "🌟 レジェチケ→9"

        elif val == "event_lucky_999":
            cnt_e = cnt_l = 0
            try:
                for i in range(len(sv.event_capsules)): sv.event_capsules[i] = 999; cnt_e += 1
            except Exception: pass
            try:
                for i in range(len(sv.lucky_tickets)): sv.lucky_tickets[i] = 999; cnt_l += 1
            except Exception: pass
            return f"🎟️ イベチケ {cnt_e} 種＋福チケ {cnt_l} 種→999"

        elif val == "leadership_9999":
            _safe_set(sv, "leadership", 9999)
            return "👑 リーダーシップ→9999"

        elif val == "labyrinth_9999":
            cnt = len(sv.labyrinth_medals)
            for i in range(cnt): sv.labyrinth_medals[i] = 9999
            return f"🏅 迷宮メダル {cnt} 種→9999"

        elif val == "xp_99999999":
            _safe_set(sv, "xp", 99_999_999)
            return "⭐ XP→99,999,999"

        elif val == "np_9999":
            _safe_set(sv, "np", 9999)
            return "🔮 NP→9999"

        elif val == "catfood_50000":
            _safe_set_multi(sv, ["cat_food", "catfood"], 50000)
            return "🐱 猫缶→50,000"

        elif val == "battle_items_9999":
            items = sv.battle_items.items
            for item in items: item.amount = 9999
            return f"⚔️ バトルアイテム {len(items)} 種→9999"

        return f"? 未知の操作: {val}"

    except Exception as e:
        import traceback as _tb
        print(f"[batch:{val}] {e}"); _tb.print_exc()
        return f"✗ {val}: {str(e)[:80]}"


class BatchActionView(discord.ui.View):
    """複数選択して一括実行するビュー"""

    def __init__(self, user_id: int, session, page: int = 0, selected: list = None):
        super().__init__(timeout=600)
        self.user_id = user_id
        self.session = session
        self.page = page
        self.selected = list(selected or [])
        self._build()

    def _build(self):
        self.clear_items()
        actions = _BATCH_P1 if self.page == 0 else _BATCH_P2

        # セレクトメニュー
        sel = discord.ui.Select(
            placeholder="実行したい操作を選んでください（複数選択可）",
            min_values=1,
            max_values=len(actions),
            options=[
                discord.SelectOption(
                    label=label,
                    value=value,
                    default=(value in self.selected),
                )
                for label, value in actions
            ],
            row=0,
        )
        sel.callback = self._on_select
        self.add_item(sel)

        # ページ切替
        if self.page == 0:
            pb = discord.ui.Button(label="アイテム編 ▶", style=discord.ButtonStyle.secondary, row=1)
        else:
            pb = discord.ui.Button(label="◀ アクション編", style=discord.ButtonStyle.secondary, row=1)
        pb.callback = self._on_page
        self.add_item(pb)

        # 実行ボタン
        n = len(self.selected)
        rb = discord.ui.Button(
            label=f"✅ 実行する（{n}件選択中）" if n > 0 else "✅ 実行する（未選択）",
            style=discord.ButtonStyle.danger if n > 0 else discord.ButtonStyle.secondary,
            row=1,
        )
        rb.callback = self._on_run
        self.add_item(rb)

    def build_embed(self):
        page_label = "アクション編 (1/2)" if self.page == 0 else "アイテム編 (2/2)"
        all_actions = _BATCH_P1 + _BATCH_P2
        selected_labels = [lbl for lbl, v in all_actions if v in self.selected]

        sel_text = (
            f"**選択中 ({len(selected_labels)}件):**\n" + "\n".join(f"• {l}" for l in selected_labels)
            if selected_labels else "下のメニューから操作を選んでください。"
        )
        return discord.Embed(
            title=f"☑️ 一括操作 — {page_label}",
            description="複数選択してまとめて実行できます。\nページ2にアイテム系の操作もあります。\n\n" + sel_text,
            color=0x5865F2,
        )

    async def _on_select(self, interaction: discord.Interaction):
        chosen = interaction.data["values"]
        current_vals = {v for _, v in (_BATCH_P1 if self.page == 0 else _BATCH_P2)}
        self.selected = [v for v in self.selected if v not in current_vals] + chosen
        self._build()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def _on_page(self, interaction: discord.Interaction):
        self.page = 1 if self.page == 0 else 0
        self._build()
        await interaction.response.edit_message(embed=self.build_embed(), view=self)

    async def _on_run(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        s = await session_manager.get(interaction.user.id)
        if not s:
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

        if not self.selected:
            await interaction.followup.send(
                embed=discord.Embed(title="❌ 未選択", description="操作を選択してから実行ボタンを押してください", color=0xE24B4A),
                ephemeral=True,
            )
            return

        sv = s.save_obj
        _selected = list(self.selected)
        print(f"[Batch] 実行: {_selected}")

        loop = asyncio.get_running_loop()

        def _do_all():
            results = []
            for act_val in _selected:
                try:
                    msg = _run_batch_action(act_val, sv)
                    print(f"[Batch] OK: {act_val} → {msg}")
                    results.append((True, msg))
                except Exception as ex:
                    import traceback as _tb; _tb.print_exc()
                    results.append((False, f"{act_val}: {str(ex)[:60]}"))
            return results

        try:
            results = await loop.run_in_executor(None, _do_all)
            s.modified = True
            ok_lines = [f"✅ {m}" for ok, m in results if ok]
            ng_lines = [f"❌ {m}" for ok, m in results if not ok]
            desc = "\n".join(ok_lines + ng_lines) or "（結果なし）"
            title = f"一括操作完了（{len(ok_lines)}件成功" + (f" / {len(ng_lines)}件失敗" if ng_lines else "") + "）"
            color = 0x3B6D11 if not ng_lines else 0xE8A838
            e = discord.Embed(title=title, description=desc[:3900], color=color)
            e.set_footer(text="💾 /download でダウンロードしてください")
            await interaction.followup.send(embed=e, ephemeral=True)
        except Exception as ex:
            traceback.print_exc()
            await interaction.followup.send(embed=err(str(ex)[:300]), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(EditorUICog(bot))
