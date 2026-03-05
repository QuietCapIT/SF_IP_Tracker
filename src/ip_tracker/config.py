from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    maxmind_account_id: str | None
    maxmind_license_key: str | None
    cache_db_path: Path

    @property
    def has_maxmind_credentials(self) -> bool:
        return bool(self.maxmind_account_id and self.maxmind_license_key)

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            maxmind_account_id=os.getenv("MAXMIND_ACCOUNT_ID"),
            maxmind_license_key=os.getenv("MAXMIND_LICENSE_KEY"),
            cache_db_path=Path(os.getenv("CACHE_DB_PATH", "data/ip_cache.sqlite")),
        )
