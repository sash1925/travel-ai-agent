import os
from dataclasses import dataclass
from typing import Any, Optional

import requests


@dataclass
class AmadeusFlightOffer:
    origin_iata: str
    destination_iata: str
    total_price: float
    currency: str
    raw: dict[str, Any]


@dataclass
class AmadeusHotelOffer:
    city_iata: str
    hotel_name: str
    price_per_night: float
    currency: str
    raw: dict[str, Any]


class AmadeusClient:
    def __init__(self) -> None:
        self.client_id = os.getenv("AMADEUS_CLIENT_ID")
        self.client_secret = os.getenv("AMADEUS_CLIENT_SECRET")
        self.hostname = os.getenv("AMADEUS_HOSTNAME", "test")  # test | production

        if self.hostname not in {"test", "production"}:
            self.hostname = "test"

        self.base_url = (
            "https://test.api.amadeus.com" if self.hostname == "test" else "https://api.amadeus.com"
        )

        self._access_token: Optional[str] = None

    def enabled(self) -> bool:
        return bool(self.client_id and self.client_secret)

    def _auth_headers(self) -> dict[str, str]:
        if not self._access_token:
            self._access_token = self._get_access_token()
        return {"Authorization": f"Bearer {self._access_token}"}

    def _get_access_token(self) -> str:
        if not self.enabled():
            raise RuntimeError("Amadeus credentials are missing. Set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET.")

        url = f"{self.base_url}/v1/security/oauth2/token"
        resp = requests.post(
            url,
            data={
                "grant_type": "client_credentials",
                "client_id": self.client_id,
                "client_secret": self.client_secret,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        token = data.get("access_token")
        if not token:
            raise RuntimeError(f"Amadeus auth failed: {data}")
        return token

    def get_city_or_airport_iata(self, keyword: str) -> str:
        url = f"{self.base_url}/v1/reference-data/locations"
        resp = requests.get(
            url,
            headers=self._auth_headers(),
            params={"keyword": keyword, "subType": "CITY,AIRPORT", "page[limit]": 1},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get("data") or []
        if not items:
            raise RuntimeError(f"Could not find IATA code for '{keyword}'.")

        # Prefer city code when available, otherwise airport.
        iata = items[0].get("iataCode")
        if not iata:
            raise RuntimeError(f"Invalid Amadeus locations response for '{keyword}': {items[0]}")
        return iata

    def search_flight_offer(
        self,
        *,
        origin_keyword: str,
        destination_keyword: str,
        departure_date: str,
        adults: int = 1,
    ) -> AmadeusFlightOffer:
        origin_iata = self.get_city_or_airport_iata(origin_keyword)
        destination_iata = self.get_city_or_airport_iata(destination_keyword)

        url = f"{self.base_url}/v2/shopping/flight-offers"
        resp = requests.get(
            url,
            headers=self._auth_headers(),
            params={
                "originLocationCode": origin_iata,
                "destinationLocationCode": destination_iata,
                "departureDate": departure_date,
                "adults": adults,
                "max": 1,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        offers = data.get("data") or []
        if not offers:
            raise RuntimeError(f"No flight offers found for {origin_iata} → {destination_iata} on {departure_date}.")

        price = offers[0].get("price") or {}
        total_str = price.get("total")
        currency = price.get("currency") or "USD"
        if not total_str:
            raise RuntimeError(f"Amadeus flight offer missing price: {offers[0]}")

        return AmadeusFlightOffer(
            origin_iata=origin_iata,
            destination_iata=destination_iata,
            total_price=float(total_str),
            currency=currency,
            raw=offers[0],
        )

    def search_hotel_offer(
        self,
        *,
        city_keyword: str,
        check_in_date: str,
        check_out_date: str,
        adults: int = 2,
    ) -> AmadeusHotelOffer:
        city_iata = self.get_city_or_airport_iata(city_keyword)

        hotels_url = f"{self.base_url}/v1/reference-data/locations/hotels/by-city"
        hotels_resp = requests.get(
            hotels_url,
            headers=self._auth_headers(),
            params={"cityCode": city_iata, "radius": 20, "radiusUnit": "KM", "hotelSource": "ALL"},
            timeout=30,
        )
        hotels_resp.raise_for_status()
        hotels_data = hotels_resp.json()
        hotels = hotels_data.get("data") or []
        if not hotels:
            raise RuntimeError(f"No hotels found for city {city_iata}.")

        hotel_id = hotels[0].get("hotelId")
        hotel_name = (hotels[0].get("name") or "Hotel").strip()
        if not hotel_id:
            raise RuntimeError(f"Amadeus hotel list missing hotelId: {hotels[0]}")

        offers_url = f"{self.base_url}/v3/shopping/hotel-offers"
        offers_resp = requests.get(
            offers_url,
            headers=self._auth_headers(),
            params={
                "hotelIds": hotel_id,
                "checkInDate": check_in_date,
                "checkOutDate": check_out_date,
                "adults": adults,
                "bestRateOnly": True,
            },
            timeout=30,
        )
        offers_resp.raise_for_status()
        offers_data = offers_resp.json()
        offer_items = offers_data.get("data") or []
        if not offer_items:
            raise RuntimeError(f"No hotel offers found for {hotel_name} ({hotel_id}).")

        # Try to read a nightly-ish price. Amadeus gives total; we convert to per-night.
        hotel = offer_items[0].get("hotel") or {}
        offers = offer_items[0].get("offers") or []
        if not offers:
            raise RuntimeError(f"Hotel offers response missing offers: {offer_items[0]}")

        price = (offers[0].get("price") or {})
        total_str = price.get("total")
        currency = price.get("currency") or "USD"
        if not total_str:
            raise RuntimeError(f"Hotel offer missing total price: {offers[0]}")

        # Compute nights from input dates (YYYY-MM-DD), no external deps.
        y1, m1, d1 = (int(x) for x in check_in_date.split("-"))
        y2, m2, d2 = (int(x) for x in check_out_date.split("-"))
        # Very small utility: approximate using datetime without importing heavy libs.
        from datetime import date

        nights = (date(y2, m2, d2) - date(y1, m1, d1)).days
        nights = max(nights, 1)

        total = float(total_str)
        per_night = total / nights

        return AmadeusHotelOffer(
            city_iata=city_iata,
            hotel_name=(hotel.get("name") or hotel_name).strip(),
            price_per_night=per_night,
            currency=currency,
            raw=offer_items[0],
        )

