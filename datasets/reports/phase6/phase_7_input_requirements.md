# KrishiWise — Phase 7 Information & Parameter Gap Requirements (Authoritative)

Generated directly from `phase_7_parameter_gap_registry.csv` across all `109` original `Parameter_ID`s:

- **Category A — Additional Observed Data / Docs:** `35` parameters
- **OBSERVED_REGIONAL_CONTEXT:** `21` parameters
- **OBSERVED_AVAILABLE:** `16` parameters
- **Category B — Farmer-Provided Inference Input:** `13` parameters
- **Category C — Authoritative Agronomic KB:** `10` parameters
- **Category E — Future Model Output:** `9` parameters
- **Category D — Justified Scenario Design:** `3` parameters
- **Category F — Scientifically Unsupported:** `2` parameters

## Farmer-Provided Inference Inputs (Category B Primary or Secondary)
- `PRM-004` (District Name / LGD Key): Phase 6 validated Parquets [code]
- `PRM-005` (Mandal / Sub-District): Farmer UI / lab soil test / farm management input (categorical) [categorical]
- `PRM-010` (Agricultural Season): Phase 6 validated Parquets [categorical]
- `PRM-011` (Sowing Date): Farmer UI / lab soil test / farm management input (ISO-8601 date) [ISO-8601 date]
- `PRM-014` (Previous Crop): Farmer UI / lab soil test / farm management input (categorical) [categorical]
- `PRM-017` (Agronomic Crop Suitability): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [suitable / marginal / unsuitable]
- `PRM-018` (Crop Rotation Compatibility): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [compatible / caution / incompatible]
- `PRM-020` (Cultivated Area (District)): Phase 6 validated Parquets [hectares (ha)]
- `PRM-031` (Farm Plant-Available Nitrogen (N)): Farmer UI / lab soil test / farm management input (kg/ha) [kg/ha]
- `PRM-032` (Farm Plant-Available Phosphorus (P)): Farmer UI / lab soil test / farm management input (kg/ha) [kg/ha]
- `PRM-033` (Farm Plant-Available Potassium (K)): Farmer UI / lab soil test / farm management input (kg/ha) [kg/ha]
- `PRM-041` (Post-Harvest Residual Nitrogen): ICAR/PJTSAU nutrient uptake & mass-balance equations [kg/ha]
- `PRM-042` (Post-Harvest Residual Phosphorus): ICAR/PJTSAU nutrient uptake & mass-balance equations [kg/ha]
- `PRM-043` (Post-Harvest Residual Potassium): ICAR/PJTSAU nutrient uptake & mass-balance equations [kg/ha]
- `PRM-054` (Irrigation Status): Farmer UI / lab soil test / farm management input (binary (1,0)) [binary (1,0)]
- `PRM-055` (Irrigation Source): Farmer UI / lab soil test / farm management input (categorical) [categorical]
- `PRM-056` (Irrigation Frequency): Farmer UI / lab soil test / farm management input (count) [count]
- `PRM-057` (Irrigation Quantity Applied): Farmer UI / lab soil test / farm management input (mm) [mm]
- `PRM-058` (Crop Water Requirement): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [mm]
- `PRM-059` (Seed Rate): Farmer UI / lab soil test / farm management input (kg/ha) [kg/ha]
- `PRM-060` (Actual Fertilizer Quantity Applied): Farmer UI / lab soil test / farm management input (kg/ha) [kg/ha]
- `PRM-061` (Recommended Fertilizer Type (KB)): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [canonical fertilizer]
- `PRM-062` (Recommended Fertilizer Dosage (KB)): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [kg/ha]
- `PRM-063` (Recommended Fertilizer Timing (KB)): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [growth stage]
- `PRM-064` (Actual Pesticide Quantity Applied): Farmer UI / lab soil test / farm management input (ml/ha or g/ha) [ml/ha or g/ha]
- `PRM-065` (Recommended Pesticide Type (KB)): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [canonical active ingredient]
- `PRM-066` (Recommended Pesticide Dosage (KB)): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [ml/ha or g/ha]
- `PRM-067` (Recommended Pesticide Timing (KB)): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [growth stage / PHI]
- `PRM-074` (Actual Crop Yield): Official DES area/production unit docs & NSS 77th Catalog 157 manual [tonnes/ha]
- `PRM-083` (Seed Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-084` (Chemical Fertilizer Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-085` (Manure Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-086` (Plant Protection (Pesticide) Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-087` (Human Labour Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-088` (Animal Labour Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-089` (Machinery Hire Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-090` (Irrigation Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-091` (Land Lease Rent Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-092` (Interest Expense): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-093` (Other Cultivation Expenses): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs)]
- `PRM-094` (Total Paid-Out vs. Comprehensive Cost): Official DES area/production unit docs & NSS 77th Catalog 157 manual [INR (Rs/ha)]
- `PRM-107` (Technical Advice Access & Adoption): Official DES area/production unit docs & NSS 77th Catalog 157 manual [binary (1,0)]
- `PRM-108` (Validated Agronomic Knowledge Base): PJTSAU Package of Practices, ICAR-STCR, CIBRC official registry [structured rules]
