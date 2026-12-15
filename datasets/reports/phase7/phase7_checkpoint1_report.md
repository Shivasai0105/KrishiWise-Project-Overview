# KrishiWise — Phase 7 Checkpoint 1: Initialization & Information Gap Prioritization

- **Project Root (`config.py`):** `D:\final year project\datasets`
- **Integrity Verified:** `109/109` original `Parameter_ID`s preserved; `92/92` raw SHA-256 hashes verified (`0` mismatches); `95/95` Phase 6 report hashes verified (`0` mismatches).
- **109-Parameter Classification Summary:**
| Requirement Bucket | Parameter Count |
|---|---:|
| Additional real-world data & authoritative documentation | 35 |
| Regional context available in Phase 6 | 21 |
| Observed / Derived available in Phase 6 | 16 |
| Farmer-provided inputs | 13 |
| Agronomic knowledge | 10 |
| Future model outputs | 9 |
| Scientifically justified scenarios | 3 |
| Scientifically unsupported information | 2 |

## Top-Priority Gaps (`phase7_prioritized_gaps.csv`)
1. **P0-1:** Unresolved 2013–2019 yield scale jump (`3,916` excluded rows + `268` Cotton(lint)) & missing 2020–2026 modern Telangana yield data.
2. **P0-2:** Market price `Model` semantics, `INR/qtl` & arrival units, and `169` market-yard locations (`405,171` rows blocked).
3. **P0-3:** Comprehensive cultivation costs (`Cost A2+FL`, `C2`, `C3`) for major Telangana crops.
4. **P1-1:** Authoritative Telangana Agronomic & CIBRC Pesticide Knowledge Base (`10` initial crops: Rice, Maize, Cotton, Groundnut, Red Gram, Bengal Gram, Chillies, Jowar, Soyabean, Turmeric).
5. **P1-2:** Farmer inference input contract (`farm_location`, `previous_crop`, `cultivation_area_ha`, `planned_season`, `sowing_date`, `soil_available_n_p_k`, `irrigation_availability`).

Checkpoint 1 is complete. Execution is paused here for independent review prior to **Checkpoint 2**.
