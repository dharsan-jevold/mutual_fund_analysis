"""Monthly labels are PeriodIndex; no forward fill and no bridging gaps."""
import numpy as np
import pandas as pd

def clean_nav(payload):
    raw = pd.DataFrame(payload['data'])
    df = raw.copy()
    df['date'] = pd.to_datetime(df['date'], format='%d-%m-%Y', errors='coerce')
    df['nav'] = pd.to_numeric(df['nav'], errors='coerce')
    valid = df['date'].notna() & np.isfinite(df['nav']) & df['nav'].gt(0)
    invalid = int((~valid).sum())
    df = df[valid].copy()
    conflicts = df.groupby('date')['nav'].nunique().gt(1)
    if conflicts.any():
        raise ValueError('Conflicting NAVs for the same date; manual source review required')
    duplicates = int(df.duplicated('date').sum())
    df = df.drop_duplicates('date').sort_values('date').set_index('date')
    monthly = df['nav'].groupby(df.index.to_period('M')).last()
    monthly = monthly.reindex(pd.period_range(monthly.index.min(), monthly.index.max(), freq='M'))
    returns = monthly.pct_change(fill_method=None)
    stats = {'raw_rows':len(raw),'invalid_date_or_nav':invalid,'duplicate_date':duplicates,'clean_rows':len(df),'missing_nav_months':int(monthly.isna().sum()),'missing_monthly_returns':int(returns.isna().sum()),'first_nav':str(df.index.min().date()),'last_nav':str(df.index.max().date())}
    before = pd.to_numeric(raw['nav'],errors='coerce').describe().to_dict()
    after = df['nav'].describe().to_dict()
    return df, monthly, returns, stats, before, after

def load_factors(path):
    raw = pd.read_csv(path)
    required = ['Date','SMB','HML','WML','MF','RF']
    if list(raw.columns) != required:
        raise ValueError(f'Expected official IIMA monthly percentage schema {required}; received {list(raw.columns)}')
    df = raw.copy()
    dates = pd.to_datetime(df.pop('Date'),format='%Y-%m',errors='coerce')
    df.index = pd.PeriodIndex(dates,freq='M')
    df = df.apply(pd.to_numeric,errors='coerce').replace([np.inf,-np.inf],np.nan)
    invalid = df.isna().any(axis=1) | df.index.isna()
    if df.index[~df.index.isna()].duplicated().any():
        raise ValueError('Duplicate factor month: do not silently average factors')
    # MF is the market risk premium, already net of RF; never subtract RF twice.
    cleaned = (df.loc[~invalid].rename(columns={'MF':'MKT'}) / 100).sort_index()
    return cleaned, {'raw_rows':len(raw),'invalid_rows':int(invalid.sum()),'clean_rows':len(cleaned),'raw_columns':required,'input_units':'percent per month','output_units':'decimal per month','MF_definition':'market excess return; no additional RF subtraction'}, raw

def align_panel(returns, factors, start='2016-01', end='2025-12'):
    expected = pd.period_range(start,end,freq='M')
    joined = returns.reindex(expected).join(factors.reindex(expected))
    missing = joined.isna().sum().to_dict()
    complete = joined.dropna()
    if len(complete) < 72:
        raise ValueError(f'Only {len(complete)} common months; at least 72 required')
    # Gaps would invalidate geometric annualisation and rolling window semantics.
    if len(pd.period_range(complete.index.min(),complete.index.max(),freq='M')) != len(complete):
        raise ValueError('Internal gaps in common sample. Inspect missing months; no returns are imputed.')
    return complete[returns.columns], complete[factors.columns], {'requested_months':len(expected),'common_months':len(complete),'excluded_months':[str(x) for x in expected.difference(complete.index)],'missing_by_column':missing}
