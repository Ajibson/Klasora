# Klasora data sources

Access date for everything below: **2026-11-28** (unless stated otherwise).
Status key: **VERIFIED** = the value was read in the document/file named here. **DIFFERENT** = the source gives a different value from the one we had. **UNVERIFIED** = could not be confirmed in a primary source; do not use as fact. **SECONDARY** = only found in a reproduction or press report.

Raw files live in `data/raw/<dataset>/`. Hand-transcribed state tables live in `data/raw/manual/` (each row carries `source_id`, `page_or_table`, `vintage`).

---

## 1. Core state-level data (public primary)

### UBEC_DIGEST_2022: 2022 Digest of Basic Education Statistics, Public Schools
- **Publisher:** Universal Basic Education Commission (UBEC), Abuja. PDF created 24 Apr 2024, 149 pages.
- **URL (original, now dead/redirects to HTML):** https://ubec.gov.ng/wp-content/uploads/2024/04/2022-Digest-of-Public-Schools.pdf
- **URL used (Wayback copy):** https://web.archive.org/web/20240427205530id_/https://ubec.gov.ng/wp-content/uploads/2024/04/2022-Digest-of-Public-Schools.pdf (the 2024-06-13 capture is truncated at 1 MB; do not use it)
- **File:** `data/raw/ubec_digest_2022/2022-Digest-of-Public-Schools.pdf` (1.8 MB)
- **Licence:** Government publication; no licence stated. Cite as UBEC (2024).
- **Vintage:** 2022 school year (2022 National Personnel Audit round). Population tables are NPC 2022 projections.
- **Used for:** state-level public primary enrolment, teachers, classrooms, schools, primary-age (6–11) population.
- **Transcribed to:** `data/raw/manual/ubec_digest_2022_state_public_primary.csv` (37 rows + national row). Columns were parsed from the PDF text and **every column sums exactly to the printed national row**.
  - Table 1.2 (pp. 7–8): population ages 6–11, total. National 35,080,841.
  - Table 1.4 (pp. 11–12): public primary enrolment. National 24,292,746.
  - Table 2.1 (p. 13): total number of public primary schools. National 65,529.
  - Table 3.2 (p. 17): public primary classrooms total / good / bad. National 408,194 / 213,011 / 195,183.
  - Table 6.9 (pp. 61–62): public primary teachers, total and qualified. National 499,202 / 410,835.
- **Status:** VERIFIED.
- **Data-quality notes:** several states report public primary enrolment above their 6–11 population (Akwa Ibom 1,305,930 against 698,012; Imo; Oyo). Lagos public enrolment is low against its population because of private provision. Table 2.1 has internal arithmetic inconsistencies in some rows (for example Anambra rural); we use the printed total column.

### UBEC_NPA_2022: 2022 National Personnel Audit (NPA) Report on Public and Private Basic Education Schools
- **Publisher:** UBEC. PDF created 23 May 2024, 780 pages.
- **URL (original):** https://ubec.gov.ng/wp-content/uploads/2024/2022-NPA-REPORT.pdf
- **URL used:** https://web.archive.org/web/20240704202954id_/https://ubec.gov.ng/wp-content/uploads/2024/2022-NPA-REPORT.pdf
- **File:** `data/raw/ubec_npa_2022/2022-NPA-REPORT.pdf` (59 MB; too large to commit, so fetch with the script)
- **Licence:** Government publication; no licence stated.
- **Vintage:** 2022.
- **Used for:** context and reconciliation. The text says the primary PTR is "35 (male- 42, female- 29)" (section 6.3.4.1). This is the **observed** public+private ratio, not a norm. Primary PTR by state (section 6.5.3.1) is given only as a figure.
- **Status:** VERIFIED for the quoted text. The 194,876 figure does **not** appear in this PDF's text; see EV_UBEC_SHORTAGE.

### MICS-based state out-of-school rates (UNICEF_EDU_FACTSHEETS_2023)
- **Title:** Nigeria Education Fact Sheets 2023: Analyses for learning and equity using MICS data
- **Publisher:** UNICEF Nigeria (data: NBS/UNICEF MICS6 2021).
- **URL:** https://www.unicef.org/nigeria/media/9211/file/Nigeria%20Education%20Fact%20Sheets.pdf
- **File:** `data/raw/unicef_nigeria_edu_factsheets_2023/Nigeria_Education_Fact_Sheets_2023.pdf` (8.3 MB, 74 pp.)
- **Licence:** UNICEF publication; © UNICEF, no open licence stated. Cite.
- **Vintage:** MICS 2021 (fieldwork Sep–Dec 2021, reference school year 2020–21).
- **Used for:** state primary out-of-school **rates** (%). Count = rate × primary-age population; the result is **modelled**.
- **Transcribed to:** `data/raw/manual/mics2021_state_primary_oos_rate.csv`. Values are read from the map labels in Figure 38, printed p. 26 (PDF p. 27). They are integers and all 37 were read. Cross-checks: the text says seven states are above 50% (Bauchi, Borno, Gombe, Kebbi, Sokoto, Yobe, Zamfara), which matches; Imo at 1% matches the text.
- **National:** 26% of primary-age children out of school; an estimated **8,978,000** primary-age OOS (Figure 3 / text, p. 24); JSS 3,917,000; SSS 4,911,000.
- **Status:** VERIFIED (read from the published figure). The full MICS 2021 Survey Findings Report table could not be downloaded (S3 returns 403); see the manual-fetch list.

### FME_PTR_2013_2016: Pupil-teacher ratio for public primary schools, 2013/14–2015/16 (Table 2.22)
- **Publisher:** Federal Ministry of Education (education.gov.ng).
- **URL (original, now 404):** https://education.gov.ng/wp-content/uploads/2019/05/Pupil-Teacher-Ratio-for-Public-Primary-Schools-2013%e2%80%93-2016..pdf
- **URL used:** https://web.archive.org/web/20230416114532id_/https://education.gov.ng/wp-content/uploads/2019/05/Pupil-Teacher-Ratio-for-Public-Primary-Schools-2013%E2%80%93-2016..pdf
- **File:** `data/raw/fme_ptr_2013_2016/Pupil-Teacher-Ratio-for-Public-Primary-Schools-2013-2016.pdf` (1 page)
- **Vintage:** 2013/14, 2014/15, 2015/16 (**old; label it as such**).
- **Transcribed to:** `data/raw/manual/fme_2013_2016_state_public_primary_ptr.csv` (37 states + national; NA kept as NA).
- **Status:** VERIFIED. **Quality flags:** obvious errors in the source (Kano 2014/15 enrolment 288,520; Benue 2014/15 14,425; Yobe 2014/15 qualified teachers 201). Use as a fallback or trend only.

### NBS_UBEC_2013_2014: Selected Basic Public Education Statistics in Nigeria 2013–2014
- **Publisher:** NBS & UBEC (17 Feb 2016).
- **URL:** https://www.nigerianstat.gov.ng/pdfuploads/selected%20Education%20-%20UBEC%20Data.pdf
- **File:** `data/raw/nbs_ubec_selected/selected_Education_UBEC_Data.pdf` (14 pp.)
- **Used for:** fallback only (public primary schools by state, 2013–14; national primary enrolment 24,185,027, 576,665 teachers, PTR 42 in 2013).
- **Status:** VERIFIED. Old vintage.

### DNEMIS_ASC_2024: Annual School Census 2024 (Digital Nigeria Education Management Information System portal)
- **Publisher:** Federal Ministry of Education, DNEMIS.
- **URL:** https://emis.education.gov.ng/portal/ (page says "Generated 22 September 2026"). Data files: https://emis.education.gov.ng/portal/data/manifest.json, then `/portal/data/census/<table>/<hash>/<table>.parquet`
- **Files:** `data/raw/dnemis_asc_2024/` (HTML snapshot, `data_manifest.json`, 8 parquet tables: fact, fact_ownership, fact_schooltype, fact_typeown, dx, ou, pe, constants; ~0.5 MB total)
- **Licence:** not stated (government portal).
- **Vintage:** ASC 2024. **National reporting rate 53.7%** (124,066 of 230,844 schools). Rivers has no data and Cross River reports only 9,231 learners, so **coverage is incomplete**.
- **Transcribed to:** `data/raw/manual/dnemis_asc2024_state_public.csv` (extracted from the parquet files; public "Pre2/Primary" school type plus all public schools).
- **Key values (portal at access date):** public schools, all levels: learners 31,542,433; teachers 585,092; learner-teacher ratio 53.9; learners per classroom 60.1. Katsina public LTR 87.4; Kano public LTR 92.6. **UBE standards** in the portal's `constants` table: learner-teacher 35, learner-classroom 35, learner-toilet 30.
- **Status:** VERIFIED (as served on the access date). Use as a cross-check only; prefer UBEC_DIGEST_2022 for the state core because DNEMIS coverage is incomplete.

---

## 2. Population

### HDX_COD_PS_NGA: Nigeria Subnational Population Statistics (COD-PS)
- **Publisher:** OCHA/HDX. Sources: NPC (2022 tables) and US Census Bureau/UNFPA (2020 tables). Projected from the 2006 Census.
- **URL:** https://data.humdata.org/dataset/cod-ps-nga
- **Files (`data/raw/hdx_cod_ps_nga/`):** `nga_admpop_adm1_2022.csv` (15 KB; 37 states, 5-year age bands by sex, ADM1_PCODE), `nga_admpop_adm0_2022.csv`, `nga_admpop_2022.xlsx` (31 KB), `nga_admpop_2020.xlsx` (1.7 MB; **ADM2/LGA, 774 rows, 5-year bands, ADM2_PCODE**), `nga_codps_qa_2023.pdf`, `hdx_metadata.json`
- **Licence:** CC BY-IGO.
- **Vintage:** 2022 (ADM0/1, NPC); 2020 (ADM2, USCB). Both are projections from the 2006 Census.
- **Used for:** primary-age population at state and LGA level (T_05_09, T_10_14 bands; 6–11 needs an assumption, such as single-year interpolation; label it modelled).
- **Status:** VERIFIED (downloaded). Note: the 5-year bands do not match the 6–11 primary age. UBEC_DIGEST_2022 Table 1.2 gives 6–11 directly at state level.

### WORLDPOP_AGESEX_2025_1KM: WorldPop Age and Sex Structures, Nigeria 2025, 1 km, constrained, UN-adjusted (R2025A)
- **URL:** https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2025/NGA/v1/1km_ua/nga_agesex_structures_2025_CN_1km_R2025A_UA_v1.zip (243.7 MB). HDX page: https://data.humdata.org/dataset/worldpop-age-and-gender-structures-2015-2030-nga
- **File:** `data/raw/worldpop_agesex_2025_1km/nga_agesex_structures_2025_CN_1km_R2025A_UA_v1.zip` (243.7 MB, downloaded and not extracted; too large to commit). It contains about 4.3 MB GeoTIFFs per sex (f/m/t) × age band (00, 01, 05, 10, …, 90). For primary age, use the `_05_` and `_10_` bands. Status: VERIFIED (downloaded).
- **Licence:** CC BY 4.0 (per HDX).
- **Used for:** optional LGA zonal statistics (needs rasterio). COD-PS ADM2 already provides LGA age bands without rasters.
- **Not downloaded (over 300 MB):** 100 m rasters, ~9.1–9.2 GB zips (for example https://data.worldpop.org/GIS/AgeSex_structures/Global_2015_2030/R2025A/2025/NGA/v1/100m/nga_agesex_structures_2025_CN_100m_R2025A_v1.zip). Legacy 2020 per-band tifs are ~438 MB each: https://data.worldpop.org/GIS/AgeSex_structures/Global_2000_2020/2020/NGA/nga_{m,f}_{5,10}_2020.tif (4 files, ~1.75 GB, licence listed as "Other").

---

## 3. Geography

### GEOBOUNDARIES_NGA: geoBoundaries gbOpen NGA ADM1 and ADM2 (simplified)
- **URLs:** https://www.geoboundaries.org/api/current/gbOpen/NGA/ADM1/ and .../ADM2/. Files from snapshot `1c423398…/gbOpen/NGA/ADM{1,2}/geoBoundaries-NGA-ADM{1,2}_simplified.geojson`
- **Files:** `data/raw/geoboundaries_nga/geoBoundaries-NGA-ADM1_simplified.geojson` (0.8 MB, 37 features), `...ADM2_simplified.geojson` (3.7 MB, 774 features), plus API metadata `gb_ADM1.json`, `gb_ADM2.json`
- **Licence:** CC BY 4.0. Underlying source: GRID3. Year represented: 2022.
- **Fields:** `shapeName`, `shapeISO` (ADM1 only, e.g. `NG-FC`), `shapeID`, `shapeGroup`, `shapeType`. **ADM2 has no parent-state field and 5 duplicate LGA names**, so the state must be derived spatially.
- **Status:** VERIFIED (downloaded).

### HDX_COD_AB_NGA: Nigeria Subnational Administrative Boundaries (COD-AB)
- **URL:** https://data.humdata.org/dataset/cod-ab-nga, file `nga_admin_boundaries.geojson.zip`, plus `nga_admin_boundaries.xlsx` (tabular p-codes)
- **Files:** `data/raw/hdx_cod_ab_nga/` (zip 11 MB, xlsx 0.5 MB, metadata)
- **Licence:** CC BY-IGO. Source: OSGOF, eHealth Africa, UN Cartographic Section. valid_on 2019-04-17; HDX updated 2026-04-16.
- **Fields (admin2):** `adm2_name`, `adm2_pcode` (e.g. `NG001001`), `adm1_name`, `adm1_pcode` (e.g. `NG001`), `adm0_pcode`, `area_sqkm`, `center_lat`, `center_lon`, `sendist_en`, `sendistpcode`, `valid_on`, `version`. Admin1 has 37 features and admin2 has 774. Not simplified (admin2 geojson 5.8 MB).
- **Status:** VERIFIED. **Recommended LGA join key: `adm2_pcode`**, which matches COD-PS `ADM2_PCODE`.

### GRID3_NGA_EDU: GRID3 NGA Education Facilities
- **URL:** https://data.humdata.org/dataset/nigeria-education-facilities (HDX dataset id ec228c18-…; last modified 2023-08-17; dataset date 2020-12-20)
- **Publisher / sources:** GRID3, NMIS, OSGOF, Proxy Logistics, eHA Polio, Bauchi JSI MCSP.
- **Licence:** CC BY (per HDX).
- **Files (`data/raw/grid3_nga_education_facilities/`):**
  - `Nigeria_-_Schools.zip` (7.8 MB) → **`Nigeria_Schools_points.csv`** (24 MB, 107,670 unique rows, **all 37 states**). This is the recommended file. Fields: `FID, globalid, uniq_id, timestamp, editor, wardname, wardcode, lganame, lgacode, statename, statecode, secondary_, student_ct, teacher_ct, poi_type, education, management, subtype, category, name, source, longitude, latitude` (WGS84). Public + Primary = 58,615 rows.
  - `NGA_Education.zip` (20 MB) → `NGA_Education_points.csv` (38 MB, 204,513 rows, **of which only 103,586 are unique `global_id`**: layers overlap). **Niger state is missing.** Fields: `id, state_code, source, name, ward_code, category, subtype, management, education, poi_type, no_of_teac, no_of_stud, global_id, layer, longitude, latitude`. `no_of_teac`/`no_of_stud` are populated for only about 5% of public primary rows.
  - `NGA_Education_Facilities.xlsx` (15.5 MB): same attributes as NGA_Education **without coordinates**.
  - The CSVs were produced by us from the shapefiles (stdlib parser; only geometry and attributes, no edits; the `path` column was dropped).
- **Join notes:** `statecode` is a GRID3 2-letter code, **not ISO**. Borno = `BR` (ISO `NG-BO`); Kebbi = `KB` (ISO `NG-KE`); FCT `statename` = "Fct". `lgacode` (e.g. `2021`, `24008`) is **not** the COD p-code, so join to LGA by point-in-polygon against COD-AB admin2.
- **Status:** VERIFIED (downloaded and inspected).

---

## 4. Evidence figures (headline claims)

| source_id | Claim checked | Result | Source / location |
|---|---|---|---|
| EV_DNEMIS_PUBLIC | 31.8M learners, 592,077 teachers, LTR 53.8:1, Kano ~88:1, Katsina ~87.4:1, LCR ~60.1:1 | **DIFFERENT / scope mismatch.** The figures come from DNEMIS ASC 2024 and cover **all public schools (pre-primary, primary, JSS, SSS, etc.), not primary only**. The live portal now shows 31,542,433 learners, 585,092 teachers, LTR 53.9, Katsina 87.4 (match), Kano 92.6 (not 88), LCR 60.1 (match, but the portal shows 60.1 for both "total" and "public"). The original numbers (31,827,244 / 592,077 / 53.8 / 88 / 87.4 / 60.1, plus Katsina LCR 107) are quoted in The Sun, 30 Aug 2026 (https://thesun.ng/alarming-teacher-shortage-in-public-schools/), which attributes them to DNEMIS; it is an earlier snapshot of the same dataset. Reporting rate is 53.7%. | `data/raw/dnemis_asc_2024/` |
| EV_UBEC_SHORTAGE | 194,876 public primary teacher shortage (2022/23 NPA) | **VERIFIED (secondary quote, primary arithmetic).** ThisDay (Uchechukwu Nnaike; undated, ~Jul 2024): UBEC ES Dr Hamid Bobboyi: "of the 694,078 teachers required at the primary school level, 499,202 are available … leaving a gap of 194,876", citing "the 2022/2023 UBEC National Personnel Audit". URL: https://thisdaylive.com/index.php/2024/07/10/dearth-of-qualified-primary-school-teachers-fuelling-learning-poverty-says-ubec. **Reconciles exactly with UBEC_DIGEST_2022:** 499,202 = Table 6.9 national public primary teachers; 694,078 = 24,292,746 (Table 1.4 public primary enrolment) ÷ 35. So the shortage = enrolment/35 − teachers, for **public primary, 2022**. | UBEC_DIGEST_2022 T1.4, T6.9 |
| EV_UNICEF_OOS | ~10.2M out-of-school children; age band; 45% NW, 28% NE | **10.2M VERIFIED, but it is "primary level"/"primary age"** (UNICEF Cheat Sheet June 2022: "10.2 million at the primary level and 8.1 million at the junior secondary school (JSS) level"; Investment Case: "10.2 million children of primary age"). Footnotes trace it to **UBEC Personnel Audit/Digest 2018 data** (vintage 2018, not MICS 2021). Nigeria's primary age is 6–11 (UBEC Digest T1.2). **Different numbers elsewhere:** the UNICEF education page says "about 10.5 million … aged 5–14"; MICS 2021 (fact sheets 2023) estimates **8,978,000 primary-age OOS (26%)**; World Bank HOPE-EDU ESSA (Mar 2025) says 14.8M OOSC aged 5–14. **45% NW / 28% NE: UNVERIFIED.** The only trace is an allAfrica article (Nov 2026) that says it computed the shares itself. The UNICEF cheat sheet says "66% of all OOSC are in the Northeast and Northwest" (combined). | `data/raw/unicef_nigeria_oos/` (Cheat Sheet p.1; Investment Case p.1); https://www.unicef.org/nigeria/education |
| EV_HOPE_EDU | 13,000 classrooms; 500,000 teachers empowered; 1.5M children | **Partly verified, with different definitions.** World Bank HOPE-EDU PforR ESSA (Final, 10 Mar 2025): "directly benefit 29 million children enrolled at public primary schools; 500,000 public primary teachers; and more than 65,000 public primary schools"; DLI 4.2 "13,000 new classrooms created through community participation"; DLI 5.2 "1,500,000 children complete NFBE program" (non-formal basic education, through 10,000 NFLCs). So **1.5M = children completing non-formal education, not children placed by new classrooms**, and 500,000 = teachers who benefit. Financing: IDA US$500M + GPE US$52.2M. Restructuring (Nairametrics, 28 May 2026) kept the 13,000-classroom target for June 2029 but cut the related allocations (e.g. "$5.2 million to $2.25 million"). | `data/raw/worldbank_hope_edu_P507001/P507001_PAD_or_PID.txt` (https://documents1.worldbank.org/curated/en/099030925184076707/text/P507001-67d7726d-3ac4-4b06-bb69-d908818d0a48.txt), sections 1.2 paras 5 and 7; DLI table |
| EV_NPE_PTR | NPE primary teacher-pupil ratio 1:35 | **VERIFIED via secondary reproduction plus official usage.** NPE 2013 (6th ed.) text, Section 20: "For effective teaching and learning at the Primary level, the teacher-pupil ratio shall be 1:35." Read from a reproduction at https://axl.cefan.ulaval.ca/afrique/nigeria-pol-education-2013.htm (not the NERDC original). Corroborated by the DNEMIS "UBE standard: learner-teacher ratio = 35" and by UBEC's 694,078 = enrolment/35. Official NERDC PDF not obtained. | as stated |
| EV_CLASSROOM_NORM | pupils per classroom norm | **VERIFIED as a UBE minimum standard (35), not found in the NPE text.** DNEMIS constants: "UBE standard: learner-classroom ratio" = 35. The NPE reproduction has no class-size sentence. | `data/raw/dnemis_asc_2024/constants.parquet` |
| EV_CLASSROOM_COST | unit cost of one primary classroom | **NOT FOUND (credible primary).** Leads, not verified: Dataphyte said UBEC 2023 approved budget averages N50M for "two block of three classrooms" (~N8.3M/classroom), but the page is now 404 with no archive. A Daily Trust item gives N13.5M per 4-classroom block (undated). The HOPE-EDU DLI allocations are disbursement incentives, **not** construction costs. Use a labelled ASSUMPTION with a low/base/high range. | none |
| EV_TEACHER_SALARY | annual primary teacher cost | **NOT FOUND (credible primary).** Only a floor is verified: National Minimum Wage (Amendment) Bill 2024 text: "N70,000.00 per month to every worker" (signed 29 Jul 2024 per press) gives a floor of ₦840,000/yr. No official SUBEB/CONPSS teacher scale was obtained. Use a labelled ASSUMPTION. | `data/raw/plac_minimum_wage_2024/National-Minimum-Wage-Amendment-Bill-2024.pdf` (https://placng.org/i/wp-content/uploads/2024/07/National-Minimum-Wage-Amendment-Bill-2024.pdf), p.1–2 |

---

## 5. Other files downloaded
- `data/raw/unicef_nigeria_oos/UNICEF_Nigeria_Cheat_Sheet_OOS.pdf` (June 2022, 2 pp.): https://www.unicef.org/nigeria/media/7746/file/UNICEF%20Nigeria%20Cheat%20Sheet:%20Out-of-school%20Children.pdf
- `data/raw/unicef_nigeria_oos/UNICEF_Nigeria_Investment_Case_Education.pdf` (4 pp.): https://www.unicef.org/nigeria/media/7776/file/UNICEF%20Nigeria%20Investment%20Case:%20Education%20Overall.pdf
- `data/raw/worldbank_hope_edu_P507001/P507001_PAD_or_PID.txt`: World Bank, HOPE-EDU PforR **Environment and Social Systems Assessment (ESSA), Final, 10 Mar 2025** (the file name is generic; the content is the ESSA). Licence: not checked (World Bank Documents & Reports terms apply); cite.
- `data/raw/plac_minimum_wage_2024/National-Minimum-Wage-Amendment-Bill-2024.pdf` (3 pp.)

## 6. Manual-fetch list (could not download automatically)
1. **MICS 2021 Survey Findings Report** (full state tables, e.g. out-of-school rate by state with CIs): https://mics-surveys-prod.s3.amazonaws.com/MICS6/West%20and%20Central%20Africa/Nigeria/2021/Survey%20findings/Nigeria%202021_MICS_SFR_English.pdf. The S3 bucket returns HTTP 403. Try via https://mics.unicef.org/surveys (browser) or the NBS copy (https://nigerianstat.gov.ng/download/1241210). This would confirm the Figure 38 rates to one decimal place.
2. **National Policy on Education 2013 (6th ed.), NERDC original PDF**: needed to replace the cefan.ulaval.ca reproduction. https://www.policyvault.africa/wp-content/uploads/policy/NGA15.pdf refused connection; the Wayback copy is a 404 page.
3. **UBEC 2023 approved budget / UBEC intervention unit costs** for a classroom unit cost (Budget Office of the Federation, 2023 Appropriation Act, UBEC line items).
4. **Official SUBEB/CONPSS teacher salary scale** (National Salaries, Incomes and Wages Commission) for an annual teacher cost.
5. Tribune "Nigeria short of 43,456 classrooms – UBEC report" (https://tribuneonlineng.com/nigeria-short-of-43456-classrooms-ubec-report) returned 403; it may state UBEC's classroom gap and standard.

---

## 7. Climate / flood exposure by state

### NIHSA_AFO_2026: 2026 Annual Flood Outlook, community risk classes
- **Publisher:** Nigeria Hydrological Services Agency (NIHSA), Federal Ministry of Water Resources and Sanitation. The AFO is the official annual flood-risk outlook.
- **URL (data):** https://nihsa.gov.ng/papi/api/data/afo_risk. This is the public JSON behind the NIHSA "Flood Outlook atlas" (https://nihsa.gov.ng/atlas/index.html), layer "Annual Flood Outlook — Risk Class", marked `free: true`, `periods: ["2026"]`, 30,815 records. The layer catalogue is at https://nihsa.gov.ng/papi/api/data/catalog.
- **Files:** `data/raw/nihsa_afo_2026/afo_risk.json` (13.9 MB; one record per community with `state`, `lga`, `place_name`, lat/lng and `risk_level` = HIGH / MEDIUM / LOW FLOOD RISK) and `data/raw/nihsa_afo_2026/catalog.json`.
- **Licence:** Government data; no licence stated. Cite as NIHSA (2026).
- **Vintage:** 2026 AFO (launched in Abuja, about mid-April 2026). Forward-looking **risk** (modelled outlook), not observed impact.
- **Used for:** state-level flood-exposure indicator for prioritising climate and sustainability education.
- **Transcribed to:** `data/raw/manual/climate_flood_by_state.csv` (37 rows, all states). We aggregated the community records by state. Columns:
  - `high_risk_lgas_n`: distinct LGAs with at least one High Flood Risk community. **Headline indicator.**
  - `medium_risk_lgas_n`: distinct LGAs with at least one Medium Flood Risk community.
  - `lgas_with_any_listed_community_n`: distinct LGAs with any listed community.
  - `high_risk_communities_n`, `medium_risk_communities_n`, `low_risk_communities_n`: counts of community records.
  - LGA names were matched case-insensitively within each state. "Fct" was renamed "FCT".
- **Reconciliation with the official headline:** ThisDay, "FG Unveils 2026 Outlook: 14,000 Communities Across 266 LGAs in 33 States Face High Flood Risk" (Folalumi Alaran and Michael Olugbode, ~Apr 2026, https://www.thisdaylive.com/2026/04/16/fg-unveils-2026-outlook-14000-communities-across-266-lgas-in-33-states-face-high-flood-risk/) gives these figures:

  | Risk class | ThisDay | Our aggregation |
  |---|---|---|
  | High | 14,118 communities, 266 LGAs, 33 states + FCT | 14,241 records (14,080 unique state/LGA/place), **266 LGAs exact**, 34 incl. FCT exact |
  | Medium | 15,597 communities, 405 LGAs | 15,651 records, 407 LGAs |
  | Low | 923 communities, 77 LGAs | **923, 77 exact** |
- **Status:** VERIFIED (downloaded and aggregated; LGA totals reconcile with the official launch figures).
- **Limitations:**
  - These are counts, not a normalised index. Large states with many LGAs score higher, so divide by the number of LGAs in each state (COD-AB admin2) if you need a share.
  - The outlook is a modelled hazard for 2026 only. It does not measure vulnerability (poverty, adaptive capacity) or drought and heat.
  - Akwa Ibom, Ekiti and Katsina have **0** high-risk LGAs. This is a true zero in the source, not missing data.
  - Some results look counter-intuitive: Rivers has 1 high-risk LGA despite heavy flooding in 2022. Do not treat the outlook as a measure of historical impact.
  - About 400 records are duplicate state/LGA/place names, so community counts are approximate.
  - The 2025 AFO PDF (176 high-risk LGAs) with its state list was **not found** online. The 2026 atlas data replaces it.

---

## 8. Global education trends

### WDI_EDU: World Bank World Development Indicators, education series
- **Publisher:** World Bank. API: `https://api.worldbank.org/v2/country/WLD;SSF;SAS;LMC;NGA/indicator/<CODE>?format=json&per_page=2000&date=2000:2025`. The API reports source 2 (WDI) as last updated 2026-11-11. HD.HCI.LAYS comes from source 63 (Human Capital Index), last updated 2020-09-21.
- **Licence:** CC BY 4.0.
- **Files:** `data/raw/wdi/raw/<CODE>.json` (10 raw responses) and `data/raw/wdi/wdi_education.csv` (long format: country_code, country_name, indicator_code, indicator_name, year, value; nulls dropped; 678 rows). The API gives an empty `countryiso3code` for Lower middle income (id `XN`); we recoded it to `LMC`.
- **Indicators:** SE.PRM.CMPT.ZS, SE.SEC.CMPT.LO.ZS, SE.PRM.UNER.ZS, SE.SEC.UNER.LO.ZS, SE.ENR.PRIM.FM.ZS, SE.ENR.SECO.FM.ZS, SE.LPV.PRIM, HD.HCI.LAYS, SE.PRM.ENRL.TC.ZS, SE.XPD.TOTL.GD.ZS. Every request succeeded.
- **Coverage gaps:**
  - SE.PRM.UNER.ZS has values only for NGA and LMC.
  - SE.SEC.UNER.LO.ZS has values only for LMC.
  - SE.LPV.PRIM has no NGA value for 2000–2025.
  - HD.HCI.LAYS covers NGA only (2017, 2018, 2020).
  - Nigeria's completion rates and pupil-teacher ratio stop at 2010.
- **Vintage:** 2000 to the latest available year (up to 2025).
- **Status:** VERIFIED (downloaded).

---

## 9. Extended state tables (retention, gender, learning, materials), added Sat 28 Nov 2026

All files are in `data/raw/manual/` and joined into `data/processed/state_master.csv` by `scripts/build_processed.py`.

### UBEC_DIGEST_2022 (more tables): `ubec_digest_2022_extended.csv`
- **How:** extracted from the PDF text layer by `scripts/extract_ubec_tables.py`. No manual retyping. The script handles state names that wrap across lines.
- **Check:** **every column equals the national row printed in the Digest** (the script prints the check).
- **Tables used:**
  - T1.3, pp.9–10: population aged 12–14 by sex.
  - T1.4, pp.11–12: primary and JSS enrolment by sex.
  - T3.3, p.18: JSS classrooms (total, good, bad).
  - T4.6, pp.27–28: Primary 6 enrolment.
  - T4.8, pp.31–32: JSS 1 enrolment by sex. Note: the national row is misspelt "Nationall" in the PDF.
  - T5.1, pp.34–35: learners who completed Primary 6 in 2021, by sex.
  - T6.16, pp.68–69: JSS teachers.
  - T8.3, pp.116–117: JSS learner instructional materials. Basic Science & Technology and Social Studies books are summed over JSS 1–3.
- **Data note:** T4.8 JSS totals differ slightly from T1.4 for some states (for example Abia: 33,676 vs 33,796). T1.4 is used for enrolment; T4.8 only for JSS 1.

### MICS 2021 state tables from UNICEF_EDU_FACTSHEETS_2023
- **`mics2021_state_foundational_learning.csv`**
  - Table "Foundational reading/numeracy skills (7 to 14) by state", printed p.23.
  - Total, male and female, for reading and numeracy.
  - Read from the rendered table image.
- **`mics2021_state_jss_oos_rate.csv`**
  - Figure 39, printed p.27, read from map labels.
  - Cross-check: the source text says the same seven states exceed 50% as at primary, with Jigawa replacing Sokoto. ✔
- **`mics2021_state_completion_rates.csv`**
  - Figures 5 and 6, printed p.9: primary and junior secondary completion.
  - Cross-checks: Anambra is highest (99) and Bauchi lowest (30) at primary; Abia, Rivers, Yobe and Gombe show no steep decline from primary to JSS. ✔
  - National rates are primary 73% and JSS 68% (p.8).
- **Derived:**
  - JSS-age out-of-school children = JSS rate × UBEC T1.3 population aged 12–14. This gives 3.98M; MICS publishes 3.917M.
  - Learning gap = 1 − reading share.

---

## 10. Datasets provided by the organisers (10Alytics Education track), added Sat 28 Nov 2026

**Location and handling:** `data/raw/provided/`, unchanged, downloaded from the organisers' "Education Track" Google Drive folder. They are processed by `scripts/build_global_lens.py` into `data/processed/global_lens_*.csv`. Values are never imputed.

| source_id | File | Content | Coverage | Known issues (handling) |
|---|---|---|---|---|
| PROVIDED_GENDER_EDU_GAP | gender_edu_gap.csv | Primary and secondary net enrolment by sex; tertiary gross enrolment by sex | 9,228 rows, 227 entities, 1820–2021 | Pre-1990 rows look modelled, so the **4,482 rows before 1990 are excluded**. Nigeria: primary 1999–2010 only (*sparse*), no secondary (*missing*). |
| PROVIDED_OOS_CHILDREN | out_of_school_children.csv | Out-of-school children, adolescents and youth of primary and secondary age, male and female (number) | 2,580 rows, 192 entities, 1970–2019 | **Nigeria absent** (*missing*); the MICS 2021 figure is shown beside it, labelled external. |
| PROVIDED_LAYS | learning_adjusted_years.csv | Learning-adjusted years of schooling | 637 rows, 185 entities, 2010–2020 | Nigeria 2018 = 2020 = 5.04, tagged *carried forward*. The same pattern holds for 20 countries, tagged by rule. |
| PROVIDED_BASIC_EDU_SHARE | basic_edu_share.csv | Share of population with no or some formal education | 468 rows, 175 entities; countries have 2015 and 2020 | Two-point change only; no interpolation. |

The files appear to be Our World in Data compilations of UNESCO UIS / World Bank series. Aggregate rows (for example "Sub-Saharan Africa (WB)", "Low-income countries") are used as provided, as peer benchmarks.

### WB_CLASS: World Bank country classification (region, income group)
- **API:** https://api.worldbank.org/v2/country?format=json&per_page=400. Accessed 28 Nov 2026.
- **Files:**
  - raw response: `data/raw/wb_class/countries.json`;
  - table: `data/raw/manual/wb_country_classification.csv`. Labels are whitespace-stripped; the API pads some, for example "Sub-Saharan Africa ".
- **Licence:** CC BY 4.0.
- **Used for:** peer-group membership only: Sub-Saharan Africa, Low income, Lower middle income.

---

## 11. Tanzania Mainland (second country, region level), added Sun 29 Nov 2026

Built by `scripts/extract_tz_best.py` and `scripts/build_tz.py` into `data/processed/tz_region_master.csv` (26 regions,
same `klasora.schema` contract as Nigeria) and `data/processed/geo/tz_regions.geojson`. Checks:
`data/processed/tz_region_master_checks.json`.

### TZ_BEST_2022: Basic Education Statistics in Tanzania (BEST) 2022, Regional Data
- **Publisher:** President's Office, Regional Administration and Local Government (PO-RALG). 438 pp.
- **URL (original, now redirects to a web app):** https://www.tamisemi.go.tz/storage/app/BEST/REGIONAL%20BEST%202022%20.pdf
- **URL used (Internet Archive, 2024-11-24):** https://web.archive.org/web/20241124161842/http://www.tamisemi.go.tz/storage/app/BEST/REGIONAL%20BEST%202022%20.pdf
- **File:** `data/raw/tz_best_2022/REGIONAL_BEST_2022.pdf` (6.2 MB). Licence: government publication, none stated; cite.
- **Tables (government schools, region sub-totals):** T2.1 primary schools (p.62); T2.5 Standard I-VII enrolment by sex
  (p.77); T2.30 teachers and PTR (p.157); T2.36 classrooms and PCR (p.180); T2.9 national population aged 7-13
  (10,522,172) and NER 94.4% (2022).
- **Transcribed to:** `data/raw/manual/tz_best2022_region_primary_gov.csv` by script (no retyping). **Every column sums
  exactly to the printed Grand Total**: 17,181 schools; 5,363,454 boys + 5,509,054 girls = 10,872,508 pupils; 173,276
  teachers; 141,749 classrooms. Enrolment is identical across T2.5, T2.30 and T2.36.
- **Standards (BEST 2022 notes):** pupil-teacher 1:45 (note to T2.30: "PTR was 1:63 compared to the standard 1:45");
  pupil-classroom 1:45 (note to T2.36).
- **Status:** VERIFIED.

### TZ_DHS_2022: Tanzania Demographic and Health Survey 2022, net primary attendance rate by region
- **Source:** DHS Program API, `https://api.dhsprogram.com/rest/dhs/data?countryIds=TZ&surveyIds=TZ2022DHS&indicatorIds=ED_NARP_B_BTH,ED_NARP_W_FEM,ED_NARP_M_MAL&breakdown=subnational`
- **File:** `data/raw/tz_dhs_2022/dhs_api_nar_primary_region_2022.json` (raw response). Also gives each region's DHS zone
  (Western, Northern, Central, Southern Highlands, Lake, Eastern, Southern, South West Highlands), used as `zone`.
- **Used for:** out-of-school rate = 100 − net attendance rate (household survey, as Nigeria uses MICS).
- **Note:** BEST's administrative NER (94.4%) implies about 0.6M out of school; DHS attendance implies about 2.1M.
  Surveys measure attendance; administrative enrolment tends to overstate. The app states this beside the figure.
- **Status:** VERIFIED (API response stored).

### HDX_COD_PS_TZA and GEOBOUNDARIES_TZA
- **Population:** HDX COD-PS Tanzania 2020 (`tza_admpop_adm1_2020_v2.csv`, CC BY-IGO). Regional share of ages 7-13
  estimated as 0.6 × (5-9) + 0.8 × (10-14) (uniform within bands), applied to BEST's 2022 national 7-13 total. **Modelled
  split of a published total.**
- **Boundaries:** geoBoundaries gbOpen TZA ADM1 (source: Tanzania National Bureau of Statistics, CC BY 4.0), mainland
  26 regions; simplified and rewound for the map. Region IDs are Klasora's own (`TZ-ARUSHA` etc.), not ISO codes.

### Tanzania unit costs (ASSUMPTIONS, TSh)
- Classroom TSh 25m (range 20-30m): district budget statements under the BOOST programme (press reports, 2022/23:
  Tanganyika DC, Tanga City) cite about TSh 20-25m per classroom. No national unit cost found.
- Teacher TSh 6.5m per year (range 5-9m): an unofficial 2022 scale gives TGTS B1 TSh 419,000 and C1 TSh 530,000 basic
  per month; plus employer costs. No official scale obtained.
- Not loaded for Tanzania (so those pages stay Nigeria-only): learning outcomes, completion/retention, classroom
  condition, flood risk, LGA/council layer (BEST also publishes council tables; a later step).
