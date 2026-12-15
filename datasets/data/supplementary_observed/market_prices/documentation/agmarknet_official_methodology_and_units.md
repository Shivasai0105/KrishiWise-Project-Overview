# AGMARKNET Official Measurement Methodology & Units

- **Source:** Directorate of Marketing & Inspection (DMI), Ministry of Agriculture & Farmers Welfare, Government of India (`https://agmarknet.gov.in/`).
- **Price Currency & Standard Unit:** Wholesale prices are reported in **Indian Rupees per Quintal (`Rs./Quintal`, 100 kg)**.
- **Price Definitions:**
  - **Minimum Price:** Lowest traded lot rate in the market yard on the reporting date.
  - **Maximum Price:** Highest traded lot rate in the market yard on the reporting date.
  - **Modal Price:** The most common/prevailing rate at which the bulk volume of the commodity traded on that date (statistical mode, not arithmetic mean).
- **Arrival Quantity Unit:** Standard physical arrival volume is reported in **Metric Tonnes (`1,000 kg`)**.
- **Commodity-Specific Unit Exceptions:** Certain leafy/bunch vegetables (e.g., `26` rows in the Telangana monthly report) are reported in **`Bundle`** (arrival) and **`Rs./Bundle`** (price). These must NEVER be converted to `Rs./Quintal` without verified bundle weights.
- **Incomplete Reporting Periods:** In `All_Type_of_Report_(All_Grades)_04-12-2026_01-47-02_AM.csv` (covering `02-Jan-2025` to `02-Dec-2026`), **`January-2025`** (missing 01-Jan-2025) and **`December-2026`** (truncated at 02-Dec-2026) are flagged as potentially incomplete reporting periods.
- **Safeguard vs `combined3.csv`:** Until `2021–2024` historical overlap is acquired and compared, `combined3.csv` (`Model`, `Minimum`, `Maximum`, `Arrivals`) remains `UNVERIFIED_CANDIDATE_MODAL_PENDING_OVERLAP`.
