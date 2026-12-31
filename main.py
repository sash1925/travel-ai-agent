from graph import graph


initial_state = {
    "user_query": "Plan my Japan trip",
    "origin": "",
    "destination": "",
    "days": 0,
    "flight_price": 0,
    "hotel_price_per_night": 0,
    "currency": "INR",
    "flight_result": "",
    "hotel_result": "",
    "itinerary": "",
    "budget": "",
    "final_response": "",
    "total_cost": 0,
}


result = graph.invoke(initial_state)

print(result["final_response"])



























# from agents.flight_agent import flight_agent
# from agents.hotel_agent import hotel_agent
# from agents.itinerary_agent import itinerary_agent
#
# state = {
#     "user_query": "Plan my Japan trip",
#     "flight_result": "",
#     "hotel_result": "",
#     "itinerary": "",
#     "final_response": ""
# }
#
#
# state = flight_agent(state)
#
# state = hotel_agent(state)
#
# state = itinerary_agent(state)
#
# print(state["itinerary"])
#
#






