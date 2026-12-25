# Data sources: discovery findings

Checked on 2026-12-24, and updated the same day after the first full ingestion. This is an independent analysis, not an official UPME or Superservicios publication.

## Verdict

The sources are enough for the project, **with four changes to the original plan**:

1. **State the scope honestly.** The bulletins cover 17-21 projects per edition awarded through UPME public tenders, not every transmission project in Colombia. Only one of them is STR.
2. **Parse the structured fields with rules and use the LLM for text.** The bulletin cards have a real text layer. A small coordinate-based parser read all three FPO dates on 61 of 61 cards. The LLM adds value on narratives and CAPT minutes.
3. **Define delay ourselves.** The bulletin's "Días de Desfase" does not measure delay against the original date.
4. **Start saving geoviewer snapshots early.** The geoviewer holds only the current state, so past states cannot be recovered later.

## 1. UPME tender bulletins (main source)

Base URL: `https://docs.upme.gov.co/PromocionSector/Documents/Documentos-interes-convocatorias/`

The folder cannot be listed (HTTP 404). This inventory combines links on the UPME home page, a web search and the Wayback Machine index. Every URL below returned HTTP 200.

| Period | File | Server date | MB | Compared field by field |
|---|---|---|---|---|
| Jan-Mar 2025 (inferred) | `Boletin_convocatorias_V3_8-5-.pdf` | 2025-05-08 | 11.9 | No |
| Jan-Mar 2025 (inferred), revised | `Boletin_convocatorias_V4_12-5-25.pdf` | 2025-05-12 | 13.8 | No |
| Apr-Jun 2025 | `Boletin_Convocatorias_v3_abr-jun_2025.pdf` | 2025-08-01 | 51.2 | No |
| Apr-Jun 2025, revised | `Boletin_Convocatorias_v4_abr-jun_2025.pdf` | 2025-08-12 | 51.2 | **Yes** |
| Jul-Sep 2025 (data mostly from August) | `Boletin_convocatorias_v4_17-10-2025.pdf` | 2025-10-17 | 23.9 | **Yes** |
| Oct-Dec 2025 (data from November) | `Boletin_Convocatorias_2026_I.pdf` | 2026-02-20 | 23.8 | No |
| Jan-Mar 2026 | `Boletin_convocatorias_UPME_ene-mar_2026.pdf` | 2026-05-22 | 25.6 | **Yes** |
| Apr-Jun 2026 (data from June) | `Boletin_convocatorias_UPME_abr-jun_2026.pdf` | 2026-10-28 | 19.9 | No |
| Jul-Sep 2026 (data from September) | `Boletin_convocatorias_UPME_jul-sep_2026.pdf` | 2026-11-26 | 22.3 | No |

That is **7 quarterly editions in 9 files**. No bulletin from before 2025 was found, but without a folder listing its absence cannot be proven. Progress maps also exist for January 2025, October 2025 and February-September 2026; they were not opened.

Projects per edition, using the latest revision: 19, 20, 20, 21, 21, 17 and 19, so **137 project cards** in total. Five completed projects left the bulletin in Apr-Jun 2026 (UPME 07-2016, 09-2016, 10-2019, 01-2023 and 02-2023). Three joined during 2026: 09-2021, 01-2024 and 06-2024. Counts per edition therefore describe different groups of projects.

File names follow no pattern, so ingestion needs a maintained manifest plus link discovery on the UPME home page. It cannot build URLs from dates.

### Structure across the three editions opened

| | Apr-Jun 2025 | Jul-Sep 2025 | Jan-Mar 2026 |
|---|---|---|---|
| Pages | 48 | 49 | 51 |
| Projects | 20 | 20 | 21 (adds UPME 02-2024) |
| Layout | Two pages per project | Same | Same |
| Date style | `30 Sep. 2025` | `30 sep. 2025` | `30 sep. 2025` |
| Percentages | `80,28%` | `80,28%` | `80,4%` |
| Progress detail (UPME 03-2010) | Grouped | Not compared | Per substation and line section |

**Stable:** code, name, departments, initial/current/estimated FPO, MME resolution, number of FPO changes, "Días de Desfase", stage, progress (general, substations, lines), benefits, narrative, month of the supervisor's report.

**Changes:** month abbreviations, decimals, dashes and spaces in codes, resolution wording, stage labels, and invisible zero-width characters inside codes. The order of labels and values in extracted text also varies, so plain text extraction can pair a label with the wrong value. Parse by position.

### Fields in the planned schema that the cards do not provide

| Field | Finding |
|---|---|
| `investor` | A **logo image** on all but one card per edition. Needs a reference table (the geoviewer has the names) or a vision model. |
| `municipalities` | Absent. The geoviewer substation layer has them. |
| `progress_planned_pct` | Not a card field. Some narratives mention planned progress. |
| `system`, `voltage_kv` | Must be derived from the code and project name. |

### "Días de Desfase" is not the total delay

It equals **estimated FPO minus current FPO**. Each time the ministry moves the official date, the number shrinks. In the Jan-Mar 2026 edition, UPME 07-2016 shows **-111 days** although it entered operation 1,422 days after its initial FPO.

Three definitions are in use and must stay separate:

| Measure | Definition | Used by |
|---|---|---|
| `slip_vs_current_days` | Estimated - current | UPME bulletin |
| `official_shift_days` | Current - initial | Superservicios STN report |
| `total_delay_days` | Estimated - initial | **Proposed main measure** |

Preliminary result, Jan-Mar 2026: **17 of 21 projects have an estimated FPO later than their initial one, with a median difference of 638 days across all 21**. Recheck before publishing; the third error below affects one project in this count.

### Errors in the source

Recomputing the published field matched 58 of 61 cards. The other three were confirmed by eye in the PDF:

| Edition | Project | Published | Recomputed | Note |
|---|---|---|---|---|
| Apr-Jun 2025 | UPME STR 01-2021 | 342 | 718 | |
| Jul-Sep 2025 | UPME 03-2023 | 92 | 123 | |
| Jan-Mar 2026 | UPME 04-2023 | 226 | -139 | Matches 226 if the estimated year were 2027, not 2026: probable typo |

Also, between the last two editions opened, the current FPO of UPME 01-2013 moved from 2025-12-26 to 2026-04-13 while the change count (12) and the resolution stayed the same.

Keep the published value, add the recomputed one, and flag the difference. Never correct silently.

## 2. CAPT minutes

Index: <https://www.upme.gov.co/simec/energia-electrica/transmision-de-energia-electrica/capt/actas-y-presentaciones/>

The folder cannot be listed, but this page embeds a JSON list with title, date and URLs. Full inventory: [`inventory/capt_minutes.csv`](inventory/capt_minutes.csv).

- **185 entries**, from no. 1 (1998-08-27) to no. 216 (2026-03-25), including one unnumbered session. All 185 links returned HTTP 200.
- **32 numbers are not listed**: 39, 69, 74, 76, 84-89, 91-104, 106, 116, 134, 135 and 190-193.
- Some dates look wrong. No. 194 is dated 2020-05-27, before no. 186 (2020-07-24).

Eleven minutes were sampled:

| Minutes | Text layer |
|---|---|
| 185, 196, 200, 207, 212, 215, 216 | Yes |
| 60, 150, 170, 180 | **None: scans that need OCR** |

The boundary probably falls between nos. 180 and 185 (2019-2020). **Recommendation: start with no. 196 onwards (November 2022).** After ingesting all 22 documents in that range, **only no. 211 (an extraordinary session) needs OCR**.

Minutes are discussion records, not tables. For example, no. 212 has a section on FPO changes for the Urabá-Montería and Corzo projects. FPO mentions vary widely, and some are about future works rather than delays.

## 3. UPME geoviewer database

**Downloadable without authentication** as ArcGIS REST services, in JSON, GeoJSON or PBF, up to 2,000 rows per request.

Base: `https://geo.upme.gov.co/server/rest/services/Capas_EnergiaElectrica/`

| Layer | Rows | Content |
|---|---|---|
| `convocatorias_lineas_transmision/FeatureServer/1` | 98 (16 in progress, 2 abandoned, 80 existing) | FPO dates, progress, stage, notes, executor, voltage, length |
| `convocatorias_otros_proyectos/FeatureServer/2` | 5 | Same idea, for transformers and batteries |
| `convocatorias__subestaciones/FeatureServer/3` | 122 | Location, municipality, owner; no FPO |

Example: append `/query?where=1=1&outFields=*&f=geojson` to a layer path.

Limits as ground truth:

- **Current state only**, with no history. It can check the newest edition, not old ones.
- **Not independent**: it comes from the same UPME team as the bulletin.
- One row per line section, so projects repeat.
- Dates are free text in mixed styles (`23/9/2026`, `28-06-2027`, `7/02/ 2027`, `--`).
- Notes appear cut at 255 characters.
- UPME 05-2021, 06-2021 and 07-2021 are in the bulletin but have no row with FPO data.
- There is no initial FPO field, despite the registry document's description of `FPO prevista`. Its values behave like an estimated date.

The registry document says the data are also on the national open data portal. A keyword search there returned nothing.

## 4. Superservicios 2026 report

105 pages with a text layer. It confirms two figures in the brief: COP 24.9 trillion and 48.5% of restrictions (189 of 390) with no associated project.

**The per-project follow-up sheets are not in the PDF.** Annex 2 (pp. 102-103) only describes their fields, and Annex 3 (p. 104) only introduces its table. No links or embedded files were found. Many delay statistics are charts. Annex 1 does list STN and STR projects, which is useful as a project catalogue.

The sheets would add planned progress and municipalities. They could be requested from Superservicios through a public information request.

## 5. Not reviewed yet

- Transmission Expansion Plan 2025-2039: the URL works (8.4 MB); content not read.
- SEI report and University of Antioquia thesis: not read. Read the thesis before claiming what is new here.
- The "60% of 42 projects" figure attributed to XM: **not verified**. Do not publish it without the primary source.
- Databricks Free Edition and Gemini free-tier limits: verify when writing their ADRs.

## Risks

| Risk | Impact | Response |
|---|---|---|
| Few projects (24 across all editions) | Repeated text about the same projects; weak statistics | Split evaluation sets **by project**, never by row; report confidence intervals |
| 137 narratives in total | 100 labels is feasible but uses most of the data | Add CAPT passages; merge causes with too few examples |
| Completed projects have no active cause | Fewer useful labels | Add a "no current cause" option |
| Checking bulletin fields against the same bulletin is circular | Inflated extraction score | Hand-verified sample; rules parser as baseline; geoviewer as a secondary check |
| Files revised under new names (v3, v4) | Duplicate editions | Hash every file; model edition and revision separately |
| UPME site changes or removes files | Broken ingestion | Manifest, stored originals, visible failure |
| Source errors | Wrong conclusions | Recompute, flag, cite the page |

## Proposed ADRs

| No. | Decision |
|---|---|
| 0001 | Zero-cost stack |
| 0002 | Download outside Databricks |
| 0003 | Document versioning by hash, with edition and revision modelled separately |
| 0004 | **New.** Scope: UPME tender projects first, CAPT no. 196 onwards second |
| 0005 | **New.** Delay definitions and handling of source errors |
| 0006 | **New.** Rules for structured fields, LLM for narratives and minutes |
| 0007 | Main and fallback LLM, with caching and a request budget |
| 0008 | Extraction schema, validation and data contracts |
| 0009 | Human-labelled gold set, split by project |
| 0010 | **New.** Periodic geoviewer snapshots |
| 0011 | Agent with tools and mandatory citations |
