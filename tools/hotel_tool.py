import os
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

client = TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY")
)


def search_hotels(destination):

    response = client.search(
        query=f"best hotels in {destination}",
        max_results=5
    )

    return response