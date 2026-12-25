"""Pages of the notch for the everyday tools: the Tools grid, devices, phone, teleprompter, AI limits and what is up next.

`k` holds the drawing helpers of the notch: text, buttons, rings and the colours of the current theme."""
from art import *
from core import *
from motion import smooth,clamp
import limits,tasks
try:import yearview   # The pages of the year. Drift also starts without them.
except Exception as ex:
    import report
    yearview=None;report.caught(ex,'yearview')
from PySide6.QtCore import QRectF,QPointF,Qt
views=('Tasks','Year','Tools','Devices','Phone','Prompter','AI usage')
# These stay open when the pointer leaves. A script keeps running until it is closed.
sticky=('Prompter','Phone')
def size(h,v):
    """Width and height of a page that depends on what it shows."""
    y=h.handy
    if v=='Tasks':n=len(h.o['tasks']);return 500,96+46*min(5,n)+(18 if n>5 else 6) if n else 232
    if v=='Year':return yearview.SIZE if yearview else (500,284)
    if v=='Prompter':return 540,206
    if v=='Phone':return 500,254
    if v=='Devices':n=len(y.gear);return 500,102+37*min(4,n) if n else 232
    if v=='AI usage':return 500,206+(60 if h.o['ai'] and any(y.limits.rows.values()) else 0)
def tools(h):
    """Key, icon, name and the small line under it."""
    s=h.studio;y=h.handy;o=h.o;sky=s.weather and s.weather['now'];bat=h.battery;low=min((a['level'] for a in y.gear if a['level'] is not None),default=None);meet=y.meet.next()
    used=[a['used'] for rows in y.limits.rows.values() for a in rows] if o['ai'] else []
    return [('Weather','Weather','Weather',s.degrees(sky['temperature_2m']) if sky else ''),('Calendar','Calendar','Calendar',clocktext(o,dt.datetime.fromtimestamp(meet['start']),False) if meet else dt.datetime.now().strftime('%d %b').lstrip('0')),('System','System','System',f'{h.stats[0]:.0f}% memory' if h.stats[2] else ''),('Battery','Battery','Battery',f'{bat.percent:.0f}%' if bat else 'Plugged in'),
        ('Keep awake','Awake','Keep awake',y.staying()),('Copy text','Scan text','Copy text',''),('Phone','Phone','Phone','Receiving' if y.phone.server else ''),('Prompter','Prompter','Prompter',''),
        ('Live video','Video','Live video','On' if h.live.source else ''),('Inbox','Mail','Inbox',f'{len(s.inbox)} new' if s.inbox else ''),('Alerts','Alerts','Alerts','' if o['alerts'] else 'Off'),('AI usage','AI usage','AI usage',f'{max(used):.0f}% used' if used else '' if o['ai'] else 'Off'),
        ('Companion','Paw','Companion','Level '+str(1+o['xp']//10)),('Output','Sound','Sound',f'{h.vol}%'),('Devices','Devices','Devices',f'{low}% lowest' if low is not None else ''),('Displays','Screen','Displays',f'{len(h.windows)} in use')]
def draw(i,p,v,w,ht,k):
    h=i.h;o=i.o;y=h.handy;fg,mut,acc,bg=k.fg,k.mut,k.acc,k.bg;txt=k.txt
    if v=='Tasks':todo(i,p,w,ht,k);return
    if v=='Year':year(i,p,w,ht,k);return
    if v=='Tools':
        for j,(key,ic,name,val) in enumerate(tools(h)):
            x=20+j%4*116;t=54+j//4*49;on=key=='Keep awake' and y.awake or key=='Phone' and y.phone.server
            k.tile(key,x,t,112,42,True,False,14)
            if on:rect(p,x,t,112,42,14,col(acc,.14))
            k.badge(x+8,t+8,26,ic)
            if val:txt(x+41,t+5,70,17,name,12,fg,True);txt(x+41,t+21,70,15,val,10,acc if on else mut,True)
            else:txt(x+41,t,70,42,name,12,fg,True)
    elif v=='Devices':
        if y.gear:txt(24,53,200,28,f"{len(y.gear)} connected",14,mut)
        k.btn('Bluetooth',366,53,110,28,'Bluetooth')
        if not y.gear:
            k.badge(w/2-23,100,46,'Devices');txt(22,158,456,24,'No devices connected',15,fg,True,True);txt(22,181,456,20,'Headphones, mice and keyboards show their battery here.',12,mut,False,True)
        for j,a in enumerate(y.gear[:4]):
            t=106+j*37;level=a['level'];c=acc if level is None or level>20 else '#ff7a6e'
            k.badge(24,t-13,26,a['kind'],c);txt(62,t-15,240,30,a['name'],13,fg,True)
            if level is None:k.right(300,t-15,176,30,'Connected',12,mut)
            else:k.bar(322,t-2.5,104,level/100,c);k.right(430,t-15,46,30,f'{level}%',12,fg,True)
            if j<min(4,len(y.gear))-1:rect(p,24,t+18,452,1,0,col(fg,.06))
    elif v=='Phone':phone(i,p,w,ht,k)
    elif v=='Prompter':prompter(i,p,w,ht,k)
    elif v=='AI usage':usage(i,p,w,ht,k)
def year(i,p,w,ht,k):
    if yearview:yearview.draw(i,p,w,ht,k);return
    today=dt.date.today();n=(dt.date(today.year,12,31)-today).days
    k.txt(22,96,w-44,44,'The last day' if not n else f"{n} {'day' if n==1 else 'days'} left",30,k.fg,False,True);k.txt(22,140,w-44,22,f"in {today.year}",13,k.mut,False,True)
    k.btn('year:open',w/2-84,184,168,32,'Open the day' if i.h.opens else 'Open your tasks',True)
def phone(i,p,w,ht,k):
    f=i.h.handy.phone;fg,mut,acc=k.fg,k.mut,k.acc;txt=k.txt
    if not f.server:
        k.badge(w/2-23,62,46,'Phone');txt(22,118,456,24,f.error or 'Send files from your phone',15,fg,True,True)
        txt(22,142,456,20,'Scan a code, pick photos or files, and they land in your Shelf.',12,mut,False,True);txt(22,160,456,20,'Phone and computer need the same Wi-Fi. No app and no account.',12,mut,False,True)
        k.btn('phone:start',w/2-74,196,148,34,'Try again' if f.error else 'Show the code',True);return
    # Phones read dark on white best, so the code keeps its own light card.
    side=176;rect(p,24,58,side,side,18,col('#ffffff'));n=len(f.grid);cell=(side-26)/n;p.save();p.setPen(Qt.NoPen);p.setBrush(col('#0b0b0e'));p.setRenderHint(QPainter.Antialiasing,False)
    for r,row in enumerate(f.grid):
        c=0
        while c<n:
            if not row[c]:c+=1;continue
            e=c
            while e<n and row[e]:e+=1
            p.drawRect(QRectF(37+c*cell,71+r*cell,(e-c)*cell,cell));c=e
    p.restore()
    txt(222,60,256,24,'Scan with your phone',17,fg,True)
    txt(222,86,256,18,'Use the camera, then pick your files.',12,mut);txt(222,104,256,18,'Both need to be on the same Wi-Fi.',12,mut)
    busy=f.part>=0;rect(p,222,136,8,8,4,col(acc,1 if f.status!='Waiting for your phone' else .45));txt(238,130,238,20,f.name if busy else f.status,12,fg,True)
    if busy:k.bar(222,158,210,f.part,acc,5);k.right(434,150,42,20,f'{round(100*f.part)}%',11,mut,True)
    else:
        for j,line in enumerate(('If the page does not open, allow Drift for','private networks in the Windows firewall.') if WIN else ('The code stops working when you press Stop.',)):txt(222,152+16*j,256,17,line,11,mut)
    k.btn('phone:link',222,202,96,30,'Copy link');k.btn('phone:stop',326,202,72,30,'Stop')
def prompter(i,p,w,ht,k):
    t=i.h.handy.prompter;o=i.o;fg,mut,acc=k.fg,k.mut,k.acc;pad=30;top=12;low=ht-54
    if not i.still:t.move()
    lines=t.wrap(w-2*pad);tall=t.tall
    if not lines:k.txt(pad,top,w-2*pad,low-top,'Press the pencil to add your text.',15,mut,False,True)
    p.save();p.setClipRect(QRectF(0,top-4,w,low-top+4),Qt.IntersectClip);p.setFont(font(o['promptSize'],True))
    first=max(0,int(t.at//tall)-1)
    for j in range(first,min(len(lines),first+12)):
        y=top+j*tall-t.at
        if y>low:break
        # A line fades as it leaves at the top and grows clear as it arrives from below.
        a=smooth((y-top+tall*.8)/(tall*.8))*smooth((low-y-tall)/(tall*1.5)+.12)
        if a>0 and lines[j]:p.setPen(col(fg,a));p.drawText(QRectF(pad,y,w-2*pad+20,tall),Qt.AlignVCenter|Qt.AlignLeft|Qt.TextDontClip,lines[j])
    p.restore()
    full=t.full();rect(p,pad,low+4,w-2*pad,2,1,col(fg,.1))
    if full:rect(p,pad,low+4,max(2,(w-2*pad)*clamp(t.at/full)),2,1,col(acc))
    y=ht-25;k.circle('prompt:play',w/2,y,17,'Pause' if t.playing else 'Media')
    k.ib('prompt:restart',pad+13,y,'Restart',16,mut);k.ib('prompt:smaller',pad+52,y,'Minus',13,mut,n=12);k.txt(pad+66,y-12,48,24,f"Size {o['promptSize']}",11,mut,True,True);k.ib('prompt:larger',pad+128,y,'Add',13,mut,n=12)
    x=w-pad;k.ib('prompt:close',x-13,y,'Close',15,mut);k.ib('prompt:edit',x-48,y,'Edit',16,mut)
    k.ib('prompt:faster',x-86,y,'Add',13,mut,n=12);k.txt(x-166,y-12,66,24,f"Speed {o['promptRate']}",11,mut,True,True);k.ib('prompt:slower',x-180,y,'Minus',13,mut,n=12)
    if t.playing and not i.still:i.keep(.15)
TOOLS=(('claude','Claude Code','Claude'),('codex','Codex','Codex'))
PERIODS=((1,'Today'),(7,'7 days'),(30,'30 days'))
def usage(i,p,w,ht,k):
    if i.aiTool:return detail(i,p,w,ht,k)
    h=i.h;o=i.o;fg,mut,acc,bg=k.fg,k.mut,k.acc,k.bg;txt=k.txt;rows=h.handy.limits.rows;now=time.time();tall=ht-114
    txt(24,54,300,24,'Tokens today',16,fg,True);k.right(220,54,256,24,'From logs on this computer',12,mut)
    for j,(tool,name,key) in enumerate(TOOLS):
        x=24+j*230;hot='ai:'+tool;k.hit(hot,x,90,222,tall)
        rect(p,x,90,222,tall,18,col(fg,.06+.05*k.warm(hot)));txt(x+18,100,150,22,name,12,mut,True)
        k.right(x+120,100,80,22,'By model',11,mix(mut,fg,k.warm(hot)));icon(p,x+208,111,'Forward',col(mix(mut,fg,k.warm(hot))),12)
        txt(x+18,122,190,40,num(h.tokens[j]) if h.tokens is not None else 'Reading…',29 if h.tokens is not None else 18,fg,True)
        if not any(rows.values()):continue
        for n,a in enumerate(rows.get(key) or []):
            y=170+n*33;c='#ff7a6e' if a['used']>=90 else '#ffc46b' if a['used']>=75 else acc
            txt(x+18,y,60,16,a['name'],11,fg,True);note=limits.left(a['reset'],now,o)
            if now-a['seen']>5400 and not note:note='older than '+limits_age(now-a['seen'])
            k.right(x+70,y,134,16,note,10,mut);k.bar(x+18,y+19,150,a['used']/100,c,4);k.right(x+164,y+12,40,17,f"{a['used']:.0f}%",11,fg,True)
        if not rows.get(key):txt(x+18,174,190,16,'Limits not known yet',11,mut);txt(x+18,190,190,16,'Settings, Notifications' if key=='Claude' else 'They come with the next run',11,mut)
def models(book,tool,days,table):
    """The rows of the detail view: up to four models, most costly first. More than four: the top three and Other."""
    import prices
    out=[dict(model=r.model,name=prices.name(r.model),tokens=r.tokens,cost=prices.cost(r.model,r,table),row=r) for r in book.rows(tool,days) if r.tokens]
    for m in out:m['unpriced']=int(m['cost'] is None)
    out.sort(key=lambda m:(m['cost'] is None,-(m['cost'] or 0),-m['tokens']))
    if len(out)>4:
        rest=out[3:];costs=[m['cost'] for m in rest if m['cost'] is not None];row=type(rest[0]['row'])('other')
        for m in rest:
            for b,v in m['row'].parts.items():row.add(b,v)
        out=out[:3]+[dict(model='other',name='Other',tokens=sum(m['tokens'] for m in rest),cost=sum(costs) if costs else None,row=row,
                          unpriced=sum(m['unpriced'] for m in rest))]
    return out
def summary(rows):
    """The line over the rows: the estimate, and how many models it leaves out."""
    known=[m['cost'] for m in rows if m['cost'] is not None];missing=sum(m['unpriced'] for m in rows)
    if not known:return 'No prices for these models',''
    return '≈ '+money(sum(known))+' at API prices',('' if not missing else f'{missing} model has no price' if missing==1 else f'{missing} models have no price')
def money(c):return 'no price' if c is None else '<$0.01' if 0<c<.005 else f'${c:,.2f}' if c<1000 else f'${c:,.0f}'
def detail(i,p,w,ht,k):
    """One tool's tokens and their worth at API prices, by model, over a chosen period."""
    h=i.h;o=i.o;fg,mut,acc=k.fg,k.mut,k.acc;txt=k.txt
    tool,name=next((a,b) for a,b,_ in TOOLS if a==i.aiTool);days=o.get('aiPeriod') if o.get('aiPeriod') in (1,7,30) else 1
    k.ib('ai:back',36,66,'Back',15,n=13);txt(56,54,170,24,name,16,fg,True)
    x=476
    for n,label in reversed(PERIODS):
        a=k.wide(label,12,True)+22;x-=a;k.btn(f'ai:{n}',x,53,a,26,label,days==n);x-=6
    book=h.book
    if book is None or (days>1 and not book.full):
        txt(24,92,452,60,'Reading the logs on this computer…',13,mut,False,True);return
    rows=models(book,tool,days,h.prices)
    if not rows:
        txt(24,92,452,60,f'No {name} use '+('today' if days==1 else f'in the last {days} days'),13,mut,False,True);return
    total=sum(m['tokens'] for m in rows);lead,note=summary(rows);a=k.wide(lead,13,True)
    txt(24,86,a+4,20,lead,13,fg,True);k.right(300,86,176,20,num(total)+' tokens',12,mut)
    if note:txt(a+36,86,296-a-36,20,note,11,mut)
    for j,m in enumerate(rows):
        y=110+j*23;key='ai:row:'+m['model'];k.hit(key,16,y,468,23);over=k.warm(key)
        if over>.02:rect(p,16,y,468,23,8,col(fg,.06*over))
        txt(24,y,112,23,m['name'],12,fg,True)
        r=m['row']
        if over>.5:
            split=f"In {num(r.input)}   Out {num(r.output)}   Write {num(r.write)}   Read {num(r.read)}"
            txt(140,y,262,23,split,10 if k.wide(split,10)<=262 else 9,mut)
        else:
            k.bar(140,y+9,170,m['tokens']/total if total else 0,acc,5);k.right(316,y,70,23,num(m['tokens']),12,fg)
        k.right(392,y,84,23,money(m['cost']),12,fg if m['cost'] is not None else mut,m['cost'] is not None)
def limits_age(s):return f'{round(s/3600)} h' if s<86400 else f'{round(s/86400)} days'
def num(n):return f'{n/1e9:.2f}B' if n>=1e9 else f'{n/1e6:.2f}M' if n>999999 else f'{n/1e3:.1f}K' if n>999 else str(n)
def todo(i,p,w,ht,k):
    """Tasks: late ones first, then by date. The buttons of a row show under the pointer."""
    h=i.h;o=i.o;rows=o['tasks'];now=dt.datetime.now();fg,mut,acc,bg=k.fg,k.mut,k.acc,k.bg;txt=k.txt;say=lambda t:clocktext(o,t,False)
    done,there=tasks.tally(rows,now);ready=sum(bool(a[2]) for a in rows);i.pages=max(1,math.ceil(len(rows)/5));i.page=min(i.page,i.pages-1)
    txt(24,53,240,28,f'{done} of {there} done today' if there else f"{len(rows)-ready} task{'s' if len(rows)-ready!=1 else ''}" if rows else '',14,mut)
    k.btn('New',380,53,96,28,'New task',True)
    if ready:k.btn('Clear done',282,53,92,28)
    if not rows:
        k.badge(w/2-23,100,46,'Tasks');txt(22,158,456,24,'Nothing to do',15,fg,True,True);txt(22,181,456,20,'Type “Gym every monday at 7am” and Drift reminds you.',12,mut,False,True);return
    for j,n in enumerate(tasks.order(rows,now)[i.page*5:i.page*5+5]):
        row=rows[n];x=tasks.info(row);y=92+46*j;id=tasks.ident(row);key=lambda act:f'row:{act}:Tasks:{id}';tick=tasks.ticked(row,now);left,kind=tasks.left(row,now,say);line=tasks.line(row,now,say);near=i.hot in [key(a) for a in ('edit','focus','remove')]
        tone={'late':'#ff8a80','soon':'#ffc46b','today':fg}.get(kind,mut) if not tick else mut
        k.tile(key('edit'),54,y+2,426,41,False,r=11);k.ib(key('done'),36,y+23,'Done' if tick else 'Todo',19,acc if tick else tone if kind in ('late','soon') else mut,n=14)
        room=(296 if near else 372-(k.wide(left,12,True) if left else -40));txt(62,y+(5 if line else 13),room,19,row[0],13,mut if tick else fg,not tick)
        if line:
            if x['repeat'] and not (kind=='late' and not tick):icon(p,68,y+31,'Repeat',col(mut),12)
            txt(79 if x['repeat'] and not (kind=='late' and not tick) else 62,y+23,300,16,line,11,mut)
        if near:
            for at,act,ic in ((408,'focus','Timer'),(434,'edit','Edit'),(460,'remove','Close')):k.ib(key(act),at,y+22,ic,15,mut,n=13)
        else:
            for at,act in ((408,'focus'),(460,'remove')):k.hit(key(act),at-13,y+9,26,26)
            secs=row[1]-now.timestamp();bar=not tick and x['deadline'] and 0<secs<=3600
            k.right(330,y+(8 if bar else 13),144,18,left,12,tone,kind in ('late','soon','today') and not tick)
            if bar:k.bar(384,y+30,90,secs/3600,tone,3)
        if j<4 and i.page*5+j<len(rows)-1:rect(p,24,y+45,452,1,0,col(fg,.06))
    if i.pages>1:
        for j in range(min(9,i.pages)):rect(p,w/2-min(9,i.pages)*5+j*10,ht-13,5,5,2.5,col(fg if j==i.page else mut,1 if j==i.page else .35))
def upnext(i,p,w,ht,k):
    """Meetings and task reminders of the next hours, in order."""
    h=i.h;o=i.o;m=h.handy.meet;now=time.time();fg,mut,acc=k.fg,k.mut,k.acc;txt=k.txt
    rows=[(a[1],a[0],'','',0) for a in o['tasks'] if a[1]>now and not a[2]]+[(a['start'],a['title'],a['link'],a['room'],a['end']) for a in m.rows if a['end']>now]
    rows=sorted(rows)[:3];k.ib('Meetings',464,67,'Meeting',16,acc if m.urls else mut,n=13)
    for j,(at,title,link,room,end) in enumerate(rows):
        y=90+j*44;when=dt.datetime.fromtimestamp(at);soon=link and at-now<900
        rect(p,316,y+2,3,32,1.5,col(acc));txt(328,y,96 if soon else 148,18,title,13,fg,True)
        day='' if when.date()==dt.date.today() else when.strftime('%a ')
        txt(328,y+18,96 if soon else 148,17,('Now' if at<=now<end else day+clocktext(o,when,False))+(f'  ·  {room}' if room and not soon else ''),11,mut)
        if soon:k.btn(f'join:{round(at)}{title}',428,y+4,50,28,'Join',True)
    if not rows:txt(316,88,160,20,'Nothing planned' if m.urls else 'No reminders set',12,mut)
    k.btn('New reminder',316,96+len(rows)*44+(24 if not rows else 0),124,28)
