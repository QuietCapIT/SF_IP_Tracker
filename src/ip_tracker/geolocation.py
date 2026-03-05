from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests


class GeoLookupError(Exception):
    """Raised when the geolocation provider cannot return a usable result."""


@dataclass(frozen=True)
class GeoLookupResult:
    ip_address: str
    city: str | None
    provider: str


class MaxMindCityClient:
    provider_name = "maxmind"
    base_url = "https://geoip.maxmind.com/geoip/v2.1/city"

    def __init__(self, account_id: str, license_key: str) -> None:
        self.account_id = account_id
        self.license_key = license_key

    def lookup_city(self, ip_address: str) -> GeoLookupResult:
        try:
            response = requests.get(
                f"{self.base_url}/{ip_address}",
                auth=(self.account_id, self.license_key),
                headers={"Accept": "application/json"},
                timeout=10,
            )
        except requests.RequestException as error:
            raise GeoLookupError(f"MaxMind lookup failed for {ip_address}: {error}") from error

        if response.status_code == 404:
            return GeoLookupResult(
                ip_address=ip_address,
                city=None,
                provider=self.provider_name,
            )

        if not response.ok:
            raise GeoLookupError(
                f"MaxMind lookup failed for {ip_address} with status {response.status_code}."
            )

        payload = response.json()
        city = self._extract_city(payload)

        return GeoLookupResult(
            ip_address=ip_address,
            city=city,
            provider=self.provider_name,
        )

    @staticmethod
    def _extract_city(payload: dict[str, Any]) -> str | None:
        city_names = payload.get("city", {}).get("names", {})
        city = city_names.get("en")
        if isinstance(city, str) and city.strip():
            return city.strip()
        return None
