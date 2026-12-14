import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
from .financial_metrics import wealth

PALETTE = ['#059669','#172e51','#3975be','#cf7635','#775da6','#ac4f70','#4e9c9a','#8a913d','#6d7d94','#b89c60','#555555']

def plot_frame(df):
    frame = df.copy()
    if isinstance(frame.index,pd.PeriodIndex):
        frame.index = frame.index.to_timestamp('M')
    return frame

def growth_chart(returns,initial=10000):
    fig = px.line(plot_frame(wealth(returns,initial)),color_discrete_sequence=PALETTE,labels={'value':'Investment value (INR)','index':'Month','variable':'Fund'},title=f'Growth of INR {initial:,.0f} | reinvested NAV returns')
    fig.update_layout(template='plotly_white',legend=dict(orientation='h',y=-.2),height=580,hovermode='x unified')
    return fig

def export_charts(returns,metrics,benchmark,folder):
    folder.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'figure.facecolor':'white','axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#172e51','text.color':'#172e51','font.size':10})
    short = lambda x: x.split(' - Direct')[0].replace(' (erstwhile Bluechip Fund)','')
    labels = [short(x) for x in returns.columns]
    interpretations = {}
    def save(fig,name,text):
        fig.tight_layout()
        fig.savefig(folder/f'{name}.png',dpi=180,bbox_inches='tight')
        fig.savefig(folder/f'{name}.svg',bbox_inches='tight')
        plt.close(fig)
        interpretations[name] = text
    fig,ax=plt.subplots(figsize=(13,7))
    w=plot_frame(wealth(returns))
    for i,col in enumerate(w):
        ax.plot(w.index,w[col],label=short(col),color=PALETTE[i],lw=2.8 if col==benchmark else 1.3)
    ax.set(title='Growth of INR 10,000 on a common observation period',xlabel='Month',ylabel='Investment value (INR)')
    ax.legend(fontsize=7,loc='upper left')
    leader=metrics.cagr.idxmax()
    save(fig,'01_growth',f'{short(leader)} ends with the highest wealth at INR {w[leader].iloc[-1]:,.2f}. All lines include the same initial investment before the first return; fees are reflected in NAVs, but investor taxes and exit loads are excluded.')
    for name,col,title,unit in [('02_cagr','cagr','Annualised geometric return','% per year'),('03_volatility','annual_volatility','Annualised volatility','% per year'),('04_sharpe','sharpe','Sharpe ratio: monthly excess-return convention','ratio'),('07_drawdown','max_drawdown','Maximum drawdown from monthly NAVs','%')]:
        vals=metrics[col].sort_values()
        scale=1 if col=='sharpe' else 100
        fig,ax=plt.subplots(figsize=(11,6))
        ax.barh([short(x) for x in vals.index],vals*scale,color=['#dc5252' if v<0 else '#059669' for v in vals])
        ax.set(title=title,xlabel=unit)
        text=f'{short(vals.idxmax())} has the highest {col.replace("_"," ")} ({vals.max()*scale:.3f} {unit}). '
        text += {'cagr':'CAGR compounds realised monthly returns and is not a forecast.','annual_volatility':'Volatility measures return dispersion; the square-root-of-time scaling is a convention and may be affected by serial dependence.','sharpe':'Sharpe uses mean monthly excess return divided by its sample standard deviation, multiplied by the square root of twelve.','max_drawdown':'Values closer to zero indicate smaller losses from prior peaks; monthly sampling can understate intramonth losses.'}[col]
        save(fig,name,text)
    fig,ax=plt.subplots(figsize=(12,7))
    for i,(fund,row) in enumerate(metrics.iterrows()):
        ax.scatter(row.annual_volatility*100,row.cagr*100,color=PALETTE[i],s=65)
        ax.annotate(short(fund),(row.annual_volatility*100,row.cagr*100),fontsize=7,xytext=(4,4),textcoords='offset points')
    ax.set(title='Risk versus realised return',xlabel='Annualised volatility (%)',ylabel='CAGR (%)')
    save(fig,'05_risk_return',f'The benchmark has {metrics.loc[benchmark,"annual_volatility"]:.2%} annualised volatility and {metrics.loc[benchmark,"cagr"]:.2%} CAGR. Higher plotted return alone does not establish alpha because the funds have different market and style exposures.')
    corr=returns.corr()
    fig,ax=plt.subplots(figsize=(12,9))
    im=ax.imshow(corr,vmin=-1,vmax=1,cmap='RdYlGn')
    ax.set_xticks(range(len(labels)),labels,rotation=55,ha='right',fontsize=8)
    ax.set_yticks(range(len(labels)),labels,fontsize=8)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j,i,f'{corr.iloc[i,j]:.2f}',ha='center',va='center',fontsize=7)
    ax.set_title('Correlation of common monthly NAV returns')
    fig.colorbar(im,ax=ax)
    mean_corr=corr.to_numpy()[np.triu_indices(len(corr),k=1)].mean()
    save(fig,'06_correlation',f'The average pairwise monthly return correlation is {mean_corr:.3f}. Strong correlation limits diversification within this large-cap sample and also makes independence-based false-positive probabilities inappropriate.')
    annual=(1+returns).groupby(returns.index.year).prod()-1
    counts=returns.groupby(returns.index.year).size()
    annual=annual.loc[counts.eq(12)]
    fig,ax=plt.subplots(figsize=(12,8))
    im=ax.imshow(annual.T*100,cmap='RdYlGn',aspect='auto')
    ax.set_xticks(range(len(annual)),annual.index)
    ax.set_yticks(range(len(labels)),labels,fontsize=8)
    for i in range(len(labels)):
        for j in range(len(annual)):
            ax.text(j,i,f'{annual.iloc[j,i]*100:.1f}',ha='center',va='center',fontsize=7)
    ax.set(title='Calendar-year compounded returns (%) | complete years only',xlabel='Year')
    fig.colorbar(im,ax=ax,label='%')
    save(fig,'08_calendar',f'The heatmap includes {len(annual)} complete calendar years. Annual returns are products of monthly gross returns; variations across years help reveal why full-period rankings may not persist.')
    growth_chart(returns).write_html(folder/'interactive_growth.html',include_plotlyjs=True)
    return interpretations
