"""
Pull the player skill indicators in the NBA skill-to-stat map from stats.nba.com
(via nba_api) for the 2020-21 through 2025-26 Regular Seasons.

For each season this saves, to data/raw-data/nba_stats/<season>/:
  * one CSV per endpoint call, with the API's columns left as they are,
    restricted to players with more than 400 total minutes that season;
and to data/raw-data/:
  * nba_skills_merged_<season>.csv: one row per qualifying player, with every
    endpoint's columns side by side, each prefixed by the endpoint's short name.

The only changes made for the merged file are the ones needed to get one row per
player: the two-level shot-zone header is flattened (e.g. "Restricted Area_FGA"),
LeagueDashPtDefend's CLOSE_DEF_PERSON_ID is renamed PLAYER_ID, and Synergy
count columns (POSS, PTS, FGM, FGA, FGMX, GP) are summed across a traded player's
team rows (Synergy's percentage columns are left out of the merged file because
they cannot be summed; they stay in the per-endpoint CSVs). A player with too
few possessions of a play type has no Synergy row, so those cells are empty
(NaN), not 0. No per-100 rates or shares are computed here; that happens during
cleaning.

Run from anywhere:
    python technical-details/data-collection/pull_nba.py            # all seasons
    python technical-details/data-collection/pull_nba.py 2025-26    # one season

stats.nba.com blocks most cloud IPs, so run this on a home/university network.
"""

import sys
import time
from pathlib import Path

import pandas as pd
from nba_api.stats.endpoints import (
    leaguedashplayershotlocations,
    leaguedashplayerstats,
    leaguedashptdefend,
    leaguedashptstats,
    leaguehustlestatsplayer,
    synergyplaytypes,
)

SEASONS = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
SEASON_TYPE = "Regular Season"
MIN_MINUTES = 400  # keep players with MORE than this many total minutes
PAUSE = 1.5        # seconds between calls, so stats.nba.com doesn't throttle us
TIMEOUT = 60

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw-data"

PT_TYPES = ["Drives", "Passing", "Possessions", "CatchShoot", "PullUpShot",
            "Defense", "Rebounding", "SpeedDistance"]
# All 11 offensive Synergy play types, so play-type frequency can be computed
# as POSS_playtype / sum(POSS over all offensive play types) during cleaning.
SYNERGY_TYPES = ["Isolation", "Transition", "PRBallHandler", "PRRollman",
                 "Postup", "Spotup", "Handoff", "Cut", "OffScreen",
                 "OffRebound", "Misc"]
SYNERGY_SUM_COLS = ["GP", "POSS", "PTS", "FGM", "FGA", "FGMX"]

# Columns that describe the player, not a stat; kept once in the merged file.
ID_COLS = {"PLAYER_ID", "PLAYER_NAME", "NICKNAME", "TEAM_ID", "TEAM_ABBREVIATION",
           "TEAM_NAME", "AGE", "SEASON_ID", "PLAYER_LAST_TEAM_ID",
           "PLAYER_LAST_TEAM_ABBREVIATION", "PLAYER_POSITION", "CLOSE_DEF_PERSON_ID",
           "PLAY_TYPE", "TYPE_GROUPING"}


def call(endpoint_cls, label, **params):
    """Call an nba_api endpoint with retries; return its first DataFrame."""
    for attempt in range(1, 5):
        try:
            df = endpoint_cls(**params, season_type_all_star=SEASON_TYPE,
                              timeout=TIMEOUT).get_data_frames()[0]
            time.sleep(PAUSE)
            return df
        except Exception as exc:  # network errors, timeouts, JSON decode errors
            wait = PAUSE * 2 ** attempt
            print(f"    {label}: attempt {attempt} failed ({exc!r}); retrying in {wait:.0f}s")
            time.sleep(wait)
    raise RuntimeError(f"{label} failed after 4 attempts")


def flatten_zone_columns(df):
    """('Restricted Area', 'FGA') -> 'Restricted Area_FGA'; ('', 'PLAYER_ID') -> 'PLAYER_ID'."""
    df = df.copy()
    df.columns = [b if not a else f"{a}_{b}" for a, b in df.columns]
    return df


def combine_ptdef_rows(df):
    """
    LeagueDashPtDefend sometimes splits a traded player into one row per listed
    position (e.g. Mikal Bridges 2022-23: 'F' with PHX, 'G-F' with BKN). Combine
    them into one row: counts are summed, D_FG_PCT is recomputed from the sums,
    NORMAL_FG_PCT is weighted by D_FGA, and PCT_PLUSMINUS = D_FG_PCT - NORMAL_FG_PCT.
    """
    dup = df["PLAYER_ID"].duplicated(keep=False)
    rows = []
    for pid, g in df[dup].groupby("PLAYER_ID"):
        row = g.iloc[0].copy()
        for c in ["GP", "G", "D_FGM", "D_FGA"]:
            row[c] = g[c].sum()
        row["D_FG_PCT"] = round(row["D_FGM"] / row["D_FGA"], 3)
        row["NORMAL_FG_PCT"] = round((g["NORMAL_FG_PCT"] * g["D_FGA"]).sum() / row["D_FGA"], 3)
        row["PCT_PLUSMINUS"] = round(row["D_FG_PCT"] - row["NORMAL_FG_PCT"], 3)
        row["PLAYER_POSITION"] = "/".join(g["PLAYER_POSITION"].astype(str).unique())
        rows.append(row)
        print(f"    PtDef: combined {len(g)} rows for {row['PLAYER_NAME']}")
    return pd.concat([df[~dup], pd.DataFrame(rows)], ignore_index=True)


def pull_season(season):
    print(f"\n=== {season} ===")
    out_dir = RAW_DIR / "nba_stats" / season
    out_dir.mkdir(parents=True, exist_ok=True)

    # --- 1. Totals first: defines the >400-minute player set -----------------
    print("  BaseTot")
    base_tot = call(leaguedashplayerstats.LeagueDashPlayerStats, "BaseTot", season=season,
                    measure_type_detailed_defense="Base", per_mode_detailed="Totals")
    keep_ids = set(base_tot.loc[base_tot["MIN"] > MIN_MINUTES, "PLAYER_ID"])
    print(f"    {len(keep_ids)} of {len(base_tot)} players have more than {MIN_MINUTES} minutes")

    frames = {"BaseTot": base_tot}  # short name -> raw DataFrame

    # --- 2. Other LeagueDashPlayerStats measure types ------------------------
    for short, measure, per_mode in [("Base100", "Base", "Per100Possessions"),
                                     ("Adv", "Advanced", "Totals"),
                                     ("Scoring", "Scoring", "Totals")]:
        print(f"  {short}")
        frames[short] = call(leaguedashplayerstats.LeagueDashPlayerStats, short, season=season,
                             measure_type_detailed_defense=measure, per_mode_detailed=per_mode)

    # --- 3. Shot zones -------------------------------------------------------
    print("  Zones")
    frames["Zones"] = flatten_zone_columns(call(
        leaguedashplayershotlocations.LeagueDashPlayerShotLocations, "Zones", season=season,
        distance_range="By Zone", per_mode_detailed="Totals"))

    # --- 4. Player tracking --------------------------------------------------
    for pt in PT_TYPES:
        print(f"  PT_{pt}")
        frames[f"PT_{pt}"] = call(leaguedashptstats.LeagueDashPtStats, f"PT_{pt}", season=season,
                                  player_or_team="Player", per_mode_simple="Totals",
                                  pt_measure_type=pt)

    # --- 5. Synergy offensive play types ------------------------------------
    for play in SYNERGY_TYPES:
        print(f"  Syn_{play}")
        frames[f"Syn_{play}"] = call(synergyplaytypes.SynergyPlayTypes, f"Syn_{play}", season=season,
                                     player_or_team_abbreviation="P",
                                     type_grouping_nullable="offensive",
                                     play_type_nullable=play, per_mode_simple="Totals")

    # --- 6. Hustle and defended FG% -----------------------------------------
    print("  Hustle")
    frames["Hustle"] = call(leaguehustlestatsplayer.LeagueHustleStatsPlayer, "Hustle",
                            season=season, per_mode_time="Totals")
    print("  PtDef")
    frames["PtDef"] = call(leaguedashptdefend.LeagueDashPtDefend, "PtDef", season=season,
                           defense_category="Overall", per_mode_simple="Totals")

    # --- Save per-endpoint raw CSVs (filtered to qualifying players) ---------
    for short, df in frames.items():
        id_col = "CLOSE_DEF_PERSON_ID" if short == "PtDef" else "PLAYER_ID"
        filtered = df[df[id_col].isin(keep_ids)]
        filtered.to_csv(out_dir / f"{short}.csv", index=False)

    # --- Build the merged one-row-per-player file ---------------------------
    merged = (base_tot[base_tot["PLAYER_ID"].isin(keep_ids)]
              [["PLAYER_ID", "PLAYER_NAME", "TEAM_ABBREVIATION", "AGE"]]
              .copy())
    merged.insert(0, "SEASON", season)

    for short, df in frames.items():
        df = df.rename(columns={"CLOSE_DEF_PERSON_ID": "PLAYER_ID"})
        df = df[df["PLAYER_ID"].isin(keep_ids)]
        if short.startswith("Syn_"):
            cols = [c for c in SYNERGY_SUM_COLS if c in df.columns]
            df = df.groupby("PLAYER_ID", as_index=False)[cols].sum()
        else:
            if short == "PtDef" and df["PLAYER_ID"].duplicated().any():
                df = combine_ptdef_rows(df)
            if df["PLAYER_ID"].duplicated().any():
                raise ValueError(f"{season} {short}: more than one row per player")
            df = df[["PLAYER_ID"] + [c for c in df.columns if c not in ID_COLS]]
        df = df.rename(columns={c: f"{short}_{c}" for c in df.columns if c != "PLAYER_ID"})
        merged = merged.merge(df, on="PLAYER_ID", how="left")

    assert len(merged) == len(keep_ids), "merge changed the number of players"
    merged_path = RAW_DIR / f"nba_skills_merged_{season}.csv"
    merged.to_csv(merged_path, index=False)
    print(f"  saved {len(frames)} endpoint CSVs to {out_dir.relative_to(PROJECT_ROOT)}")
    print(f"  saved {merged_path.relative_to(PROJECT_ROOT)}: {merged.shape[0]} players x {merged.shape[1]} columns")


if __name__ == "__main__":
    seasons = sys.argv[1:] or SEASONS
    for s in seasons:
        pull_season(s)
