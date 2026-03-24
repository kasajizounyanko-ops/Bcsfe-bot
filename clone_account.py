"""
アカウント複製 Cog (Beta)
ボタン式UI → 地域選択 → コード入力 → 4ステップ処理
"""
from __future__ import annotations
import asyncio
import traceback

import discord
from discord import app_commands
from discord.ext import commands

from session_manager import session_manager
import bcsfe_helper as bh


# ── Embed ヘルパー ──────────────────────────────────────────
def _ok(title: str, desc: str = "") -> discord.Embed:
    return discord.Embed(title=f"✅ {title}", description=desc or None, color=0x3B6D11)

def _err(title: str, desc: str = "") -> discord.Embed:
    return discord.Embed(title=f"❌ {title}", description=str(desc)[:1000] or None, color=0xE24B4A)

def _loading(title: str, desc: str = "") -> discord.Embed:
    return discord.Embed(title=f"🔄 {title}", description=desc or None, color=0x5865F2)

def _cc_label(cc_str: str) -> str:
    return {"jp": "🇯🇵 日本版", "en": "🌍 英語版", "kr": "🇰🇷 韓国版", "tw": "🇹🇼 台湾版"}.get(cc_str, cc_str)

def _step_embed(step: int, extra: str = "") -> discord.Embed:
    icons = ["⏳" if i == step else ("✅" if i < step else "⬜") for i in range(4)]
    lines = [
        f"{icons[0]} Step 1/4 — SAVE_DATA を取得中",
        f"{icons[1]} Step 2/4 — 元アカウントのコードを発行",
        f"{icons[2]} Step 3/4 — 複製アカウントを作成",
        f"{icons[3]} Step 4/4 — 複製アカウントのコードを発行",
    ]
    desc = "\n".join(lines)
    if extra:
        desc += f"\n\n{extra}"
    return discord.Embed(title="🧬 アカウント複製処理中... [Beta]", description=desc, color=0x5865F2)


async def _run(func):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, func)


# ══════════════════════════════════════════════════════════════
# コード入力モーダル（地域選択後に開く）
# ══════════════════════════════════════════════════════════════

class CloneCodeModal(discord.ui.Modal, title="引き継ぎコード・パスワードを入力"):
    transfer_input = discord.ui.TextInput(
        label="引き継ぎコード",
        placeholder="ゲームの「本データ引き継ぎ」に表示されるコード",
        min_length=1,
        max_length=20,
    )
    password_input = discord.ui.TextInput(
        label="パスワード（確認番号）",
        placeholder="引き継ぎコードと一緒に表示される数字4桁",
        min_length=1,
        max_length=10,
    )

    def __init__(self, country: str):
        super().__init__()
        self.country = country

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        t_code = self.transfer_input.value.strip()
        c_code = self.password_input.value.strip()

        if not t_code or not c_code:
            await interaction.followup.send(
                embed=_err("入力エラー", "引き継ぎコードとパスワードを両方入力してください。"),
                ephemeral=True,
            )
            return

        progress = await interaction.followup.send(
            embed=_step_embed(0, f"引き継ぎコード: `{t_code}`\nパスワード: `{c_code}`\n地域: {_cc_label(self.country)}"),
            ephemeral=True,
        )

        try:
            from bcsfe import core
        except ImportError:
            await progress.edit(embed=_err("bcsfe が見つかりません", "`python -m pip install bcsfe` を実行してください。"))
            return

        country = self.country

        # ── Step 1: SAVE_DATA 取得 ──────────────────────────
        def _step1():
            if not hasattr(core.core_data, "config") or core.core_data.config is None:
                core.core_data.init_data()
            cc = core.CountryCode(country)
            gv = core.GameVersion(140300)
            return core.ServerHandler.from_codes(
                transfer_code=t_code,
                confirmation_code=c_code,
                cc=cc, gv=gv,
                print=False,
                save_backup=False,
            )

        try:
            server_handler_orig, result = await _run(_step1)
        except Exception as e:
            traceback.print_exc()
            await progress.edit(embed=_err("Step 1 失敗", str(e)[:800]))
            return

        if server_handler_orig is None:
            detail = ""
            if result is not None and result.response is not None:
                try:
                    body = result.response.content.decode("utf-8")[:300]
                    detail = f"\n\nHTTP {result.response.status_code}: `{body}`"
                except Exception:
                    pass
            await progress.edit(embed=_err(
                "引き継ぎコード・パスワードが無効です",
                "**確認事項**\n"
                "• 引き継ぎコード・パスワードが正しいか確認してください\n"
                "• 引き継ぎコードは一度使うと無効になります\n"
                "• 正しい地域を選択しているか確認してください"
                + detail,
            ))
            return

        save_obj_orig = server_handler_orig.save_file
        orig_iq = getattr(save_obj_orig, "inquiry_code", "不明")

        # ── Step 2: 元アカウントのコード発行 ───────────────
        await progress.edit(embed=_step_embed(1))

        def _step2():
            save_obj_orig.show_ban_message = False
            server = core.ServerHandler(save_obj_orig, print=False)
            return server.get_codes(upload_managed_items=False)

        try:
            orig_codes = await _run(_step2)
        except Exception as e:
            traceback.print_exc()
            await progress.edit(embed=_err("Step 2 失敗", f"元アカウントのコード発行中にエラー:\n{str(e)[:600]}"))
            return

        if orig_codes is None:
            await progress.edit(embed=_err("Step 2 失敗", "元アカウントのコード発行に失敗しました。"))
            return

        orig_transfer, orig_pin = orig_codes

        # ── Step 3: 複製アカウント作成 ──────────────────────
        await progress.edit(embed=_step_embed(2))

        def _step3():
            raw = bytes(save_obj_orig.to_data().data)
            cc_obj = getattr(save_obj_orig, "cc", None)
            save_obj_clone = core.SaveFile(dt=core.Data(raw), cc=cc_obj, load=True)
            save_obj_clone.show_ban_message = False
            server_clone = core.ServerHandler(save_obj_clone, print=False)
            success = server_clone.create_new_account()
            if not success:
                return None, None
            clone_iq = getattr(save_obj_clone, "inquiry_code", "不明")
            return server_clone, clone_iq

        try:
            server_clone, clone_iq = await _run(_step3)
        except Exception as e:
            traceback.print_exc()
            await progress.edit(embed=_err("Step 3 失敗", f"複製アカウント作成中にエラー:\n{str(e)[:600]}"))
            return

        if server_clone is None:
            await progress.edit(embed=_err("Step 3 失敗", "複製アカウントの作成に失敗しました。"))
            return

        # ── Step 4: 複製アカウントのコード発行 ──────────────
        await progress.edit(embed=_step_embed(3))

        def _step4():
            return server_clone.get_codes(upload_managed_items=False)

        try:
            clone_codes = await _run(_step4)
        except Exception as e:
            traceback.print_exc()
            await progress.edit(embed=_err("Step 4 失敗", f"複製アカウントのコード発行中にエラー:\n{str(e)[:600]}"))
            return

        if clone_codes is None:
            await progress.edit(embed=_err(
                "Step 4 失敗",
                "複製アカウントのコード発行に失敗しました。\n"
                "Step 3 までは成功しているため複製アカウントは作成されています。"
            ))
            return

        clone_transfer, clone_pin = clone_codes

        cc_obj = getattr(save_obj_orig, "cc", None)
        try:
            cc_str = cc_obj.get_code() if cc_obj else country
        except Exception:
            cc_str = country

        # ── 完了 ────────────────────────────────────────────
        embed = discord.Embed(
            title="🧬 アカウント複製完了！ [Beta]",
            description=(
                "⚠️ **引き継ぎコードは一度しか使えません。必ず記録してください。**\n"
                "ゲームの「本データ引き継ぎ」画面でそれぞれ入力してください。"
            ),
            color=0x3B6D11,
        )
        embed.add_field(
            name=f"📱 元のアカウント（お問い合わせコード: `{orig_iq}`）",
            value=f"引き継ぎコード: ```{orig_transfer}```パスワード: ```{orig_pin}```",
            inline=False,
        )
        embed.add_field(
            name=f"🆕 複製アカウント（お問い合わせコード: `{clone_iq}`）",
            value=f"引き継ぎコード: ```{clone_transfer}```パスワード: ```{clone_pin}```",
            inline=False,
        )
        embed.add_field(name="🌍 地域", value=_cc_label(cc_str), inline=True)
        embed.set_footer(text="このメッセージはあなたにしか見えません | BCSFE Discord Bot [Beta]")
        await progress.edit(embed=embed)

    async def on_error(self, interaction: discord.Interaction, error):
        try:
            if not interaction.response.is_done():
                await interaction.response.defer(ephemeral=True)
            await interaction.followup.send(embed=_err("エラー", str(error)[:400]), ephemeral=True)
        except Exception:
            pass


# ══════════════════════════════════════════════════════════════
# 地域選択ボタンView
# ══════════════════════════════════════════════════════════════

class RegionSelectView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=120)

        regions = [
            ("🇯🇵 日本版",  "jp", discord.ButtonStyle.primary),
            ("🌍 英語版",   "en", discord.ButtonStyle.secondary),
            ("🇰🇷 韓国版",  "kr", discord.ButtonStyle.secondary),
            ("🇹🇼 台湾版",  "tw", discord.ButtonStyle.secondary),
        ]
        for label, cc, style in regions:
            btn = discord.ui.Button(label=label, style=style)
            async def callback(interaction: discord.Interaction, _cc=cc):
                await interaction.response.send_modal(CloneCodeModal(country=_cc))
            btn.callback = callback
            self.add_item(btn)


# ══════════════════════════════════════════════════════════════
# Cog
# ══════════════════════════════════════════════════════════════

class CloneAccountCog(commands.Cog, name="アカウント複製"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(
        name="アカウント複製",
        description="🧬 [Beta] アカウントを複製して元・コピー両方の引き継ぎコードを発行する",
    )
    async def clone_account(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🧬 アカウント複製 [Beta]",
            description=(
                "**手順**\n"
                "① 下から地域（バージョン）を選ぶ\n"
                "② 引き継ぎコードとパスワードを入力\n"
                "③ 処理完了後に元・複製それぞれのコードが表示されます\n\n"
                "⚠️ **引き継ぎコードは発行すると即座に使用済みになります**\n"
                "事前にゲーム内の「本データ引き継ぎ」からコードを発行してください。"
            ),
            color=0x7B2FBE,
        )
        embed.set_footer(text="このメッセージはあなたにしか見えません")
        await interaction.response.send_message(embed=embed, view=RegionSelectView(), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(CloneAccountCog(bot))
