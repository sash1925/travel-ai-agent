from typing import TypedDict


class TravelState(TypedDict):
    user_query: str

    origin: str
    destination: str
    days: int

    # Numeric fields used by the budget agent (avoid regex parsing).
    flight_price: int
    hotel_price_per_night: int
    currency: str

    flight_result: str
    hotel_result: str
    itinerary: str
    budget: str
    final_response: str
    total_cost: int
















# from typing import TypedDict
#
#
# class TravelState(TypedDict):
#
#     user_query: str
#
#     flight_result: str
#
#     hotel_result: str
#
#     itinerary: str
#
#     final_response: str