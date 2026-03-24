"""
BCSFEのAPIを調べるスクリプト
python check_bcsfe.py を実行して結果を貼り付けてください
"""
import sys

print("=" * 60)
print("BCSFE API チェッカー")
print("=" * 60)

# 1. インストール確認
try:
    import bcsfe
    print(f"\n✅ bcsfe インストール済み: {getattr(bcsfe, '__version__', '不明')}")
except ImportError as e:
    print(f"\n❌ bcsfe が見つかりません: {e}")
    sys.exit(1)

# 2. トップレベルの属性
attrs = [a for a in dir(bcsfe) if not a.startswith("_")]
print(f"\n📦 bcsfe の属性:\n  {', '.join(attrs)}")

# 3. core モジュール
try:
    from bcsfe import core
    core_attrs = [a for a in dir(core) if not a.startswith("_")]
    print(f"\n🔧 bcsfe.core の属性:\n  {', '.join(core_attrs)}")

    # SaveFile クラスがあれば詳しく調べる
    if hasattr(core, "SaveFile"):
        sf = core.SaveFile
        sf_attrs = [a for a in dir(sf) if not a.startswith("_")]
        print(f"\n💾 core.SaveFile の属性:\n  {', '.join(sf_attrs)}")

        # コンストラクタのシグネチャ
        import inspect
        try:
            sig = inspect.signature(sf.__init__)
            print(f"\n📝 SaveFile.__init__ のシグネチャ: {sig}")
        except Exception as e:
            print(f"\n  シグネチャ取得失敗: {e}")

        # from_file メソッド
        for method in ["from_file", "from_bytes", "load", "load_file"]:
            fn = getattr(sf, method, None)
            if fn:
                try:
                    sig = inspect.signature(fn)
                    print(f"📝 SaveFile.{method} のシグネチャ: {sig}")
                except Exception:
                    print(f"📝 SaveFile.{method} が存在します")

except Exception as e:
    print(f"\n❌ core のインポート失敗: {e}")

# 4. 他のサブモジュール
for mod_name in ["parse", "loader", "save", "io", "helper"]:
    try:
        import importlib
        mod = importlib.import_module(f"bcsfe.{mod_name}")
        mod_attrs = [a for a in dir(mod) if not a.startswith("_")]
        print(f"\n📂 bcsfe.{mod_name}:\n  {', '.join(mod_attrs[:20])}")
    except Exception:
        pass

print("\n" + "=" * 60)
print("この結果をコピーして貼り付けてください")
print("=" * 60)
