"""One analytics path shared by CLI, notebook, agent and dashboard."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from .data_fetcher import ROOT, RAW, IIMA_HOME, IIMA_URL, discover_and_fetch, ensure_factors
from .data_cleaner import clean_nav, load_factors, align_panel
from .financial_metrics import performance
from .regression_models import regressions
from .diagnostics import diagnostics
from .visualizations import export_charts

LIMITATIONS = '''This is a retrospective, selected sample of surviving funds, not the historical investable universe. IIMA's equity-factor survivorship adjustment does not remove mutual-fund survivorship bias. Current categories and names do not establish unchanged historical mandates; manager changes and mergers require separate AMC document research. No manager-level causal attribution is possible. Direct Growth NAVs reflect scheme expenses, but investor taxes, exit loads and transaction-specific costs are excluded. The benchmark is an investable index fund with expenses and tracking error, not the frictionless Nifty 50 TRI. IIMA's broad-market excess-return factor differs from this benchmark. Revised factor vintages are not point-in-time data; the study is explanatory, not an executable backtest. No future NAVs, backfills or forward fills enter monthly returns. Monthly drawdowns omit intramonth extremes. Linear alpha annualisation is twelve times monthly intercept, not a realised compound return. HAC inference is asymptotic despite a finite-sample correction and t reference; model misspecification and correlated funds limit skill claims. Rolling estimates overlap and are descriptive, not independent significance tests. The factor set may omit relevant risks. Positive alpha alone does not prove skill or guarantee future returns.'''

def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,default=str,allow_nan=False),encoding='utf-8')

def run(factor_path=None,refresh=False,charts=True):
    out=ROOT/'data/processed'; out.mkdir(parents=True,exist_ok=True)
    reports=ROOT/'reports'; reports.mkdir(exist_ok=True)
    funds=discover_and_fetch(refresh)
    # Retain a manually imported factor source on later dashboard/agent reruns.
    if factor_path is None and (reports/'manifest.json').exists():
        prior=json.loads((reports/'manifest.json').read_text(encoding='utf-8'))
        prior_path=prior.get('factor_input_path')
        if prior_path and (ROOT/prior_path).exists(): factor_path=ROOT/prior_path
    factor_path=ensure_factors(factor_path)
    if not factor_path.resolve().is_relative_to(ROOT.resolve()):
        imported=RAW/'imported_iima.csv'
        imported.write_bytes(factor_path.read_bytes())
        factor_path=imported
    factors,factor_audit,raw_factors=load_factors(factor_path)
    navs,returns,daily,audits,descriptive,registry={},{},[],[],[],[]
    for fund in funds:
        d,m,r,a,before,after=clean_nav(fund['payload'])
        name=fund['fund']; navs[name]=m; returns[name]=r
        daily.append(d.reset_index().assign(fund=name,code=fund['code']))
        audits.append({'fund':name,**a})
        descriptive.extend([{'fund':name,'stage':'before',**before},{'fund':name,'stage':'after',**after}])
        registry.append({k:v for k,v in fund.items() if k!='payload'})
    registry=pd.DataFrame(registry)
    benchmark=registry.loc[registry.benchmark,'fund'].item()
    returns,factors,alignment=align_panel(pd.DataFrame(returns),factors)
    metrics=performance(returns,factors.RF,benchmark)
    coefficients,results,fitted,summaries=regressions(returns,factors,benchmark)
    diag=diagnostics(returns,factors,benchmark,fitted)
    ranking=metrics.drop(index=benchmark).join(results).sort_values('FF4_alpha_annual',ascending=False)
    ranking.insert(0,'rank',range(1,len(ranking)+1))
    ranking['evidence']=ranking.apply(lambda r: 'Significant positive risk-adjusted performance' if r.FF4_alpha_p<.05 and r.FF4_alpha>0 else ('Significant negative risk-adjusted performance' if r.FF4_alpha_p<.05 and r.FF4_alpha<0 else 'Insufficient evidence of outperformance'),axis=1)
    n=len(results)
    counts={'active_funds':n,'outperform_benchmark':int((ranking.cagr_minus_benchmark>0).sum()),'positive_jensen':int((results.CAPM_alpha>0).sum()),'significant_positive_jensen':int(((results.CAPM_alpha>0)&(results.CAPM_alpha_p<.05)).sum()),'significant_positive_ff4':int(((results.FF4_alpha>0)&(results.FF4_alpha_p<.05)).sum()),'significant_positive_timing':int(((results.gamma>0)&(results.gamma_p<.05)).sum()),'expected_positive_two_sided_per_family':n*.025,'expected_positive_one_sided_per_family':n*.05,'expected_positive_two_sided_all_three':3*n*.025,'expected_any_sign_two_sided_all_three':3*n*.05,'expected_positive_one_sided_all_three':3*n*.05,'holm_positive_all_three':int(((coefficients.coefficient>0)&(coefficients.holm_p<.05)).sum())}
    source_files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [factor_path,*[RAW/f'{x["code"]}.json' for x in funds]]}
    snapshot=hashlib.sha256(json.dumps(source_files,sort_keys=True).encode()).hexdigest()
    provenance={p.name:json.loads(p.read_text(encoding='utf-8')) for p in RAW.glob('*.source.json')}
    manifest={'generated_at_utc':datetime.now(timezone.utc).isoformat(),'start':str(returns.index.min()),'end':str(returns.index.max()),'months':len(returns),'benchmark':benchmark,'snapshot_sha256':snapshot,'source_sha256':source_files,'source_provenance':provenance,'factor_source':IIMA_URL,'factor_library':IIMA_HOME,'factor_audit':factor_audit,'alignment':alignment,'counts':counts,'method':'MF / 100 is MKT; excess = NAV return - RF / 100; HAC lag 3, use_correction=True, use_t=True; annual alpha=12*monthly alpha; two-sided p<0.05 plus positive sign; Holm/BH over 30 prespecified primary tests'}
    manifest['factor_input_path']=factor_path.resolve().relative_to(ROOT.resolve()).as_posix()
    for name,frame in {'monthly_returns':returns,'factors':factors,'monthly_nav':pd.DataFrame(navs),'performance_comparison':metrics,'regression_results':results,'fund_rankings':ranking}.items():
        frame.to_csv(out/f'{name}.csv',index_label='fund' if name in ['performance_comparison','regression_results','fund_rankings'] else 'month')
    panel=returns.rename_axis('month').reset_index().melt(id_vars='month',var_name='fund',value_name='return').merge(factors.rename_axis('month').reset_index(),on='month',validate='many_to_one')
    panel['excess_return']=panel['return']-panel.RF
    panel['MKT_squared']=panel.MKT**2
    panel.to_csv(out/'cleaned_dataset.csv',index=False)
    for name,frame in {'schemes':registry,'cleaning_summary':pd.DataFrame(audits),'nav_descriptive_statistics':pd.DataFrame(descriptive),'daily_nav':pd.concat(daily),'regression_coefficients':coefficients,**diag}.items():
        frame.to_csv(out/f'{name}.csv',index=False)
    write_json(reports/'manifest.json',manifest)
    (reports/'regression_summaries.txt').write_text(summaries,encoding='utf-8')
    interpretations=export_charts(returns,metrics,benchmark,reports/'charts') if charts else {}
    if charts: write_json(reports/'chart_interpretations.json',interpretations)
    best=ranking.cagr.idxmax(); sharpe=ranking.sharpe.idxmax(); alpha=ranking.index[0]
    timing=results.index[(results.gamma>0)&(results.gamma_p<.05)].tolist()
    summary=f'''# Do Indian mutual fund managers beat the market?

Common monthly return sample: **{manifest['start']} to {manifest['end']} ({len(returns)} months)**; {n} active Direct Growth schemes plus {benchmark}. Initial NAV is from the preceding month. Source fingerprint: `{snapshot}`.

1. Highest active-fund historical return: **{best}**, CAGR **{ranking.loc[best,'cagr']:.2%}**, cumulative return **{ranking.loc[best,'cumulative_return']:.2%}**.
2. Highest active-fund Sharpe: **{sharpe}**, **{ranking.loc[sharpe,'sharpe']:.3f}**. Highest annualised four-factor alpha: **{alpha}**, **{ranking.loc[alpha,'FF4_alpha_annual']:.2%}**, HAC two-sided p **{ranking.loc[alpha,'FF4_alpha_p']:.4f}**. These are different definitions of risk-adjusted performance.
3. **{counts['outperform_benchmark']} of {n}** active funds beat benchmark CAGR **{metrics.loc[benchmark,'cagr']:.2%}**.
4. **{counts['positive_jensen']}** have positive Jensen alpha; **{counts['significant_positive_jensen']}** have positive Jensen alpha with HAC two-sided p below 0.05.
5. **{counts['significant_positive_ff4']}** retain significantly positive four-factor alpha under the same unadjusted test.
6. Significant positive timing: **{', '.join(timing) if timing else 'None'}** ({counts['significant_positive_timing']} funds). Gamma is curvature per squared decimal market return, not an annual percentage.
7. Under a symmetric global null, expected positive false discoveries are **{n*.025:.2f}** per {n}-fund family using a two-sided 5% test plus positive sign, versus **{n*.05:.2f}** with a prespecified positive one-sided 5% test. Across three primary families, those expectations are **{3*n*.025:.2f}** and **{3*n*.05:.2f}**. These fractional expectations are not observed counts or probabilities; correlation does not change the expectation but affects the distribution. **{counts['holm_positive_all_three']}** positive primary results survive Holm correction across all {3*n} tests. Inspect coefficient-level BH q-values as an additional exploratory adjustment.
8. This selected sample offers {'some' if counts['significant_positive_ff4'] else 'no conventional statistically significant'} evidence of positive net-of-expense risk-adjusted performance. It does not establish persistent manager skill or prove that active management generally justifies fees. Selection, changing managers, omitted risks and multiple comparisons can explain apparent success; a manager-level, out-of-sample study is needed.

## Limitations
{LIMITATIONS}

## Data attribution
NAVs: https://api.mfapi.in/mf (AMFI-based third-party API; cached metadata and daily records). Factors: {IIMA_HOME}. Agarwalla, S. K., Jacob, J. and Varma, J. R. (2013), Four factor model in Indian equities market, IIMA Working Paper 2013-09-05. Supplied December 2025 vintage; downloaded/imported dates and hashes are recorded separately. Historical research, not personalised investment advice.
'''
    (reports/'research_summary.md').write_text(summary,encoding='utf-8')
    diagnostic_report=f'''# Statistical diagnostics

All {n*3} models have ordinary OLS and HAC summaries, residual series, Durbin-Watson, Ljung-Box at lags 3/6/12 and Breusch-Pagan tests. HAC changes uncertainty, not OLS point estimates. It does not repair model misspecification.

Ljung-Box lag 12 p<0.05: {int((diag['diagnostic_tests'].ljung_box_p_lag_12<.05).sum())} models. Breusch-Pagan p<0.05: {int((diag['diagnostic_tests'].breusch_pagan_p<.05).sum())} models. Diagnostic p-values are exploratory and unadjusted.

Maximum non-intercept VIF: {diag['vif'].VIF.max():.3f}. VIF measures inflation from correlated regressors; the squared market term can be correlated with the linear term. VIF is reported separately by model.

Subperiod estimates use chronological halves and all three models. Rolling estimates use exactly 36 contiguous months ending at each label, for CAPM and FF4. No future observations enter the window. Rolling windows overlap heavily and their confidence intervals do not establish persistence.

Primary significance uses HAC two-sided p<0.05 and the sign of the estimate. Expected false positives and Holm correction are in the research summary. Do not compare an observed count to its expectation as if that were a formal test of skill.

See data/processed/diagnostic_tests.csv, vif.csv, subperiods.csv, rolling.csv, regression_coefficients.csv, residuals.csv and reports/regression_summaries.txt.
'''
    (reports/'diagnostics.md').write_text(diagnostic_report,encoding='utf-8')
    return {'returns':returns,'factors':factors,'metrics':metrics,'ranking':ranking,'results':results,'coefficients':coefficients,'diagnostics':diag,'manifest':manifest,'schemes':registry,'summary':summary,'interpretations':interpretations,'raw_factors':raw_factors}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--factors',type=Path)
    parser.add_argument('--refresh',action='store_true')
    args=parser.parse_args()
    result=run(args.factors,args.refresh)
    print(result['summary'])
