import json
import numpy as np
import pandas as pd
import pytest
from scipy import stats
from statsmodels.stats.sandwich_covariance import cov_hac
from src.data_fetcher import ROOT
from src.data_cleaner import clean_nav,load_factors,align_panel
from src.financial_metrics import performance,wealth
from src.regression_models import fit
from src.number_validator import validate_and_render

@pytest.fixture
def actual():
    returns=pd.read_csv(ROOT/'data/processed/monthly_returns.csv',index_col=0)
    factors=pd.read_csv(ROOT/'data/processed/factors.csv',index_col=0)
    returns.index=pd.PeriodIndex(returns.index,freq='M');factors.index=pd.PeriodIndex(factors.index,freq='M')
    return returns,factors

def test_factor_units_and_no_double_subtraction():
    f,a,raw=load_factors(ROOT/'data/raw/iima_factors.csv')
    row=raw[raw.Date=='2016-01'].iloc[0]
    assert f.loc['2016-01','MKT']==pytest.approx(row.MF/100)
    assert f.loc['2016-01','RF']==pytest.approx(row.RF/100)

def test_returns_against_daily_endpoints(actual):
    r,_=actual
    payload=json.loads((ROOT/'data/raw/119598.json').read_text())
    daily,monthly,returns,*_=clean_nav(payload)
    for month in r.index:
        current=daily.loc[daily.index.to_period('M')==month,'nav'].iloc[-1]
        previous=daily.loc[daily.index.to_period('M')==month-1,'nav'].iloc[-1]
        assert r.loc[month,payload['meta']['scheme_name']]==pytest.approx(current/previous-1)

def test_missing_month_not_bridged():
    payload=json.loads((ROOT/'data/raw/119598.json').read_text())
    payload['data']=[row for row in payload['data'] if not row['date'].endswith('02-2018')]
    _,_,returns,*_=clean_nav(payload)
    assert pd.isna(returns.loc['2018-02']) and pd.isna(returns.loc['2018-03'])

def test_metrics_independent(actual):
    r,f=actual; benchmark=r.columns[-1]
    metrics=performance(r,f.RF,benchmark)
    for fund in r:
        a=r[fund].to_numpy(); e=a-f.RF.to_numpy(); product=np.prod(1+a)
        assert metrics.loc[fund,'cagr']==pytest.approx(np.exp(np.log1p(a).sum()*12/len(a))-1)
        assert metrics.loc[fund,'sharpe']==pytest.approx(e.mean()/np.std(e,ddof=1)*np.sqrt(12))
        levels=np.r_[1,np.cumprod(1+a)]
        assert metrics.loc[fund,'max_drawdown']==pytest.approx(np.min(levels/np.maximum.accumulate(levels)-1))
        assert wealth(r)[fund].iloc[-1]==pytest.approx(product*10000)

def test_regression_lstsq_and_hac(actual):
    r,f=actual
    for model in ['CAPM','TM','FF4']:
        ols,hac=fit(r.iloc[:,0]-f.RF,f,model)
        expected=np.linalg.lstsq(ols.model.exog,ols.model.endog,rcond=None)[0]
        np.testing.assert_allclose(hac.params,expected,rtol=1e-9,atol=1e-12)
        np.testing.assert_allclose(hac.cov_params(),cov_hac(ols,nlags=3,use_correction=True),rtol=1e-8)
        np.testing.assert_allclose(hac.pvalues,2*stats.t.sf(np.abs(hac.tvalues),hac.df_resid))

def test_contiguous_common_sample(actual):
    r,f=actual
    assert len(r)==120 and r.index.equals(f.index)
    damaged=r.drop(r.index[30])
    with pytest.raises(ValueError,match='Internal gaps'): align_panel(damaged,f)

def test_validator_blocks_extra_and_wrong_claims():
    good={'title':'Report','paragraphs':['Alpha is {{alpha}}.','This remains uncertain.']}
    assert validate_and_render(good,{'alpha':'2.00% per year'},['alpha'])['passed']
    for bad in ['It earned 99%.','It earned nine percent.','It earned {{unknown}}.']:
        value={'title':'Report','paragraphs':[good['paragraphs'][0],bad]}
        assert not validate_and_render(value,{'alpha':'2.00% per year'},['alpha'])['passed']
    assert not validate_and_render(good,{'alpha':'2.00%'},['beta'])['passed']

def test_exports_consistent(actual):
    r,f=actual
    from src.dashboard import load_bundle
    b=load_bundle()
    np.testing.assert_allclose(b['returns'],r)
    pd.testing.assert_frame_equal(b['factors'],f)
    calculated=performance(r,f.RF,b['manifest']['benchmark'])
    np.testing.assert_allclose(b['metrics'],calculated)
    assert b['ranking'].FF4_alpha_annual.is_monotonic_decreasing

def test_first_loss_drawdown_keeps_initial_capital(actual):
    r,f=actual
    # Real January 2016 observations; ensure the initial wealth peak is included.
    metrics=performance(r.iloc[:1],f.RF.iloc[:1],r.columns[-1])
    np.testing.assert_allclose(metrics.max_drawdown,np.minimum(r.iloc[0],0))
