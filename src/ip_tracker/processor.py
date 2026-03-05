from __future__ import annotations

import ipaddress
from pathlib import Path
from typing import Iterable

import pandas as pd

from src.ip_tracker.cache import SQLiteIPCache
from src.ip_tracker.geolocation import GeoLookupError, MaxMindCityClient


IP_COLUMN_NAME = "IP address"
CITY_COLUMN_NAME = "City"


class ProcessingError(Exception):
    """Raised when the CSV cannot be enriched successfully."""


class ProcessingStats:
    def __init__(
        self,
        total_rows: int,
        unique_ips: int,
        cache_hits: int,
        api_calls: int,
        invalid_ips: int,
        blank_ips: int,
    ) -> None:
        self.total_rows = total_rows
        self.unique_ips = unique_ips
        self.cache_hits = cache_hits
        self.api_calls = api_calls
        self.invalid_ips = invalid_ips
        self.blank_ips = blank_ips


def validate_input_columns(columns: Iterable[str]) -> str | None:
    if IP_COLUMN_NAME not in columns:
        return f"CSV must contain an `{IP_COLUMN_NAME}` column."
    return None


def build_output_filename(input_path: Path) -> str:
    return f"{input_path.stem}_with_city{input_path.suffix}"


def enrich_dataframe_with_cities(
    dataframe: pd.DataFrame,
    client: MaxMindCityClient,
    cache: SQLiteIPCache,
) -> tuple[pd.DataFrame, ProcessingStats]:
    cache.initialize()

    original_values = dataframe[IP_COLUMN_NAME].tolist()
    cleaned_ips = [_normalize_ip(value) for value in original_values]
    unique_ips = list(dict.fromkeys(ip for ip in cleaned_ips if ip is not None))

    city_by_ip: dict[str, str | None] = {}
    cache_hits = 0
    api_calls = 0

    for ip_address in unique_ips:
        cached = cache.get_city(ip_address)
        if cached is not None:
            city_by_ip[ip_address] = cached.city
            cache_hits += 1
            continue

        try:
            lookup_result = client.lookup_city(ip_address)
        except GeoLookupError as error:
            raise ProcessingError(str(error)) from error

        city_by_ip[ip_address] = lookup_result.city
        cache.upsert_city(
            ip_address=lookup_result.ip_address,
            city=lookup_result.city,
            provider=lookup_result.provider,
        )
        api_calls += 1

    result = dataframe.drop(columns=[CITY_COLUMN_NAME], errors="ignore").copy()
    result[CITY_COLUMN_NAME] = [city_by_ip.get(ip_address) for ip_address in cleaned_ips]

    stats = ProcessingStats(
        total_rows=len(dataframe),
        unique_ips=len(unique_ips),
        cache_hits=cache_hits,
        api_calls=api_calls,
        invalid_ips=sum(1 for value in original_values if _is_invalid_ip(value)),
        blank_ips=sum(1 for value in original_values if _is_blank_ip(value)),
    )
    return result, stats


def _normalize_ip(value: object) -> str | None:
    if _is_blank_ip(value):
        return None

    text = str(value).strip()
    try:
        parsed_ip = ipaddress.ip_address(text)
    except ValueError:
        return None

    return parsed_ip.compressed


def _is_blank_ip(value: object) -> bool:
    if value is None:
        return True
    return str(value).strip() == ""


def _is_invalid_ip(value: object) -> bool:
    if _is_blank_ip(value):
        return False

    try:
        ipaddress.ip_address(str(value).strip())
    except ValueError:
        return True

    return False
