# This is what communicates with the Riot API for retrieving recent TFT matches.

import os
from pathlib import Path
from urllib.parse import quote

import requests
from dotenv import dotenv_values, load_dotenv


REQUEST_TIMEOUT = 20

# Load the Riot API key from the .env file in this project folder.
def load_api_key():
    env_path = Path(__file__).resolve().with_name(".env")
    load_dotenv(env_path)
    api_key = os.getenv("RIOT_API_KEY") or dotenv_values(env_path).get(
        "RIOT_API_KEY"
    )
    if not api_key:
        raise RuntimeError("RIOT_API_KEY is missing from Assignment4/.env.")
    return api_key

# Helper function to make a GET request to the Riot API with the provided URL, API key, and optional parameters.
# From the Riot API documentation
def _riot_get(url, api_key, params=None):
    response = requests.get(
        url,
        headers={"X-Riot-Token": api_key},
        params=params,
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()

# Resolve a Riot ID to its PUUID using the account endpoint.
# From the Riot API documentation
def get_puuid_by_riot_id(game_name, tag_line, region, api_key):
    base_url = f"https://{region}.api.riotgames.com"
    account = _riot_get(
        f"{base_url}/riot/account/v1/accounts/by-riot-id/"
        f"{quote(game_name, safe='')}/{quote(tag_line, safe='')}",
        api_key,
    )
    return account["puuid"]

# List a player's recent TFT match IDs using their PUUID.
# From the Riot API documentation
def get_recent_match_ids(puuid, region, count, api_key):
    base_url = f"https://{region}.api.riotgames.com"
    return _riot_get(
        f"{base_url}/tft/match/v1/matches/by-puuid/{quote(puuid, safe='')}/ids",
        api_key,
        params={"start": 0, "count": count},
    )

# Fetch TFT match payloads for a collection of match IDs.
# From the Riot API documentation
def get_matches_by_id(match_ids, region, api_key):
    base_url = f"https://{region}.api.riotgames.com"
    return [
        _riot_get(
            f"{base_url}/tft/match/v1/matches/{quote(match_id, safe='')}",
            api_key,
        )
        for match_id in match_ids
    ]

# Resolve a Riot ID and retrieve its recent TFT match payloads.
# From the Riot API documentation
def get_recent_matches(game_name, tag_line, region, count, api_key):
    puuid = get_puuid_by_riot_id(game_name, tag_line, region, api_key)
    match_ids = get_recent_match_ids(puuid, region, count, api_key)
    matches = get_matches_by_id(match_ids, region, api_key)
    return matches, puuid