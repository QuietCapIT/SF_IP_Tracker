from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class CachedLocation:
    ip_address: str
    city: str | None
    provider: str
    last_checked_at: str


class SQLiteIPCache:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS ip_city_cache (
                    ip_address TEXT PRIMARY KEY,
                    city TEXT,
                    provider TEXT NOT NULL,
                    last_checked_at TEXT NOT NULL
                )
                """
            )

    def get_city(self, ip_address: str) -> CachedLocation | None:
        with sqlite3.connect(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT ip_address, city, provider, last_checked_at
                FROM ip_city_cache
                WHERE ip_address = ?
                """,
                (ip_address,),
            ).fetchone()

        if row is None:
            return None

        return CachedLocation(
            ip_address=row[0],
            city=row[1],
            provider=row[2],
            last_checked_at=row[3],
        )

    def upsert_city(self, ip_address: str, city: str | None, provider: str) -> None:
        checked_at = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                """
                INSERT INTO ip_city_cache (ip_address, city, provider, last_checked_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(ip_address) DO UPDATE SET
                    city = excluded.city,
                    provider = excluded.provider,
                    last_checked_at = excluded.last_checked_at
                """,
                (ip_address, city, provider, checked_at),
            )
