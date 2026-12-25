"""Themes. A pack is a folder with theme.json and perhaps a few pictures, never code.

A year has 52 weeks and every week has a theme: colours, trim under the notch, things that fall, an outfit
that fits every character, one toy to play with and sometimes a guest. Festivals with moving dates carry a
table of their days. Rain and night are thin layers on top. Packs ship with the app or come from the 'themes'
folder of the project's GitHub repository, which Drift checks on a timer."""
from art import *
from motion import *
from core import *
import art,updates,re,random,hashlib,io,zipfile,shutil
import character_library,community_sprites
from PySide6.QtGui import QPixmap,QImageReader,QRadialGradient
from kinds import PARTS
from plays import TOYS
from PySide6.QtCore import QObject,QTimer,Signal as Event
from PySide6.QtSvg import QSvgRenderer
CAST=next((a for a in (Path(__file__).resolve().parent/'characters',Path(__file__).resolve().parent.parent/'characters') if a.is_dir()),Path('characters'))
HERE=next((a for a in (Path(__file__).resolve().parent/'themes',Path(__file__).resolve().parent.parent/'themes') if a.is_dir()),Path('themes'))
KIND={'.json','.png','.svg','.webp','.jpg','.txt','.md'}
tone=lambda v,other:v if isinstance(v,str) and re.fullmatch(r'#[0-9a-fA-F]{6}',v) else other
def amount(v,low,high,other):
    try:return max(low,min(high,float(v)))
    except (TypeError,ValueError):return other
def pair(v,low,high,other):
    try:a,b=sorted((amount(v[0],low,high,other[0]),amount(v[1],low,high,other[1])));return a,b
    except (TypeError,IndexError,KeyError):return other
def tones(v,other):return [c for c in (v if isinstance(v,list) else [])[:12] if tone(c,'')] or other
def day(v):
    m=re.fullmatch(r'(\d\d)-(\d\d)',str(v or ''));return (int(m[1]),int(m[2])) if m and 1<=int(m[1])<=12 and 1<=int(m[2])<=31 else None
def sprite(v):
    """Pixel rows with their own colours."""
    if not isinstance(v,dict) or not isinstance(v.get('rows'),list):return None
    return dict(rows=[str(r)[:40] for r in v['rows'][:40]],colors={str(k)[:1]:tone(c,'#ffffff') for k,c in dict(v.get('colors') or {}).items()},x=int(amount(v.get('x'),-12,24,0)),y=int(amount(v.get('y'),-16,20,0)))
def clothes(v):return {k:a for k in PARTS if (a:=sprite((v or {}).get(k)))}
def isoday(v):
    try:return dt.date.fromisoformat(str(v))
    except ValueError:return None
class Pack:
    """Everything read from theme.json is checked, so a bad file can look wrong but not do harm."""
    def __init__(self,folder,built=False):
        d=json.loads((folder/'theme.json').read_text('utf-8-sig'));self.folder=folder;self.built=built
        self.id=str(d['id']);self.version=int(d['version'])
        if not re.fullmatch(r'[a-z0-9-]{1,40}',self.id):raise ValueError('Bad theme id')
        self.name=str(d.get('name') or self.id)[:40];self.about=str(d.get('about') or '')[:120];self.start,self.end=day(d.get('from')),day(d.get('to'));self.span=None
        self.week=int(amount(d.get('week'),0,52,0));self.on=day(d.get('on'));self.when=d.get('when') if d.get('when') in ('rain','night') else ''
        self.dates={a.year:a for a in map(isoday,(d.get('dates') or [])[:60]) if a};self.regions=[str(r)[:2].upper() for r in (d.get('regions') or [])[:80]];self.hourly=bool(d.get('hourly'))
        sub=lambda k:d[k] if isinstance(d.get(k),dict) else {}
        self.art={str(k)[:24]:a for k,v in list(sub('art').items())[:24] if (a:=sprite(v))}
        c=sub('colors');self.colors=(tone(c.get('back'),'#050506'),tone(c.get('text'),'#f7f7fa'),tone(c.get('muted'),'#a1a1ab'),tone(c.get('accent'),'#85e6ca')) if c else None
        self.glow=tone(c.get('glow'),'');self.outfit=clothes(sub('outfit'));self.stars=int(amount(d.get('stars'),0,60,0))
        t=sub('toy');self.toy=None
        if t.get('do') in TOYS:
            self.toy={k:bool(t[k]) for k in ('spin','wear','aurora','beads','flat','low','mix') if k in t};self.toy.update({k:str(t[k])[:24] for k in ('do','item','with','way') if k in t});self.toy.update({k:tones(t[k],['#ffffff']) for k in ('colors','trail') if k in t});self.toy.setdefault('item','ball')
            if self.toy['do']=='mug' and 'item' in self.toy:self.toy.setdefault('with',self.toy['item'])   # it needs something to land in
            if 'count' in t:self.toy['count']=int(amount(t['count'],1,16,5))
            if 'size' in t:self.toy['size']=amount(t['size'],.4,4,1)
            if 'water' in t:self.toy['water']=tone(t['water'],'#6cc4ff')
            if self.toy.get('way') not in ('up','down','across','sky','dock','wave'):self.toy.pop('way',None)
        g=d.get('guest');self.guests=[str(a)[:40] for a in (g if isinstance(g,list) else [g] if g else [])[:4]]
        g=sub('hang');self.hang=dict(shape=str(g.get('shape','bulb')),colors=tones(g.get('colors'),['#ffffff']),gap=amount(g.get('gap'),16,80,30),length=amount(g.get('length'),0,16,5),size=amount(g.get('size'),3,14,7),cable=tone(g.get('cable'),'#444a48'),twinkle=bool(g.get('twinkle',True)),pictures=[a for a in map(self.picture,(g.get('images') or [g.get('image')])[:6]) if a]) if g else None
        f=sub('fall');self.fall=dict(pictures=[a for a in map(self.picture,(f.get('images') or [])[:6]) if a],colors=tones(f.get('colors'),['#ffffff']),count=int(amount(f.get('count'),0,60,20)),size=pair(f.get('size'),1,28,(5,11)),speed=pair(f.get('speed'),4,240,(14,30)),sway=amount(f.get('sway'),0,40,9),spin=amount(f.get('spin'),0,360,30),alpha=amount(f.get('alpha'),0,1,.5),streak=bool(f.get('streak'))) if f else None
        b=sub('burst');self.burst=dict(colors=tones(b.get('colors'),['#ffffff']),count=int(amount(b.get('count'),0,140,60))) if b else None
        self.moments=[dict(on=day(m.get('on')),at=str(m.get('at') or '00:00')[:5],title=str(m.get('title') or '')[:60],body=str(m.get('body') or '')[:160],burst=bool(m.get('burst'))) for m in (d.get('moments') or [])[:12] if isinstance(m,dict) and (m.get('on')=='day' or day(m.get('on'))) and m.get('title')]
        if self.colors:themes['season:'+self.id]=self.colors
    @property
    def cover(self):
        """The picture that stands for the theme."""
        if not hasattr(self,'_cover'):
            g=self.hang and self.hang['pictures'];f=self.fall and self.fall['pictures'];self._cover=g[0] if g else self.picture(self.toy['item']) if self.toy and self.toy['item'] in self.art else f[0] if f else None
        return self._cover
    @property
    def guest(self):return random.choice(self.guests) if self.guests else ''
    def festival(self,year):
        """The day it is all about, if there is one."""
        if self.dates:return self.dates.get(year)
        return dt.date(year,*self.on) if self.on else None
    def picture(self,name):
        """A picture from the pack's own art or folder, small enough to draw every frame."""
        if name in self.art:
            a=self.art[name];w,h=max(map(len,a['rows'])),len(a['rows']);z=96/max(w,h);pm=QPixmap(96,96);pm.fill(Qt.transparent);p=QPainter(pm);x0,y0=(96-w*z)/2,(96-h*z)/2
            for y,row in enumerate(a['rows']):
                for x,k in enumerate(row):
                    if k in a['colors']:
                        l,t=round(x0+x*z),round(y0+y*z);p.fillRect(l,t,round(x0+(x+1)*z)-l,round(y0+(y+1)*z)-t,QColor(a['colors'][k]))
            p.end();return pm
        if not isinstance(name,str) or not re.fullmatch(r'[\w-]+\.(png|svg|webp|jpg)',name):return None
        path=self.folder/name
        if not path.is_file() or path.stat().st_size>2_000_000:return None
        pm=QPixmap(96,96);pm.fill(Qt.transparent);p=QPainter(pm);p.setRenderHint(QPainter.Antialiasing);p.setRenderHint(QPainter.SmoothPixmapTransform)
        if path.suffix=='.svg':
            r=QSvgRenderer(str(path));ok=r.isValid()
            if ok:r.setAspectRatioMode(Qt.KeepAspectRatio);r.render(p,QRectF(0,0,96,96))
        else:
            reader=QImageReader(str(path));size=reader.size();ok=size.isValid() and size.width()<=2048 and size.height()<=2048
            if ok:
                im=reader.read().scaled(96,96,Qt.KeepAspectRatio,Qt.SmoothTransformation);p.drawImage((96-im.width())//2,(96-im.height())//2,im)
        p.end();return pm if ok else None
    def due(self,day):
        """Inside its own fixed dates. A range may run over New Year."""
        if not self.start or not self.end:return False
        t=(day.month,day.day);return self.start<=t<=self.end if self.start<=self.end else t>=self.start or t<=self.end
WEEK=lambda d:min(51,(d.timetuple().tm_yday-1)//7)
def plan(packs,year,home=''):
    """Give every week of a year its theme.

    Festivals go to the week of their day first. Where two want the same week, the one celebrated in the
    region of the user stays and the other moves next door. The quiet weeks keep their order and shuffle along
    to fill what is left, so each stays close to its season. If there is one too many, the one that helps most sits out."""
    slots=[None]*52;free=lambda w:0<=w<52 and slots[w] is None;rows=[a for a in packs if a.week and not a.when];fest=[(a,a.festival(year)) for a in rows];rest=[a for a,d in fest if not d]
    for a,d in sorted(((a,d) for a,d in fest if d),key=lambda r:(-(home in r[0].regions),bool(r[0].dates)==False,r[0].week)):
        w=WEEK(d);w=next((w+n for n in (0,-1,1,-2,2,-3,3) if free(w+n)),None)
        if w is None:rest.append(a)
        else:slots[w]=a
    rest.sort(key=lambda a:(a.week,a.id));gaps=[w for w in range(52) if slots[w] is None]
    cost=lambda rows:sum(abs(w-a.week+1)**2 for w,a in zip(gaps,rows))
    while len(rest)>len(gaps):n=min(range(len(rest)),key=lambda n:cost(rest[:n]+rest[n+1:])+9*bool(rest[n].regions));rest.pop(n)
    while len(gaps)>len(rest):gaps.pop(min(range(len(gaps)),key=lambda n:sum(abs(w-a.week+1)**2 for w,a in zip(gaps[:n]+gaps[n+1:],rest))))
    for w,a in zip(gaps,rest):slots[w]=a
    one=dt.date(year,1,1);return [(one+dt.timedelta(7*w),one+dt.timedelta(7*w+6) if w<51 else dt.date(year,12,31),a) for w,a in enumerate(slots)]
class Packs(QObject):
    changed=Event()
    library_changed=Event()
    def __init__(self,hub):
        super().__init__(hub);self.h=hub;self.o=hub.o;self.folder=hub.path.parent/'themes';self.actors=hub.path.parent/'characters';self.cast={};self.now=self.layer=None;self.all={};self.status='';self.plans={};self.trial=None;self.trialend=0;self.hour=-1
        self.wardrobe={str(a['id']):(str(a['name']),clothes(a['outfit'])) for a in json.loads((Path(__file__).resolve().parent/'wardrobe.json').read_text('utf8'))};self.load();self.refresh(True)
        self.library={};self.library_status='';self.library_job='';self.sprite_status=''
        # Downloads wait their turn; the last character picked is the one put on when its download lands.
        self.queue=[];self.urgent=set();self.installing=None;self.wanted=None;self.catalogue_checked=False
        try:self.library=character_library.catalog((CAST/'catalogue.json').read_bytes())
        except (OSError,ValueError):pass
        self.starters=[]
        try:self.starters=[key for key in json.loads((CAST/'starter.json').read_bytes()) if key in self.cast]
        except (OSError,ValueError,TypeError):pass
        self.migrate_pixel_variants()
        self.restore=self.upgrade_pick()
    def upgrade_pick(self):
        """Drift 1.3.0 had the originals built in as realistic. Someone upgrading from it gets that look back."""
        key=self.o.get('character')
        if self.o.get('version')!='1.3.0' or key not in self.starters:return None
        if (self.o.get('looks') or {}).get(key)=='pixel' or self.library.get(key,{}).get('look')!='real':return None
        return key
    def load(self):
        self.all={};self.plans={}
        self.load_cast()
        for root,built in ((HERE,True),(self.folder,False)):
            for f in sorted(root.glob('*/theme.json')) if root.is_dir() else []:
                try:a=Pack(f.parent,built)
                except (OSError,ValueError,KeyError,TypeError):continue
                if a.id not in self.all or a.version>=self.all[a.id].version:self.all[a.id]=a
    def load_cast(self,changed_key=None):
        # A queued download changes one folder. Reuse the other actors so that
        # installing a crew does not reload every existing animation each time.
        before=self.cast
        self.cast={}
        from cast import Character
        for root,built in ((CAST,True),(self.actors,False)):
            for f in sorted(root.glob('*/character.json')) if root.is_dir() else []:
                if character_library.retired(f.parent.name):continue
                existing=before.get(f.parent.name)
                if (changed_key and f.parent.name!=changed_key and existing is not None
                        and existing.folder==f.parent):
                    self.cast[existing.id]=existing
                    continue
                try:a=Character(f.parent,built)
                except (OSError,ValueError,KeyError,TypeError):continue
                if character_library.retired(a.id):continue
                if a.id not in self.cast or a.version>=self.cast[a.id].version:self.cast[a.id]=a
        if self.mend_choices():self.h.save()   # Once: the next start finds the new choice.
        for actor in self.cast.values():
            members=self.castmates(actor)
            if not any(a.id==actor.partner for a in members):
                actor.partner=members[0].id if members else ''
        self.apply_looks()
    def mend_choices(self):
        """A saved character that has left Drift makes way for one that is here, and so does the small pet that once took the place of a character. True when something changed."""
        o=self.o;pet=o.get('character')=='None' and o.get('pet') and not o.get('companionWas');gone=bool(pet or character_library.retired(o.get('character')))
        if gone:o['character']='moko' if 'moko' in self.cast else 'None'
        return gone
    def apply_looks(self):
        """Each character wears its chosen look: realistic when downloaded, unless Pixel was picked."""
        looks=self.o.get('looks') or {}
        for actor in self.cast.values():
            actor.parts=None if looks.get(actor.id)=='pixel' else actor.rendered
    def migrate_pixel_variants(self):
        """Fold the 1.3.0 pixel alternates (moko-pixel and so on) into their original's Pixel look."""
        changed=False;root=self.actors.resolve()
        for key in self.starters or [a for a in self.cast if (CAST/a).is_dir()]:
            folder=self.actors/(key+'-pixel')
            if folder.is_dir() and not folder.is_symlink() and folder.resolve().parent==root:
                shutil.rmtree(folder,ignore_errors=True);changed=True
            if self.o['character']==key+'-pixel':
                self.o['character']=key;self.o['looks']={**(self.o.get('looks') or {}),key:'pixel'};changed=True
        if changed:
            self.load_cast();self.h.save()
    def castmates(self,look):
        if look.guest:
            return []
        return sorted((a for a in self.cast.values()
                       if a.id!=look.id and a.collection==look.collection and not a.guest),
                      key=lambda a:a.name)
    @property
    def home(self):
        """Two letters of the country whose festivals come first."""
        k=self.o['region']
        if len(k)==2:return k
        from PySide6.QtCore import QLocale
        return QLocale.territoryToCode(QLocale.system().territory())
    def year(self,y):
        key=(y,self.home)
        if key not in self.plans:self.plans[key]=plan(list(self.all.values()),*key)
        return self.plans[key]
    def single(self,y):
        """Festivals that lost their week to another one. They still get their own day."""
        key=(y,self.home,'day')
        if key not in self.plans:
            rows=self.year(y);own={d:a for a in sorted(self.all.values(),key=lambda a:(self.home in a.regions,bool(a.dates))) if a.week and not a.when and (d:=a.festival(y))}
            self.plans[key]={d:a for d,a in own.items() if not any(b is a and l<=d<=r for l,r,b in rows)}
        return self.plans[key]
    def week(self,day):
        """Theme of a day in automatic mode, with its first and last day."""
        for a in self.all.values():
            if a.due(day) and not a.when:
                # A festival of the user's own region goes before fixed dates from elsewhere.
                b=next((b for b in self.all.values() if b.dates and self.home in b.regions and self.home not in a.regions and b.festival(day.year)==day),None)
                if b:return day,day,b
                y=day.year-(a.start>a.end and (day.month,day.day)<=a.end);return dt.date(y,*a.start),dt.date(y+(a.start>a.end),*a.end),a
        single=self.single(day.year)
        if day in single:return day,day,single[day]
        l,r,a=self.year(day.year)[WEEK(day)]
        for d in single:
            if day<d<=r:r=d-dt.timedelta(1)
            if l<=d<day:l=d+dt.timedelta(1)
        for b in self.all.values():
            # A theme with fixed dates cuts the week short.
            if b.start and not b.when and b.start<=b.end:
                s,e=dt.date(day.year,*b.start),dt.date(day.year,*b.end)
                if day<s<=r:r=s-dt.timedelta(1)
                if l<=e<day:l=e+dt.timedelta(1)
        return l,r,a
    def pick(self,now):
        k=self.o['season']
        if self.trial and time.time()<self.trialend:return self.trial
        self.trial=None
        if k=='Off':return None
        if k in self.all:return self.all[k]
        l,r,a=self.week(now.date())
        if a:a.span=(l,r)
        return a if a and self.o['seasonSkip']!=self.stamp(a) else None
    def over(self,now):
        """Rain or night on top of the theme, in automatic mode only."""
        o=self.o;sky=getattr(self.h,'studio',None) and self.h.studio.weather;sky=sky and sky['now']
        if o['season']!='Automatic' or self.trial:return None
        if o['rainlook'] and sky and acts.sky(sky['weather_code'])=='rain':return next((a for a in self.all.values() if a.when=='rain'),None)
        dark=not sky['is_day'] if sky else not 6<=now.hour<19
        return next((a for a in self.all.values() if a.when=='night'),None) if o['nightlook'] and dark else None
    def days(self,a,day):
        """First and last day of a theme in the year of a day. Where a festival takes its place, the days of the nearest year."""
        if a.start and a.end:return dt.date(day.year,*a.start),dt.date(day.year+(a.start>a.end),*a.end)
        for y in (day.year,day.year+1,day.year-1,day.year+2):
            for l,r,b in self.year(y):
                if b is a:return l.replace(year=l.year-y+day.year),r.replace(year=r.year-y+day.year)
        return None,None
    @staticmethod
    def stamp(a):return f'{a.id}-{a.span[0].year if a.span else 0}'
    @property
    def outfit(self):
        """What the pet and the characters wear."""
        k=self.o['outfit']
        if k=='None':return None
        if k in self.wardrobe:return self.wardrobe[k][1]
        if k in self.all:return self.all[k].outfit
        a={**(self.now.outfit if self.now else {}),**(self.layer.outfit if self.layer else {})};return a or None
    def preview(self,pack,seconds=40):
        """Try a theme on for a moment. Nothing is saved."""
        self.trial=pack;self.trialend=time.time()+seconds if pack else 0;self.refresh(True)
        if pack:QTimer.singleShot(int(seconds*1000)+60,lambda:self.refresh(True))
        s=self.h.cast.stage if hasattr(self.h,'cast') else None
        if pack and s and s.hero.mode=='rope':s.clear();s.next=s.clock+1.2;s.begin(s.life());s.perform('theme') if pack.toy else None
        if pack and s and pack.guests:self.h.cast.invite(pack.guest)
    def refresh(self,quiet=False):
        now=dt.datetime.now();new=self.pick(now);layer=self.over(now) if new or self.o['season']=='Automatic' else None;o=self.o
        if new is not self.now or layer is not self.layer:
            swap=new is not self.now;self.now=new;self.layer=layer
            for i in self.h.windows.values():
                i.deco.dress(new,layer)
                if swap and o['motion'] and i.isVisible():i.deco.shake(5)
                i.refresh()
            self.changed.emit()
        if not new or quiet or self.trial:return
        if o['season']=='Automatic' and o['seasonSeen']!=self.stamp(new) and (new.on or new.dates or new.start) and hasattr(self.h,'updater'):
            mark=o['seasonSeen']=self.stamp(new);self.h.save()
            def answer(choice):
                if choice=='plain':o['seasonSkip']=mark;self.refresh();self.h.save()
                elif choice=='open':self.h.settings('Appearance')
            self.h.updater.say('note',f'{new.name}',(new.about or 'Your notch is dressed up.')+f" Until {new.span[1]:%A, %d %B}.".replace(' 0',' '),12,(('plain','Skip it'),('open','All themes')),answer,'Gift')
        fest=new.festival(now.year)
        for m in new.moments:
            on=(fest.month,fest.day) if m['on'] is None and fest else m['on'];key=f"{new.id}-{now:%Y}-{m['at']}-{m['title'][:12]}"
            if on==(now.month,now.day) and now.strftime('%H:%M')>=m['at'] and o['moment']!=key and hasattr(self.h,'updater'):
                o['moment']=key;self.h.save();self.h.updater.say('note',m['title'],m['body'],20,icon='Gift')
                if m['burst'] and not self.h.full:self.celebrate()
                break
        if new.hourly and now.minute==0 and o['adventure']!='Never' and self.hour!=now.hour and hasattr(self.h,'cast') and self.h.cast.stage and not self.h.calm():self.hour=now.hour;self.h.cast.stage.perform('theme')
    def celebrate(self):
        for i in self.h.windows.values():
            if i.isVisible():i.deco.celebrate()
    # downloads
    def sync(self,repo):
        have={k:a.version for k,a in self.all.items()}
        self.h.job('packs',lambda:gather(repo,have,self.folder))
    def synced(self,got,err):
        self.status='Themes could not be checked' if err else ''
        if got:self.load();self.now=None if self.now and self.now.id in got else self.now;self.refresh()
        self.changed.emit()
    def more_characters(self):
        return sorted((row for key,row in self.library.items()
                       if key not in self.cast or self.cast[key].version<row['version']),
                      key=lambda row:row['name'])
    def refresh_library(self):
        if self.library_job:return
        self.library_job='character-catalog'
        self.library_status='Checking GitHub for characters…'
        self.library_changed.emit()
        self.h.job(self.library_job,lambda:character_library.refresh(updates.channel()[1]))
    def entries(self):
        """One catalogue entry per character: built in, downloaded, imported or offered for download."""
        out=[];looks=self.o.get('looks') or {}
        for key in set(self.cast)|set(self.library):
            row,actor=self.library.get(key),self.cast.get(key)
            builtin=(CAST/key/'character.json').is_file()
            if row:kinds=('pixel','real') if row['look']=='real' and builtin else (row['look'],)
            else:kinds=('real',) if actor.rendered else ('pixel',)
            have=set()
            if actor is not None:
                if actor.rendered is not None:have.add('real')
                if builtin or actor.rendered is None:have.add('pixel')
            # The chosen look when it is on the PC, else the best look on the PC, else what a download brings.
            look=looks.get(key) if looks.get(key) in have else 'real' if 'real' in have else next((k for k in kinds if k in have),kinds[-1])
            if look not in kinds:look=kinds[-1]
            outdated=bool(row and actor is not None and (self.actors/key/'character.json').is_file() and actor.version<row['version'])
            state=('working' if key==self.installing or key in self.queue else 'update' if outdated
                   else 'ready' if look in have else 'download')
            collection=row['collection'] if row else 'Seasonal visitors' if actor.guest else actor.collection
            out.append(dict(id=key,name=actor.name if actor else row['name'],collection=collection,looks=kinds,
                            have=frozenset(have),look=look,size=row['size'] if row and row['look']=='real' else 0,
                            state=state,in_use=self.o['character']==key,row=row))
        return sorted(out,key=lambda entry:entry['name'].lower())
    def use(self,key,look=None):
        """Make a character the companion in a look, downloading it first when needed."""
        entry=next((e for e in self.entries() if e['id']==key),None)
        if entry is None:return
        if look not in entry['looks']:look=entry['look']
        if look in entry['have']:
            self.wanted=None;self.wear(key,look)
            if entry['state']=='update':self.install_characters([key],True)
            return
        self.wanted=(key,look);self.install_characters([key],True)
    def wear(self,key,look):
        actor=self.cast.get(key)
        if actor is None:return
        looks={k:v for k,v in (self.o.get('looks') or {}).items() if k!=key}
        # Pixel is remembered for any original with a realistic look, even one still downloading.
        if look=='pixel' and (actor.rendered is not None or self.library.get(key,{}).get('look')=='real'):looks[key]='pixel'
        self.o['looks']=looks;self.apply_looks()
        self.h.change('character',key)
        self.library_changed.emit()
    def install_characters(self,keys,first=False):
        """Queue downloads; a copy that is already current is left alone. A pick by hand goes first."""
        for key in dict.fromkeys(keys):
            row=self.library.get(key);actor=self.cast.get(key)
            if not row or key==self.installing or key in self.queue and not first:continue
            current=(actor is not None and (self.actors/key/'character.json').is_file() and actor.version>=row['version']
                     and (row['look']!='real' or actor.rendered is not None))
            if current and key not in self.queue:continue
            if not first:self.queue.append(key);continue
            # Picks by hand keep their click order, ahead of background updates.
            if key in self.queue:self.queue.remove(key)
            self.queue.insert(sum(1 for k in self.queue if k in self.urgent),key);self.urgent.add(key)
        self.library_changed.emit()
        self.next_install()
    def next_install(self):
        if self.library_job or not self.queue:return
        key=self.queue.pop(0);self.urgent.discard(key);row=self.library[key];self.installing=key
        self.library_job='character-install';self.library_status=f'Downloading {row["name"]}…'
        self.library_changed.emit()
        self.h.job(self.library_job,lambda:character_library.install(updates.channel()[1],row,self.actors))
    def remove_download(self,key):
        """Delete a downloaded copy. An original keeps its pixel look; anyone else hands over to Moko."""
        if key==self.installing or key in self.queue:return
        if not character_library.remove(self.actors,key):return
        self.o['looks']={k:v for k,v in (self.o.get('looks') or {}).items() if k!=key}
        self.load_cast()
        # Only the character in use needs a stand-in; an empty notch stays empty.
        if self.o['character']==key and key not in self.cast:
            self.o['character']='moko' if 'moko' in self.cast else next(iter(self.starters or self.cast),'None')
        self.h.change('character',self.o['character'])
        self.changed.emit();self.library_changed.emit()
    def update_outdated(self):
        """Replace downloads older than the catalogue, such as the pixel film characters of 1.2."""
        keys=[key for key,row in sorted(self.library.items())
              if key in self.cast and (self.actors/key/'character.json').is_file() and self.cast[key].version<row['version']]
        self.install_characters(keys)
        return keys
    def import_sprites(self,source):
        if self.library_job:return
        self.library_job='character-import'
        self.sprite_status='Importing sprite artwork…'
        self.library_changed.emit()
        self.h.job(self.library_job,lambda:community_sprites.install(source,self.actors))
    def library_result(self,job,value,error):
        self.library_job=''
        if job=='character-catalog':
            if not error:
                # During a release a CDN may still serve an older catalogue.
                # Keep bundled entries until their new downloads are visible.
                try:base=character_library.catalog((CAST/'catalogue.json').read_bytes())
                except (OSError,ValueError):base={}
                self.library={**base,**value}
                for key,row in base.items():
                    if self.library[key]['version']<row['version']:self.library[key]=row
                self.queue=[key for key in self.queue if key in self.library]
                self.urgent.intersection_update(self.queue)
                if self.wanted and self.wanted[0] not in self.library:self.wanted=None
            # A failed check may run again on the next visit to the Characters page.
            if error:self.catalogue_checked=False
            self.library_status=('Could not reach GitHub. Showing the characters Drift already knows.' if error
                                 else 'Character catalogue updated.')
            if not error:
                # Downloads older than the catalogue, such as the pixel film characters of 1.2, are replaced.
                self.update_outdated()
                key,self.restore=getattr(self,'restore',None),None
                actor=self.cast.get(key)
                if (actor is not None and actor.rendered is None and self.o['character']==key
                        and (self.o.get('looks') or {}).get(key)!='pixel'):
                    self.use(key,'real')
        elif job=='character-import':
            if error:
                self.sprite_status=(str(error) if isinstance(error,ValueError)
                                    else 'Could not read this sprite folder or ZIP.')
            else:
                self.load_cast()
                self.changed.emit()
                names=', '.join(value.values()) if len(value)<=3 else f'{len(value)} characters'
                self.sprite_status=f'{names} ready under Imported sprites.'
        else:
            key,self.installing=self.installing,None
            self.load_cast(key)
            self.changed.emit()
            name=self.library.get(key,{}).get('name',key)
            pick,self.wanted=(self.wanted,None) if self.wanted and self.wanted[0]==key else (None,self.wanted)
            if error:self.library_status=f'Could not download {name}. Check the connection and try again.'
            else:
                self.library_status=f'{name} is ready.'
                if pick:self.wear(*pick)
        # Downloads picked while another job ran start now.
        self.next_install()
        self.library_changed.emit()
def gather(repo,have,folder,kind='themes'):
    """Bring the local themes in line with the repository. Returns the ids that changed."""
    base=f'https://raw.githubusercontent.com/{repo}/HEAD/{kind}/'
    rows=json.loads(updates.fetch(base+'index.json',400_000)).get(kind) or [];changed=[];listed=set()
    for row in rows[:200]:
        k,v,file=str(row.get('id')),int(row.get('version',0)),str(row.get('file') or '')
        if not re.fullmatch(r'[a-z0-9-]{1,40}',k) or not re.fullmatch(r'[\w./-]+\.zip',file) or '..' in file:continue
        listed.add(k)
        if have.get(k,-1)>=v:continue
        data=updates.fetch(base+file,6_000_000)
        if hashlib.sha256(data).hexdigest()!=str(row.get('sha256','')).lower():raise ValueError('Theme does not match its checksum')
        unpack(data,folder,k,'theme.json' if kind=='themes' else 'character.json');changed.append(k)
    for f in folder.glob('*') if folder.is_dir() else []:
        if f.is_dir() and f.name not in listed:shutil.rmtree(f,ignore_errors=True);changed.append(f.name)
    return changed
def unpack(data,folder,k,main='theme.json'):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        rows=[a for a in updates.members(z,60,20_000_000) if not a.is_dir()]
        if any('/' in a.filename or Path(a.filename).suffix.lower() not in KIND for a in rows):raise ValueError('Unexpected file in theme')
        tmp=folder/(k+'.new');shutil.rmtree(tmp,ignore_errors=True);tmp.mkdir(parents=True)
        for a in rows:(tmp/a.filename).write_bytes(z.read(a))
    if json.loads((tmp/main).read_text('utf-8-sig')).get('id')!=k:shutil.rmtree(tmp);raise ValueError('Theme id does not match')
    shutil.rmtree(folder/k,ignore_errors=True);tmp.rename(folder/k)

class Decor:
    """Decorations of one notch. The lights are pendulums, so they swing when the notch moves."""
    reach=28
    def __init__(self,island):self.i=island;self.pack=self.layer=None;self.sky=[];self.lights=[];self.flakes=[];self.bits=[];self.fade=0.;self.age=0.;self.was=None
    def dress(self,pack,layer=None):
        pack=pack or layer;self.pack=pack;self.layer=layer;self.sky=[(random.random(),random.random()**1.4,random.uniform(.5,1.25),random.uniform(0,9)) for _ in range(max(pack.stars if pack else 0,layer.stars if layer else 0))];self.flakes=[];self.bits=[];self.fade=0.;self.lights=[[random.uniform(-.05,.05),0.] for _ in range(41)] if pack and pack.hang else []
    @property
    def on(self):return bool(self.pack)
    @property
    def fall(self):
        if not self.i.o['themeEffects']:return None
        return self.layer and self.layer.fall or self.pack and self.pack.fall
    @property
    def moving(self):return bool(self.bits) or self.snowing or self.fade>.01 or any(abs(a)>.006 or abs(v)>.03 for a,v in self.lights)
    @property
    def snowing(self):return bool(self.fall and self.fall['count'] and (self.i.panel or self.i.inside) and self.age<16 and self.i.o['motion'])
    def shake(self,push=3.):
        for n,l in enumerate(self.lights):l[1]+=push*(1 if n%2 else -1)*random.uniform(.6,1.2)
    def celebrate(self):
        b=self.pack and self.pack.burst
        if not b or not self.i.o['motion'] or not self.i.o['themeEffects']:return
        i=self.i
        for _ in range(b['count']):
            a=random.uniform(.12,math.pi-.12);v=random.uniform(150,430)
            self.bits.append([i.w/2+random.uniform(-.42,.42)*i.w,i.ht-4,math.cos(a)*v,math.sin(a)*v*.62-60,random.uniform(0,6.3),random.uniform(-11,11),random.uniform(3,6.5),random.choice(b['colors']),random.randrange(3),0.])
        i.keep(3)
    def step(self,dt):
        if not self.pack:return
        i=self.i;w,h=i.w,i.ht;vw,vh=i.sw_.vel,i.sh_.vel
        ax,ay=((vw-self.was[0])/dt,(vh-self.was[1])/dt) if self.was and dt else (0,0);self.was=(vw,vh)
        mid=len(self.lights)//2
        for n,l in enumerate(self.lights):
            side=(n-mid)/max(1,mid);push=-ax*side*.0042+ay*.0011*(1 if n%2 else -1)
            force=max(-70,min(70,push))-95*math.sin(l[0])-3.1*l[1];l[1]+=force*dt;l[0]=max(-1.25,min(1.25,l[0]+l[1]*dt))
            if abs(l[0])<.006 and abs(l[1])<.03:l[0]=l[1]=0.
        f=self.fall;open_=bool(i.panel or i.inside)
        self.age=self.age+dt if open_ else 0.
        if f:
            self.fade+=((1. if self.snowing else 0.)-self.fade)*(1-math.exp(-dt*(3 if self.snowing else 5)))
            if self.fade<.01 and not self.snowing:self.flakes=[]
            elif not self.flakes:self.flakes=[self.flake(w,h,True) for _ in range(f['count'])]
            for k,a in enumerate(self.flakes):
                a[1]+=a[2]*dt;a[3]+=dt;a[5]+=a[6]*dt
                if a[1]>h+14:self.flakes[k]=self.flake(w,h)
        if not self.i.o['themeEffects']:
            self.fade=0.
            self.flakes.clear()
            self.bits.clear()
        for b in self.bits:
            drag=math.exp(-dt*2.1);b[2]*=drag;b[3]=b[3]*drag+330*dt;b[0]+=b[2]*dt;b[1]+=b[3]*dt;b[4]+=b[5]*dt;b[9]+=dt
        self.bits=[b for b in self.bits if b[9]<2.1]
    def flake(self,w,h,anywhere=False):
        f=self.fall;k=random.random();size=lerp(*f['size'],k)
        return [random.uniform(-10,max(w,500)+10),random.uniform(-10,h) if anywhere else random.uniform(-40,-8),lerp(*f['speed'],k)*random.uniform(.8,1.2),random.uniform(0,9),size,random.uniform(0,360),random.uniform(-1,1)*f['spin'],random.randrange(max(1,len(f['pictures']))),random.choice(f['colors']),.45+.55*k]
    def behind(self,p):
        """Lights under the bottom edge. Drawn before the notch, so the cable tucks in behind it."""
        g=self.pack and self.pack.hang;i=self.i
        if not g or i.placement()[0] in ('Left','Right'):return
        w,h=i.w,i.ht;r=min(h*.5,i.o['corner']*.7)+4;half=w/2-r;n=len(self.lights)//2;gap=g['gap'];spots=[]
        for k in range(-n,n+1):
            x=k*gap;s=smooth((half-abs(x)+4)/9)
            if s>0:spots.append((w/2+x,s,k))
        if not spots:return
        path=QPainterPath(QPointF(w/2-half-7,h-2));last=(w/2-half-7,h-2)
        for x,s,k in spots+[(w/2+half+7,1,None)]:
            y=h-1.2;path.quadTo(QPointF((last[0]+x)/2,h+5.5*min(1,abs(x-last[0])/gap)),QPointF(x,y if k is not None else h-2));last=(x,y)
        beat=int(time.time()) if i.o['motion'] and g['twinkle'] else 0;still=all(not l[0] for l in self.lights)
        if not still:self.string(p,g,path,spots,n,beat)
        else:i.kept(p,'lights',(self.pack.id,round(w,2),round(h,2),beat,i.o['corner'],i.o['shoulders']),QRectF(w/2-half-24,h-8,2*half+48,g['length']+g['size']*3+22),lambda q:self.string(q,g,path,spots,n,beat))
    def string(self,p,g,path,spots,n,beat):
        p.save();p.setBrush(Qt.NoBrush);p.setPen(QPen(col(g['cable']),1.3));p.drawPath(path);p.setPen(Qt.NoPen);h=self.i.ht
        for x,s,k in spots:
            a=self.lights[k+n][0];c=g['colors'][k%len(g['colors'])];lit=not g['twinkle'] or (k*7+beat)%3!=0;z=g['size']*s;y=h-.5
            p.save();p.translate(x,y);p.rotate(math.degrees(a));stem=g['length']*s
            if g['shape']!='flag':p.setPen(QPen(col(g['cable']),1.1));p.drawLine(QPointF(0,0),QPointF(0,stem));p.setPen(Qt.NoPen)
            p.translate(0,stem)
            if lit and g['shape'] in ('bulb','ball','star'):
                q=QRadialGradient(0,z*.8,z*2.1);q.setColorAt(0,col(c,.34));q.setColorAt(1,col(c,0));p.setBrush(QBrush(q));p.drawEllipse(QPointF(0,z*.8),z*2.1,z*2.1)
            p.setBrush(col(c if lit else mix(c,'#1a1c1b',.42)))
            if g['pictures']:
                if lit and g['twinkle']:q=QRadialGradient(0,z,z*1.9);q.setColorAt(0,col(c,.4));q.setColorAt(1,col(c,0));p.setBrush(QBrush(q));p.drawEllipse(QPointF(0,z),z*1.9,z*1.9)
                p.drawPixmap(QRectF(-z,0,2*z,2*z),g['pictures'][k%len(g['pictures'])],QRectF(0,0,96,96))
            elif g['shape']=='flag':
                f=QPainterPath(QPointF(-z*.8,0));f.lineTo(z*.8,0);f.lineTo(0,z*1.7);f.closeSubpath();p.drawPath(f)
            elif g['shape']=='star':
                f=QPainterPath()
                for j in range(10):
                    e=z*(.95 if j%2==0 else .42);t=-math.pi/2+j*math.pi/5;pt=QPointF(e*math.cos(t),z*.8+e*math.sin(t));f.moveTo(pt) if j==0 else f.lineTo(pt)
                f.closeSubpath();p.drawPath(f)
            elif g['shape']=='ball':p.drawEllipse(QPointF(0,z*.75),z*.75,z*.75)
            else:
                f=QPainterPath(QPointF(-z*.3,0));f.cubicTo(-z*.95,z*.55,-z*.55,z*1.35,0,z*1.75);f.cubicTo(z*.55,z*1.35,z*.95,z*.55,z*.3,0);f.closeSubpath();p.drawPath(f)
                p.setBrush(col('#ffffff',.34 if lit else .12));p.drawEllipse(QPointF(-z*.2,z*.62),z*.15,z*.32)
                p.setBrush(col(mix(g['cable'],'#ffffff',.14)));p.drawRoundedRect(QRectF(-z*.36,-z*.28,z*.72,z*.42),1.2,1.2)
            p.restore()
        p.restore()
    def inside(self,p,w,h):
        """Glow and snow, behind the content."""
        a=self.pack
        if not a:return
        if a.glow and self.i.look.startswith('season'):
            g=QRadialGradient(w/2,h*1.05,max(90,w*.62));g.setColorAt(0,col(a.glow,.30*smooth((h-30)/150)+.10));g.setColorAt(1,col(a.glow,0));p.fillRect(QRectF(-12,0,w+24,h),g)
        if self.sky and self.i.o['themeEffects']:
            t=time.time() if self.i.o['motion'] else 0;p.save();p.setPen(Qt.NoPen)
            for x,y,r,s in self.sky:p.setBrush(col('#ffffff',(.2+.5*abs(math.sin(t*.7+s)))*smooth((h-20)/60+.35)));p.drawEllipse(QPointF(x*w,y*h*.96),r,r)
            p.restore()
        if self.fade>.01 and self.fall:
            f=self.fall;p.save()
            for x,y,_,t,size,turn,_,k,c,near in self.flakes:
                p.setOpacity(self.fade*f['alpha']*near*smooth((h+6-y)/16));p.save();p.translate(x+f['sway']*math.sin(t*.9+size),y)
                if f['streak']:p.setPen(QPen(col(c),1.3,Qt.SolidLine,Qt.RoundCap));p.drawLine(QPointF(0,0),QPointF(-size*.14,-size*1.3))
                elif f['pictures']:p.rotate(turn);p.drawPixmap(QRectF(-size/2,-size/2,size,size),f['pictures'][k%len(f['pictures'])],QRectF(0,0,96,96))
                else:p.setPen(Qt.NoPen);p.setBrush(col(c));p.drawEllipse(QPointF(0,0),size/2,size/2)
                p.restore()
            p.restore()
    def front(self,p):
        if not self.bits or not self.i.o['themeEffects']:return
        p.save();p.setPen(Qt.NoPen)
        for x,y,_,_,turn,_,size,c,kind,t in self.bits:
            p.setOpacity(1-smooth((t-1.4)/.7));p.save();p.translate(x,y);p.rotate(math.degrees(turn));p.setBrush(col(c))
            if kind==0:p.drawEllipse(QPointF(0,0),size*.42,size*.42)
            else:p.scale(1,abs(math.cos(turn*1.7))*.85+.15);p.drawRoundedRect(QRectF(-size/2,-size*.28,size,size*.56),1,1)
            p.restore()
        p.restore()
