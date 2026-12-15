# DSAN 5000 Project Plan: Can We Predict the Outcome of an NBA Game?

This file turns the generic course instructions (in `instructions/` and each `technical-details/*/instructions.qmd`) into a concrete plan for one question: **can you predict the outcome of an NBA game?** Each section below names the course requirement first, then says how this project meets it.

> Note: Like the course's own instruction pages, this file is a working guide. Remove it from the rendered site before you submit.

---

## 1. Framing and Research Questions

**Course requirement:** One broad data science question, broken into **at least 5 sub-questions**, shown on the landing page (`index.qmd`). Don't pick a Kaggle topic. Frame the project as an academic paper, an industry project, or a data story.

**Suggested framing:** A *data story* (think FiveThirtyEight-style sports analytics). It reads well for a non-technical audience and still supports a rigorous technical section.

**Main question:** *Using only information available before tip-off, how accurately can we predict the winner and the margin of an NBA game?*

**Sub-questions (pick 5 or more and refine them as you go):**

1. How large is home-court advantage, and has it shrunk in recent seasons?
2. Which pre-game team statistics (Dean Oliver's "Four Factors": eFG%, TOV%, ORB%, FT rate) predict wins best?
3. Does rest matter? How do back-to-backs and days of rest affect win probability and margin?
4. How much does recent form (last 5 or 10 games) add beyond season-long averages?
5. Can we predict the **point differential** (regression), not just the winner?
6. Are some games inherently unpredictable? Do close games behave differently from blowouts?
7. Do teams fall into natural "playing style" clusters, and do style matchups affect outcomes?
8. How does our model compare with simple baselines like "always pick the home team" and "pick the team with the better record," and with published benchmarks like Elo?

---

## 2. Literature Review (Landing Page)

**Course requirement:** Start with a literature review. Cite **at least 3 academic publications per group member**, using in-text BibTeX citations stored in `assets/references.bib`.

**Where to look:** Google Scholar, arXiv, the *Journal of Quantitative Analysis in Sports*, and the MIT Sloan Sports Analytics Conference papers.

**Search terms:** `NBA game outcome prediction machine learning`, `basketball win probability model`, `four factors basketball`, `home court advantage NBA COVID`, `Elo rating NBA`.

**Starting points (check each one before citing it):**

- Dean Oliver, *Basketball on Paper* (2004). The source of the Four Factors framework.
- Loeffelholz, Bednar & Bauer (2009), "Predicting NBA Games Using Neural Networks," *Journal of Quantitative Analysis in Sports*.
- FiveThirtyEight's NBA Elo and RAPTOR methodology pages. These are good benchmarks, but they're grey literature, so pair them with peer-reviewed papers.
- Studies of home advantage during the 2020 "bubble" season, when there were no fans. These make a natural tie-in to sub-question 1.

**What to pull from the literature:** Typical published game-prediction accuracy for the NBA lands in roughly the 65–70% range. Use that as your benchmark when you discuss results (see Section 8).

**BibTeX example** (`assets/references.bib`):

```bibtex
@book{oliver2004basketball,
  title     = {Basketball on Paper: Rules and Tools for Performance Analysis},
  author    = {Oliver, Dean},
  year      = {2004},
  publisher = {Potomac Books}
}
```

Cite it in a `.qmd` file with `[@oliver2004basketball]`.

---

## 3. Data Collection (`technical-details/data-collection/main.ipynb`)

**Course requirements:**

- Use **at least one API**.
- Save raw data to `data/raw-data/` and keep that folder out of GitHub.
- Have at least one **regression**, one **binary**, and one **multiclass** target.
- Prefer tabular or text data, and avoid time-series formats.
- Document sources, methods, structure, and links so the work can be reproduced.

### Data sources

| Source | Type | What it gives you |
|---|---|---|
| `nba_api` Python package (wraps stats.nba.com) | **API (meets the requirement)** | Game logs, team box scores, advanced stats |
| balldontlie API (optional second API) | API (needs a free key) | Games and scores, useful for cross-checking |
| Basketball-Reference (optional) | Web scraping with `BeautifulSoup` | Schedules and advanced team stats. Follow their scraping rate limits. |

### Collection plan

1. Pull every regular-season game for about 8–10 seasons (for example, 2015-16 through 2025-26). That's roughly 1,230 games per season, or about 10,000+ games in total.
2. Save one raw CSV per season to `data/raw-data/`, and leave those files untouched.

**Example code.** This loop calls the `LeagueGameFinder` endpoint once per season. The endpoint returns one row per team per game, so each game shows up twice: once for the home team and once for the away team. The `time.sleep` pause is there because stats.nba.com throttles rapid requests.

```python
import time
import pandas as pd
from nba_api.stats.endpoints import leaguegamefinder

seasons = [f"{y}-{str(y + 1)[-2:]}" for y in range(2015, 2026)]  # e.g. "2015-16"

for season in seasons:
    finder = leaguegamefinder.LeagueGameFinder(
        season_nullable=season,
        league_id_nullable="00",                 # "00" = NBA
        season_type_nullable="Regular Season",
    )
    df = finder.get_data_frames()[0]
    df.to_csv(f"../../data/raw-data/games_{season}.csv", index=False)
    time.sleep(1.5)  # pause so stats.nba.com doesn't block the requests
```

### Your three required targets

All three come from the same game table, so one dataset covers every requirement.

| Target type | Variable | Definition |
|---|---|---|
| **Regression** | `point_diff` | Home points minus away points (continuous) |
| **Binary** | `home_win` | 1 if the home team won, 0 otherwise |
| **Multiclass** | `outcome_class` | Margin buckets for the home team: `Blowout Loss` (≤ −10), `Close Loss` (−9 to −1), `Close Win` (1 to 9), `Blowout Win` (≥ 10) |

### About the "no time-series" rule

Game data has dates, but you aren't doing time-series forecasting with ARIMA or similar models. Each game becomes **one tabular row** of pre-game features. Explain this choice on the page. The date still matters in two places: computing features without leakage (Section 4) and splitting train/test data in date order (Section 7).

---

## 4. Data Cleaning (`technical-details/data-cleaning/main.ipynb`)

**Course requirement:** Document the cleaning process, show the data before and after (`df.head()`, `df.describe()`), handle missing values, outliers, and data types, and save results to `data/processed-data/`.

### Cleaning steps for this project

1. **Merge the two team rows into one game row.** Split on the `MATCHUP` column, where `"vs."` means home and `"@"` means away. Then join on `GAME_ID` so each game becomes one row with `home_*` and `away_*` columns.
2. **Fix data types.** Convert `GAME_DATE` to datetime, and make team IDs categorical.
3. **Handle missing values.** Check for postponed or cancelled games, such as the 2019-20 COVID suspension and the bubble. Show a missing-value heatmap before and after cleaning.
4. **Decide on outliers.** Overtime games and extreme blowouts are real outcomes, so keep them. Flag the 2020 bubble games, which had no home crowd, and decide whether to exclude them or add an `is_bubble` indicator. Then justify that choice.
5. **Engineer pre-game features (the most important step).** Compute each feature using **only games played before** the current game, then take home-minus-away differences:
   - Rolling 10-game averages of offensive and defensive rating, pace, and the Four Factors
   - Season-to-date win percentage
   - Days of rest, plus a back-to-back flag for each team
   - An optional Elo rating that you compute and update after each game

**Leakage-safe rolling feature.** This code sorts each team's games by date. `shift(1)` moves every value down one row, so the rolling average for a game only covers the games before it. Without the shift, the current game's own result would leak into its features.

```python
team_games = team_games.sort_values(["TEAM_ID", "GAME_DATE"])
team_games["pts_last10"] = (
    team_games.groupby("TEAM_ID")["PTS"]
    .transform(lambda s: s.shift(1).rolling(10, min_periods=3).mean())
)
```

6. **Scale features.** Standardize numeric features (z-scores). Fit the scaler on the training set only, and show before/after distributions.
7. Save the cleaned table to `data/processed-data/games_model_ready.csv`.

---

## 5. Exploratory Data Analysis (`technical-details/eda/main.ipynb`)

**Course requirement:** Univariate, bivariate, and multivariate analysis, distributions, correlations, statistical tests, and clear, well-labeled visualizations.

### Suggested analyses

- **Univariate:** A histogram of `point_diff` (it should be roughly normal and centered a few points above 0). Bar charts of `home_win` and `outcome_class` class balance.
- **Home-court advantage over time:** Home win % by season as a line or bar chart, with the 2020 bubble highlighted. This answers sub-question 1.
- **Correlation heatmap:** Feature differentials vs. `point_diff`.
- **Rest effects:** Box plots of `point_diff` by rest-day difference, and win % on back-to-backs vs. rested games.
- **Statistical tests:**
  - A one-sample t-test: is the mean `point_diff` greater than 0? That tests home advantage.
  - A chi-square test of `home_win` × back-to-back status.
  - ANOVA of `point_diff` across rest categories.
- **Optional interactive plot:** A Plotly scatter of net-rating differential vs. actual margin, with team names on hover.
- **Wrap-up:** Summarize which features look predictive and what that means for modeling.

---

## 6. Unsupervised Learning (`technical-details/unsupervised-learning/main.ipynb`)

**Course requirement:** Apply **PCA** and **t-SNE** (try several perplexities and compare them), plus **K-Means, DBSCAN, and hierarchical clustering**. Write 2–4 paragraphs on each clustering method, use the elbow and silhouette methods, and compare results to existing labels.

### Applying this to the NBA question

- **What to cluster:** **team-seasons**, about 30 teams × 10 seasons ≈ 300 rows. Use season-average style stats: pace, 3-point attempt rate, eFG%, rebound rates, turnover rate, defensive rating.
- **PCA:** How many components explain about 90% of the variance? Interpret the loadings. For example, PC1 might be an "efficiency" axis and PC2 a "pace and three-point volume" axis.
- **t-SNE:** Try perplexities of 5, 15, and 30, and compare them with PCA.
- **Clustering:** Choose k for K-Means with the elbow and silhouette methods. Tune `eps` for DBSCAN with a k-distance plot. Show a dendrogram for hierarchical clustering.
- **Relating clusters to labels:** Color the clusters by winning record or playoff qualification. Do the "good" teams share a style?
- **Feeding the supervised models:** Add the cluster label as a categorical feature (for example, "home style vs. away style matchup") and test whether it improves predictions. This answers sub-question 7.

---

## 7. Supervised Learning (`technical-details/supervised-learning/main.ipynb`)

**Course requirements:**

- Include a **feature selection** section.
- Have separate **regression**, **binary classification**, and **multiclass classification** sections.
- Try **multiple models** in each and compare them.
- Document preprocessing, the train/test strategy, metrics, and visualizations.

### Train/test strategy

Split chronologically, not randomly. For example, train on 2015-16 through 2023-24, validate on 2024-25, and test on 2025-26. A random split lets future games inform predictions about past ones, which inflates accuracy. Explain this choice on the page. If you tune hyperparameters on the training seasons, use `TimeSeriesSplit` for cross-validation.

### Feature selection

Compare at least two approaches: a correlation filter, L1 (Lasso) coefficients, tree-based importances, or recursive feature elimination (RFE). State what you kept, what you dropped, and why. For example, drop features that are almost perfectly collinear with each other.

### Models to compare

| Task | Baselines | Models |
|---|---|---|
| **Regression** (`point_diff`) | Predict the home-court average margin | Linear regression, Ridge/Lasso, Random Forest, Gradient Boosting (XGBoost or LightGBM) |
| **Binary** (`home_win`) | Always pick home; pick the better record | Logistic regression, KNN, Random Forest, Gradient Boosting, (optional) a small neural network |
| **Multiclass** (`outcome_class`) | Majority class | Multinomial logistic regression, Random Forest, Gradient Boosting |

### Metrics and visualizations

- **Regression:** RMSE, MAE, R², a parity plot (predicted vs. actual margin), and a residual plot.
- **Binary:** Accuracy, precision, recall, F1, ROC-AUC with ROC curves, and **log loss or Brier score**, since win *probabilities* matter here. Add a calibration plot as an extra.
- **Multiclass:** A confusion matrix plus macro and micro F1. Expect "close" games to get confused with each other, and discuss why.
- **Feature importance plots** for the best model in each task.

---

## 8. Final Report (`report/report.qmd`)

**Course requirement:** Write for a **non-technical audience**: a strong hook, clear visuals, key insights without jargon, and actionable takeaways.

**Suggested outline (data-story framing):**

1. **Hook:** "Vegas bookmakers get it right about two-thirds of the time. Can a data science student do better?"
2. **Objective:** What we set out to predict, and why it matters to fans, teams, and analysts.
3. **Key findings:** For example, "Our best model picks the winner X% of the time, compared with Y% for simply picking the home team." Report your actual numbers.
4. **Visuals:** Home advantage over time, the impact of rest, a simple "what drives wins" bar chart, and accuracy vs. baselines.
5. **Limits:** Why upsets happen. Injuries, late lineup changes, and trades are mostly missing from box-score data.
6. **Takeaways and next steps:** Ideas like adding injury reports, player-level data, or betting-market lines as features.

---

## 9. Logs, GitHub, LLM Use, and Submission

- **Progress log** (`technical-details/progress-log.qmd`): Add a dated entry every time you work on the project.
- **LLM usage log** (`technical-details/llm-usage-log.qmd`): Record every LLM use, including this planning document. Cite any LLM-generated code or text inline with a BibTeX entry.
- **GitHub:** Commit small changes often with descriptive messages. Add `data/raw-data/` and `data/processed-data/` to `.gitignore`. Write a `README.md` covering the project's purpose, how to run it (including `pip install nba_api`), and its dependencies.
- **Hosting:** Georgetown Domains only.
- **Cleanup:** Delete the template's `instructions/` folder, the `audio/` files, the `instructions.qmd` includes, and the sample `countries_population.csv` before you submit.
- **Submit to Canvas:**
  - [ ] GU Domains URL
  - [ ] GitHub repository URL, using one of the 3 options in `github-usage.qmd`
  - [ ] One stitched PDF of these pages: landing page, report, data collection, data cleaning, EDA, unsupervised learning, and supervised learning
  - [ ] A zip of the website and a zip of the code (no data, under 50 MB)
- **Optional bonus (+7.5 points):** A 10-minute presentation with slides.

---

## 10. Suggested Timeline

| Week | Milestone |
|---|---|
| 1 | Claim the topic, write the research questions, start the literature review, test `nba_api` |
| 2 | Collect all seasons; build the cleaning and feature pipeline |
| 3 | EDA and statistical tests |
| 4 | Unsupervised learning (team-style clusters) |
| 5 | Supervised models for all three targets |
| 6 | Report, visuals polish, cleanup, deploy, submit |

**Tip from `expectations.qmd`:** Build the whole pipeline on a single season first. Once everything runs end to end, scale it up to all seasons.
