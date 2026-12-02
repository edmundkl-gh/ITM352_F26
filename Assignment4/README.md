# TFT Match Analysis

This Flask app keeps Riot API calls and match analysis in Python. Its HTML
templates contain the forms and results without custom JavaScript or CSS.

## Run locally

From this folder:

```
python main.py
```

Open `http://127.0.0.1:5000` in your browser. Add your Riot developer key as
`RIOT_API_KEY` in this folder's `.env` file. Keep the key private and do not
commit the `.env` file.

## Match Analytics (Home page)

The home page accepts a Riot ID, region, and number of recent matches. The
`/champion-usage` page uses the Riot ID to resolve a PUUID, gets recent TFT
match IDs from the TFT Match API, fetches each match payload, and calculates
champion usage across all player boards. It reports both board usage
(boards featuring a champion divided by all boards sampled) and match usage
(matches featuring a champion divided by all matches sampled).

After a successful player lookup, the app remembers that Riot ID, region, and
match count for the current browser session. Open `/champion-usage` to calculate
usage for that player without entering the Riot ID again.

## Champion usage

The program resolves the Riot ID to a PUUID, fetches recent match IDs and
payloads, then prints the IDs and champion usage report. Each champion counts
at most once per player board in each match.

## Patch notes archive

Run `python import_patch_notes.py` from this folder to check Riot's TFT Game
Updates archive and add patch articles not already listed in `patchNotes.json`.
The importer saves each article's version, date, title, and Riot source URL;
it does not copy the full article text. Existing notes are preserved. The
patch-notes page's version selector will include newly imported entries.

Run the importer again whenever you want to check for more patches. Riot does
not provide a dedicated patch-notes API, so this scraper may need updates if
the website's page structure changes.