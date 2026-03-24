"""
設定ファイル
.env を作成して環境変数を設定してください
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ===== 必須設定 =====
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN が設定されていません！ .env ファイルを確認してください")

# ===== Bot設定 =====
BOT_PREFIX: str = os.getenv("BOT_PREFIX", "!")

# スラッシュコマンドを同期するサーバーID（空リストでグローバル同期）
# 例: ALLOWED_GUILD_IDS = [123456789, 987654321]
_guild_ids_str = os.getenv("ALLOWED_GUILD_IDS", "")
ALLOWED_GUILD_IDS: list[int] = (
    [int(gid.strip()) for gid in _guild_ids_str.split(",") if gid.strip()]
    if _guild_ids_str
    else []
)

# ===== ファイル設定 =====
# セーブファイルの最大サイズ (bytes) - デフォルト10MB
MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", 10 * 1024 * 1024))

# 一時ファイルの保存ディレクトリ
TEMP_DIR: str = os.getenv("TEMP_DIR", "./temp")
os.makedirs(TEMP_DIR, exist_ok=True)

# ===== セーブデータ設定 =====
# 編集可能なアイテムの最大値
MAX_CAT_FOOD: int = int(os.getenv("MAX_CAT_FOOD", 9_999_999))    # 猫缶
MAX_XP: int = int(os.getenv("MAX_XP", 2_147_483_647))              # XP (int32 max)
MAX_RARE_TICKETS: int = int(os.getenv("MAX_RARE_TICKETS", 9_999))  # レアチケット
MAX_PLATINUM_TICKETS: int = int(os.getenv("MAX_PLATINUM_TICKETS", 9_999))  # プラチナチケット
MAX_NP: int = int(os.getenv("MAX_NP", 9_999))                      # NP (ネコ缶 / ネコビタンポイント)
MAX_LEADERSHIP: int = int(os.getenv("MAX_LEADERSHIP", 9_999))      # リーダーシップ
MAX_CATSEYE: int = int(os.getenv("MAX_CATSEYE", 999))              # ネコの目（各色）
MAX_CATAMIN: int = int(os.getenv("MAX_CATAMIN", 99))               # ネコアミノ（各種）

# ===== 権限設定 =====
# 管理者ロールID (空リストで制限なし)
_admin_roles_str = os.getenv("ADMIN_ROLE_IDS", "")
ADMIN_ROLE_IDS: list[int] = (
    [int(rid.strip()) for rid in _admin_roles_str.split(",") if rid.strip()]
    if _admin_roles_str
    else []
)

# クールダウン設定 (秒)
COOLDOWN_SECONDS: int = int(os.getenv("COOLDOWN_SECONDS", 10))
