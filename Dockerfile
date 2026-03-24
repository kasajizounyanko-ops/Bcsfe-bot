FROM python:3.11-slim

WORKDIR /app

# 依存パッケージのインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ソースコードをコピー
COPY . .

# Koyebのヘルスチェック用ポート
EXPOSE 8080

CMD ["python", "bot.py"]
