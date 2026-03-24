"""
管理者 Cog（/help・管理コマンド）
"""

import discord
from discord import app_commands
from discord.ext import commands
from discord.ext import tasks
import time

from session_manager import session_manager
from config import ADMIN_ROLE_IDS


def is_admin():
    async def predicate(interaction: discord.Interaction) -> bool:
        if not ADMIN_ROLE_IDS:
            return interaction.user.guild_permissions.administrator if interaction.guild else False
        return any(r.id in ADMIN_ROLE_IDS for r in interaction.user.roles)
    return app_commands.check(predicate)


HELP_PAGES = [
    # ── 1/5 基本操作 ────────────────────────────────────────
    {
        "title": "📖 コマンド一覧 (1/5) — 基本操作",
        "color": 0xF0992B,
        "fields": [
            ("📁 セーブファイル管理", (
                "`/upload` — セーブファイルをアップロード（国コード自動判定）\n"
                "`/upload_jp` — 🇯🇵 日本版として強制アップロード\n"
                "`/upload_en` — 🌍 英語版として強制アップロード\n"
                "`/upload_kr` — 🇰🇷 韓国版として強制アップロード\n"
                "`/upload_tw` — 🇹🇼 台湾版として強制アップロード\n"
                "`/status` — 読み込み中セーブデータの情報を表示\n"
                "`/download` — 編集済みセーブファイルをダウンロード\n"
                "`/clear_session` — 現在のセッションをクリア"
            )),
            ("🔄 引き継ぎ・複製", (
                "`/transfer` — 引き継ぎコード＋確認番号から SAVE_DATA を取得\n"
                "`/get_transfer_code` — 読み込み済み SAVE_DATA から引き継ぎコードを発行\n"
                "`/アカウント複製` — 🧬 [Beta] アカウントを複製して引き継ぎコードを発行"
            )),
            ("💡 基本的な使い方", (
                "① `/upload` または `/transfer` でセーブデータを読み込む\n"
                "② `/edit` でフルエディタ、または `/quick` でクイック操作\n"
                "③ 編集後、`/download` でファイルをダウンロード"
            )),
        ],
    },
    # ── 2/5 /edit・/quick ────────────────────────────────────
    {
        "title": "📖 コマンド一覧 (2/5) — メインUI",
        "color": 0x5865F2,
        "fields": [
            ("🐱 `/edit` — フルエディタ（全機能）", (
                "セレクトメニューで編集カテゴリを選ぶだけで全機能にアクセスできます。\n\n"
                "**📦 アイテム** — 猫缶・XP・NP・リーダーシップ・チケット類・ネコの目・ネコアミノ・マタタビ・宝箱・本能玉 など個別編集\n"
                "**🐈 猫** — 解放・レベル設定・進化・才能最大化・全猫一括操作\n"
                "**🗺️ ステージ** — EoC/ITF/COTC/SoL/Uncanny/Zero/アク界/イベント/タワーなど全クリア\n"
                "**⚡ スキル・装備** — 特殊スキル・砲台・施設・スロット・エネルギー\n"
                "**🏯 ガマトト・神社** — 基地素材・エンジニア・砲台・ネコ神社XP\n"
                "**🎰 ガチャ・イベント** — ガチャシード・迷宮メダル\n"
                "**🔧 修正** — 時間エラー・BANフラグ・チュートリアル・CPUリセット\n"
                "**📋 その他** — メダル・ミッション・ゴールドパス・ユーザーランク報酬・スキームアイテム\n"
                "**🚀 全アイテム最大化** / **🔍 セーブ情報表示**"
            )),
            ("⚡ `/quick` — クイックアクション（3ページ構成）", (
                "**P1 ステージ・キャラ・施設**\n"
                "メインステージ全クリア・金お宝 / ゾンビ / 旧・真・零レジェンド / 魔界編 / イベント\n"
                "全キャラ最高形態・LvMAX・本能全開放 / ランク報酬全受取・全キャラ開放\n"
                "ガマトトLvMAX / 助手レジェンド化 / オトート全城LvMAX / 神社LvMAX\n"
                "プレイ時間カンスト / ゴールド会員化 / スロット拡張 / メダル・図鑑全開放\n\n"
                "**P2 アイテム（全て数値入力）**\n"
                "猫缶・XP・NP・リーダーシップ / チケット類（にゃんチケ・レア・プラチ・レジェ・イベ・福）\n"
                "バトルアイテム・ネコビタン・城素材・キャッツアイ・マタタビ・地底迷宮メダル\n\n"
                "**P3 種類別個別編集（検索付き）**\n"
                "マタタビ / 本能玉 / ネコビタン / キャッツアイ / 城素材 / バトルアイテム\n"
                "→ 🔍 キーワード検索で絞り込み → 種類を選んで数値入力"
            )),
        ],
    },
    # ── 3/5 直接コマンド（アイテム・猫） ──────────────────────
    {
        "title": "📖 コマンド一覧 (3/5) — 直接コマンド①（アイテム・猫）",
        "color": 0x3B6D11,
        "fields": [
            ("📦 アイテム", (
                "`/set_catfood` — 🐱 猫缶\n"
                "`/set_xp` — ⭐ XP\n"
                "`/set_np` — 🔮 NP\n"
                "`/set_leadership` — 👑 リーダーシップ\n"
                "`/set_rare_tickets` — 🎫 レアチケット\n"
                "`/set_platinum_tickets` — 💎 プラチナチケット\n"
                "`/set_legend_tickets` — 🌟 伝説チケット\n"
                "`/set_normal_tickets` — 📄 通常チケット\n"
                "`/set_tickets` — チケット類をまとめて設定\n"
                "`/set_catseye` — 👁️ ネコの目（各色）\n"
                "`/set_catamins` — 💊 ネコアミノ（各種）\n"
                "`/max_items` — 🚀 主要アイテムを全て最大化\n"
                "`/max_all_items` — 🚀 全アイテムを最大化"
            )),
            ("🐈 猫", (
                "`/unlock_cat` — 🔓 指定した猫を解放\n"
                "`/set_cat_level` — 📈 猫のレベルを設定\n"
                "`/unlock_all_cats` — 🐱 全猫を解放\n"
                "`/max_cat_levels` — ⬆️ 全解放済み猫をLv.30に\n"
                "`/cat_unlock` — 🔓 猫を解放（別名）\n"
                "`/cat_level` — 📈 猫のレベルを設定（別名）\n"
                "`/cat_evolve` — 🌟 猫を進化（1〜4形態）\n"
                "`/cat_unlock_all` — 🐱 全猫を解放（別名）\n"
                "`/cat_max_levels` — ⬆️ 全猫のレベルを最大に（別名）\n"
                "`/cat_talents` — ✨ 猫の才能を全て最大に\n"
                "`/evolve_cat` — 🌟 猫を進化させる（別名）\n"
                "`/true_form_all_cats` — 🌟 全解放済み猫を真超進化"
            )),
        ],
    },
    # ── 4/5 直接コマンド（ステージ・その他） ─────────────────
    {
        "title": "📖 コマンド一覧 (4/5) — 直接コマンド②（ステージ・その他）",
        "color": 0x854F0B,
        "fields": [
            ("🗺️ ステージ・トレジャー", (
                "`/max_treasures` — 💰 全トレジャーを金に\n"
                "`/treasure_max` — 💰 全トレジャーを最大に（別名）\n"
                "`/clear_story` — 📖 帝国ステージを全クリア\n"
                "`/clear_all_stages` — 🗺️ 全ステージをクリア済みに（イベント含む）"
            )),
            ("🏰 基地・砲台・ガチャ・ランク", (
                "`/ototo_max` — 🏰 ガマトト基地を全て最大に\n"
                "`/cannon_max` — 💣 ネコ砲台を全て最大に\n"
                "`/set_gacha_seed` — 🎲 ガチャのシードを設定\n"
                "`/unlock_all_medals` — 🏅 全メダルを解除\n"
                "`/set_user_rank` — 🎖️ ユーザーランクポイントを設定"
            )),
            ("📋 ミッション・スキル・その他", (
                "`/complete_missions` — 📋 全ミッションを達成済みに\n"
                "`/set_scheme_items` — 🔧 スキームアイテムを設定\n"
                "`/set_energy` — ⚡ エネルギーを満タンに\n"
                "`/set_playtime` — ⏱️ プレイ時間を設定\n"
                "`/set_gold_pass` — 🥇 ゴールドパスを設定\n"
                "`/max_special_skills` — ⚡ 特殊スキルを全て最大に\n"
                "`/max_talent_orbs` — 🔮 全タレントオーブを最大に"
            )),
            ("🔧 修正・デバッグ・管理者", (
                "`/fix_save` — 🔧 セーブデータの問題を修正\n"
                "`/reset_ban` — 🚩 BANフラグをリセット\n"
                "`/save_info` — 🔍 セーブデータの情報を表示\n"
                "`/dump_fields` — 🔍 フィールド一覧（デバッグ用）\n"
                "`/debug_bcsfe` — bcsfe バージョン確認\n"
                "`/admin_status` — 🔧 [管理者] Bot ステータス確認\n"
                "`/admin_clear_sessions` — 🗑️ [管理者] 全セッション強制クリア"
            )),
            ("👾 敵図鑑・ストレージ", (
                "`/enemy_guide unlock` — 👾 全敵図鑑を解放\n"
                "`/enemy_guide clear` — 👾 全敵図鑑をリセット\n"
                "`/enemy_guide status` — 👾 敵図鑑の解放状況を確認\n"
                "`/storage view` — 🎒 ストレージの中身を確認\n"
                "`/storage clear` — 🎒 ストレージを全てクリア"
            )),
        ],
    },
    # ── 5/5 注意事項 ────────────────────────────────────────
    {
        "title": "📖 コマンド一覧 (5/5) — 注意事項",
        "color": 0x5F5E5A,
        "fields": [
            ("⚠️ 重要な注意事項", (
                "• セーブデータの編集はゲームの**利用規約に違反**する可能性があります\n"
                "• **BAN のリスクがあります。自己責任でご利用ください**\n"
                "• 必ず元のセーブファイルの**バックアップを保管**してください\n"
                "• セッションは **30分** で自動クリアされます\n"
                "• 全操作はあなただけに見える形（ephemeral）で実行されます"
            )),
            ("📝 セーブファイルの場所", (
                "**Android:**\n"
                "`/data/data/jp.co.ponos.battlecats/files/SAVE_DATA`\n"
                "※ root 権限 or バックアップアプリが必要\n\n"
                "**iOS:**\n"
                "iTunes / Finder のバックアップから取得"
            )),
            ("🔗 関連リンク", (
                "[BCSFE-Python（本家）](https://github.com/fieryhenry/BCSFE-Python)\n"
                "[Discord Developer Portal](https://discord.com/developers/applications)"
            )),
        ],
    },
]


class HelpView(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=120)
        self.user_id = user_id
        self.page = 0
        self._update_buttons()

    def _update_buttons(self):
        self.clear_items()
        if self.page > 0:
            prev_btn = discord.ui.Button(label="◀ 前へ", style=discord.ButtonStyle.secondary)
            async def prev_cb(interaction):
                if interaction.user.id != self.user_id:
                    await interaction.response.send_message("❌", ephemeral=True); return
                self.page -= 1; self._update_buttons()
                await interaction.response.edit_message(embed=self.build_embed(), view=self)
            prev_btn.callback = prev_cb
            self.add_item(prev_btn)

        self.add_item(discord.ui.Button(label=f"{self.page+1} / {len(HELP_PAGES)}", style=discord.ButtonStyle.secondary, disabled=True))

        if self.page < len(HELP_PAGES) - 1:
            next_btn = discord.ui.Button(label="次へ ▶", style=discord.ButtonStyle.primary)
            async def next_cb(interaction):
                if interaction.user.id != self.user_id:
                    await interaction.response.send_message("❌", ephemeral=True); return
                self.page += 1; self._update_buttons()
                await interaction.response.edit_message(embed=self.build_embed(), view=self)
            next_btn.callback = next_cb
            self.add_item(next_btn)

    def build_embed(self):
        p = HELP_PAGES[self.page]
        e = discord.Embed(title=p["title"], color=p["color"])
        for name, value in p["fields"]:
            e.add_field(name=name, value=value, inline=False)
        e.set_footer(text="BCSFE Discord Bot | /edit でボタンUIを開く")
        return e


class AdminCog(commands.Cog, name="管理者"):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        self.cleanup_task.start()

    def cog_unload(self):
        self.cleanup_task.cancel()

    @tasks.loop(minutes=10)
    async def cleanup_task(self):
        removed = await session_manager.cleanup_expired()
        if removed > 0:
            print(f"🧹 期限切れセッションを {removed} 件クリーンアップしました")

    @cleanup_task.before_loop
    async def before_cleanup(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="help", description="❓ 使えるコマンドの一覧と使い方を表示する")
    async def help_command(self, interaction):
        view = HelpView(interaction.user.id)
        await interaction.response.send_message(embed=view.build_embed(), view=view, ephemeral=True)

    @app_commands.command(name="admin_status", description="🔧 [管理者] Botの稼働状況・セッション数などを確認する")
    @is_admin()
    async def admin_status(self, interaction):
        await interaction.response.defer(ephemeral=True)
        uptime = int(time.time() - self.start_time)
        h, r = divmod(uptime, 3600); m, s = divmod(r, 60)
        e = discord.Embed(title="🔧 Bot ステータス", color=0x185FA5)
        e.add_field(name="⏱️ 稼働時間", value=f"{h}時間 {m}分 {s}秒", inline=True)
        e.add_field(name="📡 接続サーバー", value=f"{len(self.bot.guilds)} サーバー", inline=True)
        e.add_field(name="👥 アクティブセッション", value=f"{session_manager.count()} セッション", inline=True)
        e.add_field(name="🔌 レイテンシ", value=f"{self.bot.latency*1000:.1f} ms", inline=True)
        await interaction.followup.send(embed=e, ephemeral=True)

    @app_commands.command(name="admin_clear_sessions", description="🗑️ [管理者] 全ユーザーのセッションを強制的にリセットする")
    @is_admin()
    async def admin_clear_sessions(self, interaction):
        count = session_manager.count()
        if count == 0:
            await interaction.response.send_message(
                embed=discord.Embed(title="ℹ️ アクティブなセッションはありません", color=0x888780),
                ephemeral=True,
            )
            return

        class ConfirmView(discord.ui.View):
            def __init__(self):
                super().__init__(timeout=30)

            @discord.ui.button(label=f"🗑️ 全セッションをクリア", style=discord.ButtonStyle.danger)
            async def confirm(self2, inter: discord.Interaction, button: discord.ui.Button):
                await inter.response.defer(ephemeral=True)
                n = session_manager.count()
                session_manager._sessions.clear()
                await inter.followup.send(
                    embed=discord.Embed(title=f"✅ {n} セッションをクリアしました", color=0x3B6D11),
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
            title="🗑️ 全セッションをクリアしますか？",
            description=f"現在 **{count}** 件のアクティブなセッションがあります。\n全ユーザーの編集中データが失われます。",
            color=0xE24B4A,
        )
        await interaction.response.send_message(embed=embed, view=ConfirmView(), ephemeral=True)


async def setup(bot):
    await bot.add_cog(AdminCog(bot))
