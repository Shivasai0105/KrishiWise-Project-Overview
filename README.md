# KrishiWise: A Machine Learning and Deep Learning Framework for Profit-Oriented Crop and Pesticide Recommendation Based on Human-Factor Loss Analysis

> **Curated Project Snapshot Notice:** This private repository contains a **curated, reproducible implementation snapshot** of **KrishiWise**, including non-restricted agricultural datasets, active DuckDB databases, Python implementation scripts (`config.py`, Phases 5–7), active knowledge bases (`CP3 structured_kb_v2_1`, `CP4 structured_kb_v2`, `CP5.1`), authoritative validation reports, and this comprehensive overview. Restricted microdata (NSS 77th Round), copyrighted PDFs, and third-party datasets with unverified redistribution licenses are excluded and documented in [`sharing_manifest.csv`](sharing_manifest.csv) with acquisition instructions.
>
> **Snapshot Date:** 2026-12-15 | **Latest Completed Checkpoint:** Phase 7 — Checkpoint 5.1 (`CP5.1`: Nutrient Requirements & Removal Source Discovery; paused for review prior to `CP5.2`) | **Target Geography:** Telangana, India

---

## Table of Contents

1. [Current Progress Dashboard](#1-current-progress-dashboard)
2. [Project Introduction](#2-project-introduction)
3. [Original Approved Abstract](#3-original-approved-abstract)
4. [Problem Statement](#4-problem-statement)
5. [Project Objectives and Scope](#5-project-objectives-and-scope)
6. [Complete Project Modules](#6-complete-project-modules)
7. [End-to-End System Architecture](#7-end-to-end-system-architecture)
8. [Example System Workflow (Hypothetical Illustration)](#8-example-system-workflow-hypothetical-illustration)
9. [Dataset Inventory](#9-dataset-inventory)
10. [Dataset Verification Methodology](#10-dataset-verification-methodology)
11. [Parameter Registry and Data Availability](#11-parameter-registry-and-data-availability)
12. [Data Preprocessing and Engineering](#12-data-preprocessing-and-engineering)
13. [Database Architecture](#13-database-architecture)
14. [Completed Implementation Phases (Phases 1–6)](#14-completed-implementation-phases-phases-16)
15. [Current Phase 7 Implementation Overview](#15-current-phase-7-implementation-overview)
16. [Crop Suitability Knowledge Base (CP3)](#16-crop-suitability-knowledge-base-cp3)
17. [Crop Rotation Knowledge Base (CP4)](#17-crop-rotation-knowledge-base-cp4)
18. [Nutrient Requirements and Residual Nutrient Research (CP5)](#18-nutrient-requirements-and-residual-nutrient-research-cp5)
19. [Human-Factor Loss Analysis](#19-human-factor-loss-analysis)
20. [Scientifically Justified Synthetic Data Strategy](#20-scientifically-justified-synthetic-data-strategy)
21. [Machine Learning and Deep Learning Strategy](#21-machine-learning-and-deep-learning-strategy)
22. [Future Application Architecture](#22-future-application-architecture)
23. [Detailed Remaining Implementation Roadmap (Phases 7–12)](#23-detailed-remaining-implementation-roadmap-phases-712)
24. [Scientific and Technical Limitations](#24-scientific-and-technical-limitations)
25. [Team Collaboration and Contribution Guidelines](#25-team-collaboration-and-contribution-guidelines)
26. [Research Sources and References](#26-research-sources-and-references)

---

## 1. Current Progress Dashboard

| Metric / Workstream | Status | Verified Details (Snapshot: 2026-12-15) |
| :--- | :--- | :--- |
| **Total Project Phases** | `12` Planned | Phases 1–12 per approved roadmap |
| **Completed Phases** | `COMPLETED` / `COMPLETED WITH LIMITATIONS` | **6 / 12** phases completed (Phases 1–6; Phase 6 closed `7 PASS / 0 FAIL / 1 WARNING / 2 BLOCKED` in `09_final_validation.py` v2.1). *Note: Phase count (50.0%) does not represent total engineering effort.* |
| **Current Phase** | `IN PROGRESS` | **Phase 7** — Agronomic Knowledge Base and Scientifically Justified Scenario Design |
| **Completed Phase 7 Checkpoints** | `COMPLETED` / `COMPLETED WITH LIMITATIONS` | `CP1` (Gap Prioritization), `CP2A–2F` (Additional Real Data & Docs), `CP3.1–3.5` + `v2_1` (Crop Suitability KB), `CP4.1–4.5` (Crop Rotation KB), `CP5.1` (Nutrient Source Discovery) |
| **Current Checkpoint** | `COMPLETED` (Paused for Review) | **`CP5.1`** completed (`21` reports generated); awaiting independent review before **`CP5.2`** |
| **Remaining Phase 7 Checkpoints** | `PENDING` | `CP5.2+` (Nutrient Extraction), `CP6` (Residual Nutrient Scenarios), `CP7` (Fertilizer KB), `CP8` (Pest & Pesticide KB), `CP9` (Management & Loss Sensitivity), `CP10` (Scenario Generation), `CP11` (DuckDB KB Integration), `CP12` (Final Phase 7 Validation & Handover) |
| **Crop Suitability Knowledge Base** | `COMPLETED WITH LIMITATIONS` | Active version: **`structured_kb_v2_1`** (`63` evidence records, `13` rules, `8` advisories, `18` conditions; `29/29` deterministic tests pass) |
| **Crop Rotation Knowledge Base** | `COMPLETED WITH LIMITATIONS` | Active version: **`structured_kb_v2`** (`29` evidence records, `13` rules, `3` multi-crop sequences, `45/45` deterministic tests pass, `6/6` CP3–CP4 interop pass) |
| **Model Training (Phase 8)** | `NOT STARTED` | `0` ML/DL models trained; `0` evaluation metrics generated |
| **Synthetic Data Generation (CP10)** | `NOT STARTED` | `0` synthetic scenario rows generated (`data/scenarios/` and `data/synthetic/` empty) |
| **Backend & API (Phase 9)** | `NOT STARTED` | Only Phase 5 SQLite schema (`79` tables) & Phase 6 read-only DuckDB views (`12` views) exist |
| **Frontend Dashboard (Phase 10)** | `NOT STARTED` | Planned after Phase 9 |
| **System Testing & Deployment (Phases 11–12)** | `NOT STARTED` | Planned after Phase 10 |

---

## 2. Project Introduction

### Beginner-Friendly Overview

Most academic crop recommendation systems take a simple approach: they ask for a few soil numbers (Nitrogen, Phosphorus, Potassium, pH) and basic weather values (temperature, humidity, rainfall) and output a crop name. While useful as a classroom exercise, real farming in Telangana is far more complex. A farmer's decision depends on **what crop was grown in the previous season**, **what nutrients remain or were depleted**, **how much the crop will cost to cultivate**, **what price it might fetch in local markets**, **what avoidable management mistakes caused losses in the past**, and **which fertilizers and pesticides are actually safe and registered for that crop**.

**KrishiWise** is designed as an end-to-end, evidence-backed agricultural decision-support framework for **Telangana**. Instead of recommending a crop purely on basic soil-climate matching, KrishiWise aims to:
1. Check whether candidate succeeding crops are **agronomically suitable** for the farm's soil, season, and location.
2. Check **crop rotation compatibility** with the previous crop (e.g., avoiding continuous monocropping or leveraging legume/rice-fallow benefits).
3. Account for **soil nutrient status and residual nutrient dynamics** after the previous harvest.
4. Estimate **expected yield, prevailing market price, and cultivation cost** to rank crops by **net profitability**, not just raw yield.
5. Analyze **historical farmer-reported loss patterns** (separating natural disasters like floods and droughts from avoidable management risks).
6. Provide **context-specific, label-compliant fertilizer and pesticide guidance** grounded in Indian agricultural university and regulatory standards.

### Technical Overview

KrishiWise integrates **deterministic agronomic rule engines**, **structured agricultural knowledge bases (KBs)**, **historical government and survey datasets**, **scientifically bounded scenario design**, **machine learning / deep learning models** (Random Forest, XGBoost, Deep Neural Networks, regression/time-series where data permits), **association rule mining**, and **Explainable AI (XAI)** into a unified pipeline.

Key technical differentiators from conventional NPK-weather classifiers:
- **Temporal & Sequential Conditioning:** Models succeeding-crop selection conditioned on `previous_crop`, planned season (`Kharif`, `Rabi`, `Zaid`/Summer), and historical district/seasonal context rather than static i.i.d. soil snapshots.
- **Strict Separation of Observed vs. Experimental vs. Synthetic Data:** Public toy/experimental datasets (e.g., Kaggle NPK datasets) are quarantined from real Telangana training cohorts (`CHK-006` leakage audit), and synthetic scenarios (`is_synthetic = 1`) are isolated from real observations.
- **Natural vs. Avoidable Loss Disaggregation:** Uses National Sample Survey (NSS) 77th Round Schedule 33.1 microdata (`b16q6`, `b16q7`) to separate natural-calamity losses from biological/other losses while strictly refusing to fabricate `confirmed_human_error` ground-truth labels where none exist.
- **Economic & Unit Rigor:** Enforces strict unit harmonization (`1 tonne = 10 quintals`, `P2O5 -> P = 0.4364`, `K2O -> K = 0.8301`) before computing profitability equations.

---

## 3. Original Approved Abstract

The following is the exact approved abstract from the project specification (`abstract_1.0.pdf`, Sreenidhi Institute of Science and Technology, Department of Computer Science and Engineering, Major Project `9E888`, Batch `F11`):

> **Title:** *KrishiWise: A Machine Learning and Deep Learning Framework for Profit-Oriented Crop and Pesticide Recommendation Based on Human-Factor Loss Analysis*
>
> Machine learning (ML) has emerged as a promising approach for improving agricultural decision-making through crop recommendation and input management. However, existing systems predominantly focus on soil and climatic parameters, with limited consideration of farmer-reported errors, succeeding-crop selection, and the economic consequences of inappropriate cultivation practices. This study proposes a machine learning-based decision-support framework that integrates agronomic suitability, agrochemical management, and profitability estimation to minimize preventable agricultural losses. The proposed framework utilizes previous crop, soil type, residual nutrient status, historical yield, cultivated area, season, and geographical location to recommend suitable succeeding crops. Losses attributable to natural calamities, including floods, droughts, and hailstorms, will be identified and excluded to concentrate on avoidable farming errors. Crop suitability will be assessed using Random Forest and XGBoost, with a deep neural network incorporated for comparative model assessment. Suitable crop candidates will subsequently be evaluated based on estimated economic returns derived from predicted yield, prevailing market prices, and cultivation costs. Association rule mining and explainable artificial intelligence (XAI) techniques will identify high-risk relationships among soil characteristics, crop sequences, and pesticide application practices. Furthermore, a rule-based knowledge system derived from established agronomic recommendations will guide fertilizer and pesticide selection. Model performance will be evaluated through cross-validation using classification metrics and profit-oriented indicators. By integrating farmer-reported loss patterns, succeeding-crop recommendation, agrochemical management, and economic optimization, the proposed framework aims to address limitations in conventional approaches, improve resource-use efficiency, support transparent, evidence-based agricultural decisions, and enhance farm-level profitability.
>
> **Keywords:** Crop Recommendation, Machine Learning, Deep Learning, Human-Error Loss Analysis, Pesticide Misuse, Profit Optimization, Decision Support System, Explainable AI

### Simplified Explanation of the Abstract
In plain terms, the approved research proposes building a multi-stage decision system that: (1) filters and evaluates candidate next crops using the previous crop, soil, season, and location; (2) separates unavoidable natural-disaster losses from preventable management risks; (3) predicts yield, market price, and cultivation cost to rank crops by estimated profit; (4) uses association rules and XAI to highlight risky soil-crop-pesticide combinations; and (5) uses verified agronomic rules to recommend safe fertilizers and pesticides.

---

## 4. Problem Statement

KrishiWise addresses eight interconnected agricultural decision-support challenges in Telangana:

1. **Inappropriate Crop Selection:** Selecting crops without checking agro-climatic, soil pH/salinity/drainage, and seasonal constraints leads to poor establishment and avoidable yield penalties.
2. **Repeated Cultivation & Rotation Risks:** Continuous monocropping (e.g., Rice–Rice or Cotton–Cotton) depletes specific soil pools and builds up pest/disease inoculum, whereas compatible sequences (e.g., rice-fallow pulses or green manuring) improve system resilience.
3. **Soil Nutrient Depletion:** Ignoring nutrient removal by the preceding crop and residual soil status causes hidden nutrient mining or imbalanced fertilization.
4. **Inappropriate Fertilizer Practices:** Applying blanket or imbalanced N/P/K doses without Soil Test Crop Response (STCR) or crop-specific guidance wastes money and degrades soil health.
5. **Inappropriate Pesticide Practices:** Using unregistered molecules, wrong dosages, or ignoring Pre-Harvest Intervals (PHI) and Economic Threshold Levels (ETL) increases input cost, residue risk, and pest resistance.
6. **Avoidable Management-Related Yield Losses:** Sub-optimal sowing windows, poor seed/variety choice, irrigation timing errors, and delayed pest intervention reduce realized farm output.
7. **Limited Profitability Analysis:** High biological yield does not guarantee high net income if cultivation costs (`A2+FL`, `C2`) or seasonal mandi price drops erode margins.
8. **Incomplete Agricultural Decision Support:** Existing tools rarely unify agronomic rules, economic returns, and risk explanations in one transparent interface.

### Natural Risks vs. Avoidable Human-Factor Management Risks

KrishiWise draws a strict scientific boundary between **natural-calamity risks** and **avoidable human-factor management risks**:
- **Natural Events:** Losses caused by floods, droughts, inadequate rainfall, hailstorms, cyclones, or unseasonal weather extremes are **natural-factor losses**. In the NSS 77th Round data (`b16q7`), natural causes account for `825` of `1,162` reported loss observations in Telangana (`771` inadequate rainfall/drought, `19` flood, `35` other natural causes). These are modeled as **Natural-Factor Risk** proxies—not human errors.
- **Biological Damage Is Not Automatically Human Negligence:** In NSS `b16q7`, `299` observations report *disease / insect / animal* damage. Biological crop damage can occur even under good management due to regional outbreaks or weather-driven pest pressure. KrishiWise **does not** label biological damage as confirmed human error.
- **No Confirmed Human-Error Labels in Current Data:** Currently available real-world datasets contain **zero** confirmed human-error ground-truth labels (`confirmed_human_error` is `0 / 2,098` non-null across NSS rows). Accordingly, KrishiWise distinguishes between *observed reported loss*, *contextual management risk*, and *counterfactual avoidable loss* (explored via Phase 7–9 sensitivity scenarios rather than fabricated real-world labels).

---

## 5. Project Objectives and Scope

### Primary and Secondary Objectives
- **Succeeding-Crop & Compatibility Recommendation:** Recommend viable next crops conditioned on previous crop, soil properties, season, and location.
- **Crop Suitability Assessment:** Evaluate agronomic suitability against verified Telangana soil, climate, and waterlogging/salinity constraints.
- **Residual Nutrient Estimation:** Bound post-harvest plant-available N, P, and K scenarios using crop uptake, removal, biological nitrogen fixation (BNF), and soil-test classes.
- **Agricultural Yield Estimation:** Predict district/crop/season yield using historical production, climate, and soil features.
- **Market Price & Cultivation Cost Analysis:** Forecast prevailing mandi prices (`INR/qtl`) and estimate cultivation expenditure (`Cost A2+FL`, `C2`) to compute **profit-oriented rankings**.
- **Human-Factor Loss Analysis:** Identify high-risk soil, crop-sequence, and management associations using retrospective NSS analysis, association rule mining, and sensitivity scenarios.
- **Context-Specific Fertilizer & Pesticide Recommendations:** Deliver STCR-aligned fertilizer guidance and CIBRC-compliant Integrated Pest Management (IPM) recommendations.
- **Explainable Decision Support (XAI):** Provide transparent, source-backed explanations for every recommendation, risk warning, and data-availability limitation.

### Geographical Scope
- **Strict Implementation Scope:** **Telangana State, India** (covering both the historical 10-district and modern 33-district administrative structures).
- **Use of External Research:** National (ICAR, CIBRC, CACP, MoSPI) and out-of-state (e.g., TNAU Tamil Nadu) or international (FAO) studies are used strictly as **supporting non-regional evidence** (`E3`/`E4`) when Telangana-specific (`E1`) evidence is absent, and are never misrepresented as Telangana-validated facts.

---

## 6. Complete Project Modules

> **Documentation Note:** A standalone module specification document was not present inside `datasets/` during Phases 3–6 (the project abstract was later archived under `docs/abstracts/abstract_1.0.pdf`). Therefore, Phases 3–6 mapped technical Components **A–J** to **9 Provisional Modules** (`parameter_coverage_summary.csv`, `module_feasibility_report.md`). Their exact names, numbering, and responsibilities are preserved below.

| Module # | Module Name *(Provisional Alignment)* | Technical Component(s) | Unique Params | Current Status |
| :---: | :--- | :--- | :---: | :--- |
| **1** | **Crop Recommendation** | Component A + I (XAI) | `46` (`40` primary) | `KNOWLEDGE_BASE_DEPENDENT` & `PARTIALLY_FEASIBLE` (`CP3` & `CP4` KBs built; ML `NOT STARTED`) |
| **2** | **Yield Prediction** | Component B + I (XAI) | `33` (`11` primary) | `FEASIBLE_WITH_CONDITIONS` (`4,734`-row 1997–2011 B1 split ready; ML `NOT STARTED`) |
| **3** | **Market Price Prediction** | Component C + I (XAI) | `9` (`8` primary) | `FEASIBLE_WITH_CONDITIONS` (Phase 6 `BLOCKED`; `CP2B` verified `Modal Price Rs./Quintal` on `81/96` pairs; ML `NOT STARTED`) |
| **4** | **Cost Estimation** | Component D | `18` (`13` primary) | `PARTIALLY_FEASIBLE` (`2,116` NSS partial cost rows + `CP2C` 2018–22 DES Telangana benchmarks) |
| **5** | **Profitability Calculation** | Component E | `11` (`4` primary) | `FEASIBLE_WITH_CONDITIONS` (Deterministic formula defined; awaits Modules 2, 3, 4) |
| **6** | **Natural-Factor Risk** | Component F | `15` (`8` primary) | `FEASIBLE_WITH_CONDITIONS` (`1997–2015` seasonal climate + `825` NSS natural loss obs; daily historical gap) |
| **7** | **Loss Analysis & Association Rules** | Component G + H + I (XAI) | `22` (`16` primary) | `FEASIBLE_WITH_CONDITIONS` (Reported Loss) / `NOT_CURRENTLY_FEASIBLE` (Confirmed Human Error) |
| **8** | **Fertilizer & Pesticide Recommendation** | Component J | `20` (`7` primary) | `KNOWLEDGE_BASE_DEPENDENT` (`CP5.1` done; `CP7` & `CP8` `PENDING`) |
| **9** | **Recommendation Engine** | Phase 9 Integration & Ranking | `6` (`2` primary) | `FEASIBLE_WITH_CONDITIONS` (`NOT STARTED`) |

*(Note: Individual module parameter counts sum to `181` in `parameter_mapping.csv` because shared parameters map to multiple modules; global unique conceptual parameters = **`109`**).*

### Detailed Module Breakdown

#### Module 1: Crop Recommendation (Components A + I)
1. **Objective:** Recommend agronomically suitable and rotation-compatible succeeding crops for a Telangana farm.
2. **Problem Addressed:** Prevents planting crops mismatched to soil pH, salinity, drainage, season, or preceding crop.
3. **Farmer Inputs:** Location (district/mandal), planned season, previous crop, soil type/pH/EC/NPK (when available), irrigation availability.
4. **Historical Data:** District soil features (`soil_features_district.csv`, 33 districts), `Nutrient.csv` (2026–27 state prior), UPAg/DES cultivation context. *(Experimental Kaggle NPK datasets are strictly isolated).*
5. **Knowledge Base:** `CP3` Crop Suitability KB (`structured_kb_v2_1`) + `CP4` Crop Rotation KB (`structured_kb_v2`).
6. **Internal Processing:** Deterministic rule filtering (`CP3` suitability + `CP4` rotation compatibility) followed by candidate ranking with ML/DL models (Phase 8).
7. **Proposed Algorithms:** Deterministic rule evaluator + Random Forest, XGBoost, Deep Neural Network, SHAP explanations.
8. **Expected Output:** Ranked feasible crop list with suitability flags, rotation rationale, and missing-evidence warnings.
9. **Dependencies:** Feeds Modules 2, 3, 4, 5, 8, 9; depends on `CP3`, `CP4`, `CP6`.
10. **Current Status:** `CP3` (`structured_kb_v2_1`) and `CP4` (`structured_kb_v2`) rule evaluators completed with documented coverage limitations; ML training `NOT STARTED`.
11. **Remaining Work:** Expand `E1` Telangana coverage for missing crops/pairs; train and compare RF/XGBoost/DNN in Phase 8.
12. **Limitations:** Zero farm-level longitudinal rotation panels; `6/10` priority crops have only limited suitability assessment and `3/14` rotation crops have limited conditional support.

#### Module 2: Yield Prediction (Components B + I)
1. **Objective:** Estimate expected crop yield (`tonnes/ha` or `kg/ha`) for candidate crops in a given district and season.
2. **Problem Addressed:** Provides the biological output basis required for revenue and profitability estimation.
3. **Farmer Inputs:** District, crop, season, area (`ha`), irrigation status.
4. **Historical Data:** `Indian_crop_production_yield_dataset.csv` (`4,734` verified `1997–2011` B1 rows), `climate_features_district_year_season.csv` (`3,762` TG rows), `soil_features_district.csv`, `CP2A` UPAg/DES modern APY (`2017–2025`, pending unit metadata).
5. **Knowledge Base:** Crop calendar & seasonal water/soil constraints (`CP3`).
6. **Internal Processing:** Chronological lag feature computation (`>= 1`-year and conservative `>= 2`-year lags), weather/soil context join, regression prediction.
7. **Proposed Algorithms:** XGBoost Regressor, Random Forest Regressor, Ridge/Linear baseline, DNN Regressor, SHAP.
8. **Expected Output:** Expected yield (`t/ha`) with prediction interval / historical variance.
9. **Dependencies:** Feeds Module 5 (Profitability); depends on Module 1 & Module 6 climate features.
10. **Current Status:** `yield_b1_analytical.parquet` (`4,734` rows: `3,341` train / `466` val / `927` test) and `yield_b1_conservative_lag_candidate.parquet` ready in DuckDB; model training `NOT STARTED`.
11. **Remaining Work:** Resolve `3,916` post-2012 scale-jump rows (`CHK-009`), verify UPAg unit metadata, train & evaluate Phase 8 models.
12. **Limitations:** District-level aggregation (not plot-level); `2013–2019` excluded due to ~100x scale jump; Cotton(lint) (`268` rows) & Coconut (`52` rows) excluded.

#### Module 3: Market Price Prediction (Components C + I)
1. **Objective:** Forecast prevailing seasonal mandi prices (`INR/quintal`) for candidate crops.
2. **Problem Addressed:** Prevents farmers from choosing high-yield crops that face low market prices at harvest.
3. **Farmer Inputs:** District / nearest AMC market, crop, expected harvest month/season.
4. **Historical Data:** `combined3.csv` (`405,171` cleaned Telangana rows, `2021–2024`), `Crop_Season_Wise_Price_Arrival_*.csv` (`81` rows, `2023–26`), MSP files.
5. **Knowledge Base:** Crop harvest window & MSP reference benchmarks.
6. **Internal Processing:** AMC-to-district mapping (`147` AMCs / `169` yards), seasonal aggregation, time-series / lag-based price forecasting.
7. **Proposed Algorithms:** Time-series models (SARIMA/Prophet/lagged XGBoost where daily/weekly continuity permits), seasonal baseline.
8. **Expected Output:** Expected modal price (`INR/qtl`) and seasonal price range.
9. **Dependencies:** Feeds Module 5 (Profitability).
10. **Current Status:** `BLOCKED` in Phase 6 (`CHK-008`); partially unblocked in `CP2B` (`Modal Price Rs./Quintal` empirically verified on `81/96` matched OGD pairs), but arrival units and full AMC-to-33-district mapping still require finalization; ML `NOT STARTED`.
11. **Remaining Work:** Finalize 169-yard LGD mapping and arrival unit verification; construct chronological price splits; train Phase 8 models.
12. **Limitations:** Mandi modal price != guaranteed farm-gate sale price; `809` `Model <= 0` and `6,687` bound violations quarantined in `combined3.csv`.

#### Module 4: Cost Estimation (Component D)
1. **Objective:** Estimate expected cultivation expenditure (`INR/ha`) across inputs (seed, fertilizer, pesticide, labor, irrigation, machinery).
2. **Problem Addressed:** Captures input cost differences between low-input (e.g., pulses) and high-input (e.g., cotton, chillies) crops.
3. **Farmer Inputs:** Crop, cultivated area (`ha`), irrigation source, management level.
4. **Historical Data:** NSS 77th Round Block 7 & Block 6 (`2,116` partial cost records, `2018–19` vintage), `CP2C` DES Telangana nominal cost benchmarks (`41` rows, `12` crops, `2018–22`).
5. **Knowledge Base:** Recommended seed/fertilizer/pesticide input quantities (`CP5`, `CP7`, `CP8`).
6. **Internal Processing:** Separate paid-out costs (`Cost A2` / `A2+FL`) from comprehensive costs (`Cost C2`), scale per hectare.
7. **Proposed Algorithms:** Benchmark lookup + regression/quantile estimation where sample size permits.
8. **Expected Output:** Estimated cultivation cost (`INR/ha`) with paid-out vs. comprehensive breakdown.
9. **Dependencies:** Feeds Module 5 (Profitability); uses `CP7`/`CP8` input norms.
10. **Current Status:** `PARTIALLY_FEASIBLE` (`nss_partial_cost_partitioned.parquet` + `CP2C` DES benchmarks ready; modeling `NOT STARTED`).
11. **Remaining Work:** Acquire 2023–2026 CACP/DES updates where available; adjust or flag 2018–22 nominal vintage; build cost estimator in Phase 8.
12. **Limitations:** NSS costs are `2018–19` vintage; `b6q4`/`b6q6` area unit nuances; item-level `b7q1` codes only recently decoded via `CP2D`.

#### Module 5: Profitability Calculation (Component E)
1. **Objective:** Compute expected net return (`INR`) and profit per hectare (`INR/ha`) for each feasible crop candidate.
2. **Problem Addressed:** Aligns crop selection with farmer economic welfare rather than yield maximization alone.
3. **Farmer Inputs:** Cultivated area (`ha`), risk preference.
4. **Historical Data:** NSS Block 6 realized sales (`b6q20`, `b6q22`) for historical context only.
5. **Knowledge Base:** Unit conversion rules (`1 tonne = 10 quintals`).
6. **Internal Processing:** Deterministic economic calculation combining Modules 2, 3, and 4 with propagated uncertainty bounds.
7. **Proposed Algorithms:** Deterministic formula (no separate ML model required):
   $$\text{Expected Net Profit (INR)} = \left(\text{Area}_{\text{ha}} \times \widehat{\text{Yield}}_{\text{t/ha}} \times 10 \times \widehat{\text{Price}}_{\text{INR/qtl}}\right) - \left(\text{Area}_{\text{ha}} \times \widehat{\text{Cost}}_{\text{INR/ha}}\right)$$
8. **Expected Output:** Expected revenue, total cost, net profit (`INR`), and profit uncertainty range.
9. **Dependencies:** Strictly depends on Modules 2, 3, 4; feeds Module 9.
10. **Current Status:** Equation and unit rules defined; implementation `NOT STARTED` (awaiting Modules 2–4).
11. **Remaining Work:** Implement deterministic calculator with uncertainty propagation in Phase 8/9.
12. **Limitations:** Sensitive to compounding errors from yield, price, and cost estimates; excludes post-harvest storage/transport unless explicitly parameterized.

#### Module 6: Natural-Factor Risk (Component F)
1. **Objective:** Quantify background weather and natural-calamity risk (drought, excess rainfall, heat stress) by district and season.
2. **Problem Addressed:** Separates unavoidable climate risk from management-induced losses.
3. **Farmer Inputs:** District, planned season, sowing window.
4. **Historical Data:** `climate_features_district_year_season.csv` (`3,762` TG rows, `1997–2015`), `rainfall_districtwise_daily_imd.csv` (`3,465` rows, Aug–Dec 2026 isolated), NSS `b16q7` (`825` natural-loss obs).
5. **Knowledge Base:** Crop-specific rainfall/temperature tolerances (`CP3`).
6. **Internal Processing:** Compute seasonal rainfall anomaly, temperature extremes, and historical natural-loss incidence.
7. **Proposed Algorithms:** Statistical risk indices (SPI/rainfall departure proxies) + classification/risk scoring.
8. **Expected Output:** District-season natural risk score and climate hazard flags.
9. **Dependencies:** Feeds Module 7 & Module 9.
10. **Current Status:** `FEASIBLE_WITH_CONDITIONS` (historical seasonal climate processed; modeling `NOT STARTED`).
11. **Remaining Work:** Acquire 2016–2025 daily/seasonal weather (e.g., IMD/NASA POWER) to support dry-spell/heat-event counts; build risk scorer in Phase 8.
12. **Limitations:** `1997–2015` data is seasonal (cannot compute daily dry spells); `RS-Session-251` excluded (`0` TG rows); `2026` IMD rainfall strictly isolated.

#### Module 7: Loss Analysis & Association Rules (Components G + H + I)
1. **Objective:** Analyze retrospective farmer-reported crop loss patterns and identify high-risk soil, crop, and input associations.
2. **Problem Addressed:** Highlights management and input-practice combinations correlated with elevated crop loss.
3. **Farmer Inputs:** Crop, soil type, irrigation source, planned input/pesticide practices.
4. **Historical Data:** NSS 77th Round (`2,098` Telangana observations / `958` canonical households; `1,273` non-natural loss partition; `2,098` association transactions).
5. **Knowledge Base:** `CP9` Management & Loss Sensitivity Registry (planned).
6. **Internal Processing:** Retrospective reported-loss classification (household-grouped splits), Apriori/FP-Growth association rule mining, SHAP feature attribution, and Phase 7 sensitivity scenarios.
7. **Proposed Algorithms:** Random Forest, XGBoost, Apriori/FP-Growth association rules, SHAP.
8. **Expected Output:** High-risk practice alerts, non-causal association rules, and sensitivity-based management risk warnings.
9. **Dependencies:** Depends on Module 6 (natural risk separation) and `CP9`; feeds Module 9.
10. **Current Status:** `nss_reported_loss_analytical.parquet` (`2,098` rows, `0` HH overlap) and `nss_association_transactions_partitioned.parquet` ready; `CP9` & ML `NOT STARTED`; `confirmed_human_error` (`PRM-080`) **`BLOCKED`** (`0/2,098` non-null).
11. **Remaining Work:** Execute `CP9` (loss sensitivity design) & `CP10` (scenarios); train retrospective loss classifiers and mine association rules in Phase 8.
12. **Limitations:** Retrospective 2018–19 survey data only; association rules show correlation, **not** causation; cannot establish confirmed human error or actual avoidable loss percentage.

#### Module 8: Fertilizer & Pesticide Recommendation (Component J)
1. **Objective:** Provide soil-test-based fertilizer recommendations and CIBRC-registered, IPM-aligned pest/disease guidance.
2. **Problem Addressed:** Reduces over-fertilization, nutrient imbalance, and unsafe/ineffective pesticide use.
3. **Farmer Inputs:** Selected crop, soil test N/P/K/pH (or district context fallback), target yield, observed pest/disease (optional).
4. **Historical Data:** `Nutrient.csv` (2026–27 state prior), `soil_features_district.csv` (33 districts). *(Experimental `data_core.csv` strictly excluded from production rules).*
5. **Knowledge Base:** `CP5` Nutrient Requirements, `CP6` Residual Nutrient Scenarios, `CP7` Fertilizer KB (STCR/PJTAU), `CP8` Pest & Pesticide KB (CIBRC/NCIPM).
6. **Internal Processing:** Compute nutrient requirement minus soil-available and residual nutrients (`CP5`/`CP6`/`CP7`); match crop-pest-molecule rules with PHI/ETL and non-chemical IPM (`CP8`).
7. **Proposed Algorithms:** Deterministic STCR equations + rule-based KB lookup + XAI explanation.
8. **Expected Output:** Recommended N-P2O5-K2O schedule, fertilizer product equivalents, and label-compliant IPM/pesticide advisory.
9. **Dependencies:** Depends on `CP5`–`CP8`; feeds Module 9.
10. **Current Status:** `CP5.1` (nutrient source discovery) completed; `CP5.2+`, `CP6`, `CP7`, `CP8` `PENDING`.
11. **Remaining Work:** Complete `CP5`–`CP8` KBs and implement deterministic fertilizer/IPM engine in Phase 9.
12. **Limitations:** No farm-level observed fertilizer/pesticide dose dataset exists in real Telangana data; requires farmer soil test for precision STCR dosing.

#### Module 9: Recommendation Engine (Phase 9 Integration & Ranking)
1. **Objective:** Orchestrate Modules 1–8 into a ranked, explainable, profit- and risk-aware decision output for the farmer.
2. **Problem Addressed:** Bridges fragmented agronomic, economic, and risk insights into an actionable recommendation.
3. **Farmer Inputs:** Unified Phase 7/9 inference input contract (`farm_location`, `previous_crop`, `cultivation_area_ha`, `planned_season`, `sowing_date`, `soil_available_n_p_k`, `irrigation_availability`).
4. **Historical Data:** Indirectly via Modules 1–8.
5. **Knowledge Base:** Integrated DuckDB KB (`CP11`).
6. **Internal Processing:** Suitability & rotation gating -> Yield/Price/Cost/Profit estimation -> Natural & Management Risk scoring -> Fertilizer/IPM attachment -> Multi-criteria ranking & XAI formatting.
7. **Proposed Algorithms:** Multi-criteria decision ranking + SHAP/rule-trace explainability.
8. **Expected Output:** `final_recommended_crop`, `expected_profit_rs`, risk scores, fertilizer/IPM guidance, `prediction_uncertainty`, and explicit data-availability warnings.
9. **Dependencies:** Depends on all Modules 1–8 and `CP11`.
10. **Current Status:** `NOT STARTED` (scheduled for Phase 9).
11. **Remaining Work:** Build backend orchestration API (Phase 9) and frontend dashboard (Phase 10).
12. **Limitations:** Output reliability is bounded by weakest upstream module (e.g., 2018–19 cost vintage, regional vs. farm-level soil data).

---

## 7. End-to-End System Architecture

The diagram below distinguishes **implemented/verified foundations** (Phases 1–6 and Phase 7 `CP1`–`CP5.1`) from **in-progress/planned components** (`CP5.2`–`CP12` and Phases 8–10).

```mermaid
flowchart TB
    subgraph L1["1. Farmer Input Interface (PLANNED - Phase 10)"]
        FI["Farmer Inputs: District/Mandal, Season, Previous Crop,<br/>Area (ha), Soil Test (N/P/K/pH), Irrigation"]
    end

    subgraph L2["2. Data & Knowledge Foundations"]
        direction LR
        OBS["Observed & Analytical Data (IMPLEMENTED - Phase 6 & CP2)<br/>DuckDB 12 Views | 90 Parquets | 59,472 Split Rows"]
        KB_DONE["Completed KBs (IMPLEMENTED - CP3 & CP4)<br/>Suitability KB v2.1 (13 rules) | Rotation KB v2 (13 rules)"]
        KB_PLAN["Upcoming KBs & Scenarios (IN PROGRESS / PLANNED - CP5..CP11)<br/>CP5 Nutrient | CP6 Residual | CP7 Fertilizer | CP8 IPM | CP9-10 Scenarios"]
    end

    subgraph L3["3. Agronomic Filtering & Feature Prep (PARTIAL)"]
        SUIT["Crop Suitability & Rotation Evaluators<br/>(IMPLEMENTED - Deterministic Python)"]
        FEAT["Feature Preparation & Soil Context Join<br/>(IMPLEMENTED for Historical Splits / PLANNED for Live Inference)"]
    end

    subgraph L4["4. Predictive & Analytical Models (PLANNED - Phase 8)"]
        direction LR
        M_CROP["Crop Suitability ML/DL<br/>(RF / XGBoost / DNN)"]
        M_YIELD["Yield Prediction<br/>(XGBoost / RF / Baseline)"]
        M_PRICE["Market Price Forecast<br/>(Time-Series / Lag ML)"]
        M_COST["Cost Estimation<br/>(DES/NSS Benchmark + Reg)"]
        M_RISK["Natural & Mgmt Risk<br/>(Climate + NSS + Apriori)"]
    end

    subgraph L5["5. Economic & Advisory Engine (PLANNED - Phase 9)"]
        PROFIT["Deterministic Profitability Calculator<br/>Profit = (Area x Yield x 10 x Price) - Cost"]
        AGRO["Fertilizer (STCR) & IPM/Pesticide Guidance<br/>(CP5-CP8 Rule Engine)"]
        XAI["Explainable AI (SHAP + Rule Traces)<br/>+ Data-Availability Warnings"]
    end

    subgraph L6["6. Farmer Dashboard (PLANNED - Phase 10)"]
        OUT["Ranked Crop Recommendations, Expected Profit,<br/>Risk Warnings & Input Schedules"]
    end

    FI --> SUIT
    FI --> FEAT
    KB_DONE --> SUIT
    KB_PLAN --> AGRO
    KB_PLAN --> FEAT
    OBS --> FEAT

    SUIT -->|Feasible Candidates| M_CROP
    FEAT --> M_CROP
    FEAT --> M_YIELD
    FEAT --> M_PRICE
    FEAT --> M_COST
    FEAT --> M_RISK

    M_CROP --> PROFIT
    M_YIELD --> PROFIT
    M_PRICE --> PROFIT
    M_COST --> PROFIT

    PROFIT --> XAI
    M_RISK --> XAI
    AGRO --> XAI
    XAI --> OUT
```

### Information Flow Explanation
1. **Input Capture (Planned):** A farmer enters location, planned season, previous crop, field area, irrigation availability, and optional soil test values.
2. **Deterministic Agronomic Gating (Implemented for covered crops):** The `CP3` suitability evaluator and `CP4` rotation evaluator filter out agronomically prohibited candidates (e.g., saline/waterlogged restrictions) and attach rotation evidence or missing-evidence flags.
3. **Feature Preparation & Context Enrichment (Implemented in Phase 6 for offline cohorts; Planned for live inference):** Historical district soil, seasonal climate, and lagged yield/price context are joined without temporal leakage.
4. **Predictive Modeling (Planned — Phase 8):** Candidate crops are scored by ML/DL models for suitability, expected yield, expected mandi price, cultivation cost, and natural/management risk.
5. **Profitability & Advisory Synthesis (Planned — Phase 9):** Net profit is computed deterministically; STCR fertilizer schedules and CIBRC-compliant IPM advisories are attached; SHAP and rule-trace explanations surface both recommendations and uncertainty/data-gap warnings.

---

## 8. Example System Workflow (Hypothetical Illustration)

> **Important Disclaimer:** The scenario below is a **hypothetical illustrative walkthrough** of how KrishiWise is intended to operate once Phases 7–10 are complete. All numbers below are **illustrative placeholders**, not actual trained model predictions or real farm outputs.

```mermaid
sequenceDiagram
    actor Farmer
    participant UI as Farmer Dashboard (Planned)
    participant KB as Suitability & Rotation KB (Implemented)
    participant ML as Yield/Price/Cost/Risk Models (Planned)
    participant Eng as Profit & XAI Engine (Planned)

    Farmer->>UI: Enter District=Nalgonda, Season=Rabi,<br/>PrevCrop=Paddy, Area=2.0 ha, Soil Test (pH 7.4, Low N)
    UI->>KB: Evaluate candidate Rabi crops after Paddy
    KB-->>UI: Eligible: Black gram (rice-fallow), Green gram (rice-fallow),<br/>Maize (conditional); Flag: Missing evidence for unverified crops
    UI->>ML: Request Yield, Price, Cost, Natural & Mgmt Risk
    ML-->>Eng: Hypothetical estimates + uncertainty intervals
    Eng-->>UI: Rank by Net Profit + STCR Fertilizer + IPM + XAI Warnings
    UI-->>Farmer: Display ranked crops, profit range & risk explanations
```

1. **Farmer Input:** A farmer in Nalgonda (Telangana) plans **Rabi** cultivation on **2.0 ha** following **Kharif Paddy**, with canal/borewell irrigation and a Soil Health Card showing pH `7.4` and low available Nitrogen.
2. **Suitability & Rotation Check (`CP3` + `CP4`):** KrishiWise checks suitability and rotation rules. It identifies **Paddy → Black gram** and **Paddy → Green gram** as verified Telangana rice-fallow sequences (`ROT-RULE-0009/0010`), and **Paddy → Maize** as conditionally supported, while flagging crops with missing regional evidence.
3. **Residual Nutrient & Fertilizer Logic (`CP5`–`CP7`, Planned):** Because Paddy removes substantial N and K, the residual nutrient scenario estimates low post-harvest available N, adjusting the fertilizer guidance for the next crop (accounting for legume BNF if a pulse is chosen).
4. **Yield, Price, Cost & Risk Estimation (Phase 8, Planned):** Models estimate expected yield (`t/ha`), seasonal mandi price (`INR/qtl`), cultivation cost (`INR/ha`), and natural/management risk scores.
5. **Profitability & Explainability (Phase 9, Planned):** KrishiWise ranks the candidates by estimated net profit, displays why each crop was ranked there (e.g., lower fertilizer cost for rice-fallow pulse vs. higher input cost for Maize), and attaches CIBRC-compliant pest advisories and data-confidence warnings.

---

## 9. Dataset Inventory

All datasets remain in the working project (`D:/final year project/datasets/`) and are **not** uploaded to this repository. Counts below are verified directly from `phase6/source_reconciliation_validation_final.csv` (`41` sources, `0` reconciliation discrepancies) and `cp2f_master_acquisition_manifest.csv` (`282` Phase 7 CP2 files).

### 9.1 Primary Real-World Datasets (Phase 5–6 Baseline)

| Dataset / Family | Source / Organization | Geography & Period | Raw Rows | Telangana Rows | Accepted / Usable | Modules Supported | Key Scientific Limitations & Status |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- | :--- |
| `Indian_crop_production_yield_dataset.csv` | Govt. of India / OGD APY compilation | All India (`1997–2019`) | `575,879` | `10,253` | `8,970` accepted (`4,734` in `1997–2011` B1 cohort) | Yield (Mod 2) | `3,916` (`2013–19`) excluded for ~100x scale jump (`CHK-009`); `1,264` quarantined; `19` rejected; `268` Cotton(lint) & `52` Coconut excluded |
| `crop_long_1997_2015.csv` & `crop_production.csv` | Govt. of India APY mirrors | All India (`1997–2015`) | `246,091` each | `5,649` each | `0` independent (`Superseded`) | Reference only | **Same underlying government data** as `Indian_crop_production_yield_dataset.csv`; excluded from training to prevent double-counting |
| `crop_yield.csv` | Public crop yield compilation | India (`1997–2020`) | `19,689` | `397` | `397` (state-level) | Yield (Mod 2) | State-level only (`crop_yield(1).csv` not separately on disk) |
| `climate_features_district_year_season.csv` | Historical district seasonal climate | India (`1997–2015`) | `83,220` | `3,762` | `3,762` | Yield (Mod 2), Nat. Risk (Mod 6) | Seasonal aggregates only (no daily dry-spell counts); cuts off at `2015` |
| `rainfall_districtwise_daily_imd.csv` | India Meteorological Dept. (IMD) | India (`Aug–Dec 2026`) | `76,383` | `3,465` | `3,465` (isolated) | Nat. Risk (Mod 6) | `2026` window only; strictly isolated from `1997–2019` historical training |
| `soil_features_district.csv` | District soil properties (33 districts) | Telangana (`33` dist) | `735` | `33` | `33` (context) | Crop Rec (Mod 1), Yield (Mod 2) | District-level averages only; boundary compatibility with 10-dist historical yield unverified (`B2` conditional) |
| `Nutrient.csv` & `soil.csv` | DAFW Soil Health Card / District soil | Telangana (`2026–27` / static) | `27` / `673` | `1` / `34` | `1` / `34` (context) | Mod 1, Mod 8 | `Nutrient.csv` is `2026–27` state prior (prohibited for `1997–2019` features); `soil.csv` micronutrient denominator unverified |
| `WISE3_SITE.csv` & `WISE3_HORIZON.csv` | ISRIC WISE Soil Profile Database | Global (`Telangana profiles`) | `10,253` / `47,833` | `11` / `62` | `11` / `62` (reference) | Mod 1 | Sparse point profiles; reference context only |
| `combined3.csv` | AGMARKNET / Mandi price compilation | Telangana (`2021–2024`) | `414,348` | `414,348` | `405,171` cleaned | Price (Mod 3) | `190` exact dupes; `8,987` quarantined (`809` `Model<=0`, `6,687` bound violations); `BLOCKED` in Phase 6 pending unit/AMC verification |
| `Crop_Season_Wise_Price_Arrival_*.csv` | Govt. / OGD seasonal price & arrival | India / TG (`2023–26`) | `81` | `81` | `81` (reference) | Price (Mod 3) | Small aggregate sample; used in `CP2B` to verify `Modal Price Rs./Quintal` |
| **NSS 77th Round Schedule 33.1** (`35` CSVs in `Data_in_CSV/`) | MoSPI / NSSO, Govt. of India | All India (`2018–19`, Visits 1 & 2) | `~58k/57k` HHs | `2,098` Block 16 obs (`958` HHs) | `2,098` loss obs; `2,116` cost obs | Cost (Mod 4), Loss (Mod 7) | `2018–19` vintage; `confirmed_human_error` all-`NULL`; `49,010` lineage links audited |
| `datafile (1).csv` & `S-7-3-48-992.pdf` | Minimum Support Price (MSP) tables | All India | `49` / `10` | `49` / `5` | Reference | Price (Mod 3) | National statutory floor prices, not realized farm-gate prices |
| `RS-Session-251-AU3068-Annexure-I.csv` | Rajya Sabha natural-calamity annexure | Non-Telangana | — | `0` | `0` (**Rejected/Excluded**) | — | Zero Telangana observations; excluded |

### 9.2 Supplementary Real-World Datasets (Phase 7 `CP2A–2F`, `282` Files)

In Phase 7 Checkpoint 2, **`282` supplementary files** were inventoried (`235` supporting API artifacts, `16` original observations, `14` documentation files, `11` Telugu PDFs, `4` standardized candidates, `1` superseded, `1` equivalent copy):
- **UPAg & DES Telangana Crop Production (`CP2A`):** Modern `32`-district APY series (`2017–2025`), confirmed geographically compatible with `33` LGD districts.
- **Telangana Horticulture (`CP2F`):** `50/50` worksheets extracted into `21,318` standardized candidate rows (`20,672` district detail, `646` state total, `158` crops, `2021–2025`).
- **AGMARKNET Verification (`CP2B`):** `96` matched OGD price/arrival records (`81/96` verified `Modal Price Rs./Quintal`).
- **DES Telangana Cultivation Costs (`CP2C`):** `41` state nominal cost benchmark rows across `12` crops (`2018–2022`), upgrading `PRM-094`.
- **NSS Schedule 33.1 Codebooks (`CP2D`):** MoSPI Catalog 157/156 PDFs resolving `b5q14`, `b6q6`, `b6q18`, `b7q1/5/6`, `b15q1`, and `MLT/100` weight scaling.
- **Telangana LGD Geography (`CP2E`):** Official 33-district and mandal reference tables.

### 9.3 Experimental Datasets (Strictly Isolated)

Experimental/Kaggle datasets (`Train Dataset.csv` `18,079` raw -> `7,165` deduplicated, `Test Dataset.csv` `18,079` -> **`100%` duplicate, blocked**, `data_core.csv` `8,000`, `Soil Nutrients.csv` `15,400`, `Crop Recommendation using Soil Properties and Weather Prediction.csv` `3,867`, `dataset.csv` `620`, `agriculture_dataset.csv` `50`, `Test.csv` `2,718`) are **strictly isolated** in `data/splits/experimental/` and `data/quarantine/` (`indian_agriculture_realistic_dataset.csv`: `15,000` rows quarantined). They are **never** mixed with real Telangana analytical cohorts.

### 9.4 Agronomic & Scientific Knowledge Sources (Phase 7 `CP3–CP5`)

- **Telangana Regional (`E1`):** *Vyavasaya Padipantalu* 2026 (`11` monthly Telugu PDFs, `572` scanned pages — Jan–Nov 2026), PJTAU (*Vyavasaayam Diksoochi* — offline manual acquisition pending).
- **National (`E2`):** ICAR Kharif 2025 Handbook (`ICAR_KHARIF_2025`), ICAR-IIMR, ICAR-IISS / AICRP-STCR, ICAR-IIRR.
- **Non-Regional Supporting (`E3`):** TNAU Agritech Portal (`TNAU_AGRI_2020`, `77` pages; `TNAU_HORT_2020`, `44` pages).
- **International (`E4`):** FAO reference publications.

---

## 10. Dataset Verification Methodology

Every dataset underwent a 16-point verification protocol across Phases 3–6:
1. **Source Authenticity & Provenance:** SHA-256 hashing of all `92` raw files (`0` mismatches) and source URL/catalog verification.
2. **Geographical Filtering & Telangana Relevance:** Non-Telangana records rejected (e.g., `RS-Session-251` excluded with `0` Telangana rows).
3. **Column-Level & Data-Type Inspection:** `649` active columns verified (`268` string, `130` integer, `251` float; `0` `UNKNOWN` in active schemas).
4. **Missing-Value & Outlier Analysis:** Bounds checks (e.g., `combined3.csv` `809` `Model <= 0` and `6,687` min/max/modal bound violations quarantined).
5. **Duplicate Detection:** Exact duplicate removal (`190` in `combined3.csv`, `10,914` in `Train Dataset.csv`, `18,079` = `100%` in `Test Dataset.csv`).
6. **Measurement-Unit Verification:** Flagged `2013–2019` yield `~100x` scale jump (`3,916` rows excluded as `INCONSISTENT_MEASUREMENT_SCALE`), Cotton(lint) bale-vs-tonne ambiguity (`268` rows), Coconut count-based production (`52` rows), and NSS `b6q18` unit dependence on `b6q3`.
7. **Temporal Coverage & Leakage Prevention:** Prohibited `2026–27` `Nutrient.csv` and `Aug–Dec 2026` IMD rainfall from leaking into `1997–2019` historical splits.
8. **Geographic Boundary Changes:** Separated `10`-district historical yield (`B1`) from `33`-district modern soil joins (`B2` conditional cohort).
9. **Crop Identity Consistency:** Canonical crop IDs (`445` entries in Phase 5 `crop_mapping.csv`; verified `0` ID-name mismatches in `CP4`).
10. **Experimental Dataset Isolation:** Strictly quarantined `indian_agriculture_realistic_dataset.csv` (`15,000` rows) and isolated Kaggle splits.
11. **Disposition Classification:** Every source reconciled (`41/41` `PASS`, `0` discrepancies) into `Accepted`, `Exact_Duplicates`, `Quarantined`, `Rejected`, `Deferred`, or `Superseded_or_Reference`.

---

## 11. Parameter Registry and Data Availability

KrishiWise defines **109 unique conceptual parameters** (`PRM-001` through `PRM-109`), mapped across `181` module-specific rows in `phase3/parameter_mapping.csv`. Their final availability classification (`phase6/parameter_availability_final.csv` and preserved in `CP2F`) is summarized below:

| Availability Category | Parameter Count | Description & Examples |
| :--- | :---: | :--- |
| **Conditional observed values** | `33` | Observed in real data subject to unit, vintage, or boundary conditions (e.g., historical yield, mandi prices, NSS expenses/losses) |
| **Regional context** | `21` | District/state-level priors (e.g., 33-district soil properties, 2026–27 SHC state prior, seasonal climate) |
| **Available observed values** | `14` | Directly observed and verified in Telangana datasets (e.g., district, year, season, crop, area, production) |
| **Farmer-provided inputs** | `13` | Supplied at inference time by the user (e.g., `farm_location`, `previous_crop`, `cultivation_area_ha`, `planned_season`, `sowing_date`, `soil_available_n_p_k`, `irrigation_availability`) |
| **Knowledge-base requirements** | `10` | Curated in Phase 7 KBs (e.g., crop suitability rules, rotation compatibility, STCR fertilizer norms, CIBRC IPM rules) |
| **Future model outputs** | `9` | Generated in Phase 8/9 (e.g., predicted yield, predicted price, expected profit, risk scores, `final_recommended_crop`) |
| **Scenario-only information** | `3` | Bounded post-harvest residual N, P, K (`PRM-041..043`) |
| **Derived information** | `2` | Deterministically derived from verified inputs/outputs |
| **Missing information** | `2` | Not present in available datasets (e.g., farm-level irrigation quantity `PRM-057`) |
| **Scientifically unsupported information** | `2` | Cannot be established from current data (e.g., `confirmed_human_error` `PRM-080`, quantified real-world avoidable loss) |
| **Total Unique Parameters** | **`109`** | **100% of `PRM-001`..`PRM-109` preserved without renumbering** |

*(In `CP2F`, `25` of the `109` parameters received verification upgrades—`11` NSS codebook verifications, `7` modern 33-district UPAg compatibility confirmations, `3` mandi modal price unit verifications, `1` modern APY acquisition, `1` 2018–22 DES cost benchmark upgrade, and `2` confirmed retained-null unsupported flags—while keeping the 10-category taxonomy intact.)*

---

## 12. Data Preprocessing and Engineering

Completed in Phases 5–6 (`scripts/preprocessing/00..06`, `scripts/integration/07..07b`, `scripts/splitting/08`):
- **Immutable Raw Preservation:** `92` raw files (`57` root + `35` `Data_in_CSV/`) verified by SHA-256 (`0` modifications).
- **Canonical Standardization:** `66` district mappings (`33` modern `EXACT_MATCH` + `33` historical/conditional), `445` crop mappings, `8` season mappings (strictly separating agricultural seasons from NSS visit periods), and `10` unit conversion rules.
- **Data Quality & Quarantine:** `15` formal quality rules separating exact duplicates from conflicting repeated keys (`feature_vector_id`) and unit anomalies.
- **Feature Engineering (`243` data rows / `244` CSV lines in `analytical_feature_registry_final.csv`):** `165` `IMPLEMENTED_FEATURE` + `78` `PRESERVED_PHASE3_REQUIREMENT` *(earlier closure summary text noted `244` by counting the CSV header line)*, including `>=1`-year and conservative `>=2`-year lagged yield features (`yield_b1_conservative_lag_candidate.parquet`, `19` matched predictors).
- **Leakage-Free Splitting (`59,472` manifest rows across `12` partitioned datasets):**
  - **Yield (`B1`, `1997–2011`, `4,734` rows):** Strict chronological split — Train `1997–2006` (`3,341`), Val `2007–2008` (`466`), Test `2009–2011` (`927`). (`B2` conditional 33-district research cohort mirrors `4,734` rows 1:1).
  - **NSS Reported Loss (`2,098` obs / `958` canonical HHs):** Household-grouped split — Train `670` HHs (`1,514` obs), Val `144` HHs (`272` obs), Test `144` HHs (`312` obs) with **`0` household overlap**, inherited by `1,273` non-natural, `2,098` association, and `2,116` partial-cost partitions.
  - **Experimental Crop Rec (`7,165` rows / `6,814` unique FVs):** Grouped split — Train `5,009`, Val `1,068`, Test `1,088` with **`0` `feature_vector_id` overlap**.
- **Lineage Tracking:** `49,010` NSS lineage bridge rows (`36,422` base CSV + `12,588` expanded 6-block links) audited with `0` orphans and `0` duplicate logical links.

### Major Scientific Decisions
1. Historical `10`-district records are **not** silently treated as modern `33`-district records (`B1` vs. `B2`).
2. State-level nutrient priors (`Nutrient.csv`, 2026–27) are **never** used to reconstruct farm-level NPK or historical `1997–2019` soil features.
3. Observed succeeding crops in survey/APY data do **not** constitute optimal crop recommendations (`CP3.1A` reclassification to `OBSERVED_CULTIVATION_CONTEXT_ONLY`).
4. Realized post-sowing weather is **never** treated as pre-sowing decision information.
5. Wholesale mandi modal prices are **not** equated to guaranteed farm-gate sale prices.

---

## 13. Database Architecture

```mermaid
flowchart LR
    RAW["Raw Layer<br/>92 Immutable Files<br/>(57 root + 35 NSS CSVs)"] --> PROC["Processed Layer<br/>41 Parquets (Domain-Cleaned)"]
    RAW --> QUAR["Quarantine & Rejected<br/>6 Quarantined + 2 Rejected Parquets"]
    PROC --> INTERIM["Interim Context Layer<br/>3 Parquets (Soil 33-dist, 2026 Rain, 1997-2015 Climate)"]
    PROC --> SPLITS["Dataset Splits Layer<br/>26 Parquets (59,472 Manifest Rows)<br/>real / conditional / experimental"]
    SPLITS --> DUCK["Analytical DuckDB Layer<br/>krishiwise_analytical.duckdb (v2.0.1)<br/>12 Read-Only Views across 4 Schemas"]
    SUPP["Supplementary Observed (CP2)<br/>282 Files (UPAg, Horti, DES, AGMARKNET)"] -.->|Pending Integration| DUCK
    KB["Agronomic KB Layer (Phase 7)<br/>CP3 v2.1 (11 tables) | CP4 v2 (19 tables)<br/>CP5..CP8 (In Progress/Pending)"] -.->|CP11 Integration| DUCK
    SCEN["Future Scenario & Synthetic Layers<br/>Domain L (6 Tables, is_synthetic=1)<br/>Currently EMPTY (0 rows)"] -.->|CP10 Isolated| DUCK
```

### Verified Storage & Database Statistics
- **Logical Schema (`database_schema.sql`):** `79` tables, `540` columns across Domains A–L (validated in DuckDB `2.0.1` and SQLite in-memory with `0` syntax errors). Includes Domain A (`8` lineage/provenance tables), Domain K (`10` empty Agronomic KB schemas), and Domain L (`6` empty Synthetic schemas with `is_synthetic = 1`).
- **Physical Parquet Inventory (`phase6_dataset_inventory_final.csv`):** `90` Parquets (`41` `processed/`, `26` `splits/`, `12` `analytical/`, `6` `quarantine/`, `3` `interim/`, `2` `rejected/`).
- **Analytical Database (`krishiwise_analytical.duckdb`):** `12` read-only views across `4` isolated schemas (`real`, `conditional`, `experimental`, `lineage`), verified with `0` non-null `confirmed_human_error` (`CHK-007`).

---

## 14. Completed Implementation Phases (Phases 1–6)

| Phase | Approved Name & Focus | Key Implemented Outputs & Verified Metrics | Validation & Limitations |
| :---: | :--- | :--- | :--- |
| **Phase 1–2** | **Dataset Acquisition & Initial Inventory** | Collected `92` raw files (`57` root + `35` NSS CSVs) covering crop production, climate, soil, market prices, MSP, NSS 77th Round, and experimental benchmarks. | `92/92` SHA-256 hashes locked in `raw_data_manifest.csv`. |
| **Phase 3** | **Parameter Mapping & Data Dictionary** | Defined `109` conceptual `Parameter_ID`s (`181` module-specific mappings); audited `1,537` columns (`649` active types, `0` `UNKNOWN`); mapped `39` NSS variables. | `0` structural errors; `4` NSS codebooks & `combined3.csv` units carried as unresolved. |
| **Phase 4** | **Data Gap Analysis & Feasibility** | Assessed `109` parameters & `15` tasks (`8` `FEASIBLE_WITH_CONDITIONS`, `2` `PARTIALLY_FEASIBLE`, `3` `KNOWLEDGE_BASE_DEPENDENT`, `1` `SIMULATION_ONLY`, `1` `NOT_CURRENTLY_FEASIBLE`); cataloged `9` external sources (`SRC-001`..`009`). | `confirmed_human_error` (`PRM-080`) & quantified avoidable loss marked `NOT_CURRENTLY_FEASIBLE`. |
| **Phase 5** | **Database Architecture & Standardization** | Designed `79`-table, `540`-column schema (DuckDB `2.0.1` + SQLite); built `district_mapping` (`66`), `crop_mapping` (`445`), `season_mapping` (`8`), `unit_conversion_registry` (`10`), `15` quality rules, `23` join validations. | `0` SQL syntax errors; `4` joins explicitly `PROHIBITED` to prevent leakage. |
| **Phase 6** | **Preprocessing, Integration, Splitting & Final Handover** | Built `90` Parquets, `59,472`-row split manifest (`12` datasets, `0` HH/FV overlap), `49,010`-row NSS lineage bridge, `244`-row feature registry, `12`-view read-only DuckDB, and `95` hashed Phase 6 reports. | `09_final_validation.py` v2.1: **`7 PASS / 0 FAIL / 1 WARNING`** (`CHK-009` post-2012 yield scale) **`/ 2 BLOCKED`** (`CHK-008` market prices, `CHK-010` human-error ground truth). |

---

## 15. Current Phase 7 Implementation Overview

**Phase 7** establishes verified agricultural knowledge bases and scientifically bounded scenario designs *before* any Phase 8 machine learning model training begins.

| Checkpoint | Approved Name | Purpose & Key Deliverables | Current Status |
| :---: | :--- | :--- | :--- |
| **CP1** | **Gap Prioritization** | Prioritized `109`-parameter gaps (`P0-1` yield scale/2020–26, `P0-2` market units/yards, `P0-3` costs, `P1-1` agronomic/CIBRC KB, `P1-2` inference contract). | `COMPLETED` |
| **CP2** | **Additional Real-Data & Documentation Acquisition** (`CP2A`–`CP2F`) | Acquired & inventoried `282` supplementary files: UPAg/DES APY (`CP2A`), AGMARKNET price verification (`CP2B`), DES 2018–22 costs (`CP2C`), NSS Schedule 33.1 PDFs (`CP2D`), LGD geography (`CP2E`), `21,318`-row Horticulture standardization (`CP2F`). | `COMPLETED WITH LIMITATIONS` |
| **CP3** | **Crop Suitability Knowledge Base** (`CP3.1`–`CP3.5` + `v2_1`) | Extracted Telugu & English suitability evidence, built `11`-table KB (`structured_kb_v2_1`), deterministic evaluator (`29/29` tests). | `COMPLETED WITH LIMITATIONS` |
| **CP4** | **Crop Rotation Knowledge Base** (`CP4.1`–`CP4.5`) | Built `19`-table rotation KB (`structured_kb_v2`), deterministic evaluator (`45/45` tests, `6/6` CP3–CP4 interop). | `COMPLETED WITH LIMITATIONS` |
| **CP5** | **Nutrient Requirements & Removal** | **`CP5.1`** (Source Discovery): Defined `17` concepts, `20` dimensions, STCR semantics, stoichiometric conversions, `40`-field schema, `21` reports, Core 30 matrix, `7` Telugu articles indexed. **`CP5.2+`**: Extraction & KB build pending. | **`CP5.1` COMPLETED** / `CP5.2+ PENDING` |
| **CP6** | **Residual Nutrient Scenario Design** | Design bounded post-harvest residual N/P/K mass-balance scenarios (`PRM-041..043`). | `PENDING` |
| **CP7** | **Fertilizer Knowledge Base** | Extract STCR/PJTAU fertilizer norms (`PRM-060..063`, `PRM-108`). | `PENDING` |
| **CP8** | **Pest & Pesticide Knowledge Base** | Extract CIBRC-registered molecules, PHI, ETL, and non-chemical IPM (`PRM-065..067`, `PRM-108`). | `PENDING` |
| **CP9** | **Management & Loss Sensitivity Design** | Design bounded management-sensitivity mechanisms grounded in agronomic literature. | `PENDING` |
| **CP10** | **Scientifically Justified Scenario Generation & Validation** | Generate & physically validate bounded scenarios (`is_synthetic = 1`), strictly isolated from real splits. | `PENDING` |
| **CP11** | **Knowledge Base Integration** | Integrate all Phase 7 KBs and scenarios into DuckDB Domain K & Domain L schemas. | `PENDING` |
| **CP12** | **Final Phase 7 Validation & Phase 8 Handover** | End-to-end Phase 7 audit and formal handover to Phase 8 ML/DL training. | `PENDING` |

---

## 16. Crop Suitability Knowledge Base (CP3)

- **Active Version:** **`structured_kb_v2_1`** (narrowly scoped update from `structured_kb_v2` to restore `7` `E2` cells inadvertently dropped during CP3.5 matrix aggregation; `0` canonical crop ID mismatches verified in `CP4`).
- **Source Discovery & Extraction:** Audited `11` *Vyavasaya Padipantalu* 2026 Telugu PDFs (`572` scanned image pages with `0` extractable characters -> visual inspection), plus ICAR/TNAU/FAO sources. Reclassified observed cultivation (`UPAg`, `Horticulture`, `NSS b5q12`) as `OBSERVED_CULTIVATION_CONTEXT_ONLY` (`CP3.1A`).
- **Evidence & Rule Counts:** `63` evidence records (`15` `E1` Telangana, `10` `E2` National, `30` `E3` Non-regional, `7` `E4` FAO, `1` `CONFLICT_UNRESOLVED` quarantined); `13` structured rules (`9` `E1` Telangana-eligible, `4` `E2` conditional); `8` management advisories; `18` conditions across `11` tables.
- **Rule Semantics Separation:** Strictly distinguishes **Crop Suitability Constraints** (e.g., `RULE-0008` Jowar prohibition in saline/alkaline or waterlogged soils), **Cultivation-Method Constraints** (`RULE-0005` AWD irrigation), **Agricultural Operation Constraints** (`RULE-0001`), **Management Advisories**, and **Missing Evidence**.
- **Coverage & Readiness (`10` Priority Crops × `21` Dimensions = `210` Cells in `v2_1`):** `23` `RECONCILED_TELANGANA_CANDIDATE`, `33` `REFERENCE_ONLY_NO_TELANGANA_RULE`, `1` `QUARANTINED_CONFLICT`, `153` `MISSING_EVIDENCE`.
  - `6` crops `LIMITED_ASSESSMENT_SUPPORTED` (Paddy, Maize, Jowar, Red gram, Groundnut, Bengal gram), `2` `MANAGEMENT_ADVISORY_ONLY` (Cotton, Soybean), `2` `REFERENCE_ONLY` (Chillies, Turmeric). **Zero crops** support comprehensive suitability scoring yet.
- **Software Validation:** `29/29` deterministic rule-evaluator tests passed (`cp3_extended_rule_test_results.csv`). *Passing software tests verifies deterministic rule execution, **not** real-world agricultural prediction accuracy.*

---

## 17. Crop Rotation Knowledge Base (CP4)

- **Active Version:** **`structured_kb_v2`** (`19` tables across DuckDB, CSV, and Parquet; `39` files verified unchanged in `CP5.1`).
- **Scope & Canonical Identity:** Verified `0` crop ID mismatches across `10` core + `4` extended crops (`14` total; `100` directed core pairs).
- **Evidence & Rule Counts:** `29` evidence records (`26` `E1`, `1` `E2`, `2` `E3`), `13` active rotation rules (`2` Telangana-eligible rice-fallow `ROT-RULE-0009/0010` Paddy→Black gram/Green gram; `9` conditional regional; `2` green-manure conditional `ROT-RULE-0007/0008`), `3` multi-crop sequences (`9` stages), `6` intercropping advisories (e.g., `ROT-EV-0028` Red gram+Turmeric 1:4/1:6, `ROT-EV-0029` Red gram+Maize 1:2/1:4), `1` alternative-crop advisory, `1` contextual monocropping risk advisory, and `5` nutrient mechanism records handed over to `CP5`.
- **14-Crop Readiness:** `3` `LIMITED_CONDITIONAL_ROTATION_SUPPORTED` (Paddy, Cotton, Soybean), `1` `GREEN_MANURE_RELATIONSHIP_ONLY` (Green gram), `1` `MANAGEMENT_ADVISORY_ONLY` (Red gram), `9` `INSUFFICIENT_ROTATION_EVIDENCE`.
- **Scientific Safeguards:** Missing rotation evidence does **not** imply crop incompatibility; green manure cultivation (e.g., incorporating Green gram at 50% flowering, `45–60` DAS) is strictly separated from commercial grain cultivation.
- **Software Validation:** `45/45` deterministic tests passed (`28` original + `12` extended + `5` CP3–CP4 interop) and `6/6` CP3–CP4 interoperability cases passed.

---

## 18. Nutrient Requirements and Residual Nutrient Research (CP5)

**Checkpoint 5.1 (`CP5.1` — Source Discovery) is completed** (`21` reports generated under `reports/phase7/checkpoint5/nutrient_requirements/`); extraction (`CP5.2+`) has not yet begun.

- **Parameter & Handover Scope:** Mapped `16` original parameters (`PRM-026`, `PRM-029..043`), keeping fertilizer-dose parameters (`PRM-060..063`) separated for `CP7`. Verified `5` `CP4` nutrient mechanism records (`ROT-EV-0022..0025, 0027`, flagging unresolved fresh/dry weight basis on `ROT-EV-0022` paddy straw and `ROT-EV-0027` green gram).
- **Scientific Semantics & Conversions:** Defined `17` distinct nutrient concepts (`cp5_nutrient_semantics_registry.csv`), `20` nutrient dimensions, STCR target-yield coefficient semantics (`NR`, `Cs`, `Cf`, `Co`), stoichiometric conversions ($\text{P}_2\text{O}_5 \to \text{P} = 0.4364$, $\text{K}_2\text{O} \to \text{K} = 0.8301$), biomass weight-basis safeguards (fresh vs. dry), and a `40`-field extraction schema.
- **Source Discovery & Core 30 Matrix:**
  - Indexed `7` *Vyavasaya Padipantalu* 2026 Telugu nutrient articles (`6` queued for visual extraction in `CP5.2`: `Feb p.22`, `May p.29`, `Jun p.18`, `Jun p.35`, `Sep p.36`, `Oct p.15`), `TNAU_AGRI_2020` (`19` STCR pages, `E3`), `TNAU_HORT_2020` (`E3`), and `ICAR_KHARIF_2025` (`4` fertilizer pages routed to `CP7`).
  - Core 30 Crop-Nutrient Matrix: `26` `SUPPORTING_NON_REGIONAL_EVIDENCE` (`E3`), `3` `NOT_YET_LOCATED` (Soybean), `1` `MEASUREMENT_BASIS_UNRESOLVED` (Paddy N).
  - Offline ICAR/PJTAU publications (`ICAR_IISS_STCR`, `PJTAU_DIKSOOCHI`, `ICAR_IIRR_NUTRIENT`, `ICAR_IIPR_IIOR_CICR`) are **documented as manual-acquisition requirements** and are **not** yet locally acquired or verified.
- **Planned CP5 → CP6 → CP7 Linkage:** `CP5` supplies verified crop nutrient uptake/removal and STCR `NR` coefficients -> `CP6` uses them to bound post-harvest residual nutrient balances -> `CP7` combines soil-test indices and target-yield equations into fertilizer recommendations.

---

## 19. Human-Factor Loss Analysis

KrishiWise's approved objective includes investigating **more than 100 potential farming loss mechanisms** across management domains where supported by agricultural knowledge and scientific sources:
- Crop selection & rotation errors (monocropping, unsuitable soil/season)
- Nutrient & fertilizer management problems (under/over-application, wrong timing, imbalanced N:P:K)
- Irrigation management problems (moisture stress at critical stages, waterlogging)
- Planting, sowing, seed & variety selection issues
- Pest, disease & weed management problems (missed ETL, wrong molecule/dose, resistance)
- Harvest, post-harvest/storage & cultivation expenditure inefficiencies

**Current Implementation Status:** The >100-mechanism registry is **planned (`CP9`), not yet implemented**.
- **What NSS 77th Round Actually Provides (`2,098` Telangana rows):** `936` no loss; `825` natural-factor (`771` drought/inadequate rainfall, `19` flood, `35` other natural); `299` disease/insect/animal; `38` other causes.
- **Scientific Guardrails:**
  1. Biological damage (`299` rows) is **not** automatically labelled human error.
  2. Observed loss causes in cross-sectional survey data do **not** establish causal responsibility.
  3. Association rule mining identifies **co-occurring risk patterns**, not causal proof.
  4. `confirmed_human_error` (`PRM-080`) remains `0 / 2,098` non-null (`BLOCKED`).

---

## 20. Scientifically Justified Synthetic Data Strategy

Because several required parameters are absent from real Telangana datasets—specifically post-harvest residual NPK (`PRM-041..043`), irrigation quantity (`PRM-057`), actual farm fertilizer/pesticide dosages (`PRM-060`, `PRM-064`), and counterfactual avoidable loss (`PRM-079`)—Phase 7 (`CP6`, `CP9`, `CP10`) plans **scientifically justified, physically bounded scenarios**.

- **Zero Synthetic Data Generated So Far:** `0` synthetic rows exist (`data/scenarios/` and `data/synthetic/` are empty).
- **Planned Scenario Families (`phase_7_scenario_eligibility_plan.md`):**
  1. **Residual Nutrient Balance Scenarios (`CP6`):**
     $$\text{Residual}_{\text{avail}} = \text{Initial}_{\text{avail}} + \text{Fertilizer}_{\text{avail}} + \text{BNF} - \text{Crop}_{\text{removal}} - \text{Bounded}_{\text{losses}}$$
     Enforces non-negative pools, separates total soil stock (`g/kg`) from plant-available pools (`kg/ha`), and bounds removal by `CP5` coefficients.
  2. **Fertilizer Response & Irrigation Sensitivity Scenarios (`CP9–CP10`):** Uses diminishing-returns Mitscherlich / quadratic-plateau curves (never assuming monotonic infinite yield growth).
  3. **Hypothetical Management-Loss Sensitivity Scenarios (`CP9–CP10`):** Explores bounded yield/profit sensitivity to sub-optimal management.
- **Prohibited Actions:** Never generate synthetic market prices (`combined3.csv`), never generate synthetic `confirmed_human_error` labels, never mix synthetic rows (`is_synthetic = 1`) into real training/test splits, and never use synthetic scenarios as independent real-world validation data.

---

## 21. Machine Learning and Deep Learning Strategy

**Current Model Status:** **Zero models have been trained** (`Phase 8: NOT STARTED`). No accuracy, F1, R², or RMSE metrics exist yet.

| Analytical Component | Problem Type | Candidate Models | Primary Inputs | Target / Output | Data Feasibility & Baseline | Validation & Metrics |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Crop Suitability & Recommendation** | Multi-class / Multi-label Ranking + Rule Filter | `CP3/CP4` Rules + Random Forest, XGBoost, DNN | Soil, climate, season, prev crop, location | Feasible crop scores | `PARTIALLY_FEASIBLE` (KB-dependent; real farm labels limited) | Stratified/Group CV; Top-k Accuracy, Macro-F1, Profit@k |
| **Yield Prediction** | Tabular Regression | XGBoost, Random Forest, DNN, Ridge Baseline | Crop, district, season, lagged yield, climate, soil | `yield_t_ha` | `FEASIBLE_WITH_CONDITIONS` (`4,734` B1 rows ready) | Chronological split (`1997–2006` / `07–08` / `09–11`); RMSE, MAE, R² |
| **Market Price Estimation** | Time-Series / Lag Regression | SARIMA / Prophet / Lagged XGBoost (where frequency permits) | District/AMC, crop, month/season, lagged prices | `modal_price_inr_qtl` | `FEASIBLE_WITH_CONDITIONS` (pending `CP2B` full yard/unit integration) | Chronological split; MAPE, RMSE, MAE |
| **Cultivation Cost Estimation** | Benchmark + Regression | DES/NSS Benchmark Lookup + Quantile/Ridge Reg | Crop, area, irrigation, input norms | `cost_inr_ha` (`A2+FL`, `C2`) | `PARTIALLY_FEASIBLE` (`2018–22` nominal benchmarks) | Group/Crop CV; MAE, MAPE |
| **Profitability Estimation** | **Deterministic Calculation** | Algebraic Equation *(no ML required)* | Pred Yield, Pred Price, Est Cost, Area | `expected_profit_rs` + bounds | Depends on Yield, Price, Cost | Unit & uncertainty-propagation audit |
| **Management-Related Loss Analysis** | Classification + Association Rules | RF, XGBoost, Apriori / FP-Growth, SHAP | NSS HH/block features, crop, soil, inputs | `reported_loss` (retrospective), risk rules | `FEASIBLE_WITH_CONDITIONS` (`2,098` obs, `0` HH overlap) | HH-grouped CV; PR-AUC, F1, Support/Confidence/Lift |
| **Fertilizer & Pesticide Guidance** | **Deterministic + Rule-Based KB** | STCR Equations + CIBRC/IPM Rule Engine *(no ML required)* | Crop, soil test N/P/K/pH, target yield, pest | N-P2O5-K2O schedule, IPM/PHI | `KNOWLEDGE_BASE_DEPENDENT` (`CP5–CP8`) | Agronomic unit, dose-bound & label-compliance tests |
| **Explainability (XAI)** | Post-hoc & Rule Attribution | SHAP (TreeSHAP/KernelSHAP) + Rule Traces | Model features & KB rule matches | Feature attributions & warnings | Follows Phase 8 models | Fidelity & consistency checks |

---

## 22. Future Application Architecture

The deployable software application is scheduled for **Phases 9–10** (`NOT STARTED`).
- **Validated Database Candidate:** Phase 5 validated a `79`-table **SQLite** schema (`540` columns) for future application persistence alongside **DuckDB `2.0.1`** for analytical/KB queries.
- **Proposed Backend Responsibilities (Phase 9 — Technology Stack Options Proposed, Not Finalized, e.g., Python/FastAPI):** Input schema validation, KB rule execution (`CP3`–`CP8`), ML/DL model inference (`Phase 8`), deterministic profit & uncertainty calculation, XAI explanation formatting, structured logging, and security.
- **Proposed Frontend Responsibilities (Phase 10 — Technology Stack Options Proposed, Not Finalized):** Farmer input forms (with optional soil-test fallback), crop comparison & profitability dashboard, soil nutrient & residual balance view, management risk & XAI explanations, fertilizer/IPM schedules, and explicit regional/data-limitation notices.

---

## 23. Detailed Remaining Implementation Roadmap (Phases 7–12)

### Phase 7 — Complete Agronomic Knowledge Base & Scenario Design (`IN PROGRESS`)
- **`CP5.2+` (Nutrient Extraction & KB):** Visually extract `6` queued Telugu articles, extract `TNAU_AGRI_2020` STCR equations (`E3`), integrate manual ICAR/PJTAU tables if acquired, validate mass/unit consistency.
- **`CP6` (Residual Nutrient Scenarios):** Implement bounded post-harvest N/P/K balance formulas (`PRM-041..043`).
- **`CP7` (Fertilizer KB):** Curate STCR/PJTAU fertilizer schedules (`PRM-060..063`, `PRM-108`).
- **`CP8` (Pest & Pesticide KB):** Curate CIBRC-approved molecules, dosages, PHI, ETL, and non-chemical IPM (`PRM-065..067`, `PRM-108`).
- **`CP9` (Management & Loss Sensitivity):** Define bounded loss-sensitivity mechanisms grounded in agronomic literature.
- **`CP10` (Scenario Generation & Validation):** Generate & physically validate bounded scenarios (`is_synthetic = 1`), strictly isolated from real splits.
- **`CP11` (KB Integration):** Load all KBs and scenarios into DuckDB Domain K & Domain L.
- **`CP12` (Final Phase 7 Validation & Handover):** Audit all Phase 7 artifacts and issue Phase 8 handover.

### Phase 8 — Machine Learning and Deep Learning (`NOT STARTED`)
- Training dataset eligibility audit -> Baseline models -> RF/XGBoost/DNN/Time-Series training -> Hyperparameter tuning -> Chronological & HH-grouped validation -> Held-out test evaluation -> Error analysis -> SHAP XAI -> Model serialization & inference contracts.

### Phase 9 — Backend Development (`NOT STARTED`)
- Application service architecture -> Data & KB access layer -> Model inference wrappers -> Farmer input validation -> Recommendation & profit orchestration API -> Error handling, logging, security, and integration tests.

### Phase 10 — Frontend Development (`NOT STARTED`)
- UI/UX design -> Farmer input forms -> Crop recommendation & profitability comparison views -> Risk & XAI explanation displays -> Fertilizer/IPM guidance -> Responsive dashboard & API integration.

### Phase 11 — System Testing and Validation (`NOT STARTED`)
- Unit, integration, and end-to-end testing -> Model & deterministic rule verification -> Edge-case & missing-input handling -> Data integrity, performance, and scientific-limitation display verification.

### Phase 12 — Deployment and Final Documentation (`NOT STARTED`)
- Environment configuration & deployment preparation -> Final application documentation -> Project demonstration & academic report -> Architecture diagrams, experimental results, limitations, future research, and final handover.

---

## 24. Scientific and Technical Limitations

1. **Limited Farm-Level Nutrient Measurements:** Real Telangana data lacks plot-level NPK; `Nutrient.csv` is a `2026–27` state prior and `soil_features_district.csv` is district-level.
2. **Missing Post-Harvest Residual Nutrient Observations:** `PRM-041..043` can only be bounded via Phase 7 literature scenarios (`CP6`), not observed directly.
3. **Incomplete Regional Suitability & Rotation Coverage:** `153/210` suitability cells in `v2_1` remain `MISSING_EVIDENCE`; `9/14` rotation crops have `INSUFFICIENT_ROTATION_EVIDENCE`.
4. **Missing Verified Human-Error Labels:** `confirmed_human_error` (`PRM-080`) is `0/2,098` non-null; biological damage (`299` rows) cannot be equated to human negligence.
5. **Incomplete Quantitative Avoidable-Loss Data:** Loss quantity (`PRM-077`) and percentage (`PRM-078`) are absent in NSS Block 16.
6. **Historical District Boundary Differences:** `1997–2011` (`10` districts) vs. modern (`33` districts) requires isolating `B1` from conditional `B2`.
7. **Historical Yield Scale Anomaly:** `3,916` `2013–2019` rows excluded due to `~100x` measurement scale jump (`CHK-009`).
8. **Market Price Sampling & Unit Constraints:** Mandi modal prices are not farm-gate prices; `combined3.csv` requires full 169-yard/arrival-unit finalization.
9. **Cultivation Cost Vintage:** NSS (`2018–19`) and DES (`2018–22`) costs lag current `2024–26` input prices.
10. **Experimental Dataset Provenance:** Public Kaggle datasets are unverified/synthetic-like and strictly isolated from Telangana modeling.
11. **Missing Farm Management Inputs:** Irrigation quantity (`PRM-057`) and real-world farm pesticide/fertilizer doses are absent.
12. **Regional Applicability:** Out-of-state (`E3`, TNAU) and international (`E4`, FAO) coefficients cannot be presented as Telangana-validated facts without local verification.

---

## 25. Team Collaboration and Contribution Guidelines

### How Collaborators Can Contribute
1. **Review Core Foundations:** Read this `README.md`, the original approved abstract, and `PROJECT_STATUS.md` in the working project before proposing changes.
2. **Scientific & Literature Verification:** Assist with visual extraction/verification of Telugu (*Vyavasaya Padipantalu* 2026) and offline ICAR/PJTAU/CIBRC publications for `CP5.2`–`CP8`.
3. **Dataset & Limitation Audits:** Help verify remaining `CP2A` UPAg unit metadata and `CP2B` 169-yard LGD mappings.
4. **Phase 8–10 Engineering:** Contribute to ML/DL model experimentation (Phase 8), backend API orchestration (Phase 9), frontend dashboard development (Phase 10), and end-to-end testing (Phase 11).

### How to Set Up and Use This Snapshot

1. **Clone & Create Python Environment (`Python 3.11.5` tested):**
   ```powershell
   git clone https://github.com/Shivasai0105/KrishiWise-Project-Overview.git
   cd KrishiWise-Project-Overview
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. **Verify Portable Analytical DuckDB:**
   `datasets/data/analytical/krishiwise_analytical.duckdb` uses local Parquet paths. Rebuild it for your machine without modifying `09c_build_duckdb.py`:
   ```powershell
   python datasets/scripts/validation/rebuild_shared_duckdb.py
   ```
   This builds the `8` available non-restricted views (`yield_b1_*`, `yield_b2_*`, `regional_soil_context`, `recent_rainfall_context`, `historical_climate_context`) and skips the `4` views whose underlying NSS/experimental Parquets are excluded.
3. **Run Non-Destructive Evaluator Smoke Tests (CP3 `v2_1` & CP4 `v2`):**
   - Crop Suitability KB: `datasets/data/knowledge_base/processed/crop_suitability/structured_kb_v2_1/crop_suitability_kb_v2_1.duckdb` (`11` tables; `23` regional, `33` reference-only, `153` missing, `1` quarantined).
   - Crop Rotation KB: `datasets/data/knowledge_base/processed/crop_rotation/structured_kb_v2/crop_rotation_kb_v2.duckdb` (`19` tables; `13` rules).
   - Evaluators: `datasets/scripts/phase7/cp3_5_rule_evaluator_v2.py` and `datasets/scripts/phase7/cp4_4_rotation_rule_evaluator.py`.
4. **Optional External Acquisitions (See `sharing_manifest.csv` for Exact Paths & Hashes):**
   - **NSS 77th Round Schedule 33.1 (`RESTRICTED`):** Register and download from MoSPI Catalog 157 (`https://microdata.gov.in/NADA/index.php/catalog/157`) into `datasets/Data_in_CSV/` if reproducing `nss_*` Parquets or running full Phase 6 `09_final_validation.py`.
   - **Agronomic Publications (`RESTRICTED`):** Acquire *Vyavasaya Padipantalu* 2026 issues, ICAR-IISS STCR, PJTAU *Vyavasaayam Diksoochi*, and CIBRC registries locally before continuing `CP5.2`–`CP8`.
   - **Live OGD API Scripts:** Set `DATA_GOV_API_KEY` in your local environment (never commit `.env` or keys) before running `03_acquire_ogd_crop_production.py` or `08b_cp2b_ogd_historical_acquire_and_compare.py`.
5. **Continue Current Checkpoint (`CP5.2`):**
   - Inspect `datasets/PROJECT_STATUS.md` and `datasets/reports/phase7/checkpoint5/nutrient_requirements/cp5_2_extraction_execution_plan.md`. Do **not** re-run completed Phase 6 scripts over approved outputs unless reproducing from a full external dataset copy.

### Governance Rules
- All work follows the **checkpoint-wise approval workflow**.
- Proposed changes to the **original abstract, project modules, 109 parameter definitions, dataset transformations, synthetic data methodology, scientific coefficients, model targets, or approved roadmap** must be reviewed before modifying the working project (`D:/final year project/`).
- **Important Scope Note:** This snapshot is an active research & data-engineering codebase (`Phases 1–6` + `Phase 7 CP1–CP5.1`). Trained ML/DL models (`Phase 8`), backend APIs (`Phase 9`), and frontend UI (`Phase 10`) are **not yet implemented**.

### Updating Future Snapshots
1. Re-sync only approved new scripts, KBs, non-restricted datasets, and closure reports into `D:/KrishiWise-Project-Overview/`.
2. Regenerate `sharing_manifest.csv` hashes, update `README.md` progress & snapshot date, run privacy/evaluator checks, and commit explicitly staged files (`git push origin main`).

---

## 26. Research Sources and References

All URLs below are verified from project provenance registries (`phase7_cp2_source_discovery_report.md`, `additional_source_registry.csv`, `cp5_authoritative_source_registry.csv`). No API keys or private tokens are included.

### Government Agricultural Data & Geography
- **UPAg (Unified Portal for Agricultural Statistics):** https://upag.gov.in *(200 OK)*
- **DES Telangana (Directorate of Economics & Statistics):** https://des.telangana.gov.in *(200 OK; replaced legacy `ecostat.telangana.gov.in`)*
- **Telangana Open Data Portal:** https://data.telangana.gov.in *(200 OK)*
- **Telangana State Portal:** https://www.telangana.gov.in *(200 OK)*
- **Open Government Data (OGD) Platform India:** https://www.data.gov.in/ *(200 OK)*
- **ICRISAT District-Level Database (DLD):** http://data.icrisat.org/dld/

### Weather, Climate & Soil Information
- **India Meteorological Department (IMD):** https://mausam.imd.gov.in *(Portal terms apply for bulk historical daily data)*
- **NASA POWER Agroclimatology:** https://power.larc.nasa.gov *(Public API / Open Data)*

### Agricultural Markets & Cultivation Economics
- **AGMARKNET (Agricultural Marketing Information Network):** https://agmarknet.gov.in *(200 OK)*
- **CACP (Commission for Agricultural Costs and Prices):** https://cacp.da.gov.in *(200 OK; migrated from legacy `cacp.dacnet.nic.in`)*

### NSS Agricultural Surveys
- **MoSPI Microdata Catalog 157 (NSS 77th Round Schedule 33.1):** https://microdata.gov.in/NADA/index.php/catalog/157 *(200 OK)*
- **MoSPI Catalog 157 Related Materials:** https://microdata.gov.in/NADA/index.php/catalog/157/related-materials
- **MoSPI Catalog 156 Estimation Procedure:** https://microdata.gov.in/nada43/index.php/catalog/156/download/2001

### Telangana, ICAR & Regulatory Agronomic Sources
- **PJTAU / PJTSAU (Telangana Agricultural University):** https://pjtau.edu.in/vyavasaayam-diksoochi/ *(Note: `pjtau.edu.in` exhibited SSL certificate errors and `pjtsau.edu.in` timed out during automated checks; offline/manual verification required)*
- **CIBRC (Central Insecticides Board & Registration Committee):** https://ppqs.gov.in/divisions/cib-rc/major-uses-of-pesticides
- **ICAR-IISS / AICRP-STCR:** https://iiss.icar.gov.in/ *(Offline/manual acquisition required in sandbox)*
- **ICAR-IIRR (Indian Institute of Rice Research, Hyderabad):** https://www.icar-iirr.org/
- **ICAR-IIPR (Indian Institute of Pulses Research):** https://iipr.icar.gov.in/
- **Telangana Agricultural Extension Publication:** *Vyavasaya Padipantalu* (2026 monthly Telugu issues, Jan–Nov 2026; local PDFs excluded from this repo).
- **Non-Regional & International References:** TNAU Agritech Portal (`TNAU_AGRI_2020`, `TNAU_HORT_2020`), FAO Irrigation and Drainage Paper 56 *(HTTP 403 during automated fetch)*.
