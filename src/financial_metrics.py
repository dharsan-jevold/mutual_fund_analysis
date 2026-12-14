import numpy as np
import pandas as pd

def wealth(returns, initial=10000):
    result = (1 + returns).cumprod() * initial
    baseline = pd.DataFrame(initial,index=[returns.index[0]-1],columns=returns.columns)
    return pd.concat([baseline,result])

def performance(returns, rf, benchmark):
    if returns.isna().any().any() or not returns.index.equals(rf.index):
        raise ValueError('Metrics require aligned complete monthly observations')
    total = (1+returns).prod()
    excess = returns.sub(rf,axis=0)
    w = wealth(returns,1)
    result = pd.DataFrame({'cumulative_return':total-1,'cagr':total**(12/len(returns))-1,'annual_volatility':returns.std(ddof=1)*np.sqrt(12),'sharpe':excess.mean()/excess.std(ddof=1)*np.sqrt(12),'max_drawdown':(w/w.cummax()-1).min(),'observations':len(returns)})
    result['cagr_minus_benchmark'] = result.cagr-result.loc[benchmark,'cagr']
    result['terminal_wealth_relative'] = total/total[benchmark]-1
    result.index.name = 'fund'
    return result
