"""Source discovery and immutable-by-default, dated local snapshots."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw'
IIMA_HOME = 'https://faculty.iima.ac.in/iffm/Indian-Fama-French-Momentum/'
IIMA_URL = IIMA_HOME + 'DATA/2025-12_FourFactors_and_Market_Returns_Monthly_SurvivorshipBiasAdjusted.csv'
FAMILIES = ['SBI', 'HDFC', 'ICICI Prudential', 'Axis', 'Nippon India', 'Kotak', 'Mirae Asset', 'Canara Robeco', 'UTI', 'DSP']

def session():
    s = requests.Session()
    s.mount('https://', HTTPAdapter(max_retries=Retry(total=4, backoff_factor=1, status_forcelist=[429,500,502,503,504])))
    return s

def fetch_json(endpoint, filename, refresh=False):
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / filename
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding='utf-8'))
    url = 'https://api.mfapi.in/mf' + endpoint
    response = session().get(url, timeout=90)
    response.raise_for_status()
    payload = response.json()
    if not payload:
        raise ValueError(f'Empty API response: {url}')
    path.write_text(json.dumps(payload), encoding='utf-8')
    path.with_suffix('.source.json').write_text(json.dumps({'url':url,'downloaded_at':datetime.now(timezone.utc).isoformat(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()},indent=2),encoding='utf-8')
    return payload

def discover_and_fetch(refresh=False):
    catalog = fetch_json('', 'catalog.json', refresh)
    def normalized(name):
        return re.sub(r'[^a-z0-9]+', ' ', name.lower()).strip()
    selected = []
    for family in FAMILIES + ['UTI Nifty 50 Index']:
        benchmark = family == 'UTI Nifty 50 Index'
        matches = []
        for row in catalog:
            name = normalized(row['schemeName'])
            if (name.startswith(family.lower()) and 'direct' in name and 'growth' in name
                and not any(w in name for w in ['idcw','dividend','bonus','focused','series'])
                and ((benchmark and 'nifty 50 index fund' in name) or
                     (not benchmark and ('large cap' in name or 'largecap' in name) and 'index' not in name))):
                matches.append(row)
        if len(matches) != 1:
            raise ValueError(f'{family}: expected one unambiguous Direct Growth scheme, found {matches}')
        code = matches[0]['schemeCode']
        payload = fetch_json('/'+str(code), f'{code}.json', refresh)
        meta = payload['meta']
        name = normalized(meta['scheme_name'])
        category = meta.get('scheme_category','')
        if 'direct' not in name or 'growth' not in name or not payload.get('data'):
            raise ValueError(f'Invalid NAV metadata: {code}')
        if not benchmark and 'large cap' not in category.lower():
            raise ValueError(f'Category mismatch: {code}: {category}')
        if benchmark and ('index' not in name or 'nifty 50' not in name):
            raise ValueError('Benchmark metadata mismatch')
        selected.append({'code':code,'fund':meta['scheme_name'],'category':category,'benchmark':benchmark,'payload':payload})
    return selected

def ensure_factors(path=None):
    path = Path(path) if path else RAW / 'iima_factors.csv'
    if not path.exists():
        try:
            r = session().get(IIMA_URL, timeout=90)
            r.raise_for_status()
            if not r.text.startswith('Date,'):
                raise ValueError('Expected official CSV')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(r.content)
        except Exception as exc:
            raise RuntimeError('Download failed. Upload the official monthly CSV in the dashboard or place it at data/raw/iima_factors.csv.') from exc
    return path
