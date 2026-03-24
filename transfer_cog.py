"""
引き継ぎコード ↔ セーブファイル 変換Cog
ボタン式UI
"""
from __future__ import annotations
import asyncio
import traceback

import discord
from discord import app_commands
from discord.ext import commands

from session_manager import session_manager, SaveSession
import bcsfe_helper as bh


# ── Embed ヘルパー ──────────────────────────────────────────
def _ok(title: str, desc: str = "") -> discord.Embed:
    return discord.Embed(title=f"✅ {title}", description=desc or None, color=0x3B6D11)

def _err(title: str, desc: str = "") -> discord.Embed:
    return discord.Embed(title=f"❌ {title}", description=str(desc)[:1000] or None, color=0xE24B4A)

def _loading(title: str, desc: str = "") -> discord.Embed:
    return discord.Embed(title=f"🔄 {title}", description=desc or None, color=0x5865F2)

def _fmt(v) -> str:
    if v is None: return "不明"
    try: return f"{int(v):,}"
    except: return str(v)

def _cc_label(cc_str: str) -> str:
    return {"jp": "🇯🇵 日本版", "en": "🌍 英語版", "kr": "🇰🇷 韓国版", "tw": "🇹🇼 台湾版"}.get(cc_str, cc_str)


async def _run(func):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, func)


# ══════════════════════════════════════════════════════════════
# /transfer  コード入力モーダル
# ══════════════════════════════════════════════════════════════

class TransferModal(discord.ui.Modal, title="引き継ぎコード・パスワードを入力"):
    transfer_input = discord.ui.TextInput(
        label="引き継ぎコード",
        placeholder="ゲームの「本データ引き継ぎ」に表示されるコード",
        min_length=1, max_length=20,
    )
    password_input = discord.ui.TextInput(
        label="パスワード（確認番号）",
        placeholder="引き継ぎコードと一緒に表示される数字4桁",
        min_length=1, max_length=10,
    )

    def __init__(self, country: str):
        super().__init__()
        self.country = country

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        t_code = self.transfer_input.value.strip()
        c_code = self.password_input.value.strip()

        progress = await interaction.followup.send(
            embed=_loading(
                "サーバーに接続中...",
                f"引き継ぎコード: `{t_code}`\nパスワード: `{c_code}`\n地域: {_cc_label(self.country)}\n\n⏳ SAVE_DATA を取得しています..."
            ),
            ephemeral=True,
        )

        try:
            from bcsfe import core
        except ImportError:
            await progress.edit(embed=_err("bcsfe が見つかりません", "`python -m pip install bcsfe` を実行してください。"))
            return

        country = self.country

        def _do():
            if not hasattr(core.core_data, "config") or core.core_data.config is None:
                core.core_data.init_data()
            cc = core.CountryCode(country)
            gv = core.GameVersion(140300)
            return core.ServerHandler.from_codes(
                transfer_code=t_code,
                confirmation_code=c_code,
                cc=cc, gv=gv,
                print=False, save_backup=False,
            )

        try:
            server_handler, result = await _run(_do)
        except Exception as e:
            traceback.print_exc()
            await progress.edit(embed=_err("予期しないエラー", str(e)[:800]))
            return

        if server_handler is None:
            detail = ""
            if result is not None and result.response is not None:
                try:
                    body = result.response.content.decode("utf-8")[:400]
                    detail = f"\n\nサーバー応答 (HTTP {result.response.status_code}):\n```{body}```"
                except Exception:
                    detail = f"\n\nHTTP {result.response.status_code}"
            await progress.edit(embed=_err(
                "引き継ぎ失敗",
                "**確認事項**\n"
                "• 引き継ぎコード・パスワードが正しいか確認してください\n"
                "• 引き継ぎコードは一度使うと無効になります\n"
                "• 正しい地域を選択しているか確認してください"
                + detail,
            ))
            return

        save_obj = server_handler.save_file

        def _serialize():
            return bh.save_to_bytes(save_obj)

        try:
            data = await _run(_serialize)
        except Exception as e:
            await progress.edit(embed=_err("シリアライズエラー", str(e)))
            return

        session = SaveSession(
            user_id=interaction.user.id,
            save_data=data,
            save_obj=save_obj,
            filename=f"SAVE_DATA_{t_code}",
        )
        await session_manager.set(session)

        try:
            save_info = bh.get_save_info(save_obj)
        except Exception:
            save_info = {}

        gv_obj = getattr(save_obj, "game_version", None)
        cc_obj = getattr(save_obj, "cc", None)
        try:
            cc_str = cc_obj.get_code() if cc_obj else country
        except Exception:
            cc_str = country

        iq = getattr(save_obj, "inquiry_code", None)

        embed = discord.Embed(
            title="✅ 引き継ぎ完了！",
            description="`/edit` で編集 → `/download` でSAVE_DATAをダウンロードできます。",
            color=0x3B6D11,
        )
        embed.add_field(name="🎮 バージョン", value=str(gv_obj.game_version) if gv_obj else "不明", inline=True)
        embed.add_field(name="🌍 地域", value=_cc_label(cc_str), inline=True)
        if iq:
            embed.add_field(name="📋 お問い合わせコード", value=f"`{iq}`", inline=True)
        embed.add_field(name="\u200b", value="\u200b", inline=False)
        embed.add_field(
            name="📦 所持アイテム",
            value=(
                f"🐱 猫缶: **{_fmt(save_info.get('catfood'))}**\n"
                f"⭐ XP: **{_fmt(save_info.get('xp'))}**\n"
                f"🎫 レアチケット: **{_fmt(save_info.get('rare_tickets'))}**\n"
                f"💎 プラチナチケット: **{_fmt(save_info.get('platinum_tickets'))}**\n"
                f"🌟 伝説チケット: **{_fmt(save_info.get('legend_tickets'))}**\n"
                f"🔮 NP: **{_fmt(save_info.get('np'))}**\n"
                f"👑 リーダーシップ: **{_fmt(save_info.get('leadership'))}**"
            ),
            inline=False,
        )
        if save_info.get("unlocked_cats") is not None:
            embed.add_field(
                name="🐈 解放済み猫",
                value=f"{save_info['unlocked_cats']}/{save_info.get('total_cats', '?')}",
                inline=True,
            )
        embed.set_footer(text="このメッセージはあなたにしか見えません")
        await progress.edit(embed=embed)

    async def on_error(self, interaction, error):
        try:
            if not interaction.response.is_done(): await interaction.response.defer(ephemeral=True)
            await interaction.followup.send(embed=_err("エラー", str(error)[:400]), ephemeral=True)
        except Exception: pass


# ══════════════════════════════════════════════════════════════
# /transfer  地域選択ボタン
# ══════════════════════════════════════════════════════════════

class TransferRegionView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=120)
        for label, cc, style in [
            ("🇯🇵 日本版", "jp", discord.ButtonStyle.primary),
            ("🌍 英語版",  "en", discord.ButtonStyle.secondary),
            ("🇰🇷 韓国版", "kr", discord.ButtonStyle.secondary),
            ("🇹🇼 台湾版", "tw", discord.ButtonStyle.secondary),
        ]:
            btn = discord.ui.Button(label=label, style=style)
            async def cb(interaction: discord.Interaction, _cc=cc):
                await interaction.response.send_modal(TransferModal(country=_cc))
            btn.callback = cb
            self.add_item(btn)


# ══════════════════════════════════════════════════════════════
# /get_transfer_code  確認ボタン
# ══════════════════════════════════════════════════════════════

class GetCodeConfirmView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)

    @discord.ui.button(label="🔑 発行する", style=discord.ButtonStyle.primary)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)
        self.stop()

        session = await session_manager.get(interaction.user.id)
        if not session:
            await interaction.followup.send(
                embed=_err("セーブデータがありません", "先に `/upload` または `/transfer` でSAVE_DATAを読み込んでください。"),
                ephemeral=True,
            )
            return

        progress = await interaction.followup.send(
            embed=_loading("引き継ぎコードを発行中...", "サーバーに接続しています。\n\n⏳ 認証・アップロード処理中..."),
            ephemeral=True,
        )

        try:
            from bcsfe import core
        except ImportError:
            await progress.edit(embed=_err("bcsfe が見つかりません", "`python -m pip install bcsfe` を実行してください。"))
            return

        def _do():
            save_obj = session.save_obj
            save_obj.show_ban_message = False
            if not hasattr(core.core_data, "config") or core.core_data.config is None:
                core.core_data.init_data()
            server = core.ServerHandler(save_obj, print=False)
            return server.get_codes(upload_managed_items=False)

        try:
            result = await _run(_do)
        except Exception as e:
            traceback.print_exc()
            await progress.edit(embed=_err("予期しないエラー", str(e)[:800]))
            return

        if result is None:
            await progress.edit(embed=_err(
                "引き継ぎコードの発行失敗",
                "**考えられる原因**\n"
                "• インターネット接続を確認してください\n"
                "• セーブデータのお問い合わせコードが正しくない可能性があります\n"
                "• `/upload` で直接アップロードしたデータはアカウント情報が\n"
                "  不完全な場合があります。先に `/transfer` で取得してください\n"
                "• サーバーが一時的に利用できない可能性があります",
            ))
            return

        transfer_code, confirmation_code = result

        cc_obj = getattr(session.save_obj, "cc", None)
        try:
            cc_str = cc_obj.get_code() if cc_obj else "不明"
        except Exception:
            cc_str = "不明"

        embed = discord.Embed(
            title="🔑 引き継ぎコードを発行しました",
            description=(
                "⚠️ **引き継ぎコードは一度しか使えません。必ず記録してください。**\n\n"
                "ゲームの「本データ引き継ぎ」画面で以下を入力してください。"
            ),
            color=0x3B6D11,
        )
        embed.add_field(name="🔑 引き継ぎコード", value=f"```{transfer_code}```", inline=False)
        embed.add_field(name="🔒 パスワード",     value=f"```{confirmation_code}```", inline=False)
        embed.add_field(name="🌍 地域", value=_cc_label(cc_str), inline=True)
        embed.set_footer(text="このメッセージはあなたにしか見えません")
        await progress.edit(embed=embed)

    @discord.ui.button(label="キャンセル", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            embed=discord.Embed(title="キャンセルしました", color=0x888780),
            view=None,
        )
        self.stop()


# ══════════════════════════════════════════════════════════════
# Cog
# ══════════════════════════════════════════════════════════════

class TransferCog(commands.Cog, name="引き継ぎ"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="transfer",
        description="🔄 引き継ぎコードとパスワードを入力してSAVE_DATAを取得する",
    )
    async def transfer(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🔄 引き継ぎ",
            description=(
                "**手順**\n"
                "① 下からゲームの地域を選ぶ\n"
                "② 引き継ぎコードとパスワードを入力\n"
                "③ SAVE_DATA が読み込まれます\n\n"
                "⚠️ **引き継ぎコードは使用すると即座に無効になります**\n"
                "ゲーム内の「本データ引き継ぎ」から事前に発行してください。"
            ),
            color=0x5865F2,
        )
        embed.set_footer(text="このメッセージはあなたにしか見えません")
        await interaction.response.send_message(embed=embed, view=TransferRegionView(), ephemeral=True)

    @app_commands.command(
        name="get_transfer_code",
        description="🔑 読み込み中のセーブデータから引き継ぎコードとパスワードを新しく発行する",
    )
    async def get_transfer_code(self, interaction: discord.Interaction):
        session = await session_manager.get(interaction.user.id)
        if not session:
            await interaction.response.send_message(
                embed=_err("セーブデータがありません", "先に `/upload` または `/transfer` でSAVE_DATAを読み込んでください。"),
                ephemeral=True,
            )
            return

        cc_obj = getattr(session.save_obj, "cc", None)
        try:
            cc_str = cc_obj.get_code() if cc_obj else "不明"
        except Exception:
            cc_str = "不明"

        iq = getattr(session.save_obj, "inquiry_code", None)

        embed = discord.Embed(
            title="🔑 引き継ぎコードを発行しますか？",
            description=(
                "⚠️ **発行すると引き継ぎコードが新しくなります。**\n"
                "現在ゲームで使用中のコードがある場合は無効になります。\n\n"
                "よろしければ「発行する」を押してください。"
            ),
            color=0xF0992B,
        )
        if iq:
            embed.add_field(name="📋 お問い合わせコード", value=f"`{iq}`", inline=True)
        embed.add_field(name="🌍 地域", value=_cc_label(cc_str), inline=True)
        embed.set_footer(text="このメッセージはあなたにしか見えません")
        await interaction.response.send_message(embed=embed, view=GetCodeConfirmView(), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(TransferCog(bot))
