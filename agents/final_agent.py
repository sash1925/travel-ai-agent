def final_agent(state):

    print("Final Agent Running...")

    final_response = f"""
=================================

TRAVEL PLAN

=================================

FLIGHT DETAILS

{state["flight_result"]}

HOTEL DETAILS

{state["hotel_result"]}

BUDGET DETAILS

{state["budget"]}

ITINERARY

{state["itinerary"]}

=================================
"""

    state["final_response"] = final_response

    return state