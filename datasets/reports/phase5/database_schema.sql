-- KrishiWise Phase 5 Logical Database Schema (SQLite / DuckDB / PostgreSQL compatible DDL)
-- Design Only: Do NOT load production data or create permanent databases in Phase 5.

-- ============================================================================
-- A. METADATA AND PROVENANCE TABLES
-- ============================================================================
CREATE TABLE data_sources (
    source_id TEXT PRIMARY KEY,
    dataset_name TEXT NOT NULL,
    source_organization TEXT,
    source_url TEXT,
    source_version TEXT,
    file_hash TEXT,
    geographical_coverage TEXT,
    temporal_coverage TEXT,
    acquisition_date TEXT,
    licensing_status TEXT,
    provenance_status TEXT NOT NULL,
    validation_status TEXT NOT NULL
);

CREATE TABLE parameter_registry (
    parameter_id TEXT PRIMARY KEY,
    parameter_name TEXT NOT NULL,
    description TEXT,
    parameter_category TEXT NOT NULL,
    standardized_unit TEXT,
    availability_status TEXT NOT NULL,
    validation_status TEXT NOT NULL
);

CREATE TABLE parameter_source_mapping (
    mapping_id INTEGER PRIMARY KEY,
    parameter_id TEXT NOT NULL REFERENCES parameter_registry(parameter_id),
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    source_table TEXT NOT NULL,
    original_column TEXT NOT NULL,
    original_unit TEXT,
    transformation_required TEXT,
    source_reliability TEXT,
    observation_level TEXT NOT NULL
);

CREATE TABLE module_parameter_mapping (
    module_param_id INTEGER PRIMARY KEY,
    provisional_module TEXT NOT NULL,
    parameter_id TEXT NOT NULL REFERENCES parameter_registry(parameter_id),
    parameter_role TEXT NOT NULL,
    UNIQUE(provisional_module, parameter_id)
);

CREATE TABLE data_quality_issues (
    issue_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    affected_source_record TEXT,
    issue_category TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('CRITICAL','HIGH','MEDIUM','LOW')),
    detection_rule TEXT NOT NULL,
    resolution_status TEXT NOT NULL,
    resolution_decision TEXT
);

CREATE TABLE processing_runs (
    run_id TEXT PRIMARY KEY,
    input_versions TEXT NOT NULL,
    script_version TEXT NOT NULL,
    configuration_json TEXT,
    execution_timestamp TEXT NOT NULL,
    record_counts_json TEXT,
    output_versions TEXT
);

CREATE TABLE record_lineage (
    lineage_id TEXT PRIMARY KEY,
    target_table TEXT NOT NULL,
    target_record_id TEXT NOT NULL,
    processing_run_id TEXT NOT NULL REFERENCES processing_runs(run_id),
    transformation_method TEXT NOT NULL,
    observation_period TEXT,
    publication_date TEXT,
    record_origin TEXT NOT NULL CHECK (record_origin IN (
        'OFFICIAL_SURVEY','OBSERVED','FARMER_REPORTED','REGIONAL_AGGREGATE',
        'DERIVED','ESTIMATE','USER_PROVIDED','KNOWLEDGE_BASE','EXPERIMENTAL','SYNTHETIC','UNVERIFIED'
    )),
    verification_status TEXT NOT NULL
);

CREATE TABLE lineage_source_links (
    link_id INTEGER PRIMARY KEY,
    lineage_id TEXT NOT NULL REFERENCES record_lineage(lineage_id),
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    source_table TEXT NOT NULL,
    source_row_id TEXT NOT NULL,
    raw_file_hash TEXT NOT NULL,
    source_version TEXT
);

-- ============================================================================
-- B. GEOGRAPHICAL REFERENCE TABLES
-- ============================================================================
CREATE TABLE state_master (
    state_id TEXT PRIMARY KEY,
    state_name TEXT NOT NULL UNIQUE,
    nss_state_code TEXT,
    lgd_state_code TEXT
);

CREATE TABLE district_boundary_versions (
    boundary_version_id TEXT PRIMARY KEY,
    version_name TEXT NOT NULL,
    effective_start_date TEXT NOT NULL,
    effective_end_date TEXT,
    district_count INTEGER NOT NULL
);

CREATE TABLE district_master (
    district_id TEXT PRIMARY KEY,
    state_id TEXT NOT NULL REFERENCES state_master(state_id),
    boundary_version_id TEXT NOT NULL REFERENCES district_boundary_versions(boundary_version_id),
    district_name TEXT NOT NULL,
    district_key TEXT,
    lgd_district_code TEXT,
    nss_district_code TEXT
);

CREATE TABLE district_crosswalk (
    crosswalk_id INTEGER PRIMARY KEY,
    source_district_id TEXT NOT NULL REFERENCES district_master(district_id),
    target_district_id TEXT NOT NULL REFERENCES district_master(district_id),
    relationship_type TEXT NOT NULL CHECK (relationship_type IN (
        'EXACT_MATCH','VERIFIED_ALIAS','HISTORICAL_PARENT','DISTRICT_SPLIT',
        'DISTRICT_MERGE','PARTIAL_BOUNDARY_OVERLAP','UNVERIFIED_MATCH','UNMATCHED'
    )),
    mapping_evidence TEXT,
    validation_status TEXT NOT NULL
);

CREATE TABLE mandal_master (
    mandal_id TEXT PRIMARY KEY,
    district_id TEXT NOT NULL REFERENCES district_master(district_id),
    mandal_name TEXT NOT NULL,
    lgd_subdistrict_code TEXT,
    validation_status TEXT NOT NULL
);

CREATE TABLE market_master (
    market_id TEXT PRIMARY KEY,
    amc_code TEXT NOT NULL,
    amc_name TEXT NOT NULL,
    yard_code TEXT NOT NULL,
    yard_name TEXT NOT NULL,
    UNIQUE(amc_code, yard_code)
);

CREATE TABLE market_location_mapping (
    market_loc_id INTEGER PRIMARY KEY,
    market_id TEXT NOT NULL REFERENCES market_master(market_id),
    district_id TEXT REFERENCES district_master(district_id),
    mandal_id TEXT REFERENCES mandal_master(mandal_id),
    state_id TEXT REFERENCES state_master(state_id),
    official_source TEXT,
    validation_status TEXT NOT NULL
);

-- ============================================================================
-- C. AGRICULTURAL REFERENCE TABLES
-- ============================================================================
CREATE TABLE crop_master (
    crop_id TEXT PRIMARY KEY,
    standardized_crop_name TEXT NOT NULL,
    commodity_form TEXT NOT NULL,
    crop_category TEXT
);

CREATE TABLE crop_aliases (
    alias_id INTEGER PRIMARY KEY,
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    original_crop_name TEXT NOT NULL,
    original_crop_code TEXT,
    mapping_status TEXT NOT NULL
);

CREATE TABLE crop_varieties (
    variety_id TEXT PRIMARY KEY,
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    variety_code TEXT,
    variety_name TEXT NOT NULL
);

CREATE TABLE season_master (
    season_id TEXT PRIMARY KEY,
    standardized_season_name TEXT NOT NULL UNIQUE,
    typical_months TEXT,
    year_convention TEXT
);

CREATE TABLE season_aliases (
    alias_id INTEGER PRIMARY KEY,
    season_id TEXT NOT NULL REFERENCES season_master(season_id),
    original_season_label TEXT NOT NULL,
    source_id TEXT REFERENCES data_sources(source_id)
);

CREATE TABLE soil_type_master (
    soil_type_id TEXT PRIMARY KEY,
    soil_type_name TEXT NOT NULL UNIQUE,
    classification_system TEXT
);

CREATE TABLE agricultural_input_master (
    input_item_id TEXT PRIMARY KEY,
    nss_item_code TEXT,
    input_name TEXT NOT NULL,
    input_category TEXT NOT NULL,
    verification_status TEXT NOT NULL
);

CREATE TABLE measurement_unit_master (
    unit_id TEXT PRIMARY KEY,
    unit_name TEXT NOT NULL UNIQUE,
    dimension TEXT NOT NULL
);

CREATE TABLE unit_conversion_registry (
    conversion_id TEXT PRIMARY KEY,
    from_unit_id TEXT NOT NULL REFERENCES measurement_unit_master(unit_id),
    to_unit_id TEXT NOT NULL REFERENCES measurement_unit_master(unit_id),
    conversion_factor REAL,
    prerequisites TEXT,
    verification_status TEXT NOT NULL
);

-- ============================================================================
-- D. CROP PRODUCTION OBSERVATIONS (STAGED BY SOURCE)
-- ============================================================================
CREATE TABLE crop_production_observations (
    production_record_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    source_row_id INTEGER NOT NULL,
    lineage_id TEXT REFERENCES record_lineage(lineage_id),
    district_id TEXT REFERENCES district_master(district_id),
    boundary_version_id TEXT NOT NULL REFERENCES district_boundary_versions(boundary_version_id),
    source_vintage TEXT NOT NULL,
    agricultural_year INTEGER NOT NULL,
    observation_period TEXT NOT NULL,
    season_id TEXT NOT NULL REFERENCES season_master(season_id),
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    original_area REAL CHECK (original_area >= 0),
    original_area_unit TEXT NOT NULL,
    standardized_area_ha REAL CHECK (standardized_area_ha >= 0),
    original_production REAL CHECK (original_production >= 0),
    original_production_unit TEXT NOT NULL,
    standardized_production REAL,
    standardized_production_unit TEXT,
    reported_yield REAL,
    calculated_yield REAL,
    yield_unit TEXT,
    record_origin TEXT NOT NULL,
    verification_status TEXT NOT NULL,
    validation_status TEXT NOT NULL
);

-- ============================================================================
-- E. SOIL TABLES
-- ============================================================================
CREATE TABLE district_soil_properties (
    soil_dist_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    lineage_id TEXT REFERENCES record_lineage(lineage_id),
    district_id TEXT NOT NULL REFERENCES district_master(district_id),
    boundary_version_id TEXT NOT NULL REFERENCES district_boundary_versions(boundary_version_id),
    source_vintage TEXT NOT NULL,
    depth_interval TEXT NOT NULL,
    soil_ph REAL,
    soil_soc_g_kg REAL,
    soil_total_n_g_kg REAL,
    soil_cec_cmol_kg REAL,
    soil_clay_pct REAL,
    soil_sand_pct REAL,
    soil_silt_pct REAL,
    soil_bulk_density_g_cm3 REAL,
    is_nearest_neighbor_filled INTEGER CHECK (is_nearest_neighbor_filled IN (0,1)),
    validation_status TEXT NOT NULL
);

CREATE TABLE soil_profile_sites (
    wise3_id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    latitude REAL,
    longitude REAL,
    district_id TEXT REFERENCES district_master(district_id),
    observation_year INTEGER,
    validation_status TEXT NOT NULL
);

CREATE TABLE soil_profile_horizons (
    horizon_id INTEGER PRIMARY KEY,
    wise3_id TEXT NOT NULL REFERENCES soil_profile_sites(wise3_id),
    horizon_num INTEGER NOT NULL,
    top_depth_cm REAL,
    bottom_depth_cm REAL,
    org_c_g_kg REAL,
    exch_k_cmol_kg REAL,
    ph_h2o REAL,
    lab_method_code TEXT
);

CREATE TABLE regional_nutrient_statistics (
    stat_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    state_id TEXT NOT NULL REFERENCES state_master(state_id),
    reporting_cycle TEXT NOT NULL,
    nutrient_name TEXT NOT NULL,
    high_count INTEGER,
    medium_count INTEGER,
    low_count INTEGER,
    publication_date TEXT
);

CREATE TABLE district_micronutrient_statistics (
    micro_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    district_id TEXT REFERENCES district_master(district_id),
    zn_pct REAL,
    fe_pct REAL,
    cu_pct REAL,
    mn_pct REAL,
    b_pct REAL,
    s_pct REAL,
    denominator_status TEXT NOT NULL
);

CREATE TABLE farmer_soil_tests (
    soil_test_id TEXT PRIMARY KEY,
    farm_or_plot_id TEXT NOT NULL,
    farmer_user_ref TEXT,
    district_id TEXT REFERENCES district_master(district_id),
    test_date TEXT NOT NULL,
    sampling_depth_cm TEXT NOT NULL,
    measurement_method TEXT NOT NULL,
    original_unit TEXT NOT NULL,
    n_original REAL,
    p_original REAL,
    k_original REAL,
    ph REAL,
    soc_pct REAL,
    standardized_kg_ha_status TEXT NOT NULL,
    available_n_kg_ha REAL,
    available_p_kg_ha REAL,
    available_k_kg_ha REAL,
    record_origin TEXT NOT NULL CHECK (record_origin = 'USER_PROVIDED')
);

-- ============================================================================
-- F. WEATHER AND CLIMATE TABLES
-- ============================================================================
CREATE TABLE district_seasonal_climate (
    clim_seas_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    lineage_id TEXT REFERENCES record_lineage(lineage_id),
    district_id TEXT NOT NULL REFERENCES district_master(district_id),
    boundary_version_id TEXT NOT NULL REFERENCES district_boundary_versions(boundary_version_id),
    source_vintage TEXT NOT NULL,
    agricultural_year INTEGER NOT NULL,
    observation_period TEXT NOT NULL,
    season_id TEXT NOT NULL REFERENCES season_master(season_id),
    temp_mean_c REAL,
    temp_max_c REAL,
    temp_min_c REAL,
    humidity_pct REAL,
    solar_mj_m2_day REAL,
    wind_m_s REAL,
    rainfall_mm REAL CHECK (rainfall_mm >= 0),
    data_resolution TEXT NOT NULL
);

CREATE TABLE district_daily_weather (
    weather_daily_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    district_id TEXT NOT NULL REFERENCES district_master(district_id),
    obs_date TEXT NOT NULL,
    daily_actual_rainfall_mm REAL,
    daily_normal_rainfall_mm REAL,
    daily_departure_pct REAL,
    publication_date TEXT
);

CREATE TABLE climate_normals (
    normal_id INTEGER PRIMARY KEY,
    district_id TEXT NOT NULL REFERENCES district_master(district_id),
    season_id TEXT NOT NULL REFERENCES season_master(season_id),
    baseline_period TEXT NOT NULL,
    normal_rainfall_mm REAL,
    normal_temp_mean_c REAL
);

CREATE TABLE weather_risk_indicators (
    risk_ind_id INTEGER PRIMARY KEY,
    district_id TEXT NOT NULL REFERENCES district_master(district_id),
    period_label TEXT NOT NULL,
    indicator_name TEXT NOT NULL,
    calculation_method TEXT NOT NULL,
    required_temporal_resolution TEXT NOT NULL,
    historical_baseline TEXT,
    indicator_value REAL,
    validation_status TEXT NOT NULL
);

-- ============================================================================
-- G. MARKET DATA TABLES
-- ============================================================================
CREATE TABLE market_price_observations (
    price_obs_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    source_row_id INTEGER NOT NULL,
    ddate TEXT NOT NULL,
    market_id TEXT NOT NULL REFERENCES market_master(market_id),
    comm_code TEXT NOT NULL,
    comm_name TEXT NOT NULL,
    varity_code TEXT,
    varity_name TEXT,
    arrivals REAL,
    minimum_price REAL,
    maximum_price REAL,
    model_raw REAL,
    prog_arrivals REAL,
    valuation REAL,
    market_fee REAL,
    standardized_modal_price_rs_qtl REAL,
    unit_validation_status TEXT NOT NULL
);

CREATE TABLE commodity_market_mapping (
    comm_map_id INTEGER PRIMARY KEY,
    comm_code TEXT NOT NULL,
    comm_name TEXT NOT NULL,
    crop_id TEXT REFERENCES crop_master(crop_id),
    validation_status TEXT NOT NULL
);

CREATE TABLE market_arrivals (
    arrival_id INTEGER PRIMARY KEY,
    market_id TEXT NOT NULL REFERENCES market_master(market_id),
    crop_id TEXT REFERENCES crop_master(crop_id),
    arrival_date TEXT NOT NULL,
    arrival_qty REAL,
    original_unit TEXT NOT NULL,
    validation_status TEXT NOT NULL
);

CREATE TABLE minimum_support_prices (
    msp_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    crop_id TEXT REFERENCES crop_master(crop_id),
    marketing_year TEXT NOT NULL,
    season_id TEXT REFERENCES season_master(season_id),
    msp_rs_per_qtl REAL CHECK (msp_rs_per_qtl > 0)
);

CREATE TABLE seasonal_market_statistics (
    seas_mkt_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    crop_id TEXT REFERENCES crop_master(crop_id),
    marketing_year TEXT NOT NULL,
    season_id TEXT REFERENCES season_master(season_id),
    avg_price_rs_per_qtl REAL,
    arrival_metric_tonnes REAL
);

-- ============================================================================
-- H. NSS AGRICULTURAL HOUSEHOLD SURVEY TABLES (77TH ROUND SCH. 33.1)
-- ============================================================================
CREATE TABLE survey_households (
    canonical_hhid_candidate TEXT PRIMARY KEY,
    original_hhid_sample TEXT,
    canonical_id_verification_status TEXT NOT NULL,
    state_code TEXT NOT NULL,
    district_code TEXT NOT NULL,
    state_district_code TEXT NOT NULL,
    nss_region TEXT
);

CREATE TABLE survey_household_visits (
    hh_visit_id TEXT PRIMARY KEY,
    original_hhid TEXT NOT NULL,
    canonical_hhid_candidate TEXT NOT NULL REFERENCES survey_households(canonical_hhid_candidate),
    visit_no INTEGER NOT NULL CHECK (visit_no IN (1,2)),
    mlt_raw REAL NOT NULL,
    nsc_raw REAL NOT NULL,
    standardized_weight REAL,
    weight_verification_status TEXT NOT NULL,
    UNIQUE(original_hhid, visit_no)
);

CREATE TABLE survey_land_holdings (
    land_id INTEGER PRIMARY KEY,
    hh_visit_id TEXT NOT NULL REFERENCES survey_household_visits(hh_visit_id),
    land_serial_no TEXT NOT NULL,
    operated_area_ha REAL,
    is_irrigated INTEGER CHECK (is_irrigated IN (0,1)),
    irrigation_source_code TEXT
);

CREATE TABLE survey_crop_production (
    nss_crop_rec_id INTEGER PRIMARY KEY,
    hh_visit_id TEXT NOT NULL REFERENCES survey_household_visits(hh_visit_id),
    crop_serial_no INTEGER NOT NULL,
    nss_crop_code TEXT NOT NULL,
    b6q3_unit_code TEXT,
    irrigated_area_raw REAL,
    unirrigated_area_raw REAL,
    area_unit_status TEXT NOT NULL,
    total_production_raw REAL,
    UNIQUE(hh_visit_id, crop_serial_no, nss_crop_code)
);

CREATE TABLE survey_crop_output_valuation (
    valuation_id INTEGER PRIMARY KEY,
    nss_crop_rec_id INTEGER NOT NULL UNIQUE REFERENCES survey_crop_production(nss_crop_rec_id),
    b6q16_qty_sold REAL,
    b6q17_sale_value_rs REAL,
    b6q18_rate_raw REAL,
    b6q20_output_value_rs REAL,
    b6q22_total_value_rs REAL
);

CREATE TABLE survey_crop_input_expenses (
    expense_id INTEGER PRIMARY KEY,
    nss_crop_rec_id INTEGER REFERENCES survey_crop_production(nss_crop_rec_id),
    hh_visit_id TEXT NOT NULL REFERENCES survey_household_visits(hh_visit_id),
    b7q3_crop_srl_raw TEXT,
    b7q4_crop_code_raw TEXT,
    b7q1_item_code TEXT NOT NULL,
    b7q5_procurement_code TEXT,
    b7q6_quality_code TEXT,
    b7q7_paid_out_rs REAL,
    b7q8_imputed_rs REAL,
    summary_row_status TEXT NOT NULL CHECK (summary_row_status IN ('ITEM_ROW','CANDIDATE_SUMMARY','UNRESOLVED'))
);

CREATE TABLE survey_msp_awareness (
    msp_survey_id INTEGER PRIMARY KEY,
    nss_crop_rec_id INTEGER NOT NULL REFERENCES survey_crop_production(nss_crop_rec_id),
    b14q3_msp_aware INTEGER CHECK (b14q3_msp_aware IN (0,1))
);

CREATE TABLE survey_technical_advice (
    advice_id INTEGER PRIMARY KEY,
    hh_visit_id TEXT NOT NULL REFERENCES survey_household_visits(hh_visit_id),
    b15q1_source_code TEXT NOT NULL,
    b15q3_accessed INTEGER CHECK (b15q3_accessed IN (0,1)),
    b15q5_adopted INTEGER CHECK (b15q5_adopted IN (0,1))
);

CREATE TABLE survey_crop_losses (
    loss_id INTEGER PRIMARY KEY,
    nss_crop_rec_id INTEGER NOT NULL UNIQUE REFERENCES survey_crop_production(nss_crop_rec_id),
    b16q6_raw INTEGER NOT NULL CHECK (b16q6_raw IN (1,2)),
    crop_loss_occurred INTEGER NOT NULL CHECK (crop_loss_occurred IN (0,1)),
    b16q7_cause_code INTEGER CHECK (b16q7_cause_code IN (1,2,3,4,9)),
    standardized_loss_category TEXT NOT NULL,
    confirmed_human_error INTEGER CHECK (confirmed_human_error IS NULL)
);

CREATE TABLE survey_crop_insurance (
    ins_id INTEGER PRIMARY KEY,
    nss_crop_rec_id INTEGER NOT NULL REFERENCES survey_crop_production(nss_crop_rec_id),
    b16q3_insured_code INTEGER CHECK (b16q3_insured_code IN (1,2,3))
);

CREATE TABLE survey_variable_dictionary (
    var_name TEXT PRIMARY KEY,
    block_level TEXT NOT NULL,
    official_definition TEXT NOT NULL,
    verification_status TEXT NOT NULL
);

CREATE TABLE survey_category_codes (
    cat_code_id INTEGER PRIMARY KEY,
    var_name TEXT NOT NULL REFERENCES survey_variable_dictionary(var_name),
    code_value TEXT NOT NULL,
    code_label TEXT NOT NULL,
    verification_status TEXT NOT NULL
);

CREATE TABLE survey_weight_metadata (
    weight_meta_id INTEGER PRIMARY KEY,
    round_number INTEGER NOT NULL,
    formula_description TEXT NOT NULL,
    verification_status TEXT NOT NULL
);

-- ============================================================================
-- I. CULTIVATION ECONOMICS TABLES
-- ============================================================================
CREATE TABLE historical_crop_costs (
    hist_cost_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    crop_id TEXT REFERENCES crop_master(crop_id),
    observation_year INTEGER NOT NULL,
    paid_out_cost_rs REAL,
    imputed_cost_rs REAL,
    area_unit_status TEXT NOT NULL
);

CREATE TABLE cultivation_expense_components (
    comp_id INTEGER PRIMARY KEY,
    hist_cost_id INTEGER NOT NULL REFERENCES historical_crop_costs(hist_cost_id),
    expense_category TEXT NOT NULL,
    paid_out_rs REAL,
    imputed_rs REAL
);

CREATE TABLE cultivation_cost_benchmarks (
    benchmark_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    crop_id TEXT REFERENCES crop_master(crop_id),
    cost_concept TEXT NOT NULL CHECK (cost_concept IN ('NSS_PAID_OUT','NSS_PAID_OUT_PLUS_IMPUTED','CACP_A2','CACP_A2_FL','CACP_C2','CACP_C3')),
    cost_rs_per_ha REAL,
    reference_year TEXT NOT NULL
);

CREATE TABLE farmer_reported_costs (
    farmer_cost_id TEXT PRIMARY KEY,
    crop_id TEXT REFERENCES crop_master(crop_id),
    paid_out_cost_rs REAL,
    record_origin TEXT NOT NULL CHECK (record_origin = 'USER_PROVIDED')
);

CREATE TABLE crop_revenue_observations (
    rev_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    crop_id TEXT REFERENCES crop_master(crop_id),
    observation_year INTEGER NOT NULL,
    realized_revenue_rs REAL
);

-- ============================================================================
-- J. EXPERIMENTAL DATASETS (STRICTLY ISOLATED)
-- ============================================================================
CREATE TABLE experimental_dataset_metadata (
    exp_source_id TEXT PRIMARY KEY,
    dataset_name TEXT NOT NULL,
    provenance_warning TEXT NOT NULL
);

CREATE TABLE experimental_farm_records (
    exp_rec_id INTEGER PRIMARY KEY,
    exp_source_id TEXT NOT NULL REFERENCES experimental_dataset_metadata(exp_source_id),
    exp_farm_id TEXT NOT NULL,
    district_name TEXT,
    crop_name TEXT
);

CREATE TABLE experimental_crop_sequences (
    exp_seq_id INTEGER PRIMARY KEY,
    exp_rec_id INTEGER NOT NULL REFERENCES experimental_farm_records(exp_rec_id),
    c_last TEXT,
    crop_current TEXT,
    c_next TEXT
);

CREATE TABLE experimental_soil_observations (
    exp_soil_id INTEGER PRIMARY KEY,
    exp_source_id TEXT NOT NULL REFERENCES experimental_dataset_metadata(exp_source_id),
    n_val REAL,
    p_val REAL,
    k_val REAL,
    ph_val REAL
);

CREATE TABLE experimental_fertilizer_records (
    exp_fert_id INTEGER PRIMARY KEY,
    exp_source_id TEXT NOT NULL REFERENCES experimental_dataset_metadata(exp_source_id),
    fertilizer_name TEXT,
    crop_type TEXT
);

-- ============================================================================
-- K. AGRONOMIC KNOWLEDGE-BASE TABLES (EMPTY SCHEMAS FOR PHASE 7)
-- ============================================================================
CREATE TABLE agronomic_rule_references (
    ref_id TEXT PRIMARY KEY,
    organization TEXT NOT NULL,
    publication_title TEXT NOT NULL,
    publication_date TEXT,
    url TEXT
);

CREATE TABLE crop_suitability_rules (
    rule_id TEXT PRIMARY KEY,
    rule_version TEXT NOT NULL,
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    geographical_applicability TEXT NOT NULL,
    season_id TEXT REFERENCES season_master(season_id),
    soil_type_id TEXT REFERENCES soil_type_master(soil_type_id),
    ph_min REAL,
    ph_max REAL,
    temp_min_c REAL,
    temp_max_c REAL,
    validity_conditions TEXT,
    effective_from TEXT,
    effective_to TEXT,
    regulatory_status TEXT,
    ref_id TEXT NOT NULL REFERENCES agronomic_rule_references(ref_id),
    verification_status TEXT NOT NULL
);

CREATE TABLE crop_rotation_rules (
    rot_rule_id TEXT PRIMARY KEY,
    prev_crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    next_crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    compatibility_status TEXT NOT NULL,
    ref_id TEXT NOT NULL REFERENCES agronomic_rule_references(ref_id)
);

CREATE TABLE crop_nutrient_requirements (
    req_id TEXT PRIMARY KEY,
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    n_kg_ha REAL,
    p_kg_ha REAL,
    k_kg_ha REAL,
    ref_id TEXT NOT NULL REFERENCES agronomic_rule_references(ref_id)
);

CREATE TABLE crop_nutrient_removal_coefficients (
    rem_id TEXT PRIMARY KEY,
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    n_kg_per_tonne REAL,
    p_kg_per_tonne REAL,
    k_kg_per_tonne REAL,
    ref_id TEXT NOT NULL REFERENCES agronomic_rule_references(ref_id)
);

CREATE TABLE crop_water_requirements (
    water_req_id TEXT PRIMARY KEY,
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    season_id TEXT REFERENCES season_master(season_id),
    water_req_mm REAL,
    ref_id TEXT NOT NULL REFERENCES agronomic_rule_references(ref_id)
);

CREATE TABLE fertilizer_recommendation_rules (
    fert_rule_id TEXT PRIMARY KEY,
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    fertilizer_name TEXT NOT NULL,
    dosage_kg_ha REAL,
    application_timing TEXT,
    ref_id TEXT NOT NULL REFERENCES agronomic_rule_references(ref_id)
);

CREATE TABLE pest_disease_master (
    pest_id TEXT PRIMARY KEY,
    pest_name TEXT NOT NULL,
    pest_type TEXT NOT NULL
);

CREATE TABLE pesticide_approved_uses (
    pest_rule_id TEXT PRIMARY KEY,
    rule_version TEXT NOT NULL,
    crop_id TEXT NOT NULL REFERENCES crop_master(crop_id),
    pest_id TEXT NOT NULL REFERENCES pest_disease_master(pest_id),
    geographical_applicability TEXT NOT NULL,
    active_ingredient TEXT NOT NULL,
    formulation TEXT,
    dosage TEXT,
    phi_days INTEGER,
    validity_conditions TEXT,
    effective_from TEXT,
    effective_to TEXT,
    regulatory_status TEXT NOT NULL,
    ref_id TEXT NOT NULL REFERENCES agronomic_rule_references(ref_id),
    verification_status TEXT NOT NULL
);

CREATE TABLE pesticide_safety_rules (
    safety_id TEXT PRIMARY KEY,
    pest_rule_id TEXT NOT NULL REFERENCES pesticide_approved_uses(pest_rule_id),
    safety_precautions TEXT NOT NULL,
    banned_flag INTEGER NOT NULL CHECK (banned_flag IN (0,1))
);

-- ============================================================================
-- L. SYNTHETIC SCENARIO TABLES (EMPTY SCHEMAS FOR PHASE 7)
-- ============================================================================
CREATE TABLE synthetic_scenarios (
    scenario_id TEXT PRIMARY KEY,
    scenario_type TEXT NOT NULL,
    source_assumptions TEXT NOT NULL,
    agronomic_constraints TEXT NOT NULL,
    intended_use TEXT NOT NULL,
    prohibited_use TEXT NOT NULL
);

CREATE TABLE synthetic_generation_runs (
    syn_run_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL REFERENCES synthetic_scenarios(scenario_id),
    generation_method TEXT NOT NULL,
    generation_version TEXT NOT NULL,
    random_seed INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE synthetic_entities (
    syn_entity_id TEXT PRIMARY KEY,
    syn_run_id TEXT NOT NULL REFERENCES synthetic_generation_runs(syn_run_id),
    is_synthetic INTEGER NOT NULL CHECK (is_synthetic = 1)
);

CREATE TABLE synthetic_parameter_values (
    syn_val_id INTEGER PRIMARY KEY,
    syn_entity_id TEXT NOT NULL REFERENCES synthetic_entities(syn_entity_id),
    parameter_id TEXT NOT NULL REFERENCES parameter_registry(parameter_id),
    simulated_value REAL,
    unit TEXT
);

CREATE TABLE synthetic_reference_sources (
    syn_ref_id INTEGER PRIMARY KEY,
    scenario_id TEXT NOT NULL REFERENCES synthetic_scenarios(scenario_id),
    source_id TEXT REFERENCES data_sources(source_id)
);

CREATE TABLE synthetic_validation_results (
    syn_val_res_id INTEGER PRIMARY KEY,
    syn_run_id TEXT NOT NULL REFERENCES synthetic_generation_runs(syn_run_id),
    validation_check TEXT NOT NULL,
    passed INTEGER NOT NULL CHECK (passed IN (0,1))
);

-- ============================================================================
-- INDEXES FOR ANALYTICAL QUERIES
-- ============================================================================
CREATE INDEX idx_crop_prod_dist_yr ON crop_production_observations(district_id, agricultural_year, season_id);
CREATE INDEX idx_clim_seas_dist_yr ON district_seasonal_climate(district_id, agricultural_year, season_id);
CREATE INDEX idx_mkt_price_comm_dt ON market_price_observations(market_id, comm_code, ddate);
CREATE INDEX idx_nss_crop_hh ON survey_crop_production(hh_visit_id, nss_crop_code);
CREATE INDEX idx_nss_loss_crop ON survey_crop_losses(nss_crop_rec_id);
