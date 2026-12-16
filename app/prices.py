"""What tokens would cost at API list prices, from the public LiteLLM price list.

A small table cut from that list ships with Drift. While AI usage is on, Drift fetches the list again at most once a
day and keeps the cut next to its settings. The public price request includes no model names, logs or token counts.
The API estimate is separate from any subscription bill."""
import json,re,time
from pathlib import Path
SOURCE='https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json'
LIMIT=12_000_000
SHIPPED=Path(__file__).with_name('prices.json')
from ledger import BANDS   # The request sizes the tally keeps apart.
WANTED=re.compile(r'(claude-|gpt-|o\d|codex-)[\w.\-]*')
RATES=('input','output','read','write','write1h')
def number(v):return v if isinstance(v,(int,float)) and not isinstance(v,bool) and 0<=v<1 else None
def extract(lite):
    """The plain Claude, GPT, o-series and Codex rows of a LiteLLM list, in Drift's own small shape. Only the prices it gives."""
    out={}
    for name,row in lite.items():
        if not isinstance(name,str) or not WANTED.fullmatch(name) or not isinstance(row,dict):continue
        rate=lambda k:number(row.get(k))
        p={a:rate(k) for a,k in (('input','input_cost_per_token'),('output','output_cost_per_token'),('read','cache_read_input_token_cost'),
            ('write','cache_creation_input_token_cost'),('write1h','cache_creation_input_token_cost_above_1hr'))}
        if p['input'] is None or p['output'] is None:continue
        p={a:v for a,v in p.items() if v is not None}
        for k in row:
            m=re.fullmatch(r'input_cost_per_token_above_(\d+)k_tokens',k)
            if m and rate(k) is not None:
                n=m.group(1);size=int(n)*1000
                if 'long' in p and p['long']['from']<=size:continue
                long=dict(input=rate(k),output=rate(f'output_cost_per_token_above_{n}k_tokens'),read=rate(f'cache_read_input_token_cost_above_{n}k_tokens'),
                          write=rate(f'cache_creation_input_token_cost_above_{n}k_tokens'))
                p['long']={**{a:v for a,v in long.items() if v is not None},'from':size}
        out[name]=p
    return out
def clean(entry):
    """The usable prices of one model from a file: numbers in range only."""
    if not isinstance(entry,dict):return {}
    out={a:entry[a] for a in RATES if number(entry.get(a)) is not None}
    long=entry.get('long')
    if isinstance(long,dict) and type(long.get('from')) is int and long['from']>0 and number(long.get('input')) is not None:
        out['long']={**{a:long[a] for a in ('input','output','read','write') if number(long.get(a)) is not None},'from':long['from']}
    return out
def models_of(path):
    try:got=json.loads(Path(path).read_text('utf-8'))
    except (OSError,ValueError,RecursionError):return {}
    models=got.get('models') if isinstance(got,dict) else None
    return {k:clean(v) for k,v in models.items() if isinstance(k,str)} if isinstance(models,dict) else {}
_shipped=None
def table(cache=None):
    """The prices in use: the shipped table, with a newer downloaded copy on top, price by price."""
    global _shipped
    if _shipped is None:_shipped=models_of(SHIPPED)
    models={k:dict(v) for k,v in _shipped.items()}
    if cache:
        for k,v in models_of(cache).items():
            shipped=models.get(k,{})
            if 'long' in v and shipped.get('long',{}).get('from')==v['long']['from']:
                v['long']={**shipped['long'],**v['long']}
            models[k]={**shipped,**v}
    return {'models':models}
def lookup(model,prices):
    models=prices['models']
    if not model:return None
    for name in (model,re.sub(r'-\d{8}$','',model),re.sub(r'@.*$','',model)):
        if name in models:return models[name]
    return None
def rates(p):
    """Every rate, falling back the way price lists mean it: cache prices default to the input price."""
    r=dict(input=p['input'],output=p['output']);r['read']=p.get('read',r['input']);r['write']=p.get('write',r['input'])
    r['write1h']=p.get('write1h',r['write']);return r
def cost(model,row,prices=None):
    """Dollars for a ledger Row at API list prices, or None when the model has no price."""
    p=lookup(model,prices or table())
    if not p or 'input' not in p or 'output' not in p:return None
    base=rates(p);long=p.get('long');total=0.
    for b,(inp,out,w5,w1h,rd) in row.parts.items():
        r=base
        if b and long and BANDS[b-1]>=long['from']:
            r={**base,**{a:long[a] for a in ('input','output','read','write') if a in long}}
            r['write1h']=base['write1h']*(r['write']/base['write'] if base['write'] else 1)
        total+=inp*r['input']+out*r['output']+w5*r['write']+w1h*r['write1h']+rd*r['read']
    return total
def name(model):
    """A short name: Opus 5.5 for claude-opus-5-5. Other ids stay as they are."""
    if not model:return 'Unknown model'
    m=re.fullmatch(r'claude-([a-z]+)((?:-\d{1,2})*)',re.sub(r'-\d{8}$','',model))
    if m:return (m.group(1).capitalize()+' '+'.'.join(m.group(2).strip('-').split('-'))).strip()
    return model
def stale(cache,now=None):
    try:return (now or time.time())-Path(cache).stat().st_mtime>86400
    except OSError:return True
def refresh(cache,fetch):
    """Fetch the public list and keep Drift's cut of it. Anything odd keeps the prices already there."""
    try:
        lite=json.loads(fetch(SOURCE,LIMIT))
        models=extract(lite) if isinstance(lite,dict) else {}
        if len(models)<3 or not any(k.startswith('claude-') for k in models):return False
        cache=Path(cache);tmp=cache.with_suffix('.tmp')
        tmp.write_text(json.dumps({'source':SOURCE,'fetched':time.strftime('%Y-%m-%d'),'models':models}),encoding='utf-8');tmp.replace(cache)
        return True
    except (OSError,ValueError,TypeError,AttributeError,RecursionError):return False
