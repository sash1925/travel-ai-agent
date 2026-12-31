from agents.query_parser_agent import query_parser_agent

state = {
    "user_query": "Plan 10 day trip from Patna to Delhi"
}

result = query_parser_agent(state)

print(result)