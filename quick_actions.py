"""
クイックアクション Cog
よく使う操作をワンタッチで実行（/quick コマンド）
"""
import traceback
import asyncio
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


def ok(title, desc=""):
    e = discord.Embed(title=f"✅ {title}", description=desc or None, color=0x3B6D11)
    e.set_footer(text="💾 /download でダウンロードしてください")
    return e


def err(desc):
    return discord.Embed(title="❌ エラー", description=str(desc)[:800], color=0xE24B4A)


def _clear_chapters_generic(chapters_obj):
    """ステージ全クリア汎用関数"""
    count = 0
    if chapters_obj is None:
        return count
    if hasattr(chapters_obj, "chapters"):
        top = chapters_obj.chapters
        if isinstance(top, list):
            for item in top:
                count += _clear_chapters_generic(item)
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


# ─── アクション定義 ──────────────────────────────────────────

# ページ1: ステージ・キャラ・施設アクション（25項目）
QUICK_ACTIONS_P1 = [
    ("🗺️ メインステージ全クリア・金お宝",         "main_clear"),
    ("🧟 メインゾンビステージ全クリア",             "zombie_clear"),
    ("📜 旧レジェンド全クリア (SoL)",              "sol_clear"),
    ("✨ 真レジェンド全クリア (Uncanny)",           "uncanny_clear"),
    ("🌑 零レジェンド全クリア",                    "zero_clear"),
    ("👹 魔界編全クリア",                          "aku_clear"),
    ("🎪 イベントステージ全クリア",                "event_clear"),
    ("🌈 全キャラ最高形態",                        "cats_max_form"),
    ("⬆️ 全キャラ/施設 LvMAX",                   "cats_facilities_max"),
    ("✨ 全キャラ本能全開放",                       "cats_max_talents"),
    ("🎖️ ユーザーランク報酬全受取・全キャラ開放",  "rank_rewards_all"),
    ("🗑️ エラーキャラ削除",                        "delete_error_cats"),
    ("🏯 ガマトットLvMAX",                         "gamatoto_max"),
    ("🤝 ガマトト助手全員レジェンド化",             "gamatoto_helpers_legend"),
    ("🏰 オトート全城強化LvMAX",                   "ototo_max"),
    ("⛩️ にゃんこ神社LvMAX",                      "catshrine_max"),
    ("⏱️ プレイ時間カンスト",                      "playtime_max"),
    ("🥇 ゴールド会員化",                          "gold_pass"),
    ("🎰 編成スロット数最大拡張",                  "slots_max"),
    ("🏅 にゃんこメダル全開放",                    "medals_all"),
    ("👾 敵キャラ図鑑全開放",                      "enemy_guide_all"),
    ("💊 ネコビタン全種（数値入力）",               "catamins_modal"),
    ("🏗️ 城素材全種（数値入力）",                  "base_materials_modal"),
    ("👁️ キャッツアイ全種（数値入力）",             "catseyes_modal"),
    ("🍎 マタタビ全種（数値入力）",                 "catfruit_modal"),
]

# ページ2: アイテム・チケット・通貨
QUICK_ACTIONS_P2 = [
    ("🐱 猫缶（数値入力）",                         "catfood_modal"),
    ("⭐ XP（数値入力）",                           "xp_modal"),
    ("🔮 NP（数値入力）",                           "np_modal"),
    ("👑 リーダーシップ（数値入力）",               "leadership_modal"),
    ("🔮 本能玉全種（数値入力）",                   "talent_orbs_modal"),
    ("🎫 にゃんチケ＆レアチケ（数値入力）",         "normal_rare_tickets_modal"),
    ("💎 プラチケ（数値入力）",                     "plat_tickets_modal"),
    ("🌟 レジェチケ（数値入力）",                   "legend_tickets_modal"),
    ("🎟️ イベチケ＆福チケ（数値入力）",             "event_lucky_modal"),
    ("⚔️ バトルアイテム全種（数値入力）",           "battle_items_modal"),
    ("💊 ネコビタン全種（数値入力）",               "catamins_modal"),
    ("🏗️ 城素材全種（数値入力）",                  "base_materials_modal"),
    ("👁️ キャッツアイ全種（数値入力）",             "catseyes_modal"),
    ("🍎 マタタビ全種（数値入力）",                 "catfruit_modal"),
    ("🏅 地底迷宮メダル全種（数値入力）",           "labyrinth_modal"),
]


# ページ3: 個別編集（種類別）
QUICK_ACTIONS_P3 = [
    ("🍎 マタタビを種類別に個別編集",               "catfruit_individual"),
    ("🔮 本能玉を種類別に個別編集",                 "talent_orbs_individual"),
    ("💊 ネコビタンを種類別に個別編集",             "catamins_individual"),
    ("👁️ キャッツアイを種類別に個別編集",           "catseyes_individual"),
    ("🏗️ 城素材を種類別に個別編集",                "base_materials_individual"),
    ("⚔️ バトルアイテムを種類別に個別編集",         "battle_items_individual"),
]


# ─── View ────────────────────────────────────────────────────

class QuickActionsView(discord.ui.View):
    def __init__(self, user_id: int, page: int = 0):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.page = page
        self._build()

    def _build(self):
        self.clear_items()
        if self.page == 0:
            actions = QUICK_ACTIONS_P1
        elif self.page == 1:
            actions = QUICK_ACTIONS_P2
        else:
            actions = QUICK_ACTIONS_P3
        options = [
            discord.SelectOption(label=label, value=value)
            for label, value in actions
        ]
        sel = discord.ui.Select(
            placeholder="⚡ 実行する操作を選んでください...",
            options=options
        )
        sel.callback = self.on_select
        self.add_item(sel)

        # ◀ 前ページ
        if self.page > 0:
            btn_prev = discord.ui.Button(label="◀ 前へ", style=discord.ButtonStyle.secondary, row=1)
            async def prev_cb(inter, p=self.page):
                await inter.response.defer(ephemeral=True)
                v = QuickActionsView(self.user_id, p - 1)
                await inter.followup.send(embed=v.build_embed(), view=v, ephemeral=True)
            btn_prev.callback = prev_cb
            self.add_item(btn_prev)

        # ▶ 次ページ
        if self.page < 2:
            btn_next = discord.ui.Button(label="次へ ▶", style=discord.ButtonStyle.secondary, row=1)
            async def next_cb(inter, p=self.page):
                await inter.response.defer(ephemeral=True)
                v = QuickActionsView(self.user_id, p + 1)
                await inter.followup.send(embed=v.build_embed(), view=v, ephemeral=True)
            btn_next.callback = next_cb
            self.add_item(btn_next)

    def build_embed(self):
        if self.page == 0:
            title = "⚡ クイックアクション (1/3) — ステージ・キャラ・施設"
            desc = (
                "下のメニューから操作を選ぶとすぐに実行されます。\n"
                "⚠️ 一部の操作は取り消せません。実行前に `/download` でバックアップを推奨します。"
            )
        elif self.page == 1:
            title = "⚡ クイックアクション (2/3) — アイテム・チケット（数値入力）"
            desc = "選ぶと入力画面が開きます。デフォルト値が入っているのでそのままEnterで最大値、変えたい場合だけ書き換えてください。"
        else:
            title = "⚡ クイックアクション (3/3) — 種類別個別編集"
            desc = "アイテムの種類を検索・一覧から選んで個別に数値を設定できます。"
        return discord.Embed(title=title, description=desc, color=0xF0992B)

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
            ),
                ephemeral=True
            )
            return

        # ── 数値入力モーダル（アイテム系は全てここで処理）────────
        MODAL_VALS = {
            # 単一フィールド
            "catfood_modal":               ("🐱 猫缶を設定",                "cat_food",            0, 9_999_999),
            "xp_modal":                    ("⭐ XPを設定",                  "xp",                  0, 2_147_483_647),
            "np_modal":                    ("🔮 NPを設定",                  "np",                  0, 9_999),
            "leadership_modal":            ("👑 リーダーシップを設定",      "leadership",          0, 9_999),
            "legend_tickets_modal":        ("🌟 レジェチケを設定",          "legend_tickets",      0, 9_999),
            "plat_tickets_modal":          ("💎 プラチケを設定",            "platinum_tickets",    0, 9_999),
            # リスト系（フィールド名を "_" で始める）
            "catamins_modal":              ("💊 ネコビタン全種を設定",      "_catamins",           0, 9_999),
            "base_materials_modal":        ("🏗️ 城素材全種を設定",         "_base_materials",     0, 9_999),
            "catseyes_modal":              ("👁️ キャッツアイ全種を設定",    "_catseyes",           0, 9_999),
            "catfruit_modal":              ("🍎 マタタビ全種を設定",        "_catfruit",           0, 999),
            "talent_orbs_modal":           ("🔮 本能玉全種を設定",          "_talent_orbs",        0, 9_999),
            "normal_rare_tickets_modal":   ("🎫 にゃんチケ＆レアチケを設定","_normal_rare_tickets", 0, 9_999),
            "event_lucky_modal":           ("🎟️ イベチケ＆福チケを設定",   "_event_lucky",        0, 9_999),
            "battle_items_modal":          ("⚔️ バトルアイテム全種を設定",  "_battle_items",       0, 99),
            "labyrinth_modal":             ("🏅 地底迷宮メダル全種を設定",  "_labyrinth",          0, 9_999),
        }
        if val in MODAL_VALS:
            title, field, min_v, max_v = MODAL_VALS[val]
            _val = val; _title = title; _field = field; _min_v = min_v; _max_v = max_v; _s = s

            class NumModal(discord.ui.Modal):
                def __init__(self2):
                    super().__init__(title=_title[:45])
                    lim = f"{_max_v:,}" if _max_v < 100_000 else f"{_max_v:,}"
                    self2.num = discord.ui.TextInput(
                        label=f"数値 ({_min_v} 〜 {lim})",
                        placeholder=f"例: {_max_v:,}",
                        default=str(_max_v),
                    )
                    self2.add_item(self2.num)

                async def on_submit(self2, inter):
                    await inter.response.defer(ephemeral=True)
                    try:
                        n = max(_min_v, min(int(self2.num.value.strip().replace(",","").replace("_","")), _max_v))
                        sv2 = _s.save_obj
                        if not _field.startswith("_"):
                            setattr(sv2, _field, n)
                            msg = f"**{n:,}** に設定しました"
                        elif _field == "_catamins":
                            cnt = len(sv2.catamins)
                            for i in range(cnt): sv2.catamins[i] = n
                            msg = f"💊 {cnt} 種類すべてを **{n:,}** にしました"
                        elif _field == "_base_materials":
                            mats = sv2.ototo.base_materials.materials
                            cnt = len(mats)
                            for m in mats: m.amount = n
                            msg = f"🏗️ {cnt} 種類すべてを **{n:,}** にしました"
                        elif _field == "_catseyes":
                            cnt = len(sv2.catseyes)
                            for i in range(cnt): sv2.catseyes[i] = n
                            msg = f"👁️ {cnt} 種類すべてを **{n:,}** にしました"
                        elif _field == "_catfruit":
                            cnt = len(sv2.catfruit)
                            for i in range(cnt): sv2.catfruit[i] = n
                            msg = f"🍎 {cnt} 種類すべてを **{n:,}** にしました"
                        elif _field == "_talent_orbs":
                            from bcsfe.core.game.catbase.talent_orbs import TalentOrb, OrbInfoList
                            import asyncio as _asyncio
                            loop = _asyncio.get_running_loop()
                            try:
                                olist = await loop.run_in_executor(None, lambda: OrbInfoList.create(sv2))
                            except Exception:
                                olist = None
                            cnt = 0
                            if olist:
                                for oi in olist.orb_info_list:
                                    sv2.talent_orbs.orbs[oi.raw_orb_info.orb_id] = TalentOrb(oi.raw_orb_info.orb_id, n)
                                    cnt += 1
                            else:
                                for oid, orb in sv2.talent_orbs.orbs.items():
                                    orb.value = n; cnt += 1
                            msg = f"🔮 {cnt} 種類すべてを **{n:,}** にしました"
                        elif _field == "_normal_rare_tickets":
                            sv2.normal_tickets = n; sv2.rare_tickets = n
                            msg = f"📄 にゃんチケ: **{n:,}** / 🎫 レアチケット: **{n:,}**"
                        elif _field == "_event_lucky":
                            cnt_e = cnt_l = 0
                            try:
                                for i in range(len(sv2.event_capsules)):
                                    sv2.event_capsules[i] = n; cnt_e += 1
                            except Exception: pass
                            try:
                                for i in range(len(sv2.lucky_tickets)):
                                    sv2.lucky_tickets[i] = n; cnt_l += 1
                            except Exception: pass
                            msg = f"🎟️ イベチケ {cnt_e} 種 ＋ 福チケ {cnt_l} 種 を **{n:,}** にしました"
                        elif _field == "_battle_items":
                            items_list = sv2.battle_items.items
                            cnt = len(items_list)
                            for item in items_list: item.amount = n
                            msg = f"⚔️ {cnt} 種類すべてを **{n:,}** にしました"
                        elif _field == "_labyrinth":
                            cnt = len(sv2.labyrinth_medals)
                            for i in range(cnt): sv2.labyrinth_medals[i] = n
                            msg = f"🏅 {cnt} 種類すべてを **{n:,}** にしました"
                        else:
                            msg = "完了"
                        _s.modified = True
                        await inter.followup.send(embed=ok(_title, msg), ephemeral=True)
                    except Exception as e:
                        import traceback as _tb; _tb.print_exc()
                        await inter.followup.send(embed=err(str(e)), ephemeral=True)

                async def on_error(self2, inter, error):
                    try:
                        if not inter.response.is_done(): await inter.response.defer(ephemeral=True)
                        await inter.followup.send(embed=err(str(error)), ephemeral=True)
                    except Exception: pass

            await interaction.response.send_modal(NumModal())
            return

        # ── defer して実行（run_in_executor でブロッキング処理をスレッドに逃がす）───
        await interaction.response.defer(ephemeral=True)
        sv = s.save_obj
        _loop = asyncio.get_running_loop()

        try:
            if val in ("catfruit_individual", "talent_orbs_individual",
                       "catamins_individual", "catseyes_individual",
                       "base_materials_individual", "battle_items_individual"):
                # P3: async ビルドが必要なので別処理
                view = await IndividualEditView.build(interaction.user.id, sv, s, val)
                if view is None:
                    await interaction.followup.send(embed=err("データがありません"), ephemeral=True)
                else:
                    await interaction.followup.send(embed=view.build_embed(), view=view, ephemeral=True)
                return

            # 重い同期処理をスレッドで実行
            result = await _loop.run_in_executor(None, lambda: _sync_action(val, sv, s))
            title, desc = result

            if title == "_noop_":
                pass
            elif title == "_unknown_":
                await interaction.followup.send(embed=err(f"未実装の操作: `{val}`"), ephemeral=True)
            else:
                s.modified = True
                await interaction.followup.send(embed=ok(title, desc), ephemeral=True)

        except Exception as e:
            print(f"[QuickActions:{val}] {e}")
            traceback.print_exc()
            await interaction.followup.send(embed=err(str(e)), ephemeral=True)


def _sync_action(val: str, sv, s) -> tuple:
    """重い同期処理を全てここで実行（スレッド内）"""

    # ════ ステージ ════════════════════════════════════

    if val == "main_clear":
        count = 0
        for chapter in sv.story.chapters:
            chapter.progress = len(chapter.stages)
            for stage in chapter.stages:
                if getattr(stage, "clear_times", 0) == 0:
                    stage.clear_times = 1
                stage.treasure = 3
                count += 1
        s.modified = True
        return ("メインステージ全クリア・金お宝", f"🗺️ {count} ステージをクリア＋金お宝にしました")

    elif val == "zombie_clear":
        count = 0
        outbreaks = getattr(sv, "outbreaks", None)
        if outbreaks:
            for chapter in getattr(outbreaks, "chapters", {}).values():
                for outbreak in getattr(chapter, "outbreaks", {}).values():
                    if not outbreak.cleared:
                        outbreak.cleared = True
                        count += 1
        s.modified = True
        return ("メインゾンビステージ全クリア", f"🧟 {count} 件のアウトブレイクをクリアしました")

    elif val == "sol_clear":
        event_stages = getattr(sv, "event_stages", None)
        count = 0
        if event_stages:
            groups = getattr(event_stages, "chapters", [])
            if groups:
                count = _clear_chapters_generic(groups[0])
        s.modified = True
        await interaction.followup.send(
            embed=ok("旧レジェンド全クリア (SoL)", f"📜 {count} ステージ"), ephemeral=True
        )

    elif val == "uncanny_clear":
        count = _clear_chapters_generic(getattr(sv, "uncanny", None))
        s.modified = True
        await interaction.followup.send(
            embed=ok("真レジェンド全クリア (Uncanny)", f"✨ {count} ステージ"), ephemeral=True
        )

    elif val == "zero_clear":
        count = _clear_chapters_generic(getattr(sv, "zero_legends", None))
        s.modified = True
        return ("零レジェンド全クリア", f"🌑 {count} ステージ")

    elif val == "aku_clear":
        # アク界解放
        try:
            from bcsfe.cli.edits.aku_realm import unlock_aku_realm
            unlock_aku_realm(sv)
        except Exception: pass
        # ステージクリア
        count = 0
        aku = getattr(sv, "aku", None)
        if aku:
            for ch_stars in getattr(aku, "chapters", []):
                for ch in getattr(ch_stars, "chapters", []):
                    for stage in getattr(ch, "stages", []):
                        if getattr(stage, "clear_times", 0) == 0:
                            stage.clear_times = 1
                        count += 1
                    if hasattr(ch, "current_stage"):
                        ch.current_stage = len(getattr(ch, "stages", []))
        s.modified = True
        return ("魔界編全クリア", f"👹 アク界解放＋ {count} ステージ")

    elif val == "event_clear":
        event_stages = getattr(sv, "event_stages", None)
        count = 0
        if event_stages:
            for group in getattr(event_stages, "chapters", []):
                count += _clear_chapters_generic(group)
        s.modified = True
        return ("イベントステージ全クリア", f"🎪 {count} ステージ")

    # ════ キャラ ══════════════════════════════════════

    elif val == "cats_max_form":
        core = _init()
        cats = sv.cats.cats
        set_current = core.core_data.config.get_bool(core.ConfigKey.SET_CAT_CURRENT_FORMS)
        try:
            sv.cats.fourth_form_cats(sv, cats, force=True, set_current_forms=set_current)
        except Exception:
            # 第4形態非対応の場合は真超進化にフォールバック
            sv.cats.true_form_cats(sv, cats, force=True, set_current_forms=set_current)
        s.modified = True
        await interaction.followup.send(
            embed=ok("全キャラ最高形態", f"🌈 全 {len(cats)} 体を最高形態にしました"), ephemeral=True
        )

    elif val == "cats_facilities_max":
        # 全猫 Lv.30
        cats = sv.cats.cats
        count_cats = sum(1 for c in cats if c.unlocked and not setattr(c.upgrade, "base", 29))
        # 施設
        try:
            from bcsfe.cli.edits.basic_items import BasicItems
            BasicItems.edit_base_materials(sv)
        except Exception: pass
        s.modified = True
        return ("全キャラ/施設 LvMAX", f"⬆️ 猫 {count_cats} 体をLv.30 ＋ 施設を最大化しました")

    elif val == "cats_max_talents":
        talent_data = sv.cats.read_talent_data(sv)
        count = 0
        for c in sv.cats.cats:
            if c.talents is None:
                continue
            if talent_data:
                data = talent_data.get_cat_talents(c)
                if data:
                    _, max_levels, _, ids = data
                    for i, tid in enumerate(ids):
                        t = c.get_talent_from_id(tid)
                        if t:
                            t.level = max_levels[i]
                    count += 1
        s.modified = True
        return ("全キャラ本能全開放", f"✨ {count} 体の本能を最大化しました")

    elif val == "rank_rewards_all":
        # 全猫解放
        cats = sv.cats.cats
        for c in cats:
            c.unlock(sv)
        # ランク報酬全受取
        count_rewards = 0
        try:
            for reward_id in list(sv.user_rank_rewards.clear_states.keys()):
                sv.user_rank_rewards.clear_states[reward_id] = 1
                count_rewards += 1
        except Exception: pass
        s.modified = True
        await interaction.followup.send(
            embed=ok("ユーザーランク報酬全受取・全キャラ開放",
                     f"🎖️ ランク報酬 **{count_rewards}** 件受取 ＋ 全 **{len(cats)}** 体解放"),
            ephemeral=True
        )

    elif val == "delete_error_cats":
        core = _init()
        cats = sv.cats.cats
        reset = core.core_data.config.get_bool(core.ConfigKey.RESET_CAT_DATA)
        count = 0
        for c in cats:
            if c.unlocked and getattr(c, "is_error", False):
                c.remove(reset=reset, save_file=sv)
                count += 1
        s.modified = True
        return ("エラーキャラ削除", f"🗑️ {count} 体のエラーキャラを削除しました")

    # ════ 施設・その他 ════════════════════════════════

    elif val == "gamatoto_max":
        core = _init()
        try:
            mx_xp = core.core_data.max_value_manager.get("gamatoto_xp") or 9_999_999
        except Exception:
            mx_xp = 9_999_999
        sv.gamatoto.xp = mx_xp
        if hasattr(sv.gamatoto, "level"):
            sv.gamatoto.level = 99
        s.modified = True
        return ("ガマトットLvMAX", f"🏯 XP: **{mx_xp:,}** に設定しました")

    elif val == "gamatoto_helpers_legend":
        helpers = getattr(sv.gamatoto, "helpers", [])
        # ガマトト助手のグレード: 0=ふつう, 1=すこし, 2=かなり, 3=とても, レジェンド=最大値
        # BCSFE では helpers は整数リスト（グレードID）
        legend_grade = 3
        for i in range(len(helpers)):
            helpers[i] = legend_grade
        s.modified = True
        await interaction.followup.send(
            embed=ok("ガマトト助手全員レジェンド化",
                     f"🤝 {len(helpers)} 人全員をレジェンドグレードにしました"), ephemeral=True
        )

    elif val == "ototo_max":
        from bcsfe.core.game.gamoto.ototo import CastleRecipeUnlock
        ototo = sv.ototo
        recipe = CastleRecipeUnlock(sv)
        count = 0
        for cannon_id, cannon in ototo.cannons.cannons.items():
            cannon.development = 3
            for part_id in range(len(cannon.levels)):
                mx = recipe.get_max_level(cannon_id, part_id)
                if mx is not None:
                    cannon.levels[part_id] = mx if part_id > 0 else mx - 1
            count += 1
        # 施設も最大化
        try:
            from bcsfe.cli.edits.basic_items import BasicItems
            BasicItems.edit_base_materials(sv)
        except Exception: pass
        s.modified = True
        return ("オトート全城強化LvMAX", f"🏰 {count} 個の砲台 ＋ 施設を最大化しました")

    elif val == "catshrine_max":
        core = _init()
        try:
            mx = core.core_data.max_value_manager.get("catshrine_xp") or 9_999_999
        except Exception:
            mx = 9_999_999
        sv.cat_shrine.xp = mx
        s.modified = True
        return ("にゃんこ神社LvMAX", f"⛩️ XP: **{mx:,}** に設定しました")

    elif val == "playtime_max":
        sv.play_time = 2_147_483_647
        s.modified = True
        await interaction.followup.send(
            embed=ok("プレイ時間カンスト", "⏱️ プレイ時間を最大値 (2,147,483,647) に設定しました"),
            ephemeral=True
        )

    elif val == "gold_pass":
        from bcsfe.core.game.catbase.nyanko_club import NyankoClub
        officer_id = NyankoClub.get_random_officer_id()
        sv.officer_pass.gold_pass.get_gold_pass(officer_id, 30, sv)
        s.modified = True
        return ("ゴールド会員化", f"🥇 30日間のゴールドパスを有効化しました\nofficer_id: `{officer_id}`")

    elif val == "slots_max":
        from bcsfe.cli.edits.basic_items import BasicItems
        BasicItems.edit_unlocked_slots(sv)
        s.modified = True
        return ("編成スロット数最大拡張", "🎰 全スロットを解放しました")

    elif val == "medals_all":
        core = _init()
        medal_names = core.core_data.get_medal_names(sv)
        count = 0
        if medal_names and medal_names.medal_names:
            for i in range(len(medal_names.medal_names)):
                sv.medals.add_medal(i)
                count += 1
        s.modified = True
        return ("にゃんこメダル全開放", f"🏅 {count} 個のメダルを獲得しました")

    elif val == "enemy_guide_all":
        try:
            from bcsfe.cli.edits.enemy_guide import EnemyGuide
            EnemyGuide.unlock_all(sv)
        except Exception:
            # フォールバック: 直接フィールドを操作
            eg = getattr(sv, "enemy_guide", None)
            if eg and hasattr(eg, "enemies"):
                for enemy in eg.enemies:
                    if hasattr(enemy, "unlocked"):
                        enemy.unlocked = True
        s.modified = True
        return ("敵キャラ図鑑全開放", "👾 全敵キャラの図鑑を解放しました")

    # ════ アイテム（上部モーダルで処理済み）═════════════

    # ════ P3 個別編集 ═════════════════════════════════
    elif val in ("catfruit_individual", "talent_orbs_individual",
                 "catamins_individual", "catseyes_individual",
                 "base_materials_individual", "battle_items_individual"):
        return ("_individual_", val)

    else:
        return ("_unknown_", val)

return ("_noop_", "")





# ─── 個別編集ビュー（検索付き）────────────────────────────────

# アイテムタイプ定義
_INDIV_TYPES = {
    "catfruit_individual":        ("🍎 マタタビ",         999,  "catfruit"),
    "catamins_individual":        ("💊 ネコビタン",       9999, "catamins"),
    "catseyes_individual":        ("👁️ キャッツアイ",    9999, "catseyes"),
    "base_materials_individual":  ("🏗️ 城素材",          9999, "base_materials"),
    "battle_items_individual":    ("⚔️ バトルアイテム",   99,   "battle_items"),
    "talent_orbs_individual":     ("🔮 本能玉",           9999, "talent_orbs"),
}

# カテゴリIDで名前を引く（catseyes=3, catamins=6, battle_items=3... 重複あり）
# 正確なカテゴリIDはBCSFE側に依存するため、best-effortで取得
_CATEGORY_IDS = {
    "catseyes":       3,
    "catamins":       6,
    "battle_items":   3,   # battle_items も 3 の場合あり（データ次第）
    "base_materials": 7,
}

_CATFRUIT_NAMES = [
    "赤マタタビ", "青マタタビ", "黄マタタビ", "緑マタタビ", "紫マタタビ",
    "虹マタタビ", "虹シード", "赤シード", "青シード", "黄シード",
    "緑シード", "紫シード",
]
_CATSEYES_NAMES = [
    "ノーマル目", "EX目", "レア目", "Sレア目", "SSレア目", "伝説目",
]
_CATAMINS_NAMES = [
    "ネコビタンA", "ネコビタンB", "ネコビタンC", "ネコビタンD", "ネコビタンR",
]
_BATTLE_ITEM_NAMES = [
    "スニャイパー", "ネコボン", "ネコシールド", "ウルトラソウル",
    "ネコカベ", "スピードアップ",
]


def _get_names_for_type(type_key: str, save_obj, items_len: int) -> list[str]:
    """タイプに応じたアイテム名リストを返す（長さ items_len に揃える）"""
    try:
        core = _init()
        item_buy = core.core_data.get_gatya_item_buy(save_obj)
        item_names_obj = core.core_data.get_gatya_item_names(save_obj)
        cat_id = _CATEGORY_IDS.get(type_key)
        if cat_id is not None:
            items = item_buy.get_by_category(cat_id)
            if items:
                names = []
                for item in items[:items_len]:
                    n = item_names_obj.get_name(item.id)
                    names.append(n if n else f"{type_key}#{len(names)+1}")
                while len(names) < items_len:
                    names.append(f"{type_key}#{len(names)+1}")
                return names
    except Exception:
        pass
    # フォールバック: 静的名前リスト
    fallbacks = {
        "catfruit":       _CATFRUIT_NAMES,
        "catseyes":       _CATSEYES_NAMES,
        "catamins":       _CATAMINS_NAMES,
        "battle_items":   _BATTLE_ITEM_NAMES,
    }
    static = fallbacks.get(type_key, [])
    names = list(static[:items_len])
    while len(names) < items_len:
        names.append(f"#{len(names)+1}")
    return names


def _get_items_and_setter(type_key: str, save_obj):
    """(items_list, setter_fn) を返す。setter_fn(idx, val) でアイテムをセット。"""
    if type_key == "talent_orbs":
        # 本能玉は dict -> (orb_id, TalentOrb) のリスト
        return None, None  # 専用処理
    elif type_key == "base_materials":
        mats = save_obj.ototo.base_materials.materials
        values = [m.amount for m in mats]
        def setter(idx, val, _mats=mats):
            _mats[idx].amount = val
        return values, setter
    elif type_key == "battle_items":
        items = save_obj.battle_items.items
        values = [item.amount for item in items]
        def setter(idx, val, _items=items):
            _items[idx].amount = val
        return values, setter
    else:
        lst = getattr(save_obj, type_key, [])
        values = list(lst)
        def setter(idx, val, _lst=lst):
            _lst[idx] = val
        return values, setter


class IndividualEditView(discord.ui.View):
    """検索 + ページネーション付き個別編集ビュー"""

    def __init__(self, user_id, session, type_key: str,
                 display_title: str, max_val: int,
                 names: list, values: list, setter_fn,
                 page: int = 0, search: str = ""):
        super().__init__(timeout=300)
        self.user_id = user_id
        self.session = session
        self.type_key = type_key
        self.display_title = display_title
        self.max_val = max_val
        self.all_names = names
        self.all_values = values
        self.setter_fn = setter_fn
        self.page = page
        self.search = search.lower()
        self.per_page = 10
        self._filtered = self._apply_filter()
        self._build()

    def _apply_filter(self):
        """検索フィルタ後の (idx, name, value) リストを返す"""
        result = []
        for i, (name, val) in enumerate(zip(self.all_names, self.all_values)):
            if not self.search or self.search in name.lower():
                result.append((i, name, val))
        return result

    @classmethod
    async def build(cls, user_id, save_obj, session, type_key: str):
        """非同期ファクトリ（本能玉はOrbInfoListが必要なためasync）"""
        if type_key not in _INDIV_TYPES:
            return None
        display_title, max_val, field = _INDIV_TYPES[type_key]

        if type_key == "talent_orbs_individual":
            field = "talent_orbs"
            # 本能玉: OrbInfoList から名前と現在値を取得
            try:
                from bcsfe.core.game.catbase.talent_orbs import OrbInfoList, TalentOrb
                import asyncio as _asyncio
                loop = _asyncio.get_running_loop()
                orb_info_list = await loop.run_in_executor(None, lambda: OrbInfoList.create(save_obj))
            except Exception:
                orb_info_list = None

            if orb_info_list:
                orb_entries = []  # (orb_id, name, current_val)
                ORB_GRADE = {0: "🔴S", 1: "🟠A", 2: "🟡B", 3: "🟢C", 4: "🔵D"}
                for oi in orb_info_list.orb_info_list:
                    orb_id = oi.raw_orb_info.orb_id
                    grade = ORB_GRADE.get(oi.raw_orb_info.rank_id, "🔮")
                    effect = oi.effect.replace("%@", "").strip()[:15]
                    target = (oi.target or "全")[:8]
                    name = f"{grade} {effect}({target})"
                    current = save_obj.talent_orbs.orbs.get(orb_id)
                    val = current.value if current else 0
                    orb_entries.append((orb_id, name, val))
                names = [e[1] for e in orb_entries]
                values = [e[2] for e in orb_entries]
                orb_ids = [e[0] for e in orb_entries]
            else:
                # フォールバック: 既存オーブのみ
                orb_ids = list(save_obj.talent_orbs.orbs.keys())
                names = [f"オーブID:{oid}" for oid in orb_ids]
                values = [save_obj.talent_orbs.orbs[oid].value for oid in orb_ids]

            def talent_setter(idx, val, _save_obj=save_obj, _orb_ids=orb_ids):
                from bcsfe.core.game.catbase.talent_orbs import TalentOrb
                orb_id = _orb_ids[idx]
                _save_obj.talent_orbs.orbs[orb_id] = TalentOrb(orb_id, val)

            return cls(user_id, session, "talent_orbs", display_title, max_val,
                       names, values, talent_setter)

        else:
            values, setter = _get_items_and_setter(field, save_obj)
            if values is None:
                return None
            names = _get_names_for_type(field, save_obj, len(values))
            return cls(user_id, session, field, display_title, max_val,
                       names, values, setter)

    def _build(self):
        self.clear_items()

        # 🔍 検索ボタン（モーダル）
        search_btn = discord.ui.Button(
            label=f"🔍 検索: {self.search if self.search else '（全表示）'}",
            style=discord.ButtonStyle.secondary, row=1
        )
        async def search_cb(inter, _self=self):
            class SearchModal(discord.ui.Modal, title="🔍 名前で検索"):
                keyword = discord.ui.TextInput(
                    label="キーワード（空欄で全表示）",
                    placeholder="例: 赤, SSレア, スニャイパー",
                    required=False,
                    default=_self.search,
                )
                async def on_submit(self2, inter2):
                    await inter2.response.defer(ephemeral=True)
                    v = IndividualEditView(
                        _self.user_id, _self.session, _self.type_key,
                        _self.display_title, _self.max_val,
                        _self.all_names, _self.all_values, _self.setter_fn,
                        page=0, search=self2.keyword.value.strip()
                    )
                    await inter2.followup.send(embed=v.build_embed(), view=v, ephemeral=True)
                async def on_error(self2, inter2, error):
                    try:
                        if not inter2.response.is_done(): await inter2.response.defer(ephemeral=True)
                        await inter2.followup.send(embed=err(str(error)), ephemeral=True)
                    except Exception: pass
            await inter.response.send_modal(SearchModal())
        search_btn.callback = search_cb
        self.add_item(search_btn)

        # ページネーション
        total_pages = max(1, (len(self._filtered) + self.per_page - 1) // self.per_page)
        page = min(self.page, total_pages - 1)

        start = page * self.per_page
        end = min(start + self.per_page, len(self._filtered))
        chunk = self._filtered[start:end]

        if chunk:
            options = [
                discord.SelectOption(
                    label=name[:100],
                    value=str(orig_idx),
                    description=f"現在: {val:,} / 最大: {self.max_val:,}"
                )
                for orig_idx, name, val in chunk
            ]
            sel = discord.ui.Select(
                placeholder=f"編集する項目を選んでください ({start+1}〜{end}/{len(self._filtered)}件)...",
                options=options, row=0
            )
            sel.callback = self._on_item_select
            self.add_item(sel)

        if page > 0:
            btn = discord.ui.Button(label="◀ 前へ", style=discord.ButtonStyle.secondary, row=2)
            async def prev_cb(inter, _p=page):
                await inter.response.defer(ephemeral=True)
                v = IndividualEditView(
                    self.user_id, self.session, self.type_key,
                    self.display_title, self.max_val,
                    self.all_names, self.all_values, self.setter_fn,
                    page=_p - 1, search=self.search
                )
                await inter.followup.send(embed=v.build_embed(), view=v, ephemeral=True)
            btn.callback = prev_cb
            self.add_item(btn)

        if page < total_pages - 1:
            btn = discord.ui.Button(label="次へ ▶", style=discord.ButtonStyle.secondary, row=2)
            async def next_cb(inter, _p=page):
                await inter.response.defer(ephemeral=True)
                v = IndividualEditView(
                    self.user_id, self.session, self.type_key,
                    self.display_title, self.max_val,
                    self.all_names, self.all_values, self.setter_fn,
                    page=_p + 1, search=self.search
                )
                await inter.followup.send(embed=v.build_embed(), view=v, ephemeral=True)
            btn.callback = next_cb
            self.add_item(btn)

    def build_embed(self):
        total_pages = max(1, (len(self._filtered) + self.per_page - 1) // self.per_page)
        page = min(self.page, total_pages - 1)
        start = page * self.per_page
        end = min(start + self.per_page, len(self._filtered))
        chunk = self._filtered[start:end]

        lines = [
            f"`{name}`: **{val:,}**" if val > 0 else f"`{name}`: 0"
            for _, name, val in chunk
        ]
        total_items = len(self.all_names)
        filtered_count = len(self._filtered)
        filter_note = f" (「{self.search}」でフィルタ中: {filtered_count}件)" if self.search else f" (全{total_items}種)"

        e = discord.Embed(
            title=f"{self.display_title} — 個別編集{filter_note}",
            description="\n".join(lines) if lines else "該当するアイテムがありません",
            color=0x3B6D11
        )
        e.set_footer(text=f"ページ {page+1}/{total_pages} | 最大値: {self.max_val:,} | 🔍 で名前検索")
        return e

    async def _on_item_select(self, interaction: discord.Interaction):
        orig_idx = int(interaction.data["values"][0])
        name = self.all_names[orig_idx] if orig_idx < len(self.all_names) else f"#{orig_idx}"
        current = self.all_values[orig_idx] if orig_idx < len(self.all_values) else 0
        _max = self.max_val
        _self = self

        class ItemSetModal(discord.ui.Modal):
            def __init__(self2):
                super().__init__(title=f"{name[:40]} を設定")
                self2.num = discord.ui.TextInput(
                    label=f"数値 (0 〜 {_max:,})",
                    placeholder=f"現在: {current:,}",
                    default=str(current),
                )
                self2.add_item(self2.num)

            async def on_submit(self2, inter):
                await inter.response.defer(ephemeral=True)
                try:
                    n = max(0, min(int(self2.num.value.strip().replace(",","").replace("_","")), _max))
                    _self.setter_fn(orig_idx, n)
                    _self.all_values[orig_idx] = n
                    _self.session.modified = True
                    # フィルタ更新
                    _self._filtered = _self._apply_filter()
                    v = IndividualEditView(
                        _self.user_id, _self.session, _self.type_key,
                        _self.display_title, _max,
                        _self.all_names, _self.all_values, _self.setter_fn,
                        page=_self.page, search=_self.search
                    )
                    await inter.followup.send(
                        embed=ok(f"{name} を設定",
                                 f"**{n:,}** / 最大: **{_max:,}**"),
                        ephemeral=True
                    )
                except Exception as e:
                    import traceback as _tb; _tb.print_exc()
                    await inter.followup.send(embed=err(str(e)), ephemeral=True)

            async def on_error(self2, inter, error):
                try:
                    if not inter.response.is_done(): await inter.response.defer(ephemeral=True)
                    await inter.followup.send(embed=err(str(error)), ephemeral=True)
                except Exception: pass

        await interaction.response.send_modal(ItemSetModal())


# ─── Cog ────────────────────────────────────────────────────

class QuickActionsCog(commands.Cog, name="クイックアクション"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="quick",
        description="⚡ よく使う操作をワンタッチで実行（ステージ・キャラ・アイテムなど）"
    )
    async def quick(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        s = await session_manager.get(interaction.user.id)
        if not s:
            await interaction.followup.send(
                embed=discord.Embed(
                    title="❌ セーブデータなし",
                    description="先に `/upload` でセーブファイルをアップロードしてください。",
                    color=0xE24B4A
                ),
                ephemeral=True
            )
            return
        view = QuickActionsView(interaction.user.id, 0)
        await interaction.followup.send(
            embed=view.build_embed(), view=view, ephemeral=True
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(QuickActionsCog(bot))
