import json
import os
import re
import tempfile
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests


ARCHIVE_URL = (
    "https://teamfighttactics.leagueoflegends.com/"
    "en-us/news/game-updates/"
)
SITE_HOST = "teamfighttactics.leagueoflegends.com"
PATCH_PATH_PATTERN = re.compile(
    r"^/en-us/news/game-updates/"
    r"teamfight-tactics-patch-(\d+(?:-\d+)+)/?$"
)
REQUEST_TIMEOUT = 20
PATCH_NOTES_PATH = Path(__file__).with_name("patchNotes.json")


class RiotPageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.json_scripts = []
        self._script_parts = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])
        elif (
            tag == "script"
            and attributes.get("type") == "application/ld+json"
        ):
            self._script_parts = []

    def handle_data(self, data):
        if self._script_parts is not None:
            self._script_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._script_parts is not None:
            self.json_scripts.append("".join(self._script_parts))
            self._script_parts = None


def _article_nodes(data):
    if isinstance(data, list):
        for item in data:
            yield from _article_nodes(item)
    elif isinstance(data, dict):
        graph = data.get("@graph")
        if graph:
            yield from _article_nodes(graph)
        else:
            yield data


def discover_patch_urls(archive_html):
    parser = RiotPageParser()
    parser.feed(archive_html)

    patch_urls = {}
    for href in parser.links:
        url = urljoin(ARCHIVE_URL, href)
        parsed_url = urlsplit(url)
        match = PATCH_PATH_PATTERN.fullmatch(parsed_url.path)
        if parsed_url.hostname != SITE_HOST or not match:
            continue

        slug_version = match.group(1).replace("-", ".")
        patch_urls[slug_version] = url

    return patch_urls


def parse_patch_metadata(article_html, source_url):
    parser = RiotPageParser()
    parser.feed(article_html)

    for script in parser.json_scripts:
        try:
            structured_data = json.loads(script)
        except json.JSONDecodeError:
            continue

        for article in _article_nodes(structured_data):
            version = article.get("version")
            title = article.get("headline")
            published = article.get("datePublished")
            if not version or not title or not published:
                continue

            try:
                date = datetime.fromisoformat(
                    published.replace("Z", "+00:00")
                ).date().isoformat()
            except ValueError:
                continue

            return {
                "version": str(version),
                "date": date,
                "title": title,
                "notes": [],
                "source_url": source_url,
            }

    raise ValueError(
        f"Could not find patch metadata in Riot article: {source_url}"
    )


def _load_patch_file(path):
    with path.open("r", encoding="utf-8") as file:
        patches = json.load(file)
    if not isinstance(patches, list):
        raise ValueError(f"{path.name} must contain a JSON list.")
    if any(not isinstance(patch, dict) for patch in patches):
        raise ValueError(f"Every entry in {path.name} must be an object.")
    return patches


def _save_patch_file(path, patches):
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_path = Path(file.name)
            json.dump(patches, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temp_path, path)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()


def import_patch_notes(path=PATCH_NOTES_PATH):
    with requests.Session() as client:
        client.headers.update(
            {"User-Agent": "ITM352 TFT patch notes importer"}
        )
        archive_response = client.get(
            ARCHIVE_URL, timeout=REQUEST_TIMEOUT
        )
        archive_response.raise_for_status()
        patch_urls = discover_patch_urls(archive_response.text)
        if not patch_urls:
            raise ValueError(
                "No TFT patch articles were found in Riot's update archive."
            )

        patches = _load_patch_file(path)
        known_versions = {
            str(patch["version"])
            for patch in patches
            if "version" in patch
        }
        added = []

        for version, url in patch_urls.items():
            if version in known_versions:
                continue

            response = client.get(url, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            patch = parse_patch_metadata(response.text, url)
            if patch["version"] in known_versions:
                continue

            patches.append(patch)
            known_versions.add(patch["version"])
            added.append(patch)

    if added:
        patches.sort(key=lambda patch: patch.get("date", ""), reverse=True)
        _save_patch_file(path, patches)

    return added


def main():
    try:
        added = import_patch_notes()
    except (OSError, requests.RequestException, ValueError) as error:
        raise SystemExit(f"Patch import failed: {error}") from error

    if not added:
        print("No new TFT patch articles found.")
        return

    for patch in added:
        print(f"Added patch {patch['version']}: {patch['title']}")
    print(f"Updated {PATCH_NOTES_PATH.name} with {len(added)} new patch(es).")


if __name__ == "__main__":
    main()
