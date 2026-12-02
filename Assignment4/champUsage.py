# Takes the recent matches and summarizes champion usage across them.

import argparse
from collections import Counter

import requests

from riot_api import (
    get_matches_by_id,
    get_puuid_by_riot_id,
    get_recent_match_ids,
    load_api_key,
)


REGIONS = ("americas", "asia", "europe", "sea")
MAX_MATCHES = 20

# Count boards and matches featuring each champion.
# Counts once per participant board and once per match, even if the payload contains duplicate entries for that champion.
def calculate_champion_usage(matches):
    boards_using_champion = Counter()
    matches_using_champion = Counter()
    total_boards = 0

    for match in matches:
        participants = match.get("info", {}).get("participants", [])
        champions_in_this_match = set()

        for participant in participants:
            total_boards += 1
            champion_ids = {
                unit.get("character_id")
                for unit in participant.get("units", [])
                if unit.get("character_id")
            }
            boards_using_champion.update(champion_ids)
            champions_in_this_match.update(champion_ids)

        matches_using_champion.update(champions_in_this_match)

    match_count = len(matches)
    champions = []
    if match_count and total_boards:
        for champion_id, board_appearances in boards_using_champion.items():
            matches_using = matches_using_champion[champion_id]
            champions.append(
                {
                    "champion": champion_id,
                    "boards_using": board_appearances,
                    "matches_using": matches_using,
                    "average_boards_per_match": round(
                        board_appearances / match_count, 2
                    ),
                    "board_usage_percent": round(
                        board_appearances / total_boards * 100, 1
                    ),
                    "match_usage_percent": round(
                        matches_using / match_count * 100, 1
                    ),
                }
            )
        champions.sort(
            key=lambda row: (
                -row["board_usage_percent"],
                -row["match_usage_percent"],
                row["champion"],
            )
        )

    return {
        "matches_sampled": match_count,
        "boards_sampled": total_boards,
        "champions": champions,
    }


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Calculate TFT champion usage from a player's recent matches."
    )
    parser.add_argument(
        "game_name",
        help="The game name portion of the player's Riot ID.",
    )
    parser.add_argument(
        "tag_line",
        help="The tagline portion of the player's Riot ID, without #.",
    )
    parser.add_argument(
        "--region",
        choices=REGIONS,
        default="americas",
        help="Riot match routing region (default: americas).",
    )
    parser.add_argument(
        "--count",
        type=int,
        choices=range(1, MAX_MATCHES + 1),
        default=10,
        metavar=f"1-{MAX_MATCHES}",
        help=f"Number of recent matches to analyze (default: 10, max: {MAX_MATCHES}).",
    )
    return parser.parse_args()


def main():
    args = parse_arguments()

    try:
        api_key = load_api_key()
        puuid = get_puuid_by_riot_id(
            args.game_name, args.tag_line, args.region, api_key
        )
        match_ids = get_recent_match_ids(
            puuid, args.region, args.count, api_key
        )
        matches = get_matches_by_id(match_ids, args.region, api_key)
    except RuntimeError as error:
        print(error)
        return 1
    except requests.HTTPError as error:
        status = error.response.status_code if error.response is not None else "unknown"
        if status == 403:
            message = "Check that the Riot API key is valid and enabled."
        elif status == 404:
            message = "Check that the Riot ID and region are correct."
        elif status == 429:
            message = "Riot's rate limit was reached. Wait briefly and try again."
        else:
            message = "Check the match IDs and Riot routing region."
        print(f"Riot API request failed (HTTP {status}). {message}")
        return 1
    except requests.RequestException as error:
        print(f"Could not reach the Riot API: {error}")
        return 1

    print(f"Recent matches found: {len(match_ids)}")
    for match_id in match_ids:
        print(f"  {match_id}")

    analysis = calculate_champion_usage(matches)
    if not analysis["champions"]:
        print("No champion usage data was found in the player's recent matches.")
        return 0

    print(
        f"Champion usage across {analysis['matches_sampled']} match(es) "
        f"and {analysis['boards_sampled']} player boards"
    )
    print(
        f"{'Champion':<28} {'Boards':>7} {'Matches':>8} "
        f"{'Avg boards/match':>17} {'Board rate':>12} {'Match rate':>12}"
    )
    print("-" * 90)
    for row in analysis["champions"]:
        print(
            f"{row['champion']:<28} {row['boards_using']:>7} "
            f"{row['matches_using']:>8} "
            f"{row['average_boards_per_match']:>17.2f} "
            f"{row['board_usage_percent']:>11.1f}% "
            f"{row['match_usage_percent']:>11.1f}%"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())