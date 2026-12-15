"""
Pull NBA MVP voting results (vote points and vote share) for the 2020-21
through 2025-26 seasons from Basketball-Reference, which nba_api does not cover.

Saves data/raw-data/mvp_voting_2020-21_to_2025-26.csv with one row per player
who received MVP votes in a season, with Basketball-Reference's own column names
plus SEASON (e.g. "2025-26").

Basketball-Reference's robots.txt allows /awards/ pages and asks for a 3-second
crawl delay, and its terms limit heavy automated scraping. This script makes one
request per season (6 in total), waits 5 seconds between them, and identifies
itself as a student project. Don't run it in a loop.

Run:
    python technical-details/data-collection/pull_mvp.py
"""

import time
from io import StringIO
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup, Comment

SEASONS = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
PAUSE = 5  # seconds between requests (robots.txt asks for at least 3)
HEADERS = {"User-Agent": "Mozilla/5.0 (DSAN 5000 student project; one request per season)"}

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = PROJECT_ROOT / "data" / "raw-data" / "mvp_voting_2020-21_to_2025-26.csv"


def award_year(season):
    """'2025-26' -> 2026 (Basketball-Reference names award pages by the end year)."""
    return int(season[:4]) + 1


def find_mvp_table(html):
    """Return the <table id="mvp"> element, also checking inside HTML comments."""
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", id="mvp")
    if table is None:
        for c in soup.find_all(string=lambda s: isinstance(s, Comment)):
            if 'id="mvp"' in c:
                table = BeautifulSoup(c, "html.parser").find("table", id="mvp")
                break
    if table is None:
        raise ValueError("no MVP table on the page")
    return table


def parse_mvp_table(table):
    """Turn the MVP table into a DataFrame, using each cell's data-stat as the column name."""
    rows = []
    for tr in table.find("tbody").find_all("tr"):
        if "thead" in (tr.get("class") or []):
            continue  # repeated header rows
        row = {}
        for cell in tr.find_all(["th", "td"]):
            stat = cell.get("data-stat")
            row[stat] = cell.get_text(strip=True)
            if stat == "player":
                link = cell.find("a")
                # Basketball-Reference player id, e.g. "jokicni01"
                row["player_id_bref"] = cell.get("data-append-csv") or (
                    link["href"].rsplit("/", 1)[-1].replace(".html", "") if link else None)
        rows.append(row)
    df = pd.DataFrame(rows)
    for col in df.columns:
        if col in ("player", "player_id_bref", "team_id", "rank"):
            continue
        try:
            df[col] = pd.to_numeric(df[col].replace("", None))
        except (ValueError, TypeError):
            pass  # leave non-numeric columns as text
    return df


def main():
    frames = []
    for i, season in enumerate(SEASONS):
        url = f"https://www.basketball-reference.com/awards/awards_{award_year(season)}.html"
        print(f"{season}: {url}")
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        resp.encoding = "utf-8"  # the page is UTF-8; requests guesses Latin-1 otherwise
        df = parse_mvp_table(find_mvp_table(resp.text))
        df.insert(0, "SEASON", season)
        print(f"  {len(df)} players received votes")
        frames.append(df)
        if i < len(SEASONS) - 1:
            time.sleep(PAUSE)

    out = pd.concat(frames, ignore_index=True)
    out.to_csv(OUT_PATH, index=False)
    print(f"saved {OUT_PATH.relative_to(PROJECT_ROOT)}: {out.shape[0]} rows x {out.shape[1]} columns")


if __name__ == "__main__":
    main()
