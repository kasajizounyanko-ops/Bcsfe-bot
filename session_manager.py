"""
セーブセッション管理
ユーザーごとのセーブデータを一時的に保持する
"""

import asyncio
import time
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SaveSession:
    """ユーザーのセーブセッション"""
    user_id: int
    save_data: bytes          # 生のセーブファイルデータ
    save_obj: object          # bcsfe の SaveFile オブジェクト
    filename: str             # 元のファイル名
    created_at: float = field(default_factory=time.time)
    modified: bool = False

    @property
    def age_seconds(self) -> float:
        return time.time() - self.created_at

    @property
    def is_expired(self) -> bool:
        # 30分でセッション期限切れ
        return self.age_seconds > 1800


class SessionManager:
    """全ユーザーのセッションを管理するシングルトン"""

    def __init__(self):
        self._sessions: dict[int, SaveSession] = {}
        self._lock = asyncio.Lock()

    async def set(self, session: SaveSession) -> None:
        async with self._lock:
            self._sessions[session.user_id] = session

    async def get(self, user_id: int) -> Optional[SaveSession]:
        async with self._lock:
            session = self._sessions.get(user_id)
            if session and session.is_expired:
                del self._sessions[user_id]
                return None
            return session

    async def delete(self, user_id: int) -> None:
        async with self._lock:
            self._sessions.pop(user_id, None)

    async def cleanup_expired(self) -> int:
        """期限切れセッションを削除し、削除数を返す"""
        async with self._lock:
            expired = [uid for uid, s in self._sessions.items() if s.is_expired]
            for uid in expired:
                del self._sessions[uid]
            return len(expired)

    def count(self) -> int:
        return len(self._sessions)


# グローバルインスタンス
session_manager = SessionManager()
