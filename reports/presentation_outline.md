# Presentation outline

1. **Research question.** Separate realised return, factor exposure, timing and luck. NAV returns are net of scheme expenses.
2. **Data (M1).** 10 active Direct Growth schemes plus UTI Nifty 50 index fund; 2016-01–2025-12, 120 months. Show scheme codes and source provenance. Cite MFAPI/AMFI and IIMA.
3. **Cleaning (M2).** Last monthly NAV, preceding December base, explicit units, no gap filling, common sample. MF is already an excess return. Show audit tables.
4. **Performance (M3).** Show growth, CAGR and risk-return charts. 8 funds beat benchmark CAGR. Highest CAGR: Nippon India Large Cap Fund - Direct Plan - Growth Option (15.92%); highest Sharpe: Canara Robeco Large Cap Fund - Direct Plan - GROWTH OPTION (0.694).
5. **Risk (M3).** Show volatility, drawdown, correlation and calendar heatmaps. Explain monthly sampling and common exposures.
6. **Models (M4).** Present CAPM, timing and four-factor equations. Alpha is unexplained return; beta is market sensitivity; gamma is curvature. Distinguish arithmetic alpha annualisation from CAGR.
7. **Findings (M4).** Positive Jensen alphas: 6; significant positive Jensen: 0; significant positive FF4: 1; significant positive timing: 0. Highest FF4 point estimate: Nippon India Large Cap Fund - Direct Plan - Growth Option, 3.61%, p=0.1445. A large estimate need not be significant.
8. **Robustness (M5).** Show ordinary/HAC comparison, residual and ACF panels, VIF, chronological halves, rolling alpha and beta. Overlapping windows are descriptive.
9. **Luck (M5).** Expected positive discoveries per family: 0.25 for two-sided tests plus sign, versus 0.50 for positive one-sided tests. Holm-positive primary findings: 0. An expected count is not itself a formal test.
10. **AI audit (M6).** Show computed JSON, prompt, real response when available, verification and human sign-off. No API key was available for the delivered run: real AI evidence is pending.
11. **Conclusion.** Raw outperformance is common in this selected sample, but multiplicity-adjusted positive evidence is absent. This does not establish persistent manager skill or general fee justification. Discuss survival/selection bias, manager changes, revised factors and omitted risks.
12. **Reproduction.** Demonstrate the notebook and dashboard. Show exports, source hashes and full summaries. Historical rankings are not investment recommendations.
