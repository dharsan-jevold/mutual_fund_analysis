import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

MODELS = {'CAPM':['MKT'],'TM':['MKT','MKT_squared'],'FF4':['MKT','SMB','HML','WML']}

def fit(y, factors, model):
    f = factors.assign(MKT_squared=factors.MKT**2)
    X = sm.add_constant(f[MODELS[model]],has_constant='add')
    if not y.index.equals(X.index) or y.isna().any() or X.isna().any().any():
        raise ValueError('Regression inputs must be complete and aligned')
    if np.linalg.matrix_rank(X) != X.shape[1]:
        raise ValueError('Rank deficient design matrix')
    ols = sm.OLS(y,X).fit()
    hac = sm.OLS(y,X).fit(cov_type='HAC',cov_kwds={'maxlags':3,'use_correction':True},use_t=True)
    return ols,hac

def regressions(returns,factors,benchmark):
    rows, consolidated, fitted, summaries = [], [], {}, []
    for fund in returns.columns.drop(benchmark):
        result = {'fund':fund}
        y = returns[fund]-factors.RF
        for model in MODELS:
            ols,hac = fit(y,factors,model)
            fitted[(fund,model)] = (ols,hac)
            ci = hac.conf_int()
            equation = 'excess_return = ' + ' + '.join(f'({v:.8f})'+('' if k=='const' else '*'+k) for k,v in hac.params.items())
            summaries.append(f'\n{fund} | {model}\n{equation}\n\nORDINARY OLS\n{ols.summary()}\n\nHAC (three lags; t inference; finite sample correction)\n{hac.summary()}\n')
            for term in hac.params.index:
                p = float(hac.pvalues[term])
                one_sided = p/2 if hac.params[term] > 0 else 1-p/2
                rows.append({'fund':fund,'model':model,'term':term,'coefficient':hac.params[term],'annualised_alpha':12*hac.params[term] if term=='const' else np.nan,'ordinary_se':ols.bse[term],'ordinary_t':ols.tvalues[term],'ordinary_p':ols.pvalues[term],'hac_se':hac.bse[term],'t':hac.tvalues[term],'p_two_sided':p,'p_one_sided_positive':one_sided,'ci_low':ci.loc[term,0],'ci_high':ci.loc[term,1],'r_squared':hac.rsquared,'adjusted_r_squared':hac.rsquared_adj,'n':int(hac.nobs)})
            result.update({f'{model}_alpha':hac.params['const'],f'{model}_alpha_annual':12*hac.params['const'],f'{model}_alpha_p':hac.pvalues['const'],f'{model}_beta':hac.params['MKT'],f'{model}_r2':hac.rsquared})
            if model=='TM':
                result.update(gamma=hac.params.MKT_squared,gamma_p=hac.pvalues.MKT_squared)
        consolidated.append(result)
    table = pd.DataFrame(rows)
    mask = ((table.model.isin(['CAPM','FF4']) & table.term.eq('const')) | (table.model.eq('TM') & table.term.eq('MKT_squared')))
    # Single prespecified family: all three primary hypotheses across all active funds.
    table.loc[mask,'holm_p'] = multipletests(table.loc[mask,'p_two_sided'],method='holm')[1]
    table.loc[mask,'bh_q'] = multipletests(table.loc[mask,'p_two_sided'],method='fdr_bh')[1]
    return table,pd.DataFrame(consolidated).set_index('fund'),fitted,'\n'.join(summaries)
