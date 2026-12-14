# FundScope — Indian Mutual Fund Performance

A real-data research pipeline, executed academic notebook and eight-view Streamlit dashboard. Ten active large-cap Direct Growth schemes are compared with UTI Nifty 50 Index Fund Direct Growth over January 2016–December 2025: 120 common monthly returns.

## Run locally

Python 3.11 or newer recommended. From this folder in PowerShell:

```powershell
python -m pip install -r requirements.txt
python -m src.pipeline
python -m pytest -q
python -m streamlit run app.py
```

Open http://localhost:8501. Cached real data are included. Normal analysis reruns do not need network access. Use `python -m src.pipeline --refresh` to deliberately refresh NAVs; revised data may change findings. An optional exact local environment record is supplied in `reports/environment_versions.json`.

To import factors, use the dashboard upload or:

```powershell
python -m src.pipeline --factors "path/to/official_monthly_factors.csv"
```

The parser requires the official Date,SMB,HML,WML,MF,RF schema in percentage points. Missing data or API failures produce explicit errors, never fabricated replacements. The latest imported factor source is retained for subsequent agent reruns.

## Notebook / Google Colab

Open **notebooks/Indian_Mutual_Fund_Performance_Analysis.ipynb** and run all cells. Executed outputs include full model summaries, required charts, checks, AI prompt and explicit incomplete status when no key exists.

The notebook is standalone: a compressed real-data and source snapshot is embedded in its setup cell. Colab extracts it into `mutual-fund-analytics/` and installs missing dependencies; no repository URL or machine-specific path is needed. Locally it imports this project's modules. After changing source, run `python scripts/build_notebook.py` and re-execute the notebook to update the embedded snapshot. Rebuilding clears outputs.

The original `Project_5_Mutual_Fund_Performance.ipynb` is preserved for history but contains superseded calculations. Use the new notebook for submission.

## Delivered findings

- Nippon India has the highest active-fund CAGR: **15.92%**, versus **13.73%** for the benchmark. **8/10** active funds beat benchmark CAGR.
- Canara Robeco has the highest Sharpe: **0.694**.
- **0/10** funds have significant positive Jensen alpha; **0/10** have significant positive timing gamma.
- Canara Robeco alone has positive four-factor alpha significant before multiplicity correction: **3.57% annualised**, **p=0.0435**.
- No positive primary result survives **Holm correction across 30 hypotheses**. Nippon has the highest four-factor point estimate, **3.61%**, but p=**0.1445**.

These results do not establish persistent manager skill or show that active management generally justifies fees. `reports/research_summary.md` is generated dynamically and is authoritative after reruns; these README figures describe the delivered snapshot.

## Methods

Scheme discovery verifies unambiguous Direct Growth names and API categories for the ten requested fund families. Last-available monthly NAVs produce returns; January 2016 uses December 2015 as the base. No missing months are filled or bridged. All comparisons use identical contiguous months.

The supplied IIMA CSV is byte-identical to the official December 2025 download. **MF already represents market excess return; RF is not subtracted twice.** Percentage inputs are divided by 100. Sources: [IIMA data library](https://faculty.iima.ac.in/iffm/Indian-Fama-French-Momentum/), [working paper](https://faculty.iima.ac.in/iffm/Indian-Fama-French-Momentum/four-factors-India-90s-onwards-IIM-WP-Version.pdf), [MFAPI](https://api.mfapi.in/mf). Citation: Agarwalla, Jacob and Varma (2013), IIMA W.P. 2013-09-05.

CAGR compounds actual returns. Annualised volatility uses sample standard deviation times sqrt(12). Sharpe uses mean monthly excess return divided by sample standard deviation of monthly excess return times sqrt(12). Annual alpha is twelve times the monthly intercept, not CAGR. Monthly drawdown includes initial capital.

CAPM, Treynor–Mazuy and four-factor OLS are estimated for every active fund. HAC inference uses three monthly lags, finite-sample correction and a t reference. Both ordinary and robust results are exported. Primary significance is two-sided p<0.05 plus a positive estimate. Expected positive false discoveries under a symmetric null are 0.25 per ten-fund family for that rule, versus 0.50 under a prespecified positive one-sided 5% test. Across three families the expectations are 0.75 and 1.50. Correlation affects their distribution, not those expectations. Holm covers all thirty primary hypotheses; exploratory BH q-values are supplied.

## AI and human review

Copy `.env.example` to `.env` and set `OPENAI_API_KEY`, or use environment variables / Colab Secrets. `OPENAI_MODEL` is configurable and defaults to `gpt-4.1-mini`. Never commit keys.

```powershell
python -m src.ai_agent
```

The agent loads data, runs analytics, ranks actual results and passes named Python facts to a real OpenAI model. Model text must reference numerical claims with named placeholders. Code rejects unknown references, missing mandatory facts and numerical literals, then renders verified values with units. A failed response receives one correction attempt before being blocked. Prompt, raw response, verification and corrected report are saved under timestamped `reports/ai/` folders.

Use AI Research Assistant in the dashboard for a fund card or overall conclusion. A named reviewer must attest to review before downloading an approved report. Sign-off is bound to the report hash and source fingerprint; it is an academic attestation, not an authenticated electronic signature. Human review must check qualitative interpretation and whether figures are described correctly; numerical grounding alone cannot do that.

**M6 remains incomplete in the delivered run:** no key was configured, so no real model response, approved AI report or human signature is claimed. The deterministic research summary is a separate output and is not labelled AI-generated. Automated transport-stub tests exercise validation and approval without pretending to be real model evidence.

## Deliverables

| Location | Contents |
|---|---|
| `notebooks/Indian_Mutual_Fund_Performance_Analysis.ipynb` | Executed M1–M6, standalone Colab bootstrap |
| `src/` | Collection, cleaning, metrics, models, diagnostics, charts, agent and validator |
| `app.py`, `src/dashboard.py` | Eight views using shared research exports |
| `data/raw/` | Real catalog, eleven daily NAV snapshots, factors and source records |
| `data/processed/` | Cleaned panel, metrics, rankings, coefficients, diagnostics and audits |
| `reports/research_summary.md` | Computed answers to all eight research questions |
| `reports/regression_summaries.txt` | Ordinary/HAC summaries and fitted equations for thirty models |
| `reports/diagnostics.md` | Statistical validation interpretation |
| `reports/charts/` | Presentation-ready PNG/SVG figures, diagnostic panels, interactive HTML |
| `reports/manifest.json` | Acquisition dates, units, fingerprints, coverage, inference conventions |
| `reports/assessment_coverage.md` | M1–M6 evidence and outstanding requirements |
| `reports/presentation_outline.md` | Presentation structure with computed findings |
| `tests/` | Real-data calculations and dashboard/AI-control tests |

## Limitations

This is a selected sample of surviving funds. IIMA's stock-factor survivorship adjustment does not remove mutual-fund survivorship bias. Current categories do not verify unchanged historical mandates. Manager changes, mergers and historical category changes were not independently reconstructed. NAVs reflect scheme expenses but exclude investor taxes and exit loads. The benchmark has fees and tracking error; the IIMA market factor is a different broad-market portfolio. Revised factors are not point-in-time inputs. Positive alpha does not prove causal or persistent skill. The separate assignment PDF was not supplied; assessment coverage follows the pasted requirements.

The dashboard uses native Streamlit components with the requested navy/emerald/white palette, informed by [21st Fathom analytics](https://21st.dev/community/sites?site=usefathom.com&section=03-section). 21st's automated reviewer does not scan Python UI files; browser inspection and Streamlit tests provide verification.
