from llm import llm

response = llm.invoke(
    "Tell me a one-line joke."
)

print(response.content)