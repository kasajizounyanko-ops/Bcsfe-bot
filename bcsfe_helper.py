"""
BCSFE ヘルパー関数
core_data.init_data() で初期化してから使用
"""
from __future__ import annotations
import traceback


def _init_bcsfe():
    """bcsfeのcore_dataを初期化する（必須）"""
    from bcsfe import core
    if not hasattr(core.core_data, 'config') or core.core_data.config is None:
        core.core_data.init_data()
    return core


def get_bcsfe_info() -> dict:
    result = {"installed": False, "version": None, "attrs": [], "error": None}
    try:
        import bcsfe
        result["installed"] = True
        result["version"] = getattr(bcsfe, "__version__", "不明")
        result["attrs"] = [a for a in dir(bcsfe) if not a.startswith("_")]
    except ImportError as e:
        result["error"] = str(e)
    return result


def load_save(data: bytes, country_code: str = "jp"):
    """セーブファイルをロードする"""
    try:
        core = _init_bcsfe()
    except ImportError:
        raise ImportError("bcsfe がインストールされていません。\n`python -m pip install bcsfe` を実行してください")

    # 自動検出
    try:
        save = core.SaveFile(dt=core.Data(data), load=True)
        return save
    except Exception:
        pass

    # 国コードを試す
    errors = []
    for cc_str in [country_code] + [c for c in ["jp", "en", "kr", "tw"] if c != country_code]:
        try:
            cc = core.CountryCode(cc_str)
            save = core.SaveFile(dt=core.Data(data), cc=cc, load=True)
            return save
        except Exception as e:
            errors.append(f"[{cc_str}] {e}")

    raise ValueError(
        "セーブデータの読み込みに失敗しました。\n"
        + "\n".join(f"• {e}" for e in errors)
    )


def load_save_from_transfer(transfer_code: str, confirmation_code: str, country_code: str = "jp"):
    """引き継ぎコード→セーブデータ"""
    core = _init_bcsfe()

    cc = core.CountryCode(country_code)
    gv = core.GameVersion(140300)

    server_handler, result = core.ServerHandler.from_codes(
        transfer_code=transfer_code,
        confirmation_code=confirmation_code,
        cc=cc,
        gv=gv,
        print=False,
        save_backup=False,
    )

    if server_handler is None:
        error_detail = ""
        if result is not None and result.response is not None:
            try:
                body = result.response.content.decode("utf-8")
                error_detail = f"\nサーバー応答: {body[:200]}"
            except Exception:
                error_detail = f"\nHTTP: {result.response.status_code}"
        raise ValueError(f"サーバーへの接続に失敗しました。引き継ぎコードと確認番号を確認してください。{error_detail}")

    save_obj = server_handler.save_file
    data = save_to_bytes(save_obj)
    return save_obj, data


def get_codes_from_save(save_obj) -> tuple:
    """セーブデータ→引き継ぎコード"""
    core = _init_bcsfe()

    server = core.ServerHandler(save_obj, print=False)
    codes = server.get_codes(upload_managed_items=False)

    if codes is None:
        raise ValueError(
            "引き継ぎコードの取得に失敗しました。\n"
            "• インターネット接続を確認してください\n"
            "• セーブデータのアカウントが存在するか確認してください"
        )
    return codes  # (transfer_code, confirmation_code)


def save_to_bytes(save_obj) -> bytes:
    """SaveFile → bytes"""
    try:
        dt = save_obj.to_data()
        return bytes(dt.data)
    except Exception as e:
        raise ValueError(f"セーブデータの書き出しに失敗しました: {e}")


def get_save_info(save_obj) -> dict:
    info = {}
    try:
        gv = getattr(save_obj, "game_version", None)
        if gv:
            info["version_str"] = str(gv.game_version)

        info["inquiry_code"]     = getattr(save_obj, "inquiry_code", None)
        info["transfer_code"]    = getattr(save_obj, "transfer_code", None)
        info["catfood"]          = getattr(save_obj, "catfood", None)
        info["xp"]               = getattr(save_obj, "xp", None)
        info["rare_tickets"]     = getattr(save_obj, "rare_tickets", None)
        info["platinum_tickets"] = getattr(save_obj, "platinum_tickets", None)
        info["legend_tickets"]   = getattr(save_obj, "legend_tickets", None)
        info["np"]               = getattr(save_obj, "np", None)
        info["leadership"]       = getattr(save_obj, "leadership", None)

        cats_container = getattr(save_obj, "cats", None)
        if cats_container:
            cats = getattr(cats_container, "cats", None)
            if cats:
                info["total_cats"]    = len(cats)
                info["unlocked_cats"] = sum(1 for c in cats if c.unlocked)
    except Exception as e:
        info["_error"] = str(e)
    return info
