import streamlit as st

from graph import graph


st.set_page_config(
    page_title="AI Travel Planner",
    page_icon="✈️",
    layout="wide"
)

# Sidebar
st.sidebar.title("Travel Planner AI")

st.sidebar.info(
    """
    Multi-Agent AI System

    Agents Used:

    ✈️ Flight Agent

    🏨 Hotel Agent

    🗺️ Itinerary Agent

    💰 Budget Agent

    📋 Final Agent
    """
)

# Main Title
st.title("✈️ Multi-Agent AI Travel Planner")

st.caption(
    "Built using LangGraph, Groq, Llama 3.3 70B and Streamlit"
)

st.markdown("---")

# User Input
user_query = st.text_area(
    "Enter your travel request",
    placeholder="Example: Plan a 7 day Japan trip under ₹2 lakh"
)

# Generate Button
if st.button("Generate Travel Plan"):

    if not user_query.strip():
        st.warning("Please enter a travel request.")
        st.stop()

    initial_state = {
        "user_query": user_query,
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
        "total_cost": 0
    }

    with st.spinner("Generating travel plan..."):

        result = graph.invoke(initial_state)

    st.success("Travel Plan Generated Successfully!")

    st.markdown("---")

    # Flight Details
    st.subheader("✈️ Flight Details")
    st.write(result["flight_result"])

    st.markdown("---")

    # Hotel Details
    st.subheader("🏨 Hotel Details")
    st.write(result["hotel_result"])

    st.markdown("---")

    # Budget Details
    st.subheader("💰 Budget Details")
    st.write(result["budget"])

    st.markdown("---")

    # Itinerary
    st.subheader("🗺️ Travel Itinerary")
    st.write(result["itinerary"])

    st.markdown("---")

    # Final Plan
    st.subheader("📋 Final Travel Plan")
    st.write(result["final_response"])

    st.markdown("---")

    # Total Cost
    st.metric(
        label="Estimated Total Cost",
        value=f"{'₹' if result.get('currency') == 'INR' else (str(result.get('currency') or '') + ' ')}{result['total_cost']:,}"
    )

    st.markdown("---")

    # Download Button
    st.download_button(
        label="📥 Download Travel Plan",
        data=result["final_response"],
        file_name="travel_plan.txt",
        mime="text/plain"
    )