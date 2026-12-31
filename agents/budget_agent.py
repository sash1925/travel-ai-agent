import re


def budget_agent(state):

    print("Budget Agent Running...")

    flight_text = state.get("flight_result", "")
    hotel_text = state.get("hotel_result", "")

    currency = state.get("currency") or "INR"

    # Prefer structured numeric fields set by agents.
    flight_price = int(state.get("flight_price") or 0)
    hotel_price_per_night = int(state.get("hotel_price_per_night") or 0)

    # Backward-compatible fallback: parse ₹ amounts from free text.
    if flight_price <= 0:
        flight_match = re.search(r"₹\s*(\d+)", flight_text)
        if flight_match:
            flight_price = int(flight_match.group(1))
            currency = "INR"

    if hotel_price_per_night <= 0:
        hotel_match = re.search(r"₹\s*(\d+)", hotel_text)
        if hotel_match:
            hotel_price_per_night = int(hotel_match.group(1))
            currency = "INR"

    days = int(state.get("days") or 7)
    nights = max(days - 1, 1)

    hotel_total = hotel_price_per_night * nights

    food_cost = 14000

    transport_cost = 6000

    total_cost = (
        flight_price
        + hotel_total
        + food_cost
        + transport_cost
    )

    state["total_cost"] = total_cost

    symbol = "₹" if currency == "INR" else f"{currency} "
    state["currency"] = currency
    state["flight_price"] = flight_price
    state["hotel_price_per_night"] = hotel_price_per_night

    state["budget"] = f"""
Flight Cost : {symbol}{flight_price}

Hotel Cost : {symbol}{hotel_total}
({symbol}{hotel_price_per_night} × {nights} nights)

Food Cost : {symbol}{food_cost}

Transport Cost : {symbol}{transport_cost}

Total Estimated Cost : {symbol}{total_cost}
"""

    return state






















# def budget_agent(state):
#
#     print("Budget Agent Running...")
#
#     budget = """
# Flight Cost : ₹45000
#
# Hotel Cost : ₹35000
# (₹5000 × 7 nights)
#
# Food Cost : ₹14000
#
# Transport Cost : ₹6000
#
# Total Estimated Cost : ₹100000
# """
#
#     state["budget"] = budget
#
#     return state