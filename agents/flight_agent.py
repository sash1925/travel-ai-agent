from datetime import date, timedelta

from llm import llm
from tools.amadeus_tool import AmadeusClient
from tools.flight_tool import search_flights


def flight_agent(state):

    print("Flight Agent Running...")

    origin = state.get("origin") or "Unknown"
    destination = state.get("destination") or "Unknown"

    # We do not currently collect trip dates, so use a near-future date for pricing.
    departure_date = (date.today() + timedelta(days=30)).isoformat()

    amadeus = AmadeusClient()

    def _clean(val: object, fallback: str = "Unknown") -> str:
        if val is None:
            return fallback
        s = str(val).strip()
        return s if s else fallback

    if origin != "Unknown" and destination != "Unknown":
        if amadeus.enabled():
            try:
                offer = amadeus.search_flight_offer(
                    origin_keyword=origin,
                    destination_keyword=destination,
                    departure_date=departure_date,
                    adults=1,
                )

                state["currency"] = offer.currency
                state["flight_price"] = int(round(offer.total_price))

                state["flight_result"] = f"""
Route: {origin} → {destination}
Quoted date: {departure_date}
Price (real-time): {offer.currency} {offer.total_price:.2f}
IATA route: {offer.origin_iata} → {offer.destination_iata}
"""
                return state
            except Exception as e:
                # Fall through to the legacy API / estimate.
                state["flight_result"] = f"Real-time flight pricing unavailable (Amadeus): {e}\n"
        else:
            state["flight_result"] = (
                "Real-time flight pricing disabled: missing Amadeus credentials "
                "(set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET).\n"
            )

    # Legacy integration (AviationStack): live flight status, not pricing.
    try:
        data = search_flights()
        flight = (data.get("data") or [])[0]

        airline_obj = flight.get("airline") or {}
        airline = _clean(
            airline_obj.get("name")
            or airline_obj.get("iata")
            or airline_obj.get("icao"),
            fallback="Unknown",
        )

        departure_obj = flight.get("departure") or {}
        departure = _clean(
            departure_obj.get("airport") or departure_obj.get("iata") or departure_obj.get("icao"),
            fallback="Unknown",
        )

        arrival_obj = flight.get("arrival") or {}
        arrival = _clean(arrival_obj.get("airport") or arrival_obj.get("iata") or arrival_obj.get("icao"), fallback="Unknown")

        status = _clean(flight.get("flight_status"), fallback="Unknown")

        prefix = state.get("flight_result") or ""
        state["flight_result"] = f"""{prefix}
Airline: {airline}
From: {departure}
To: {arrival}
Status: {status}

Note: This is live flight status data (not fare/pricing). A price estimate is used for budgeting.
"""
    except Exception as e:
        state["flight_result"] = f"Flight data unavailable: {e}"

    # Ensure we never show ₹0 purely due to missing price fields.
    if int(state.get("flight_price") or 0) <= 0:
        try:
            estimate_prompt = f"""
Estimate a reasonable total round-trip flight cost PER PERSON in INR for:
Origin: {origin}
Destination: {destination}

Return ONLY JSON like:
{{"flight_price_inr": 45000}}
"""
            resp = llm.invoke(estimate_prompt)
            import json

            data = json.loads(resp.content)
            estimated = int(data.get("flight_price_inr") or 0)
            if estimated > 0:
                state["currency"] = "INR"
                state["flight_price"] = estimated
                state["flight_result"] += f"\nEstimated price: ₹{estimated}\n"
        except Exception:
            # Keep flight_price as-is (likely 0) if estimation fails.
            pass

    return state



















# def flight_agent(state):
#
#     print("Flight Agent Running...")
#
#     state["flight_result"] = """
#     Delhi → Tokyo
#     Price: ₹45000
#     """
#
#     return state