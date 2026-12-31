import json

from llm import llm


def query_parser_agent(state):

    print("Query Parser Agent Running...")

    prompt = f"""
Extract travel information from:

{state["user_query"]}

Return ONLY valid JSON.

Example:

{{
    "origin":"Patna",
    "destination":"Delhi",
    "days":10
}}
"""

    response = llm.invoke(prompt)

    try:

        data = json.loads(response.content)

        state["origin"] = data["origin"]

        state["destination"] = data["destination"]

        state["days"] = data["days"]

    except Exception:

        state["origin"] = "Unknown"

        state["destination"] = "Unknown"

        state["days"] = 7

    return state