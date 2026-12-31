import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("AVIATIONSTACK_API_KEY")


def search_flights():

    url = "http://api.aviationstack.com/v1/flights"
    params = {
        "access_key": API_KEY,
        "limit": 5
    }

    response = requests.get(
        url,
        params=params
    )

    data = response.json()

    return data