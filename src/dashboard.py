"""Streamlit presentation; all values come from pipeline exports."""
import json
import pandas as pd
import plotly.express as px
import streamlit as st
from .data_fetcher import ROOT
from .pipeline import run, LIMITATIONS
from .visualizations import growth_chart, plot_frame

PAGES=['Market Overview','Fund Comparison','Manager Skill Analysis','Market Timing','Fund Rankings','Statistical Diagnostics','AI Research Assistant','Dataset and Methodology']

def load_bundle():
    out=ROOT/'data/processed'
    manifest=json.loads((ROOT/'reports/manifest.json').read_text(encoding='utf-8'))
    b={'manifest':manifest}
    for key,file in [('returns','monthly_returns'),('factors','factors'),('metrics','performance_comparison'),('ranking','fund_rankings'),('results','regression_results')]:
        b[key]=pd.read_csv(out/f'{file}.csv',index_col=0)
        if key in ['returns','factors']: b[key].index=pd.PeriodIndex(b[key].index,freq='M')
    b['coefficients']=pd.read_csv(out/'regression_coefficients.csv')
    return b

def frame(name): return pd.read_csv(ROOT/f'data/processed/{name}.csv')
def chart(fig):
    fig.update_layout(template='plotly_white',font_color='#13243d',margin=dict(l=15,r=15,t=55,b=20))
    st.plotly_chart(fig,width='stretch')

def show():
    st.set_page_config(page_title='FundScope | Indian fund research',page_icon='📈',layout='wide')
    st.markdown('''<style>
    .block-container{padding-top:4.5rem;max-width:1540px} h1{font-size:2.2rem!important;letter-spacing:-.045em} h2{font-size:1.35rem!important}
    [data-testid="stMetric"]{background:#f3f6fa;border:1px solid #e5eaf0;border-radius:12px;padding:18px}
    [data-testid="stSidebar"]{border-right:1px solid #e5eaf0} [data-testid="stMetricValue"]{font-size:1.7rem}
    .eyebrow{color:#059669;font-size:12px;font-weight:700;letter-spacing:.15em} .note{color:#67778c;font-size:14px}
    </style>''',unsafe_allow_html=True)
    with st.sidebar:
        st.markdown('## FundScope')
        st.caption('INDIAN EQUITY · RESEARCH LAB')
        page=st.radio('Research workspace',PAGES,label_visibility='collapsed')
        st.divider()
        st.caption('Direct Growth plans · Monthly data\n\nHistorical evidence, thoughtfully examined.')
    if not (ROOT/'reports/manifest.json').exists():
        st.info('Build the verified research dataset to begin.')
        upload=st.file_uploader('Official IIMA monthly factor CSV',type='csv')
        if st.button('Collect data and run analysis',type='primary'):
            try:
                path=None
                if upload:
                    path=ROOT/'data/raw/uploaded_iima.csv'; path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(upload.getvalue())
                with st.spinner('Collecting data and estimating models…'): run(path)
                st.rerun()
            except Exception as exc: st.error(str(exc))
        st.stop()
    try: b=load_bundle()
    except Exception as exc:
        st.error(f'Cannot read analysis exports: {exc}. Run python -m src.pipeline to rebuild.'); st.stop()
    m=b['manifest']; counts=m['counts']; ranks=b['ranking']; co=b['coefficients']; benchmark=m['benchmark']
    st.markdown('<div class="eyebrow">FUNDSCOPE / RESEARCH WORKSPACE</div>',unsafe_allow_html=True)
    st.title(page)
    st.caption(f"{m['start']} — {m['end']}  /  {m['months']} common monthly observations  /  AMFI NAVs + IIMA factors")
    if page=='Market Overview':
        st.markdown('### Do active managers earn their edge?')
        st.write('Compare realised returns with evidence of investment skill and market timing.')
        for columns,items in [(st.columns(4),[('Active funds',counts['active_funds']),('Benchmark CAGR',f"{b['metrics'].loc[benchmark,'cagr']:.2%}"),('Beat benchmark',f"{counts['outperform_benchmark']} / {counts['active_funds']}"),('Positive FF alpha',counts['significant_positive_ff4'])]),(st.columns(3),[('Timing evidence',counts['significant_positive_timing']),('Analysis period',f"{m['months']} months"),('Positive Jensen evidence',counts['significant_positive_jensen'])])]:
            for col,(label,value) in zip(columns,items): col.metric(label,value)
        winner=ranks.cagr.idxmax()
        st.success(f"Highest historical CAGR · {winner} · {ranks.loc[winner,'cagr']:.2%}")
        chart(growth_chart(b['returns']))
        st.caption('Evidence counts use unadjusted HAC two-sided p < 0.05 and a positive estimate. Inspect multiplicity adjustments before interpreting skill.')
    elif page=='Fund Comparison':
        chosen=st.multiselect('Choose funds',list(b['returns'].columns),default=[ranks.index[0],benchmark])
        initial=st.number_input('Hypothetical initial investment (INR)',min_value=100,value=10000,step=1000)
        if not chosen: st.info('Select at least one fund.'); return
        chart(growth_chart(b['returns'][chosen],initial))
        st.dataframe(b['metrics'].loc[chosen],width='stretch')
        nav=frame('monthly_nav').set_index('month')[chosen]
        nav=nav.loc[(nav.index>=str(b['returns'].index.min()-1))&(nav.index<=m['end'])]
        chart(px.line(nav,labels={'value':'NAV (INR)','month':'Month'},title='Month-end NAV history | price levels are not comparable across schemes'))
        chart(px.bar(b['metrics'].loc[chosen].reset_index(),x='fund',y='cagr_minus_benchmark',title='CAGR difference versus benchmark (decimal return)'))
    elif page=='Manager Skill Analysis':
        fund=st.selectbox('Fund',list(ranks.index)); row=ranks.loc[fund]
        st.info(row.evidence)
        cols=st.columns(4)
        for col,label,value in zip(cols,['Jensen alpha / year','Four-factor alpha / year','Four-factor beta','Four-factor R²'],[f'{row.CAPM_alpha_annual:.2%}',f'{row.FF4_alpha_annual:.2%}',f'{row.FF4_beta:.3f}',f'{row.FF4_r2:.3f}']): col.metric(label,value)
        subset=co[(co.fund==fund)&(co.model.isin(['CAPM','FF4']))]
        st.dataframe(subset.drop(columns='fund'),width='stretch')
        exposure=subset[(subset.model=='FF4')&(subset.term!='const')].copy()
        exposure['upper']=exposure.ci_high-exposure.coefficient;exposure['lower']=exposure.coefficient-exposure.ci_low
        chart(px.bar(exposure,x='term',y='coefficient',error_y='upper',error_y_minus='lower',title='Factor exposures | HAC 95% confidence intervals',color_discrete_sequence=['#059669']))
        st.caption('Alpha is unexplained monthly excess return. Beta is market sensitivity; SMB, HML and WML measure small-cap, value and momentum exposure. Confidence intervals in the table are monthly for alpha.')
    elif page=='Market Timing':
        t=co[(co.model=='TM')&(co.term=='MKT_squared')].copy()
        t['evidence']=t.apply(lambda r:'Positive timing' if r.p_two_sided<.05 and r.coefficient>0 else 'Negative timing' if r.p_two_sided<.05 else 'Insufficient evidence',axis=1)
        t['upper']=t.ci_high-t.coefficient;t['lower']=t.coefficient-t.ci_low
        chart(px.bar(t,x='coefficient',y='fund',orientation='h',error_x='upper',error_x_minus='lower',color='evidence',color_discrete_map={'Positive timing':'#059669','Negative timing':'#dc5252','Insufficient evidence':'#8493a7'},title='Treynor–Mazuy gamma | HAC 95% confidence intervals'))
        st.dataframe(t[['fund','coefficient','p_two_sided','ci_low','ci_high','holm_p','evidence']],width='stretch')
        st.caption('Positive gamma indicates convex exposure consistent with timing. It does not uniquely identify intentional timing skill. Gamma uses squared decimal market returns.')
    elif page=='Fund Rankings':
        st.caption('Historical rankings · Default: annualised four-factor alpha · Click table headers to sort')
        order=st.selectbox('Rank by',['FF4_alpha_annual','cagr','sharpe','CAPM_alpha_annual','gamma'])
        evidence=st.multiselect('Evidence filter',list(ranks.evidence.unique()))
        selected=ranks[ranks.evidence.isin(evidence)] if evidence else ranks
        st.dataframe(selected.sort_values(order,ascending=False)[['rank','cagr','sharpe','CAPM_alpha_annual','FF4_alpha_annual','gamma','FF4_alpha_p','evidence']],width='stretch')
        st.caption('Rank column always records the default four-factor ordering. Returns and alphas are decimals. Rankings are not predictions or investment recommendations.')
    elif page=='Statistical Diagnostics':
        fund=st.selectbox('Fund',list(ranks.index)); model=st.selectbox('Model',['CAPM','TM','FF4'])
        residuals=frame('residuals'); residuals=residuals[(residuals.fund==fund)&(residuals.model==model)]
        chart(px.line(residuals,x='month',y='residual',title='Regression residuals through time (decimal excess return)'))
        chart(px.scatter(residuals,x='fitted',y='residual',title='Residuals versus fitted excess returns'))
        rolling=frame('rolling'); rolling=rolling[(rolling.fund==fund)&(rolling.model==('FF4' if model=='TM' else model))]
        if model=='TM': st.caption('Rolling chart shows FF4; CAPM and FF4 rolling estimates are provided.')
        for column in ['alpha_annual','beta']: chart(px.line(rolling,x='month',y=column,title='Trailing 36-month '+column.replace('_',' ')))
        for table in ['diagnostic_tests','subperiods','vif']:
            df=frame(table)
            if 'fund' in df: df=df[(df.fund==fund)&(df.model==model)]
            else: df=df[df.model==model]
            st.markdown('#### '+table.replace('_',' ').title());st.dataframe(df,width='stretch')
        st.dataframe(co[(co.fund==fund)&(co.model==model)],width='stretch')
        st.json(counts)
        text=(ROOT/'reports/regression_summaries.txt').read_text(encoding='utf-8')
        section=next((x for x in text.split('\n'+fund+' | ') if x.startswith(model+'\n')),None)
        if section: st.code(section.split('\n\n\n')[0])
        with st.expander('Full regression summaries for every fund'): st.text(text)
        st.markdown((ROOT/'reports/diagnostics.md').read_text(encoding='utf-8'))
    elif page=='AI Research Assistant':
        from .ai_agent import generate_report,approve
        st.write('Code computes. The model writes. Code checks. A person signs.')
        selected=st.selectbox('Report scope',['Overall research conclusion']+list(ranks.index))
        st.caption('Set OPENAI_API_KEY in your local environment or .env. Only calculated public-fund statistics are sent to the model.')
        if st.button('Generate verified research draft',type='primary'):
            with st.spinner('Running analytics and preparing the model report…'):
                try:
                    fresh=run(charts=False)
                    st.session_state['ai']=generate_report(fresh,None if selected=='Overall research conclusion' else selected)
                except Exception as exc: st.error(str(exc))
        state=st.session_state.get('ai')
        if state:
            st.info(state['status']);folder=ROOT/state['folder']
            with st.expander('Prompt and calculated facts'): st.code((folder/'prompt.txt').read_text(encoding='utf-8'))
            for raw in sorted(folder.glob('raw_response_*.txt')):
                with st.expander(raw.name): st.code(raw.read_text(encoding='utf-8'))
            st.json(state.get('validation',{'status':'Awaiting real model response'}))
            if (folder/'final_report.md').exists():
                report=(folder/'final_report.md').read_text(encoding='utf-8');st.markdown(report)
                reviewer=st.text_input('Reviewer name')
                attested=st.checkbox('I reviewed the source data, calculations, statistical interpretation and complete report.')
                if st.button('Approve final report',disabled=not(reviewer.strip() and attested)):
                    try: st.session_state['signoff']=approve(folder,reviewer,attested,m['snapshot_sha256']);st.success('Human sign-off saved.')
                    except ValueError as exc: st.error(str(exc))
                if (folder/'human_signoff.json').exists():
                    sign=(folder/'human_signoff.json').read_text(encoding='utf-8')
                    st.download_button('Download approved report and sign-off',report+'\n\nHuman sign-off:\n'+sign,file_name='approved_report.md')
            else: st.warning(state.get('reason','Report blocked; inspect validation errors.'))
    elif page=='Dataset and Methodology':
        st.dataframe(frame('schemes'),width='stretch')
        st.dataframe(frame('cleaning_summary'),width='stretch')
        st.json(m)
        st.markdown('Monthly return = NAV(t) / NAV(t−1) − 1. Excess return = fund return − RF. MF is already a market excess return. Official percentage inputs are divided by 100. CAPM uses MKT; timing adds MKT²; FF4 adds SMB, HML and WML. All models use OLS with Newey–West HAC inference (three monthly lags).')
        st.markdown(LIMITATIONS)
        st.link_button('IIMA factor library',m['factor_library']);st.link_button('MFAPI source','https://api.mfapi.in/mf')
        for file in ['cleaned_dataset','performance_comparison','regression_results','regression_coefficients','fund_rankings']:
            st.download_button('Download '+file.replace('_',' '),(ROOT/f'data/processed/{file}.csv').read_bytes(),file_name=file+'.csv',mime='text/csv')
        upload=st.file_uploader('Import an official IIMA monthly CSV',type='csv')
        if st.button('Validate and rebuild analysis',disabled=upload is None):
            try:
                from .data_cleaner import load_factors
                import io
                load_factors(io.BytesIO(upload.getvalue()))
                path=ROOT/'data/raw/uploaded_iima.csv';path.write_bytes(upload.getvalue())
                with st.spinner('Rebuilding all research outputs…'): run(path)
                st.rerun()
            except Exception as exc: st.error(str(exc))
    st.divider();st.caption('Academic research · NAV returns include scheme expenses · No guarantee of future performance')
