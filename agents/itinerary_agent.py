from llm import llm


def itinerary_agent(state):

    print("Itinerary Agent Running...")

    user_query = state["user_query"]

    flight = state["flight_result"]

    hotel = state["hotel_result"]
    days = state.get("days") or 7

    prompt = f"""
You are an expert travel planner.

User Request:
{user_query}

Flight Details:
{flight}

Hotel Details:
{hotel}

Create a detailed {days}-day travel itinerary.

Include:

- Day-wise plan
- Attractions
- Food suggestions
- Travel tips

Keep it well formatted.
"""

    response = llm.invoke(prompt)

    state["itinerary"] = response.content

    return state






















# def itinerary_agent(state):
#
#     print("Itinerary Agent Running...")
#
#     flight = state["flight_result"]
#     hotel = state["hotel_result"]
#
#     itinerary = f"""
# 7-Day Japan Trip
#
# Flight:
# {flight}
#
# Hotel:
# {hotel}
#
# Day 1:
# Arrive in Tokyo
#
# Day 2:
# Visit Tokyo Tower
#
# Day 3:
# Visit Shibuya
#
# Day 4:
# Mount Fuji
#
# Day 5:
# Kyoto Tour
#
# Day 6:
# Shopping
#
# Day 7:
# Return Home
# """
#
#     state["itinerary"] = itinerary
#
#     return state