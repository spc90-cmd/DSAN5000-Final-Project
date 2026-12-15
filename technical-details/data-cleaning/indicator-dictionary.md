# Indicator dictionary

The 30 candidate skill indicators considered on the [Data cleaning](main.ipynb) page, grouped by skill area. 18 were selected for the analysis; the other 12 are kept in the cleaned data with a `cand_` prefix for robustness checks. Every indicator is a rate or a share, so it describes *how* a player plays rather than *how much*.

Source abbreviations: **Adv** = advanced box score, **Base100** = per-100-possession box score, **BaseTot** = season totals, **Scoring** = scoring breakdown, **Zones** = shot locations, **PT** = player tracking, **Hustle** = hustle stats, **Syn** = Synergy play types, **PtDef** = defended field-goal percentage. `POSS` is the player's own possessions.

## Selected indicators (18)

### Shot creation

| Indicator | Source and formula | Why it is in |
|---|---|---|
| `usg_pct` | Adv USG_PCT | Share of team plays a player ends while on court. The standard measure of offensive load, and the clearest sign of a primary option. |
| `uast_fgm_share` | Scoring PCT_UAST_FGM | Share of made shots that were not assisted. Separates players who create their own shot from finishers who are set up by others. |
| `pullup_fga_100` | PT:PullUpShot PULL_UP_FGA / POSS x 100 | Pull-up attempts per 100 possessions. Direct tracking of shooting off the dribble, the core self-creation skill. |

### Shot profile

| Indicator | Source and formula | Why it is in |
|---|---|---|
| `rim_fga_share` | Zones Restricted Area FGA / zone FGA | Share of attempts in the restricted area. Captures how much of a player's diet is at the rim. |
| `mid_fga_share` | Zones Mid-Range FGA / zone FGA | Share of attempts from mid-range. The shot modern offenses avoid, so it marks a distinct scoring style. Least correlated with the other shot-profile shares. |
| `fg3a_rate` | BaseTot FG3A / FGA | Three-point attempts per field-goal attempt. The main axis of modern shot selection. Kept over catch-and-shoot share (r = 0.87), which is a narrower slice of the same thing. |
| `ft_rate` | BaseTot FTA / FGA | Free-throw attempts per field-goal attempt. Measures drawing contact, a skill the shot-location shares miss. Low correlation with everything else. |

### Playmaking

| Indicator | Source and formula | Why it is in |
|---|---|---|
| `ast_pct` | Adv AST_PCT | Share of teammates' made shots a player assisted while on court. The standard playmaking rate. Kept over potential assists (r = 0.97) because it is the better-known measure and the two are nearly identical. |
| `tov_pct` | Adv TM_TOV_PCT | Turnovers per 100 plays. Ball security, the cost side of playmaking. Almost uncorrelated with the other indicators, so it adds new information. |
| `frontcourt_touches_100` | PT:Possessions FRONT_CT_TOUCHES / POSS x 100 | Front-court touches per 100 possessions. How often the offense runs through a player, separate from how often they shoot (r = 0.58 with usage). |

### Rim attack and interior

| Indicator | Source and formula | Why it is in |
|---|---|---|
| `drives_100` | PT:Drives DRIVES / POSS x 100 | Drives per 100 possessions. Direct tracking of attacking the basket off the dribble. |
| `paint_post_touches_100` | PT:Possessions (PAINT + POST)_TOUCHES / POSS x 100 | Paint plus post touches per 100 possessions. Interior presence, the NBA counterpart of the paper's penalty-area presence. Kept over offensive rebound % (r = 0.86) because it covers the whole interior game, not only putbacks. |

### Defense

| Indicator | Source and formula | Why it is in |
|---|---|---|
| `stl_100` | Base100 STL | Steals per 100 possessions. Perimeter disruption. Kept over deflections (r = 0.88) because it has the longer, cleaner record. |
| `blk_100` | Base100 BLK | Blocks per 100 possessions. Rim protection. Kept over rim shots defended and contests, which correlate with it and with each other (r = 0.87). |
| `dreb_pct` | Adv DREB_PCT | Share of available defensive rebounds a player grabs. Finishing the defensive possession, a different big-man skill from shot blocking (r < 0.75). |

### Activity

| Indicator | Source and formula | Why it is in |
|---|---|---|
| `avg_speed` | PT:SpeedDistance AVG_SPEED | Average speed on court. The only pure movement measure, and nearly independent of everything else. |
| `box_outs_100` | Hustle BOX_OUTS / POSS x 100 | Box-outs per 100 possessions. The physical, off-ball work that rebound totals miss. Kept over screen assists (r = 0.86) and roll/cut frequency because it is less tied to one offensive role. |
| `loose_balls_100` | Hustle LOOSE_BALLS_RECOVERED / POSS x 100 | Loose balls recovered per 100 possessions. Effort plays. Nearly uncorrelated with the other indicators. |

## Candidates not selected (12)

### Shot creation

| Indicator | Source and formula | Why it is out |
|---|---|---|
| `iso_pnr_freq` (column `cand_iso_pnr_freq`) | Syn Isolation + PRBallHandler POSS / all Synergy POSS | r = 0.82 with unassisted share and 0.79 with pull-ups, so it repeats shot creation. Also 0 by construction for the few players with no Synergy rows. |
| `dribbles_per_touch` (column `cand_dribbles_per_touch`) | PT:Possessions AVG_DRIB_PER_TOUCH | r = 0.92 with isolation and P&R frequency, and above 0.8 with unassisted share, drives and potential assists. It mostly measures the same ball-handler role. |

### Shot profile

| Indicator | Source and formula | Why it is out |
|---|---|---|
| `corner3_share` (column `cand_corner3_share`) | Zones (Left + Right Corner 3) FGA / FG3A | it describes where a player shoots threes, not how many, and is undefined for the 48 player-seasons with no three-point attempts. |
| `catch_shoot_fga_share` (column `cand_catch_shoot_fga_share`) | PT:CatchShoot CATCH_SHOOT_FGA / FGA | r = 0.87 with three-point rate. |

### Playmaking

| Indicator | Source and formula | Why it is out |
|---|---|---|
| `potential_ast_100` (column `cand_potential_ast_100`) | PT:Passing POTENTIAL_AST / POSS x 100 | r = 0.97 with assist %. |

### Rim attack and interior

| Indicator | Source and formula | Why it is out |
|---|---|---|
| `roll_cut_putback_freq` (column `cand_roll_cut_putback_freq`) | Syn PRRollman + Cut + OffRebound POSS / all Synergy POSS | r = 0.87 with both offensive rebound % and screen assists, so it repeats interior and activity information. |
| `oreb_pct` (column `cand_oreb_pct`) | Adv OREB_PCT | r = 0.86 with paint and post touches and 0.82 with rim share. It had the higher average correlation with the other selected indicators, so it was the one to go. |

### Defense

| Indicator | Source and formula | Why it is out |
|---|---|---|
| `rim_def_fga_100` (column `cand_rim_def_fga_100`) | PT:Defense DEF_RIM_FGA / POSS x 100 | r = 0.87 with contests and 0.77 with blocks. |
| `deflections_100` (column `cand_deflections_100`) | Hustle DEFLECTIONS / POSS x 100 | r = 0.88 with steals. |
| `contests_100` (column `cand_contests_100`) | Hustle CONTESTED_SHOTS / POSS x 100 | r = 0.87 with rim shots defended and about 0.77 with blocks and box-outs, so it adds little once those are in. |
| `dfg_pct_diff` (column `cand_dfg_pct_diff`) | PtDef PCT_PLUSMINUS | defended FG% vs. expected is very noisy from year to year and is closer to a defensive outcome than a style. |

### Activity

| Indicator | Source and formula | Why it is out |
|---|---|---|
| `screen_assists_100` (column `cand_screen_assists_100`) | Hustle SCREEN_ASSISTS / POSS x 100 | r = 0.86 with box-outs and 0.87 with roll/cut frequency. |
