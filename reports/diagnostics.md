# Statistical diagnostics

All 30 models have ordinary OLS and HAC summaries, residual series, Durbin-Watson, Ljung-Box at lags 3/6/12 and Breusch-Pagan tests. HAC changes uncertainty, not OLS point estimates. It does not repair model misspecification.

Ljung-Box lag 12 p<0.05: 1 models. Breusch-Pagan p<0.05: 19 models. Diagnostic p-values are exploratory and unadjusted.

Maximum non-intercept VIF: 1.463. VIF measures inflation from correlated regressors; the squared market term can be correlated with the linear term. VIF is reported separately by model.

Subperiod estimates use chronological halves and all three models. Rolling estimates use exactly 36 contiguous months ending at each label, for CAPM and FF4. No future observations enter the window. Rolling windows overlap heavily and their confidence intervals do not establish persistence.

Primary significance uses HAC two-sided p<0.05 and the sign of the estimate. Expected false positives and Holm correction are in the research summary. Do not compare an observed count to its expectation as if that were a formal test of skill.

See data/processed/diagnostic_tests.csv, vif.csv, subperiods.csv, rolling.csv, regression_coefficients.csv, residuals.csv and reports/regression_summaries.txt.
