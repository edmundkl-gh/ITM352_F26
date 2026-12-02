# This is what analyzes match data retrieved from the Riot API for one player.
from datetime import datetime

# Return a placement summary and per-match details for one player.
def analyze_matches(matches, puuid):
    player_matches = []
    for match in matches:
        info = match.get("info", {})
        player = next(
            (
                participant
                for participant in info.get("participants", [])
                if participant.get("puuid") == puuid
            ),
            None,
        )
        if player is None:
            continue

        played_at = info.get("game_datetime")
        player_matches.append(
            {
                "placement": player.get("placement"),
                "level": player.get("level"),
                "round": player.get("last_round"),
                "players_eliminated": player.get("players_eliminated"),
                "played_at": (
                    datetime.fromtimestamp(played_at / 1000).strftime(
                        "%Y-%m-%d %H:%M"
                    )
                    if played_at
                    else "Unknown"
                ),
                "units": [
                    unit.get("character_id")
                    for unit in player.get("units", [])
                    if unit.get("character_id")
                ],
            }
        )

    placements = [
        match["placement"]
        for match in player_matches
        if isinstance(match["placement"], (int, float))
    ]
    summary = None
    if placements:
        summary = {
            "matches": len(placements),
            "average_placement": round(sum(placements) / len(placements), 2),
            "top_four_rate": round(
                sum(placement <= 4 for placement in placements)
                / len(placements)
                * 100,
                1,
            ),
            "first_places": sum(placement == 1 for placement in placements),
        }
    return summary, player_matches
