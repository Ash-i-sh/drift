"""AI usage by model: the running tally of the logs, the prices, and the detail view. No real logs, settings or network."""
import sys;sys.path[:0]=['app','build']
import os,json,tempfile,datetime as dt,time
from pathlib import Path
bad=[]
def check(text,ok,more=''):print('ok  ' if ok else 'FAIL',text,'' if ok else more);bad.append(text) if not ok else None

home=Path(tempfile.mkdtemp());os.environ['CODEX_HOME']=str(home/'.codex')
import ledger
now=time.time();today=dt.date.fromtimestamp(now)
def stamp(days=0,hour=None):
    t=dt.datetime.fromtimestamp(now)-dt.timedelta(days=days)
    if hour is not None:t=t.replace(hour=hour)
    return t.astimezone().isoformat()
def claude(mid,model,days=0,inp=0,out=0,w5=0,w1h=0,read=0,req='r'):
    return json.dumps(dict(timestamp=stamp(days),requestId=req+mid,message=dict(id=mid,model=model,usage=dict(
        input_tokens=inp,output_tokens=out,cache_creation_input_tokens=w5+w1h,cache_read_input_tokens=read,
        cache_creation=dict(ephemeral_5m_input_tokens=w5,ephemeral_1h_input_tokens=w1h)))))
def turn(model,days=0):return json.dumps(dict(timestamp=stamp(days),type='turn_context',payload=dict(model=model)))
def tokens(total,inp,cached,out,days=0,write=0):
    return json.dumps(dict(timestamp=stamp(days),type='event_msg',payload=dict(type='token_count',info=dict(total_token_usage=dict(total_tokens=total),
        last_token_usage=dict(input_tokens=inp,cached_input_tokens=cached,cache_write_input_tokens=write,output_tokens=out,total_tokens=inp+out)))))
def write(path,lines,end='\n'):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text('\n'.join(lines)+end,encoding='utf-8')
def append(path,text):
    with path.open('a',encoding='utf-8') as f:f.write(text)

a=home/'.claude/projects/shop/one.jsonl';b=home/'.claude/projects/shop/two.jsonl';x=home/'.codex/sessions/2026/12/run.jsonl'
write(a,[claude('m1','claude-opus-5-5',inp=10,out=100,w5=1000,w1h=2000,read=5000),
         claude('m2','claude-sonnet-5-5',days=3,inp=1,out=2,read=3),
         claude('m3','claude-opus-5-5',days=12,inp=7,out=7),
         claude('m4','claude-opus-5-5',days=40,inp=999,out=999),
         claude('m5','claude-opus-5-5',inp=150000,out=1,read=100000),
         'not json at all',json.dumps(dict(timestamp=stamp(),message=dict(id='m6',usage=dict(input_tokens=4,output_tokens=4))))])
# A resumed session copies an earlier message into a new file.
write(b,[claude('m1','claude-opus-5-5',inp=10,out=100,w5=1000,w1h=2000,read=5000)])
write(x,[tokens(50,40,30,10),turn('gpt-6.2-sol'),tokens(150,80,60,20),tokens(150,80,60,20),turn('gpt-6.3-astra',days=2),tokens(400,200,0,50,days=2)])

book=ledger.Ledger(home).update(now)
def rows(tool,days):return {r.model:r for r in book.rows(tool,days)}
r=rows('claude',1)
check('today has the models used today',set(r)=={'claude-opus-5-5',''},sorted(r))
o=r.get('claude-opus-5-5')
check('a resumed session is counted once',o and o.input==150010 and o.output==101,o and (o.input,o.output))
check('cache writes keep their 1 hour part',o and o.write==3000 and o.write1h==2000 and o.read==105000,o and (o.write,o.write1h,o.read))
check('a long request is marked long',o and set(o.parts)=={0,2},o and o.parts)
check('a message with no model still counts',r.get('') and r[''].tokens==8)
check('7 days adds the sonnet from 3 days ago',set(rows('claude',7))=={'claude-opus-5-5','claude-sonnet-5-5',''})
check('30 days adds 12 days ago but not 40',rows('claude',30)['claude-opus-5-5'].output==108,rows('claude',30)['claude-opus-5-5'].output)
c=rows('codex',1)
check('codex models come from the turn they belong to',set(c)=={'','gpt-6.2-sol'},sorted(c))
g=c.get('gpt-6.2-sol')
check('cached codex input is part of its input',g and g.input==20 and g.read==60 and g.output==20,g and (g.input,g.read,g.output))
check('a repeated codex event is counted once',g and g.tokens==100,g and g.tokens)
check('codex 7 days adds the older model',set(rows('codex',7))=={'','gpt-6.2-sol','gpt-6.3-astra'})
check('the cards add up today',book.today()==[150010+101+3000+105000+8,50+100],book.today())

# Only new lines are read; a line cut off mid-write waits until it is whole.
led=ledger.Ledger(home);led.update(now)
half=claude('m7','claude-haiku-4-5-20251001',inp=5,out=5)
append(a,half[:40])
book=led.update(now)
check('half a line is not counted','claude-haiku-4-5-20251001' not in {r.model for r in book.rows('claude',1)})
append(a,half[40:]+'\n')
book=led.update(now)
check('the finished line is counted once',{r.model:r.tokens for r in book.rows('claude',1)}.get('claude-haiku-4-5-20251001')==10)
book=led.update(now)
check('reading again adds nothing',{r.model:r.tokens for r in book.rows('claude',1)}.get('claude-haiku-4-5-20251001')==10)
write(b,[claude('m1','claude-opus-5-5',inp=10,out=100,w5=1000,w1h=2000,read=5000)][:0]+[''],end='')
book=led.update(now)
check('a file that shrinks does no harm',{r.model:r.input for r in book.rows('claude',1)}.get('claude-opus-5-5')==150010)
# A deleted log is forgotten; a stopped reading reads nothing more.
gone=home/'.claude/projects/shop/gone.jsonl';write(gone,[claude('g1','claude-opus-5-5',inp=1,out=1)]);led.update(now)
check('a new log is read',gone in led.files)
gone.unlink();led.update(now)
check('a deleted log is forgotten',gone not in led.files)
quiet=ledger.Ledger(home);quiet.halt();quiet.update(now)
check('a stopped reading reads nothing more',quiet.files=={} and quiet.stopped,len(quiet.files))
import core
check('the old daily total still works',core.usage(home)[1]==150,core.usage(home))
# A total-only event may still supply a cache breakdown. It must not be counted twice.
partial=json.loads(tokens(500,80,50,20))
del partial['payload']['info']['last_token_usage']['input_tokens']
append(x,json.dumps(partial)+'\n')
append(a,claude('negative','bad-entry',inp=-80,out=90)+'\n')
partial_book=led.update(now)
check('cached tokens inside a total-only event count once',partial_book.today()[1]==250,partial_book.today())
check('invalid negative counts do not distort totals','bad-entry' not in {r.model for r in partial_book.rows('claude',1)})

# Prices: worked out when shown, from a table that ships with Drift and a daily copy of the public list.
import prices
lite={'claude-opus-5-5':dict(input_cost_per_token=4e-06,output_cost_per_token=2e-05,cache_read_input_token_cost=2e-07,
        cache_creation_input_token_cost=5e-06,cache_creation_input_token_cost_above_1hr=8e-06),
      'gpt-6.2-sol':dict(input_cost_per_token=2e-06,output_cost_per_token=1e-05,cache_read_input_token_cost=1e-07,cache_creation_input_token_cost=2.5e-06,
        input_cost_per_token_above_272k_tokens=4e-06,output_cost_per_token_above_272k_tokens=1.5e-05,cache_read_input_token_cost_above_272k_tokens=2e-07),
      'claude-haiku-4-5':dict(input_cost_per_token=1e-06,output_cost_per_token=5e-06),
      'bedrock/claude-opus-5-5':dict(input_cost_per_token=9,output_cost_per_token=9),'sample_spec':dict(input_cost_per_token='x'),
      'gpt-6.1-sol':dict(input_cost_per_token=2e-06,output_cost_per_token=1e-05),'o9-mini':dict(input_cost_per_token=1e-06,output_cost_per_token=4e-06),
      'claude-sonnet-5-5':dict(input_cost_per_token=2e-06,output_cost_per_token=1e-05)}
models=prices.extract(lite)
check('only plain Claude, GPT, o and Codex models are kept',set(models)=={'claude-opus-5-5','gpt-6.2-sol','claude-haiku-4-5','gpt-6.1-sol','o9-mini','claude-sonnet-5-5'},sorted(models))
cache=home/'prices.json'
opus=rows('claude',1)['claude-opus-5-5']
want=150010*4e-06+101*2e-05+1000*5e-06+2000*8e-06+105000*2e-07
check('Claude cost counts 1 hour cache writes at their own rate',abs(prices.cost('claude-opus-5-5',opus,{'models':models})-want)<1e-9,prices.cost('claude-opus-5-5',opus,{'models':models}))
long=ledger.Row('gpt-6.2-sol');long.add(3,[100,10,0,0,1000]);long.add(0,[100,10,0,0,1000])
want=100*4e-06+10*1.5e-05+1000*2e-07+100*2e-06+10*1e-05+1000*1e-07
check('long requests use long-context rates',abs(prices.cost('gpt-6.2-sol',long,{'models':models})-want)<1e-12)
haiku=ledger.Row('claude-haiku-4-5-20251001');haiku.add(0,[1000,1000,0,0,0])
check('a dated model id finds its price',abs((prices.cost('claude-haiku-4-5-20251001',haiku,{'models':models}) or 0)-.006)<1e-12)
check('a model with no price has no cost',prices.cost('codex-auto-review',haiku,{'models':models}) is None and prices.cost('',haiku,{'models':models}) is None)
check('friendly names',[prices.name(m) for m in ('claude-opus-5-5','claude-haiku-4-5-20251001','claude-opus-5','gpt-6.3-astra','')]==['Opus 5.5','Haiku 4.5','Opus 5','gpt-6.3-astra','Unknown model'],
      [prices.name(m) for m in ('claude-opus-5-5','claude-haiku-4-5-20251001','claude-opus-5','gpt-6.3-astra','')])
check('the shipped table has the main models',all(m in prices.table()['models'] for m in ('claude-opus-5-5','claude-sonnet-5-5','gpt-6.2-sol')))
asked=[]
def fake(url,limit):asked.append((url,limit));return json.dumps(lite).encode()
check('a stale copy is refreshed',prices.stale(cache) and prices.refresh(cache,fake) and not prices.stale(cache))
check('the public list is what is asked for',asked and asked[0][0].startswith('https://raw.githubusercontent.com/BerriAI/litellm/') and asked[0][1]>=8_000_000,asked)
check('the refreshed copy is used',prices.table(cache)['models']['claude-opus-5-5']['write1h']==8e-06)
for broken in (b'not json',b'[]',json.dumps({'x':1}).encode()):
    check(f'a broken download keeps the old prices ({broken[:8]!r})',not prices.refresh(cache,lambda u,l,b=broken:b) and prices.table(cache)['models']['claude-opus-5-5']['input']==4e-06)
def offline(url,limit):raise OSError('offline')
check('no connection keeps the old prices',not prices.refresh(cache,offline) and 'gpt-6.2-sol' in prices.table(cache)['models'])

# One set of request sizes, and long-context prices from any of them.
check('one set of request sizes for the tally and the prices',prices.BANDS is ledger.BANDS and 100_000 in ledger.BANDS)
t5={'models':{'m-long':dict(input=1e-06,output=1e-06,read=1e-06,write=1e-06,write1h=1e-06,long={'from':100000,'input':5e-06,'output':5e-06,'read':5e-06,'write':5e-06})}}
r5=ledger.Row('m-long');r5.add(ledger.band(150_000),[1000,0,0,0,0])
check('a long-context price from 100K applies above 100K',abs((prices.cost('m-long',r5,t5) or 0)-1000*5e-06)<1e-12,prices.cost('m-long',r5,t5))
# A download that lacks a cache price for a model keeps the shipped one; a damaged copy is ignored where it is wrong.
lite2=dict(lite);lite2['claude-opus-5-5']=dict(input_cost_per_token=4e-06,output_cost_per_token=2e-05)
cache3=home/'prices3.json';prices.refresh(cache3,lambda u,l:json.dumps(lite2).encode())
reads=ledger.Row('claude-opus-5-5');reads.add(0,[0,0,0,0,1_000_000])
check('a download missing a cache price keeps the shipped one',abs((prices.cost('claude-opus-5-5',reads,prices.table(cache3)) or 0)-.2)<1e-9,prices.cost('claude-opus-5-5',reads,prices.table(cache3)))
check('with no cache price at all, reads cost the input price',abs((prices.cost('claude-haiku-4-5',reads,{'models':prices.extract(lite)}) or 0)-1.0)<1e-9)
cache3.write_text(json.dumps({'models':{'claude-opus-5-5':{'input':'x','read':None},'odd':5,'claude-new-9':{'input':1e-06}}}),encoding='utf-8')
try:t6=prices.table(cache3);ok=abs(prices.cost('claude-opus-5-5',reads,t6)-.2)<1e-9 and prices.cost('claude-new-9',reads,t6) is None
except Exception as ex:ok=repr(ex)
check('a damaged price copy is ignored where it is wrong',ok is True,ok)
base=prices.table()['models']['gpt-6.2-sol']['long']
cache3.write_text(json.dumps({'models':{'gpt-6.2-sol':{'long':{'from':base['from'],'input':7e-6}}}}),encoding='utf-8')
check('partial long-context updates retain matching shipped rates',
      prices.table(cache3)['models']['gpt-6.2-sol']['long']=={**base,'input':7e-6})

# The detail view lists up to four models, most costly first; more than four fold into Other.
import panels
day=dt.date.today();table={'models':models}
def tally(*rows):return ledger.Book({('claude',day,m,0):[i,o,0,0,0] for m,i,o in rows},day)
five=tally(('claude-opus-5-5',1000,1000),('claude-sonnet-5-5',3000,0),('claude-haiku-4-5',100,100),('mystery-model',9000,9000),('gpt-6.1-sol',10,10))
got=panels.models(five,'claude',1,table)
check('more than four models fold into Other',[g['name'] for g in got]==['Opus 5.5','Sonnet 5.5','Haiku 4.5','Other'],[g['name'] for g in got])
check('Other adds up the rest',got[-1]['tokens']==18000+20 and abs(got[-1]['cost']-(10*2e-06+10*1e-05))<1e-12,got[-1])
check('Other counts the models it holds without a price',got[-1]['unpriced']==1,got[-1])
check('the summary says how many models have no price',panels.summary(got)==('≈ $0.03 at API prices','1 model has no price'),panels.summary(got))
two=panels.models(tally(('mystery-model',5,5),('other-mystery',5,5),('claude-opus-5-5',1000,0)),'claude',1,table)
check('and says it for more than one',panels.summary(two)==('≈ <$0.01 at API prices','2 models have no price'),panels.summary(two))
check('with no prices at all it says so',panels.summary(panels.models(tally(('mystery-model',5,5)),'claude',1,table))==('No prices for these models',''))
check('a model without a price has no cost',[g['cost'] for g in panels.models(tally(('mystery-model',5,5)),'claude',1,table)]==[None])
four=panels.models(tally(('mystery-model',9,9),('claude-opus-5-5',1,1),('claude-sonnet-5-5',1,1),('claude-haiku-4-5',1,1)),'claude',1,table)
check('four models need no Other, priced ones first',[g['name'] for g in four]==['Opus 5.5','Sonnet 5.5','Haiku 4.5','mystery-model'],[g['name'] for g in four])
check('an empty period has no rows',panels.models(five,'codex',30,table)==[])
check('big totals read as billions',[panels.num(n) for n in (10_373_970_000,37_720_000,945_000,900)]==['10.37B','37.72M','945.0K','900'],[panels.num(n) for n in (10_373_970_000,37_720_000,945_000,900)])

# The panel itself, in the real app: cards open the details, periods switch, back returns. No real logs, no network.
from film import Film,app,real_sleep,real
import updates
asked=[]
def no_network(url,limit):asked.append(url);return json.dumps(lite).encode()
updates.fetch=no_network
film=Film(size=(560,240),ai=True,updates='Off',themeSync=False,claude=False,pet=False)
h=film.h;i=film.i;now=time.time()
home2=Path(tempfile.mkdtemp());os.environ['CODEX_HOME']=str(home2/'.codex')
write(home2/'.claude/projects/p/a.jsonl',[claude('n1','claude-opus-5-5',inp=2000,out=40000,read=900000),claude('n2','claude-sonnet-5-5',inp=10,out=3000),
    claude('n3','claude-opus-5-5',days=5,inp=1,out=1)])
write(home2/'.codex/sessions/r.jsonl',[turn('gpt-6.2-sol'),tokens(900,800,500,100)])
cache2=h.path.parent/'prices.json';cache2.write_text(json.dumps({'models':models}),encoding='utf-8')
h.ledger=ledger.Ledger(home2)
def settle(test,seconds=20):
    end=real[0]()+seconds
    while not test() and real[0]()<end:app.processEvents();real_sleep(.02)
    return test()
film.open('AI usage');h.next.pop('usage',None);h.read_panel()
check('the panel reads the logs and the prices',settle(lambda:h.book is not None and h.book.full),h.book)
check('the cards show today from the same reading',h.tokens==h.book.today() and h.tokens[0]==2000+40000+900000+10+3000,h.tokens)
check('prices come from the copy next to the settings',h.prices['models'].get('claude-opus-5-5',{}).get('input')==4e-06)
film.run(.8,False)
keys=lambda:{k for _,k in i.items}
check('each card opens its details',{'ai:claude','ai:codex'}<=keys(),sorted(keys()))
film.still(Path(os.environ.get('DRIFT_SHOTS',tempfile.gettempdir()))/'usage-cards.png')
film.tap('ai:claude',keep=False);film.run(.4,False)
check('Claude Code details open',i.aiTool=='claude' and {'ai:back','ai:1','ai:7','ai:30'}<=keys(),sorted(keys()))
check('today is the first period',h.o['aiPeriod']==1)
check('each model has a row',{'ai:row:claude-opus-5-5','ai:row:claude-sonnet-5-5'}<=keys(),sorted(keys()))
film.still(Path(os.environ.get('DRIFT_SHOTS',tempfile.gettempdir()))/'usage-claude-today.png')
film.seen=1;film.glide('ai:row:claude-opus-5-5',.3,keep=False);film.run(.3,False)
check('pointing at a row shows its split',i.hot=='ai:row:claude-opus-5-5',i.hot)
film.still(Path(os.environ.get('DRIFT_SHOTS',tempfile.gettempdir()))/'usage-claude-hover.png');film.glide((40,200),.2,keep=False)
film.tap('ai:7',keep=False);film.run(.3,False)
saved=json.loads(h.path.read_text('utf-8'))
check('the period is remembered',h.o['aiPeriod']==7 and saved.get('aiPeriod')==7,(h.o['aiPeriod'],saved.get('aiPeriod')))
check('7 days adds the older request',any(r.model=='claude-opus-5-5' and r.output==40001 for r in h.book.rows('claude',7)))
film.still(Path(os.environ.get('DRIFT_SHOTS',tempfile.gettempdir()))/'usage-claude-week.png')
film.tap('ai:back',keep=False);film.run(.3,False)
check('back returns to the cards',i.aiTool=='' and 'ai:claude' in keys())
film.tap('ai:codex',keep=False);film.run(.3,False)
check('Codex details open',i.aiTool=='codex' and 'ai:row:gpt-6.2-sol' in keys(),sorted(keys()))
film.still(Path(os.environ.get('DRIFT_SHOTS',tempfile.gettempdir()))/'usage-codex.png')
film.open('Home');film.open('AI usage');film.run(.2,False)
check('opening the panel again starts at the cards',i.aiTool=='')
check('nothing was downloaded while the prices were fresh',asked==[],asked)
cache2.unlink();h.next.pop('prices',None);h.read_panel()
check('old prices are fetched again',settle(lambda:cache2.exists()) and asked==[prices.SOURCE],asked)
h.read_panel();settle(lambda:False,.5)
check('and not again within the hour',asked==[prices.SOURCE],asked)
old=h.ledger
# Hold both jobs in the queue, revoke consent, then run their callbacks.
from unittest.mock import patch
jobs={}
cache2.unlink()
h.next.pop('prices',None);h.next.pop('usage',None)
with patch.object(h,'job',side_effect=lambda key,fn:jobs.update({key:fn})):
    h.read_panel()
    h.change('ai',False)
    check('queued reads and price requests are cancelled on opt-out',
          not jobs['usage']() and not jobs['prices']() and h.ledger is None and asked==[prices.SOURCE])
check('turning AI usage off forgets the reading',h.tokens is None and h.book is None)
check('and stops a reading under way',old is not None and old.stopped)
later=ledger.Ledger(home2);h.ledger=later;h.cleanup()
check('quitting stops a reading under way',later.stopped)

print('All AI usage checks passed.' if not bad else f'{len(bad)} failed')
sys.stdout.flush();os._exit(1 if bad else 0)
