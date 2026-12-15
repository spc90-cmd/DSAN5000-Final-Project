# How many superstars are there in the NBA?

DSAN 5000 final project, Georgetown University, by Sean Clavadetscher.

## Purpose

The project asks how many NBA players are "superstars", using MVP voting as the clearest public verdict on who is elite. It covers every player with at least 400 minutes in the six seasons from 2020-21 to 2025-26 (2,357 player-seasons) and 18 skill indicators chosen from 30 candidates.

- **Unsupervised learning** (PCA, t-SNE, K-Means, DBSCAN, hierarchical clustering) groups players by playing style and checks whether MVP-level players form a group of their own.
- **Supervised learning** (linear and logistic regression, KNN, decision trees, random forests, gradient boosting) predicts each player's MVP vote share, whether they receive any votes, and whether they finish in the top 3.

The findings are written up for a non-technical reader in the report (`report/report.qmd`). The technical pages under `technical-details/` document every step.

## Repository layout

| Path | What it holds |
|---|---|
| `index.qmd` | Landing page: about me, motivation, literature review, references |
| `report/report.qmd` | The non-technical report |
| `technical-details/data-collection/` | Data collection page and the two scripts that pull the data (`pull_nba.py`, `pull_mvp.py`) |
| `technical-details/data-cleaning/` | Cleaning and indicator selection notebook, plus the indicator dictionary (`indicator-dictionary.md`) |
| `technical-details/eda/` | Exploratory data analysis notebook |
| `technical-details/unsupervised-learning/` | Dimensionality reduction and clustering notebook |
| `technical-details/supervised-learning/` | Regression, binary and multiclass classification notebook |
| `technical-details/progress-log.qmd`, `llm-usage-log.qmd` | Project log and record of AI use |
| `assets/` | Bibliography (`references.bib`), citation style and logo |
| `_site/` | The rendered website |
| `build.sh` | Renders the site and uploads it to Georgetown Domains |
| `xtra/` | The course's template example; not part of the site |

## Data

The data is not stored in this repository. Both folders are on Google Drive:
https://drive.google.com/drive/folders/1xAuDtHY9tJH6tFKhRdj6kSWyaakhPMMg

To run the notebooks, download them into the project so the layout is:

```
data/raw-data/        season files, MVP voting file and the nba_stats/ folder
data/processed-data/  files written by the notebooks
```

Player statistics come from the NBA's stats site (through the `nba_api` package) and MVP voting comes from Basketball-Reference.

## How to run the code

1. Install the dependencies (see below).
2. Get the data, either by downloading it from Google Drive (above) or by re-pulling it with the collection scripts. Re-pulling takes a long time because the NBA stats site limits the request rate.
   ```bash
   python technical-details/data-collection/pull_nba.py
   python technical-details/data-collection/pull_mvp.py
   ```
3. Run the notebooks in this order. Each one reads the previous one's output from `data/processed-data/`.
   1. `technical-details/data-collection/main.ipynb`
   2. `technical-details/data-cleaning/main.ipynb`
   3. `technical-details/eda/main.ipynb`
   4. `technical-details/unsupervised-learning/main.ipynb`
   5. `technical-details/supervised-learning/main.ipynb` (takes about 7 minutes because of the model tuning)

   For example:
   ```bash
   jupyter nbconvert --to notebook --execute --inplace technical-details/data-cleaning/main.ipynb
   ```
4. Render the website from the project folder. The output goes to `_site/`.
   ```bash
   quarto render
   ```
5. To publish, run `./build.sh`. It renders the site, then asks before pushing to GitHub and before uploading to Georgetown Domains.

## Dependencies

Tested with Python 3.13 and Quarto 1.9.

| Package | Version used |
|---|---|
| pandas | 3.0.3 |
| numpy | 2.5.0 |
| scikit-learn | 1.10.0 |
| scipy | 1.18.0 |
| matplotlib | 3.10.9 |
| seaborn | 0.13.2 |
| jupyter (nbconvert) | any recent version |
| nba_api, requests, beautifulsoup4 | needed only to re-pull the data |

```bash
pip install pandas numpy scikit-learn scipy matplotlib seaborn jupyter nba_api requests beautifulsoup4
```

## About this repository's history

The planning, data collection and analysis were done from late October 2026, in local notebooks and separate AI chats (see the LLM usage log). The GitHub repository was created on December 14, at the end of the project, so the commit history starts then and doesn't show the earlier work.

## Use of AI

Claude (Anthropic) was used to help draft text and analysis code. Every technical page says so in each section, and `technical-details/llm-usage-log.qmd` describes how AI was used.
