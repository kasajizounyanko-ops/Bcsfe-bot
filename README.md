# 🐱 BCSFE Discord Bot

にゃんこ大戦争のセーブファイルを Discord Bot で編集できるツールです。  
[BCSFE-Python](https://github.com/fieryhenry/BCSFE-Python) をバックエンドに使用しています。

---

## 📋 機能一覧

| コマンド | 説明 |
|---|---|
| `/upload` | セーブファイルをアップロードして編集開始 |
| `/status` | 現在のセーブデータの情報を表示 |
| `/download` | 編集済みセーブファイルをダウンロード |
| `/clear_session` | セッションをクリア |
| `/edit_cat_food` | 🐱 にゃんこ石を編集 |
| `/edit_xp` | ⭐ XPを編集 |
| `/edit_rare_tickets` | 🎫 レアチケットを編集 |
| `/edit_platinum_tickets` | 💎 プラチナチケットを編集 |
| `/edit_np` | 🔮 NPを編集 |
| `/edit_leadership` | 👑 リーダーシップを編集 |
| `/max_items` | 🚀 主要アイテムを全て最大化 |
| `/unlock_cat` | 指定した猫を解放 |
| `/set_cat_level` | 猫のレベルを設定 |
| `/unlock_all_cats` | 全猫を解放 |
| `/max_cat_levels` | 全猫をLv.30に |
| `/help` | コマンド一覧を表示 |
| `/enemy_guide unlock` | 👾 全敵図鑑を解放 |
| `/enemy_guide clear` | 👾 全敵図鑑をリセット |
| `/enemy_guide status` | 👾 敵図鑑の解放状況を確認 |
| `/storage view` | 🎒 ストレージの中身を確認 |
| `/storage clear` | 🎒 ストレージを全てクリア |
| `/admin_status` | 🔧 [管理者] Botのステータス確認 |
| `/admin_clear_sessions` | 🔧 [管理者] 全セッションをクリア |

---

## 🚀 セットアップ方法

### 必要なもの
- Python 3.10 以上
- Discord Bot Token（[Discord Developer Portal](https://discord.com/developers/applications) で取得）

### 1. インストール

```bash
# リポジトリをクローン または ファイルを配置
cd bcsfe-bot

# 仮想環境を作成（推奨）
python -m venv venv
source venv/bin/activate      # Linux/Mac
venv\Scripts\activate         # Windows

# 依存パッケージをインストール
pip install -r requirements.txt
```

### 2. 設定ファイルの作成

```bash
# env.example を .env にコピー
cp env.example .env

# .env を編集してBOT_TOKENを設定
nano .env
```

`.env` の最低限の設定:
```env
BOT_TOKEN=あなたのBotトークン
```

### 3. Discord Developer Portal の設定

1. [Discord Developer Portal](https://discord.com/developers/applications) でアプリを作成
2. **Bot** タブ → **MESSAGE CONTENT INTENT** を有効化
3. **OAuth2** → **URL Generator** で以下の権限を選択:
   - Scopes: `bot`, `applications.commands`
   - Bot Permissions: `Send Messages`, `Use Slash Commands`, `Attach Files`
4. 生成されたURLでBotをサーバーに招待

### 4. 起動

```bash
python bot.py
```

---

## 📖 使い方

### 基本的な流れ

```
1. /upload → セーブファイルをアップロード
2. /edit_cat_food 9999999 → にゃんこ石を設定
3. /edit_xp 99999999 → XPを設定
4. /download → 編集済みファイルをダウンロード
5. ダウンロードしたファイルをゲームのフォルダに配置
```

### セーブファイルの場所

**Android:**
```
/data/data/jp.co.ponos.battlecats/files/SAVE_DATA
```
※ root権限またはバックアップアプリ（Titanium Backup等）が必要

**iOS:**
```
iTunes / Finder のバックアップから取得
```

---

## ⚠️ 注意事項

> **重要**: セーブデータの編集はゲームの利用規約に違反する可能性があります。
> BANリスクがあります。**自己責任**でご利用ください。
> 必ず元のセーブファイルのバックアップを保管してください。

---

## 🗂️ ファイル構成

```
bcsfe-bot/
├── bot.py              # メインエントリーポイント
├── config.py           # 設定管理
├── session_manager.py  # ユーザーセッション管理
├── bcsfe_helper.py     # BCSFE ラッパー関数
├── requirements.txt    # 依存パッケージ
├── env.example         # 環境変数テンプレート
└── cogs/
    ├── __init__.py
    ├── save_editor.py  # アップロード/ダウンロード
    ├── items_editor.py # アイテム編集
    ├── cats_editor.py  # 猫編集
    └── admin.py        # 管理者コマンド
```

---

## 🛠️ トラブルシューティング

### `bcsfe がインストールされていません` というエラーが出る

```bash
pip install bcsfe
```

### スラッシュコマンドが表示されない

- `ALLOWED_GUILD_IDS` にサーバーIDを設定すると即座に反映されます
- グローバル同期の場合は最大1時間かかります
- Botを一度サーバーから追い出して再招待してみてください

### セーブファイルの解析に失敗する

- 正しい BATTLE_CATS のセーブファイル（`SAVE_DATA`）か確認してください
- バージョンが古い BCSFE では対応していないバージョンのセーブは読めないことがあります
- `pip install --upgrade bcsfe` でBCSFEを最新版にアップデートしてください

---

## 📝 ライセンス

このBotは MIT ライセンスの下で公開されています。  
BCSFE-Python のライセンスに従ってご使用ください。
