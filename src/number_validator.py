"""Fail-closed numerical grounding with named, unit-bearing placeholders."""
import re

TOKEN = re.compile(r'\{\{([a-zA-Z_][a-zA-Z_0-9]*)\}\}')
NUMBER_WORDS = re.compile(r'\b(zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|hundred|thousand|million|billion|half|quarter|percent|percentage|double|triple|twice|once|first|second|third)\b',re.I)

def validate_and_render(response,facts,required):
    if not isinstance(response,dict) or set(response)!={'title','paragraphs'} or not isinstance(response['title'],str) or not isinstance(response['paragraphs'],list) or not all(isinstance(p,str) for p in response['paragraphs']):
        return {'passed':False,'errors':['Invalid response schema'],'report':None}
    text=response['title']+'\n\n'+'\n\n'.join(response['paragraphs'])
    refs=TOKEN.findall(text)
    errors=[]
    unknown=set(refs)-set(facts)
    if unknown: errors.append('Unknown fact references: '+', '.join(sorted(unknown)))
    missing=set(required)-set(refs)
    if missing: errors.append('Missing required references: '+', '.join(sorted(missing)))
    prose=TOKEN.sub('',text)
    if re.search(r'\d|[%₹$€]|\{|\}',prose) or NUMBER_WORDS.search(prose):
        errors.append('Literal or spelled-out numerical claims are forbidden; use verified placeholders')
    if len(text)>7000 or not 2<=len(response['paragraphs'])<=8:
        errors.append('Expected a concise report with two to eight paragraphs')
    report=TOKEN.sub(lambda m:str(facts.get(m.group(1),'UNVERIFIED')),text) if not errors else None
    return {'passed':not errors,'errors':errors,'verified_references':sorted(set(refs)),'report':report,'scope':'All numeric references match named Python facts. Human review remains required for semantic interpretation.'}
