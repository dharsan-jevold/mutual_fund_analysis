import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.diagnostic import acorr_ljungbox, het_breuschpagan
from statsmodels.stats.stattools import durbin_watson
from statsmodels.stats.outliers_influence import variance_inflation_factor
from .regression_models import fit, MODELS

def diagnostics(returns,factors,benchmark,fitted):
    tests, residuals, vifs, halves, rolling = [],[],[],[],[]
    for (fund,model),(ols,hac) in fitted.items():
        lb = acorr_ljungbox(ols.resid,lags=[3,6,12],return_df=True)
        tests.append({'fund':fund,'model':model,'durbin_watson':durbin_watson(ols.resid),'breusch_pagan_p':het_breuschpagan(ols.resid,ols.model.exog)[1],**{f'ljung_box_p_lag_{lag}':lb.loc[lag,'lb_pvalue'] for lag in [3,6,12]}})
        residuals.extend({'fund':fund,'model':model,'month':str(month),'residual':resid,'fitted':fitval} for month,resid,fitval in zip(returns.index,ols.resid,ols.fittedvalues))
    for model,columns in MODELS.items():
        X = sm.add_constant(factors.assign(MKT_squared=factors.MKT**2)[columns])
        vifs.extend({'model':model,'term':term,'VIF':variance_inflation_factor(X.to_numpy(),i)} for i,term in enumerate(X.columns) if term!='const')
    for fund in returns.columns.drop(benchmark):
        y = returns[fund]-factors.RF
        cut = len(y)//2
        for model in MODELS:
            for label,sl in [('First half',slice(0,cut)),('Second half',slice(cut,None))]:
                _,m = fit(y.iloc[sl],factors.iloc[sl],model)
                halves.append({'fund':fund,'model':model,'period':label,'start':str(y.iloc[sl].index.min()),'end':str(y.iloc[sl].index.max()),'n':int(m.nobs),'alpha_annual':12*m.params['const'],'alpha_p':m.pvalues['const'],'beta':m.params.MKT,'gamma':m.params.get('MKT_squared',np.nan)})
        for stop in range(36,len(y)+1):
            for model in ['CAPM','FF4']:
                _,m = fit(y.iloc[stop-36:stop],factors.iloc[stop-36:stop],model)
                rolling.append({'fund':fund,'model':model,'month':str(y.index[stop-1]),'alpha_annual':12*m.params['const'],'beta':m.params.MKT,'alpha_ci_low':12*m.conf_int().loc['const',0],'alpha_ci_high':12*m.conf_int().loc['const',1]})
    return {key:pd.DataFrame(value) for key,value in [('diagnostic_tests',tests),('residuals',residuals),('vif',vifs),('subperiods',halves),('rolling',rolling)]}
