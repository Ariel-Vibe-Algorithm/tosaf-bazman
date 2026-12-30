# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project context

**תוסף בזמן (TosafBazman)**: a student project for the "Vibe Coding with Claude" course at Ariel University (semester A, 5787). It builds a personal schedule for taking dietary supplements and estimates who should get tested for a deficiency.

- **Team** (roles updated 30/12/2026; the course grades 30% per role: product, data, code, design, and checks who did what on GitHub and in the README team table):
  - Ran Refaelov (`refaeloveran`): programmer (code), repo and Streamlit. First-year nutrition sciences.
  - Polina Shifitsin (`polina414`): product (the choice and the demo). In M2 she also did NHANES cleaning, the research table, timing rules and the Data Card. First-year nutrition sciences.
  - Avital Magnetza (`avitalmag`): UX/UI (design). First-year nutrition sciences.
  - Oz Levy (`OzLevy1111`, commits also as "Levy Oz"): data. Did the M3 model notebook, `build_model_table.py`, the M3 page tables, the 30 rows and the honest check. Faculty not given yet.
- **Repo:** team repo in the course org: https://github.com/Ariel-Vibe-Algorithm/tosaf-bazman (moved from `refaeloveran/M1--nutrition`). Grading = what is on `main` at the deadline.
- **Milestones:** M1 done. **M2 (25/11/2026 14:00) = `eda.ipynb`**, a Jupyter notebook that answers the four EDA questions (column types, quality, distributions esp. of y, correlation with y incl. leakage), with a conclusion under every chart, plus clean data, README (problem, y, source, fixes, team table, insight, baseline), updated CLAUDE.md and a commit from every member. Streamlit is no longer required for M2 (update of 24/11); `app.py` stays as a bonus. 3-minute pitch straight from the notebook. **M3 submitted 23/12/2026**: one public page (GitHub Pages, `docs/index.html`), see below. Course notes: private repo `Ariel-Vibe-Algorithm/session-notes` (`t4.md` + `submissions/M3 - הנחיות.pdf` hold the M3 rules: all models on test only with baseline + a simple rule, choice by the costly error, 30 random test rows with a fixed seed, the team's explanation, branch + PR approved by a teammate, notebook with one sentence on overfitting and one on leakage). Next: 30/12 model in the app (together in class), **Demo Day 6/1/2027**.
- **Language:** the user writes in Hebrew, and `README.md` is in Hebrew. Reply in Hebrew unless asked otherwise. The team has no programming background, so explain in plain words.
- **Source of truth:** `README.md` is the spec and also holds the M2 Data Card, "what we fixed and why", insights, baseline and team table. Read it before planning work.

## Repo layout

- `eda.ipynb`: the M2 deliverable. Built to run top to bottom (Run All) from the repo root, Hebrew RTL markdown, English chart labels (matplotlib breaks Hebrew). Main y = `vitd_low`. Leakage findings: `vitd_low`/`vitd_status` derive from `vitd_nmol_l`, `iron_low` from ferritin (100% reproducible), `seqn` encodes the cycle (r = 0.20); no real feature has |r| > 0.9. 466 people answered "no supplement" yet have calcium/magnesium doses (likely antacids counted by NHANES, vitamin D never affected). Keep every conclusion consistent with the printed numbers.
  - Appendix at the end (added 29/11/2026): loads `SLQ`/`PAQ`, builds `life` and `life_clean` (sleep and sitting). Same cleaning rules as `scripts/build_model_table.py`; keep the two in sync. `df` is never changed there.
- `model.ipynb`: the M3 model notebook (in progress). Reads `data/nhanes_model_ready.csv`. y = `vitd_low`. Drops 7 columns (leakage `vitd_nmol_l`, `vitd_status`; other target `iron_low`; `ferritin_ng_ml`; `ferritin_measured`; `seqn`; `weight_kg`) → 23 features. Split 80/20, `random_state=42`, stratified on `vitd_low` + `cycle` (train 7,576, test 1,894, both 24.3% low and 47.1% 2021–23). Pipeline = `StandardScaler` (numeric) + `OneHotEncoder` (cycle, sex, race_ethnicity, exam_season) + `LogisticRegression(class_weight="balanced")`. 5-fold CV on train only: accuracy 0.732, recall 0.808, precision 0.47, ROC AUC 0.837 vs baseline accuracy 0.757 / recall 0. **The model was chosen on CV before the test set was touched; the test set was used in step 7 (29/11/2026) for the chosen model only. On 23/12/2026 all models were also scored on test, for the M3 page only (`scripts/test_all_models.py`). Do not tune or re-select models based on test numbers.**
  - Step 5 = leakage audit (29/11/2026), no leak found: no forbidden column, 0 train/test overlap, strongest single feature `supp_vitd_mcg` AUC 0.728, shuffled-y CV AUC 0.505, re-clipping doses with train-only p99 changes 55 values and leaves AUC at 0.8366 (so the all-rows clipping in `clean_data.py` is negligible), train 0.841 vs CV 0.837.
  - Step 6 = model comparison (5-fold CV on train, ROC AUC): random forest 0.838 (train 0.949), logistic 0.837, gradient boosting 0.831 (train 0.959), SVM 0.825 (train 0.868), tree depth 5 0.815, KNN 0.806 (recall 0.318), naive Bayes 0.800 (recall 0.872, precision 0.376), logistic without `cycle`/`race_ethnicity` 0.796. Decision: logistic regression (tied for top AUC, no overfit, highest recall of the top three, explainable).
  - Step 7 = final test (1,894 rows): accuracy 0.729, recall 0.794 (366/461), precision 0.466, F1 0.587, ROC AUC 0.833 (CV was 0.837). Confusion matrix: 1,014 TN, 419 FP, 95 FN, 366 TP. Baseline accuracy on test 0.757. Open: `cycle` and `race_ethnicity` do not exist for an Israeli app user (costs 0.04 AUC).
  - Step 8 = final model: coefficient chart/table (strongest: `supp_vitd_mcg` -1.85, Non-Hispanic White -0.92, Non-Hispanic Black +0.82, May-Oct -0.45), saves the train-fitted pipeline to `models/vitd_low_logreg.joblib` and reloads it to predict 5 test rows. Then a Hebrew summary with the leakage, comparison and test tables. The notebook is final for model selection.
  - Last cell (markdown, added 23/12/2026) = the M3 "honest check": overfitting (train AUC 0.841 vs test 0.833, recall 0.820 vs 0.794) and leakage (why `vitd_nmol_l`/`vitd_status`/`ferritin_ng_ml` are out). Outputs were not re-run for that cell, so the saved outputs are unchanged.
  - Saved **with outputs** (29/11/2026). There is no `nbclient`/`nbconvert`, so it was executed through `jupyter_client` (a kernel from `.venv`, cwd = repo root) and the outputs were written into the file. Cell 1 sets `sklearn.set_config(display="text")`, because sklearn's HTML pipeline diagram crashes with UnicodeDecodeError on Windows with a Hebrew (cp1255) locale.

- `docs/index.html`: **the M3 submission page**, live at https://ariel-vibe-algorithm.github.io/tosaf-bazman/ (Pages serves `docs/` from `main`, so changes go live only after merge; merged via PR #4 from branch `m3-page`, approved by Avital, 23/12/2026). Static Hebrew RTL HTML, data hard-coded in its script, no server, no model. Sections: all-models table on test, why logistic regression (costly error = missed low), chosen model test vs CV, 30 rows, the team's explanation, glossary. No script builds it: if numbers change, update it by hand from the two CSVs below.
  - `scripts/test_all_models.py` → `docs/test_all_models.csv`: same split and pipelines as `model.ipynb` step 6, every model fit on train and scored on test, plus baseline and the simple rule **"low if `supp_vitd_mcg == 0`"**. Test results (FN missed / FP false alarm): logistic 95/419 (recall 0.794, train recall 0.820), SVM 86/443, tree 104/430, random forest 115/363 (train recall 0.926), gradient boosting 120/357 (0.939), KNN 307/81 (accuracy 0.795, only model above baseline accuracy), naive Bayes 58/657, logistic without cycle/race 68/547, rule 58/656, baseline 461/0 (accuracy 0.757).
  - `scripts/sample_test_rows.py` → `docs/test_sample_30.csv`: loads the saved model, asserts the full-test confusion matrix (1,014/419/95/366), samples 30 test rows with `random_state=7` (never re-draw). Result: 22/30 correct (vs 72.9% on full test), 10 TP, 12 TN, 7 FP (all with no vitamin D supplement), 1 FN (row 4: score 44, level 45.8; the row the team explains in the demo). The page does not show `seqn`.
- `app.py`: Streamlit app (RTL Hebrew, phone width). **First visit = onboarding** (`onboarding.py`, added 25/12/2026): a welcome screen, then one question per screen (supplements, wake, meals, biggest meal, sleep, workout) and a summary. `s_onboarded` marks it done and is saved in the browser by `memory.py`; "לעבור שוב על שאלות הפתיחה" in השעות שלי reopens it, and the reset clears it. Then 5 tabs in a bottom bar (`nav.py` `TABS`): היום, התוספים (menu: list, full day, clock, alerts, reminders, guide), ויטמין D, נתונים (menu: research, blood, model), השעות שלי. Widget keys starting with `s_` (schedule) and `r_` (risk form) are re-assigned at the top of `app.py` so answers survive switching screens and steps; never use these prefixes for buttons. User-facing wording is gender-neutral.
  0. **Today**, added 7/12/2026, redesigned 16/12/2026, code in `schedule_view.py`. User picks supplements (with an optional reason, display only) + wake/meal/sleep/workout times and which meal is biggest; the home screen shows a summary card (taken/total ring + next dose), morning/noon/evening cards and one card per dose with a round "לקחתי" button, status per dose (`s_taken`, session only, reset on a new date), a 24h SVG clock, an ICS calendar file for reminders, and the table + CSV. `PLAN` (keyed by `timing_rules.csv` `id`) translates the free-text `best_time` into ordered anchor candidates per dose; edit it if a rule changes, and it must cover all 40 ids. `separate_from` pairs are parsed (`ALIAS` fixes "סיבים (פסיליום)"; `NOT_SUPPLEMENTS` = antibiotics/antacids, shown as notes only) and the constrained supplements are solved by exhaustive search (fewest violations, then closest to preferred anchors); the rest take their first anchor; vitamin C follows iron. With all 40 chosen and default times, 0 violations. Timing only, never doses.
  1. **Timing and dosing, all 40 supplements.** Reads `data/timing_rules.csv` and `data/supplement_research.csv`. Filters: category, confidence, source country. KPI = % of supplements that need separating from another one. Charts: time of day, separation map, facts per supplement by country, confidence by category. Also a per-supplement card and the research table with links.
  2. **Blood levels: vitamin D and iron.** Reads `data/nhanes_supplements_vitd_clean.csv` and `data/supplement_intake_by_person.csv`. Filters: survey cycle, age, sex, race/ethnicity, exam season. Includes a cycle-comparison chart. A target switch (vitamin D / iron) changes the metrics, baseline and charts. Also an "Israel" table of Israeli research rows and a sample table.
  3. **Risk check: vitamin D (the model)**, added 6/12/2026, code in `risk_view.py`. Loads `models/vitd_low_logreg.joblib` (never retrains) and predicts from a 3-step form (`r_step`; step 4 = result; answering "no supplements" zeroes all doses) (age, sex, height+weight → BMI, season defaulting to today's month, 7 doses with an IU/mcg switch, 5 product types, number of products, sleep, sitting). Decision (user, 6/12): **keep the current 23-feature model**: `cycle` is fixed to `2021-2023`; `race_ethnicity` is optional, default = train-share-weighted average of the probabilities over the 6 categories. Inputs are clipped to the train max; sitting is cut to `(24 - weekday sleep) * 60` like the cleaning. Shows a 0–100 score (not a probability, because `class_weight="balanced"` inflates it), the recommendation at threshold 0.5, and the % truly low among **test** rows in the same score bin (recomputed by reproducing the notebook split: 0–20 2.2%, 20–40 12.3%, 40–50 21.8%, 50–60 28.2%, 60–80 41.2%, 80–100 68.0%). "What raises/lowers your score" = coef × (user's transformed value − train mean), top 3 each way, `cycle`/race excluded.
  - `scripts/check_risk_view.py` (added 30/12/2026): runs `app.py` headless with Streamlit `AppTest`, fills the risk form for 7 people (no supplements, IU and mcg, chosen race, "no" after filling doses, a dose above the train max, long sitting, age 80) and asserts the shown score equals the model computed directly, that steps 1–3 open, that "המשך" ×3 reaches the result, that the score-bin % match the numbers above, and that no range shows "-0" (bug fixed 30/12: `pd.cut` starts the first bin just below 0). Run it after every UI change; all 26 checks pass.
  - No map: the data has no location. Inside charts the CSS keeps `direction: ltr`, otherwise RTL breaks the Vega axis labels.
- `data/supplement_research.csv`: research facts table (one fact per row, each with `source`, `url`, `country` ישראל/ארה"ב/בינלאומי and `source_type`). Built by `scripts/build_research_table.py` from `data/supplement_timing_reference.csv` + `data/research_sources/*.csv`. The script dedupes rows, maps name variants to the `timing_rules.csv` names (see `SAME_AS`), and asserts ≥300 rows and an http url on every row. To add facts, add a CSV in `research_sources/` with the same 9 columns and rebuild.
- `data/raw/`: original NHANES XPT files from two cycles: 2017–2018 (`_J`) and Aug 2021–Aug 2023 (`_L`), each with `DEMO`, `DSQTOT`, `DSQIDS`, `VID`, `FERTIN`, `BMX`. Never modify them. The 2019–2020 cycle was cut short by COVID and has no vitamin D, so it is not used.
  - Added 29/11/2026 for both cycles: `PAQ` (physical activity), `SLQ` (sleep), `DR1IFF` (individual foods, day 1 dietary recall). `PAQ`/`SLQ` feed `build_model_table.py`; `DR1IFF` is **not used yet**. `clean_data.py` does not read any of them.
  - The `PAQ` questionnaire changed completely between cycles (2017–18: work/transport/recreation; 2021–23: leisure-time only). Only `SLD012` (weekday sleep), `SLD013` (weekend sleep) and `PAD680` (sitting min/day) are comparable across cycles. Sleep codes: 2 = "less than 3 h", 14 = "14 h or more". `PAD680` 7777/9999 = refused/don't know; SAS stores 0 as ~5e-79, so round it.
  - `DR1IFF_J.xpt` (~76MB) and `DR1IFF_L.xpt` (~67MB) are too big for GitHub and are gitignored (`data/raw/DR1IFF_*.xpt`). They exist only locally. Teammates download them by hand (links in README "איך מריצים"), so any code that reads them must fail with a clear message if they are missing.
- `scripts/clean_data.py`: raw (both cycles) → `data/nhanes_supplements_vitd_clean.csv` + `data/cleaning_log.csv`. Must print `21187 שורות -> נקי: 9626 שורות` (2017-2018: 5090, 2021-2023: 4536).
- `scripts/build_model_table.py` (run after `clean_data.py`): clean CSV + `SLQ`/`PAQ` → `data/nhanes_model_ready.csv`, **9,470 rows × 31 columns** (2017-2018: 5005, 2021-2023: 4465). Adds `ferritin_measured` (1 = has ferritin, 5,898; 0 = not, 3,572), `sleep_weekday_h`, `sleep_weekend_h`, `sedentary_min`. Cleaning decided by the user: drop the 156 people missing any of the three answers (never impute); sleep code 2 → 3 (so 3 means "3 h or less"), 14 stays; for the 38 people whose weekday sleep + sitting > 24 h, cut sitting to `(24 - sleep) * 60`. Ends with asserts. The M2 clean file stays untouched so the M2 numbers in README stay valid.
  - `ferritin_measured` reflects survey design (2021–23 measured only women ≤49, no men), not the person, so it is not a model feature (r = -0.24 with vitamin D only because it proxies cycle/sex/age).
  - The 124 adults dropped for missing BMI cannot be recovered: none has both weight and height, 87 have neither.
- `scripts/build_supplement_tables.py`: → `data/supplement_intake_by_person.csv` (16 nutrients per person) and `data/supplement_prevalence.csv`.
- `scripts/build_timing_rules.py`: the rules are written in Python dicts here and it writes `data/timing_rules.csv`. `scripts/make_xlsx.py` turns that CSV into `docs/timing_rules.xlsx` for human review. Edit rules in the script, then rebuild both.
- `prototype/tosaf-bazman.html`: the M1 prototype (single-file Hebrew RTL HTML, vanilla JS). Published artifact: https://claude.ai/artifact/XW47W1rhrcCKfZRuuHZBdY. Republish to that same URL; a new publish creates a new link.
- `requirements.txt`: pinned (`streamlit==1.67.0`, `altair==6.3.0`, `pandas==3.1.1`, `numpy==2.5.5`, `matplotlib==3.11.2`, `ipykernel==7.4.0` for the notebooks, `scikit-learn==1.9.1` for `model.ipynb`, added 29/11/2026). Tested in a fresh venv on 18/11/2026. `.venv/` runs Python 3.13.9 on Windows; on the Mac copy (16/12/2026) the system Python is 3.9 (too old for the pins), so `.venv/` was built with `uv` and Python 3.13.18. There is no `gh` CLI on the Mac, so PRs are opened in the browser.
- `.gitignore` excludes `venv/`, `.venv/`, `.vs/`, `__pycache__/` and `data/raw/DR1IFF_*.xpt`. Never commit a virtual environment.

## What we learned from the data (M2)

- Clean file: **9,626 adults × 27 columns** (2017–2018: 5,090; 2021–2023: 4,536), no duplicates. Column `cycle` marks the survey round. 21,187 → 9,626: adults 18+, not pregnant, with a vitamin D measurement, BMI, and an answer to the supplement question (1,202 adults in 2021–23 skipped the supplement interview).
- **Ferritin is intentionally missing** for 3,634 rows (`ferritin_ng_ml` and `iron_low` empty): in 2021–23 the CDC measured ferritin only in women 12–49. Rows are kept for vitamin D; iron analyses use only the 5,992 rows with ferritin. All other columns have no missing values.
- 2021–23 used a different sample design (no oversampling by race/Hispanic origin; 62% Non-Hispanic White vs 35% in 2017–18), and the CDC advises caution when combining it with earlier cycles. Cycle differences are association only.
- Empty supplement doses were filled with 0 (= no intake from supplements), not the mean. Ferritin and doses were clipped at the 99th percentile. The target was not clipped. NHANES survey weights were **not** applied, so numbers describe the sample, not the US population.
- Target: `vitd_nmol_l` (regression). Derived: `vitd_low` (1 if < 50 nmol/L) and `vitd_status` (<30 deficient, 30–49.9 insufficient, ≥50 sufficient, per NIH ODS).
- Both cycles: mean 25(OH)D 75.1 nmol/L, median 70.2, **24.4%** below 50. By cycle: 2017–18 29.4% low, 37.7% take vitamin D supplements; 2021–23 18.7% low, 51.2% take them (Non-Hispanic Black 51.2% → 39.8%).
- % low by vitamin D dose from supplements (both cycles): none 38.0% (n=5,386) · >0–10 mcg 20.5% · >10–25 mcg 7.3% · >25–50 mcg 2.4% · >50 mcg 0.5%.
- 59.3% took any supplement in the last 30 days. Large race/ethnicity gap (Non-Hispanic Black 47.8% low vs Non-Hispanic White 11.8%); small sex gap. BMI > 30: 28.2% low vs ~21% at 18.5–30.
- Exam season (`exam_season`, from `RIDEXMON`): Nov-Apr 30.4% low vs May-Oct 18.9% (vitamin D non-users: 46.3% vs 30.1%). NHANES runs winter exams mostly in southern states, so the true seasonal gap is likely larger.
- Second target `iron_low` = ferritin < 15 ng/mL (WHO 2020 cutoff for healthy adults), on the 5,992 measured: 6.5% overall, women 10.1% vs men 1.4% (men only from 2017–18). In 2017–18 alone: women 9.3% vs men 1.4%. Women 18–50 ≈15%, 51+ 2.3%. Ferritin is clipped at p99, so use the classification target, not ferritin regression.
- NHANES does not measure creatine or protein powder as nutrients (only 34 and 53 people across both cycles named such a product). Never write "too few people take creatine" as if it were a research gap: the creatine and protein facts come from the research table (ISSN position stands, NIH ODS).
- **Baseline for M3 (both cycles):** vitamin D regression = predict the median 70.2 → MAE 26.7 nmol/L. `vitd_low` = always "not low" → accuracy 75.6%. `iron_low` = always "not low" → accuracy 93.5% on rows with ferritin (imbalanced, so report recall too). The dashboard recomputes these per cycle filter.
- **Israel focus:** the app is for Israel first. There is no open Israeli person-level blood dataset, so the model trains on NHANES and the dashboard shows Israeli research next to it. For example, Clalit 2009: 46.5% of Jews and 76.7% of Arabs were below 50 nmol/L (Saliba 2012). NIH ODS and gov.il (Ministry of Health) block automated fetching. The user can save those pages as PDF and upload them.

## Timing rules table (`data/timing_rules.csv`)

- 40 supplements, one row each. Columns: `best_time`, `with_food`, `doses_per_day`, `next_dose_after_hours` (24 = once a day, 12 = twice), `can_split`, `separate_from` (format `name:minutes; name:minutes`, applies in both directions), `avoid_food_drinks` + `food_drinks_gap_minutes`, `drug_interactions` + `drug_gap`, `severity` (חמורה/בינונית/קלה), `works_well_with`, `caution`, `confidence`, `confidence_note`, `source_main`, `source_extra`.
- `confidence`: מבוסס = stated in NIH ODS / NCCIH; חלקי = partly sourced, partly common practice (usually time of day); מקובל = common practice only and needs team review. Keep every rule traceable to a source, and never upgrade a confidence level without a source.
- Known gaps: psyllium and collagen have no source yet; glucosamine and L-theanine are only loosely sourced. MedlinePlus was not reachable when the table was built.
- The prototype's `SEP` pairs (iron vs calcium/zinc/magnesium, zinc vs calcium) match this table.

## Writing rules (important)

- **Association, not causation.** Cross-sectional data. Write "supplement users have higher levels on average", never "the supplement raised the level".
- NHANES has no performance data (strength, running), and it is US-only, not Israel. Israeli facts must come from Israeli sources (`country=ישראל`).
- Every research fact needs the url of the page it came from. Don't add a number you did not see on that page.
- Every number in the README or the pitch must come from the clean file or a script. Don't invent numbers.
- The app is a helper, not medical advice. No personal dosing instructions.

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## UI rules (design system, added 19/12/2026 on branch `ui-design-system`)

- **Current look (approved by Avital 25/12/2026, branch `ui-warm`):** warm and gentle, inspired by modern onboarding apps: cream, peach, rose
  and honey gradients, white rounded cards, charcoal pill buttons, font **Rubik**. Every screen must fit the phone (390×844 and 412×915)
  without scrolling, unless a long list or form makes it necessary. Decisions at the top of DESIGN.md.
- Earlier base: the Figma kit **Pill Mind** (link and decisions in DESIGN.md; branch `ui-pill-mind`, 23/12/2026), plus the
  accessibility and process rules of **DESIGN.md**. Read DESIGN.md, including its
  "Decisions" section (how it is adapted to a Streamlit web app), before any UI work, and follow it.
- Figma reference: the Apple iOS 27 UI Kit plus our app frames, through the Figma MCP server. When given a Figma link,
  fetch the frame with the Figma tools and match it; don't guess from memory.
- Plan and audit: `docs/ui_plan.md`.

Hard rules:
1. Never hard-code colours, font sizes, spacing, or radii in screens or components. Take them from `theme.py` only
   (CSS uses its `var(--...)` names).
2. Prefer native components (here: Streamlit's built-in widgets) over custom ones. Ask before building a custom
   version of a native control.
3. Icons go through the single wrapper in `icons.py` (the kit's icons in `assets/icons/`; Material Symbols only on screens
   not restyled yet). Never ship SF Symbols or SF Pro (Apple licence). Font: Rubik (Heebo stays in `theme.FONTS` as the tested alternative).
4. Every screen must support light + dark mode and text scaling.
5. Every touchable has an accessible label and a ≥ 44px target.
6. Do NOT change business logic, data models, storage, or navigation structure while restyling. UI-only changes
   unless explicitly asked.
7. Work one screen at a time. After each screen: run the app, take screenshots (light + dark, iPhone and Android
   sizes), compare against the Figma frame / DESIGN.md, fix differences, then commit.

Workflow: small, focused commits (`ui(today): apply HIG layout`). If something in DESIGN.md is ambiguous, choose what a
first-party Apple app does and note the decision in DESIGN.md under "Decisions".
