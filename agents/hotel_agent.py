from tools.hotel_tool import search_hotels
from datetime import date, timedelta

from llm import llm
from tools.amadeus_tool import AmadeusClient


def hotel_agent(state):

    print("Hotel Agent Running...")

    destination = state.get("destination") or state.get("user_query") or "Unknown"
    days = int(state.get("days") or 7)
    nights = max(days - 1, 1)

    check_in = (date.today() + timedelta(days=30)).isoformat()
    check_out = (date.today() + timedelta(days=30 + nights)).isoformat()

    amadeus = AmadeusClient()
    if amadeus.enabled() and destination != "Unknown":
        try:
            offer = amadeus.search_hotel_offer(
                city_keyword=destination,
                check_in_date=check_in,
                check_out_date=check_out,
                adults=2,
            )

            state["currency"] = offer.currency
            state["hotel_price_per_night"] = int(round(offer.price_per_night))

            state["hotel_result"] = f"""
City: {destination}
Quoted dates: {check_in} → {check_out} ({nights} nights)
Hotel (real-time): {offer.hotel_name}
Price per night (real-time): {offer.currency} {offer.price_per_night:.2f}
City code: {offer.city_iata}
"""
            return state
        except Exception as e:
            state["hotel_result"] = f"Real-time hotel pricing unavailable (Amadeus): {e}\n"

    results = search_hotels(destination)

    try:

        hotels = []

        for hotel in results["results"][:3]:

            hotels.append(
                f"""
Hotel: {hotel['title']}

Source: {hotel['url']}
"""
            )

        state["hotel_result"] += "\n".join(hotels)

    except Exception as e:

        state["hotel_result"] = f"Hotel search failed: {e}"

    # Ensure we never show ₹0 purely due to missing price fields.
    if int(state.get("hotel_price_per_night") or 0) <= 0:
        try:
            estimate_prompt = f"""
Estimate a reasonable hotel cost per night in INR for a mid-range hotel for:
Destination: {destination}

Return ONLY JSON like:
{{"hotel_price_per_night_inr": 5000}}
"""
            resp = llm.invoke(estimate_prompt)
            import json

            data = json.loads(resp.content)
            estimated = int(data.get("hotel_price_per_night_inr") or 0)
            if estimated > 0:
                state["currency"] = "INR"
                state["hotel_price_per_night"] = estimated
                state["hotel_result"] += f"\nEstimated price per night: ₹{estimated}\n"
        except Exception:
            pass

    return state





















# def hotel_agent(state):
#
#     print("Hotel Agent Running...")
#
#     state["hotel_result"] = """
#     Tokyo Grand Hotel
#     Price: ₹5000/night
#     """
#
#     return state