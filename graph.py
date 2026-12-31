from langgraph.graph import StateGraph, START, END

from state import TravelState

from agents.flight_agent import flight_agent
from agents.hotel_agent import hotel_agent
from agents.itinerary_agent import itinerary_agent
from agents.final_agent import final_agent
from agents.budget_agent import budget_agent
from agents.query_parser_agent import query_parser_agent


builder = StateGraph(TravelState)

builder.add_node("query_parser",query_parser_agent)

builder.add_node("flight", flight_agent)

builder.add_node("hotel", hotel_agent)

builder.add_node("itinerary", itinerary_agent)

builder.add_node("budget", budget_agent)

builder.add_node("final", final_agent)



builder.add_edge(START, "query_parser")

builder.add_edge("query_parser", "flight")

builder.add_edge("flight", "hotel")

builder.add_edge("hotel", "itinerary")

builder.add_edge("itinerary", "budget")

builder.add_edge("budget", "final")

builder.add_edge("final", END)

graph = builder.compile()