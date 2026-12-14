import json
from pathlib import Path
import pandas as pd

root=Path(__file__).resolve().parents[1]
m=json.loads((root/'reports/manifest.json').read_text())
r=pd.read_csv(root/'data/processed/fund_rankings.csv').set_index('fund')
c=m['counts']
text=f'''# Presentation outline

1. **Research question.** Separate realised return, factor exposure, timing and luck. NAV returns are net of scheme expenses.
2. **Data (M1).** {c['active_funds']} active Direct Growth schemes plus UTI Nifty 50 index fund; {m['start']}–{m['end']}, {m['months']} months. Show scheme codes and source provenance. Cite MFAPI/AMFI and IIMA.
3. **Cleaning (M2).** Last monthly NAV, preceding December base, explicit units, no gap filling, common sample. MF is already an excess return. Show audit tables.
4. **Performance (M3).** Show growth, CAGR and risk-return charts. {c['outperform_benchmark']} funds beat benchmark CAGR. Highest CAGR: {r.cagr.idxmax()} ({r.cagr.max():.2%}); highest Sharpe: {r.sharpe.idxmax()} ({r.sharpe.max():.3f}).
5. **Risk (M3).** Show volatility, drawdown, correlation and calendar heatmaps. Explain monthly sampling and common exposures.
6. **Models (M4).** Present CAPM, timing and four-factor equations. Alpha is unexplained return; beta is market sensitivity; gamma is curvature. Distinguish arithmetic alpha annualisation from CAGR.
7. **Findings (M4).** Positive Jensen alphas: {c['positive_jensen']}; significant positive Jensen: {c['significant_positive_jensen']}; significant positive FF4: {c['significant_positive_ff4']}; significant positive timing: {c['significant_positive_timing']}. Highest FF4 point estimate: {r.index[0]}, {r.iloc[0].FF4_alpha_annual:.2%}, p={r.iloc[0].FF4_alpha_p:.4f}. A large estimate need not be significant.
8. **Robustness (M5).** Show ordinary/HAC comparison, residual and ACF panels, VIF, chronological halves, rolling alpha and beta. Overlapping windows are descriptive.
9. **Luck (M5).** Expected positive discoveries per family: {c['expected_positive_two_sided_per_family']:.2f} for two-sided tests plus sign, versus {c['expected_positive_one_sided_per_family']:.2f} for positive one-sided tests. Holm-positive primary findings: {c['holm_positive_all_three']}. An expected count is not itself a formal test.
10. **AI audit (M6).** Show computed JSON, prompt, real response when available, verification and human sign-off. No API key was available for the delivered run: real AI evidence is pending.
11. **Conclusion.** Raw outperformance is common in this selected sample, but multiplicity-adjusted positive evidence is absent. This does not establish persistent manager skill or general fee justification. Discuss survival/selection bias, manager changes, revised factors and omitted risks.
12. **Reproduction.** Demonstrate the notebook and dashboard. Show exports, source hashes and full summaries. Historical rankings are not investment recommendations.
'''
(root/'reports/presentation_outline.md').write_text(text,encoding='utf-8')
