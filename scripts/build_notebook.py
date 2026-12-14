"""Build a standalone notebook with a compressed, auditable source snapshot."""
import base64
import io
import sys
import zipfile
from pathlib import Path
import nbformat as nbf

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
cells=[]
def md(text): cells.append(nbf.v4.new_markdown_cell(text))
def code(text): cells.append(nbf.v4.new_code_cell(text))

md('''# Do Indian Mutual Fund Managers Beat the Market?
## Financial Analytics · Project 5 · M1–M6

**Research question:** Does net-of-expense active large-cap fund performance reflect systematic exposure, investment skill, market timing or luck?

This notebook contains a real-data snapshot and the exact reusable Python modules, so it can run standalone in Google Colab. Locally, it imports the project modules. The original `Project_5_Mutual_Fund_Performance.ipynb` is preserved for history and is not the submission notebook.

**Run:** Runtime → Run all in Colab, or run this notebook from the project root. The embedded snapshot is used by default for reproducibility; live discovery and refresh are supported by the source functions. No synthetic financial observations are used. No key is needed for M1–M5. M6 explicitly remains incomplete until a real API response and human sign-off are obtained.

The separate assignment PDF was not supplied. Coverage follows the pasted M1–M6 brief, not an independently verified marking document.
''')
buf=io.BytesIO()
with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
    for pattern in ['src/*.py','data/raw/*.json','data/raw/*.csv','requirements.txt']:
        for p in ROOT.glob(pattern): z.write(p,p.relative_to(ROOT).as_posix())
payload=base64.b64encode(buf.getvalue()).decode()
code('''# Portable bootstrap: install only missing dependencies and unpack trusted project sources.
import importlib.util, subprocess, sys, os, json, base64, io, zipfile
from pathlib import Path
dependencies={'pandas':'pandas','numpy':'numpy','scipy':'scipy','statsmodels':'statsmodels','requests':'requests','matplotlib':'matplotlib','plotly':'plotly','dotenv':'python-dotenv','openai':'openai'}
missing=[package for module,package in dependencies.items() if importlib.util.find_spec(module) is None]
if missing:
    subprocess.check_call([sys.executable,'-m','pip','install','-q',*missing])
if (Path.cwd()/'src/pipeline.py').exists():
    ROOT=Path.cwd()
elif (Path.cwd().parent/'src/pipeline.py').exists():
    ROOT=Path.cwd().parent
else:
    ROOT=Path.cwd()/'mutual-fund-analytics'
    ROOT.mkdir(exist_ok=True)
    embedded_snapshot="""'''+payload+'''"""
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(embedded_snapshot))) as archive:
        for member in archive.infolist():
            target=(ROOT/member.filename).resolve()
            if not target.is_relative_to(ROOT.resolve()):
                raise ValueError('Unsafe archive path')
        archive.extractall(ROOT)
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
import pandas as pd
import numpy as np
from IPython.display import display, Markdown, Image
from src.pipeline import run, LIMITATIONS
from src.data_fetcher import discover_and_fetch, ensure_factors, IIMA_HOME
from src.data_cleaner import clean_nav, load_factors
print('Research workspace:', ROOT.name)
''')
md('''## M1 — Data Collection (10 marks)

MFAPI provides AMFI-based daily NAVs. Discovery requires unambiguous Direct Growth names and verifies each active fund's current large-cap API category; all ten requested fund families are retained. The benchmark is the UTI Nifty 50 Index Fund, Direct Growth. It is an investable fund benchmark, not a frictionless index series.

IIMA source: https://faculty.iima.ac.in/iffm/Indian-Fama-French-Momentum/ . Citation: Agarwalla, Jacob and Varma (2013), *Four factor model in Indian equities market*, IIMA W.P. 2013-09-05. MF is the market risk premium; RF must **not** be subtracted again. Columns are Date, SMB, HML, WML, MF, RF. Dates use YYYY-MM and returns are percentage points per month. The parser validates that schema and explicitly divides by one hundred, without scale guessing.

The December 2025 vintage was supplied by the user. Per-source acquisition records and SHA-256 hashes distinguish source dates from analysis-run dates. Automatic downloads use retry/backoff and timeouts; failures raise explicit errors. Cache files make reruns reproducible. Set `REFRESH_NAVS=True` below to obtain a new snapshot. For a new manual file set `FACTOR_PATH` or use the Colab upload helper.
''')
code('''REFRESH_NAVS=False
FACTOR_PATH=None  # e.g. Path('uploaded_factors.csv')
def upload_factors_in_colab():
    from google.colab import files
    uploaded=files.upload()
    if len(uploaded)!=1:
        raise ValueError('Upload exactly one official IIMA monthly CSV')
    filename=next(iter(uploaded))
    candidate=Path(filename)
    load_factors(candidate)  # validate before use
    return candidate

selected=discover_and_fetch(refresh=REFRESH_NAVS)
fpath=ensure_factors(FACTOR_PATH)
factors,factor_audit,raw_factors=load_factors(fpath)
display(pd.DataFrame([{k:v for k,v in f.items() if k!='payload'} for f in selected]))
print('Factor dimensions:', raw_factors.shape, 'Columns:', list(raw_factors.columns))
display(raw_factors.head()); display(raw_factors.tail())
for f in selected:
    nav=pd.DataFrame(f['payload']['data'])
    print(f['code'], f['fund'], nav.shape, list(nav.columns))
    display(nav.head(2))
''')
md('''## M2 — Data Cleaning and Feature Engineering (15 marks)

Daily dates use DD-MM-YYYY. Invalid dates, non-finite or non-positive NAVs are removed with counts; identical-date duplicates are removed, but conflicting NAVs stop the analysis. The final available NAV of each calendar month defines month-end value. A missing month is explicitly inserted as missing, and both that month's return and the next return remain missing: no forward filling or gap bridging.

Monthly return = NAV(t)/NAV(t−1) − 1; excess return = fund return − RF; timing regressor = MKT². December 2015 NAV is required for the January 2016 return. Returns are calculated before restricting the study period. All funds and factors use the same complete contiguous observation months. The pipeline stops on internal gaps rather than annualising a noncontiguous sample.

This is retrospective attribution. The calculation never uses a future NAV or future rolling observation, but current fund selection and revised factor history are not a point-in-time backtest and carry selection bias.
''')
code('''bundle=run(factor_path=fpath,refresh=False,charts=True)
returns=bundle['returns']; factors=bundle['factors']; metrics=bundle['metrics']; ranking=bundle['ranking']
display(pd.read_csv('data/processed/cleaning_summary.csv'))
display(pd.read_csv('data/processed/nav_descriptive_statistics.csv'))
display(pd.DataFrame([bundle['manifest']['factor_audit']]))
print('Alignment audit:',json.dumps(bundle['manifest']['alignment'],indent=2))
print('Source acquisition records:',json.dumps(bundle['manifest']['source_provenance'],indent=2))
print('Exact common period:',str(returns.index.min()),str(returns.index.max()),'months:',len(returns))
display(returns.describe().T)
display(factors.describe().T)
display(pd.read_csv('data/processed/cleaned_dataset.csv').head())
''')
md('''## M3 — Exploratory Data Analysis (15 marks)

All charts use the exact same common monthly observations and include the benchmark. Growth starts at INR 10,000 immediately before the first return. CAGR = product(1+r)^(12/N)−1; annual volatility = sample standard deviation(r) × √12; Sharpe = mean(r−RF)/sample standard deviation(r−RF) × √12. Sharpe annualisation is a conventional approximation under serial dependence. Maximum drawdown includes initial capital as the first peak. Calendar-year returns compound twelve months; incomplete years are excluded.

The table includes cumulative returns, CAGR, volatility, Sharpe, monthly-sampled maximum drawdown, CAGR difference versus benchmark and terminal relative wealth.
''')
code("display(metrics)\ndisplay(ranking[['rank','cagr','sharpe','FF4_alpha_annual','FF4_alpha_p']])")
for name in ['01_growth','02_cagr','03_volatility','04_sharpe','05_risk_return','06_correlation','07_drawdown','08_calendar']:
    code(f"display(Image(filename='reports/charts/{name}.png'))\ndisplay(Markdown(bundle['interpretations']['{name}']))")
md('''## M4 — Regression Analysis (25 marks)

For every active fund, OLS estimates:

- CAPM: r−RF = α + βMKT + ε.
- Treynor–Mazuy: r−RF = α + βMKT + γMKT² + ε.
- Four-factor: r−RF = α + βMKT + sSMB + hHML + wWML + ε.

Alpha is return unexplained by included factors, not proof of skill. Annualised alpha is **12 × the monthly intercept**, an arithmetic attribution convention, not CAGR. Beta measures broad-market sensitivity. Positive SMB exposure suggests smaller-stock tilt; HML indicates value tilt; WML indicates momentum tilt. Gamma describes curvature consistent with changing exposure and may also reflect nonlinear payoffs or model misspecification.

Confidence intervals, SEs, t-statistics and two-sided p-values use HAC with three monthly lags, a finite-sample covariance correction and a t reference distribution. Both ordinary and robust summaries are included. R² measures in-sample explanatory fit, not forecasting success. Coefficient confidence intervals use native monthly units, while annual alpha is separately labelled.
''')
code("display(bundle['results'])\ndisplay(bundle['coefficients'])\nprint(Path('reports/regression_summaries.txt').read_text(encoding='utf-8'))")
md('''## M5 — Statistical Diagnostics and Validation (20 marks)

All models receive residual-time and fitted-value checks, Durbin–Watson, Ljung–Box at monthly lags three, six and twelve, and Breusch–Pagan heteroscedasticity diagnostics. VIF is calculated separately for each model. Compare ordinary with HAC SEs rather than assuming robust inference always increases uncertainty. Subperiod fits split the common sample chronologically in half. Rolling CAPM and four-factor windows contain exactly thirty-six months and overlap, so their repeated intervals are not independent tests of skill.

Primary significance is two-sided p<0.05 combined with the coefficient sign. Under a symmetric null, a **positive** finding has probability 0.025 under that rule, versus 0.05 under a prespecified positive one-sided test. Fractional expected counts must not be rounded to whole funds. We report both expectations; neither is itself a statistical test of the observed count. The prespecified multiplicity family contains CAPM alpha, four-factor alpha and timing gamma across ten funds: thirty tests. Holm controls family-wise error; BH q-values are exploratory, with dependence qualifications.
''')
code('''for name in ['diagnostic_tests','vif','subperiods']:
    display(Markdown('### '+name.replace('_',' ').title()))
    display(bundle['diagnostics'][name])
display(bundle['coefficients'][['fund','model','term','ordinary_se','hac_se','p_two_sided','p_one_sided_positive','holm_p','bh_q']])
display(pd.DataFrame([bundle['manifest']['counts']]).T.rename(columns={0:'value'}))
display(Markdown(Path('reports/diagnostics.md').read_text(encoding='utf-8')))
''')
code('''import matplotlib.pyplot as plt
from statsmodels.graphics.tsaplots import plot_acf
residuals=bundle['diagnostics']['residuals']
for model in ['CAPM','TM','FF4']:
    fig,axes=plt.subplots(len(ranking),3,figsize=(17,3*len(ranking)))
    for row,fund in enumerate(ranking.index):
        data=residuals[(residuals.fund==fund)&(residuals.model==model)]
        dates=pd.to_datetime(data.month)
        axes[row,0].plot(dates,data.residual,linewidth=.8)
        axes[row,0].axhline(0,color='gray',linewidth=.6)
        axes[row,0].set_title(fund.split(' - Direct')[0],fontsize=9)
        axes[row,0].set_ylabel('Residual (decimal)')
        axes[row,1].scatter(data.fitted,data.residual,s=8)
        axes[row,1].set_xlabel('Fitted excess return')
        plot_acf(data.residual,lags=12,ax=axes[row,2],zero=False,title='Residual autocorrelation')
    fig.suptitle(model+' residual time series, fitted-value scatter and ACF',y=1.002)
    fig.tight_layout()
    filename='reports/charts/diagnostics_'+model+'.png'
    fig.savefig(filename,dpi=120,bbox_inches='tight');plt.close(fig)
    display(Image(filename=filename))
''')
code('''rolling=bundle['diagnostics']['rolling']
for model in ['CAPM','FF4']:
    fig,axes=plt.subplots(len(ranking),2,figsize=(15,2.8*len(ranking)))
    for row,fund in enumerate(ranking.index):
        d=rolling[(rolling.fund==fund)&(rolling.model==model)]
        dates=pd.to_datetime(d.month)
        axes[row,0].plot(dates,100*d.alpha_annual)
        axes[row,0].fill_between(dates,100*d.alpha_ci_low,100*d.alpha_ci_high,alpha=.15)
        axes[row,0].axhline(0,color='gray',linewidth=.7)
        axes[row,0].set_title(fund.split(' - Direct')[0],fontsize=9)
        axes[row,0].set_ylabel('Annual alpha (%)')
        axes[row,1].plot(dates,d.beta,color='#059669')
        axes[row,1].set_ylabel('Market beta')
    fig.suptitle(model+' trailing 36-month estimates; shaded HAC alpha intervals',y=1.002)
    fig.tight_layout()
    filename='reports/charts/rolling_'+model+'.png'
    fig.savefig(filename,dpi=120,bbox_inches='tight');plt.close(fig)
    display(Image(filename=filename))
display(Markdown(LIMITATIONS))
''')
code('''# Independent numerical checks on real observations, not fabricated returns.
from src.financial_metrics import performance
from src.regression_models import fit
from statsmodels.stats.sandwich_covariance import cov_hac
recomputed=performance(returns,factors.RF,bundle['manifest']['benchmark'])
np.testing.assert_allclose(recomputed,metrics)
for fund in ranking.index:
    for model in ['CAPM','TM','FF4']:
        ols,hac=fit(returns[fund]-factors.RF,factors,model)
        np.testing.assert_allclose(hac.params,np.linalg.lstsq(ols.model.exog,ols.model.endog,rcond=None)[0],atol=1e-10)
        np.testing.assert_allclose(hac.cov_params(),cov_hac(ols,nlags=3,use_correction=True),rtol=1e-7,atol=1e-12)
exported=pd.read_csv('data/processed/fund_rankings.csv',index_col=0)
np.testing.assert_allclose(exported.FF4_alpha_annual,ranking.FF4_alpha_annual)
print('PASS: all point estimates, HAC covariance, metrics and shared dashboard/notebook ranking exports agree.')
''')
md('''## M6 — Agentic AI Component (15 marks)

**Code computes the numbers, the model only writes, code checks the numbers, a person signs.**

The research agent fetches or loads data, runs the shared Python pipeline, reads the calculated rankings, sends structured named facts to an actual OpenAI model, validates its JSON response, optionally requests one correction and blocks release until human approval. The model uses named placeholders for every numerical claim; Python substitutes only the corresponding verified value and unit. Unknown references, missing mandatory evidence and literal/spelled-out numeric claims fail validation. Numerical grounding cannot establish that every qualitative inference is sound; human semantic review remains mandatory.

Secrets: set OPENAI_API_KEY in the environment or in Colab Secrets. OPENAI_MODEL is configurable. No secrets are printed or embedded in exports. Without a key, the prompt, facts and explicit incomplete status are recorded; a deterministic template is **not** represented as an AI response.
''')
code('''# Load a secret without printing it. Colab access must be enabled by the owner.
try:
    from google.colab import userdata
    if not os.getenv('OPENAI_API_KEY'):
        try: os.environ['OPENAI_API_KEY']=userdata.get('OPENAI_API_KEY')
        except Exception: pass
except ImportError:
    pass
from src.ai_agent import run_agent, approve
AI_FUND=ranking.index[0]
ai_state=run_agent(AI_FUND)
ai_folder=ROOT/ai_state['folder']
display(Markdown('### AI prompt'))
print((ai_folder/'prompt.txt').read_text(encoding='utf-8'))
display(Markdown('### Raw model response and numerical verification'))
for file in sorted(ai_folder.glob('raw_response_*.txt')):
    print(file.name, file.read_text(encoding='utf-8'))
for file in sorted(ai_folder.glob('validation_*.json')):
    print(file.name, file.read_text(encoding='utf-8'))
print(json.dumps(ai_state,indent=2))
display(Markdown('### Corrected final report'))
if (ai_folder/'final_report.md').exists():
    display(Markdown((ai_folder/'final_report.md').read_text(encoding='utf-8')))
else:
    display(Markdown('**INCOMPLETE:** A real model response that passes validation is required. No AI-generated report is claimed.'))
''')
code('''# HUMAN SIGN-OFF — only the reviewing person may complete these fields.
REVIEWER_NAME=''
REVIEWED_DATA_CODE_AND_REPORT=False
APPROVE_REPORT=False
if APPROVE_REPORT:
    signoff=approve(ai_folder,REVIEWER_NAME,REVIEWED_DATA_CODE_AND_REPORT,bundle['manifest']['snapshot_sha256'])
    print(json.dumps(signoff,indent=2))
else:
    print('PENDING: human review and approval. No signature has been fabricated.')
''')
md('''### Computed answers, final research conclusion and exports

The following answers are generated from this execution, not fixed narrative assumptions. A successful notebook run with no API key completes M1–M5 but leaves the real-response evidence and sign-off portion of M6 pending.
''')
code("display(Markdown(bundle['summary']))\nprint('Exports:')\nprint('\\n'.join(str(p.relative_to(ROOT)) for p in sorted((ROOT/'data/processed').glob('*.csv'))))\nprint('Charts and research reports: reports/')")
nb=nbf.v4.new_notebook(cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'},'colab':{'name':'Indian_Mutual_Fund_Performance_Analysis.ipynb'}})
path=ROOT/'notebooks/Indian_Mutual_Fund_Performance_Analysis.ipynb'
nbf.write(nb,path)
print(f'Built {path.name}: {len(cells)} cells')
