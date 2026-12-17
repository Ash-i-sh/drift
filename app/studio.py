"""Activity models and on-demand integrations for Drift."""
from core import *
import re,subprocess,ctypes,clips
from PySide6.QtCore import Qt,QPoint,QUrl,QTimer,QFileInfo
from PySide6.QtGui import QCursor,QDesktopServices,QPixmap,QIcon,QColor
from PySide6.QtWidgets import (QApplication,QDialog,QLabel,QLineEdit,QPlainTextEdit,QDialogButtonBox,QVBoxLayout,
    QHBoxLayout,QMenu,QFileDialog,QFileIconProvider,QCheckBox,QMessageBox,QListWidget,QPushButton)
import native
ROOT=Path(__file__).resolve().parent
tracks=['Afterglow','Still Water']
extras=dict(notes=[],tasks=[],favorites=[],shortcuts=['','',''],dwell=260,accent='Mint',focuslog={},focusgoal=120,
    autoBreak=True,autoPause=True,city='',shelf=[],keepFiles=False,private=False,quietFeed=True,signals=False,clockface='Digital',
    lasttask='',notifications=[],daily=0,lyrics=False)
def lookup(host,path,params):
    from urllib.parse import urlencode
    from urllib.request import Request,urlopen
    request=Request('https://'+host+path+'?'+urlencode(params),headers={'User-Agent':'DriftDesktop/2.1'})
    with urlopen(request,timeout=7) as r:return json.loads(r.read(2000000))
def weather(city):
    row=lookup('geocoding-api.open-meteo.com','/v1/search',dict(name=city,count=1))['results'][0]
    r=lookup('api.open-meteo.com','/v1/forecast',dict(latitude=round(row['latitude'],2),longitude=round(row['longitude'],2),
        current='temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day',hourly='temperature_2m,weather_code,is_day',forecast_hours=12,
        daily='weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max',timezone='auto',forecast_days=5))
    a,b=r['hourly'],r['daily']
    return dict(place=row['name']+', '+row.get('country_code',''),now=r['current'],
        hours=[dict(hour=t[11:13],temp=n,code=k,day=d) for t,n,k,d in zip(a['time'],a['temperature_2m'],a['weather_code'],a['is_day'])],
        days=[dict(day=dt.date.fromisoformat(t),code=k,high=x,low=n,rain=p or 0) for t,k,x,n,p in zip(b['time'],b['weather_code'],b['temperature_2m_max'],b['temperature_2m_min'],b['precipitation_probability_max'])])
noise={'official','video','song','audio','lyric','lyrics','lyrical','full','hd','hq','4k','music','visualizer','remastered','topic','vevo','ft','feat','the','from'}
def words(text):
    """The words that identify a song, without brackets and upload clutter."""
    text=re.sub(r'\([^)]*\)|\[[^\]]*\]',' ',text.split('|')[0])
    return [a for a in re.findall(r'\w+',text.casefold()) if a not in noise]
def match(want,row):
    """How much of the wanted title appears in a search result, 0 to 1."""
    from difflib import SequenceMatcher as Same
    have=words(row.get('trackName',''))+words(row.get('collectionName',''))+words(row.get('artistName',''))
    return sum(any(a==b or min(len(a),len(b))>4 and Same(None,a,b).ratio()>.82 for b in have) for a in want)/max(1,len(want))
def find_cover(title,artist):
    """Cover picture for a song, from Apple's public search. None when nothing clearly matches."""
    from urllib.parse import urlsplit
    from urllib.request import Request,urlopen
    want=words(title)
    if not want:return None
    for extra in dict.fromkeys((' '.join(words(artist or '')),'')):
        rows=lookup('itunes.apple.com','/search',dict(term=(' '.join(want[:8])+' '+extra).strip(),media='music',entity='song',limit=12)).get('results',[])
        best=max(rows,key=lambda r:match(want,r),default=None)
        if best and match(want,best)>=.6:
            url=best.get('artworkUrl100','').replace('100x100','400x400');at=urlsplit(url)
            if at.scheme!='https' or not (at.hostname or '').endswith('.mzstatic.com'):return None
            with urlopen(Request(url,headers={'User-Agent':'DriftDesktop/2.1'}),timeout=7) as r:return r.read(3000000)
    return None
def lyrics(song):
    r=lookup('lrclib.net','/api/get',dict(artist_name=song['artist'],track_name=song['title'],duration=round(song['duration'])))
    return [(60*int(m)+float(s),line.strip()) for m,s,line in re.findall(r'\[(\d+):([\d.]+)\]([^\n]+)',r.get('syncedLyrics') or '') if line.strip()]
def parse_task(text,now=None):
    now=now or dt.datetime.now()
    match=re.search(r'\s+(?:at\s+)?(\d{1,2})(?::(\d\d))?\s*(am|pm)?$',text,re.I)
    if match and (match[2] or match[3]):
        hr,minute=int(match[1]),int(match[2] or 0)
        if minute<60 and (1<=hr<=12 if match[3] else 0<=hr<24):
            if match[3]:hr=hr%12+12*(match[3].lower()=='pm')
            target=now.replace(hour=hr,minute=minute,second=0,microsecond=0)
            if target<=now:target+=dt.timedelta(days=1)
            return text[:match.start()].strip(),target.timestamp()
    return text,0

class Ambient:
    def __init__(self):
        self.index=0;self.playing=False;self.offset=0;self.start=0
        self.opened=False;self.player=None
    def position(self):
        return (self.offset+(time.monotonic()-self.start if self.playing else 0))%32
    def command(self,s):
        return ctypes.windll.winmm.mciSendStringW(s,None,0,None)
    def close(self):
        if self.opened:
            if WIN:self.command('close driftloop')
            else:self.player.stop()
        self.opened=self.playing=False
    def run(self,key,val=0):
        current=self.position()
        if key in ('next','previous'):
            self.close();self.index=1-self.index;current=0
        if key=='seek':current=max(0,min(31.92,val))
        play=not self.playing if key=='play' else self.playing if key=='seek' else True
        if not self.opened:
            path=ROOT/('loop%d.wav'%self.index)
            if WIN:
                if self.command('open "'+str(path)+'" type waveaudio alias driftloop'):return False
                self.command('set driftloop time format milliseconds')
            else:
                import AppKit
                self.player=AppKit.NSSound.alloc().initWithContentsOfFile_byReference_(str(path),True)
                if not self.player:return False
                self.player.setLoops_(True)
            self.opened=True
        if WIN:
            self.command('stop driftloop')
            if play and self.command('play driftloop from '+str(int(current*1000))):
                self.close();return False
        else:
            self.player.stop()
            self.player.setCurrentTime_(current)
            if play:self.player.play()
        self.playing=play;self.start=time.monotonic();self.offset=current
        return True
    def tick(self):
        if WIN and self.playing and self.offset+time.monotonic()-self.start>=32:self.run('seek',0)
    def info(self):
        return dict(title=tracks[self.index],artist='Drift  ·  Ambient',duration=32,pos=self.position(),playing=self.playing,seek=True,local=True)

class Studio:
    def __init__(self,h):
        self.h=h;self.o=h.o
        self.ambient=Ambient()
        self.forced=False;self.cover=None;self.icons={}
        self.weather=None;self.status='';self.lines=[];self.lyric_key=None
        self.focusstart=0;self.autopaused=False;self.inbox=[];self.laststat=0
        self.search='';self.images=[];self.active=None;self.silent=False;self.lastTitle=''
        self.focusTask='';self.hue=None;self.covers={};self.skytime=0
        h.files=list(self.o['shelf']) if self.o['keepFiles'] else []
    def song(self):
        if self.forced or not self.h.track:return self.ambient.info()
        d=self.h.track.copy()
        if d.get('playing') and d.get('duration'):d['pos']=min(d['duration'],d.get('pos',0)+max(0,time.monotonic()-d.get('received',time.monotonic())))
        return d
    def media(self,key,val=0):
        if not self.o['media']:return self.h.settings('Features')
        if self.song().get('local'):
            self.forced=True
            if not self.ambient.run(key,val):
                i=self.h.current()
                if i:i.card('Playback unavailable','Choose an output or a different source')
        else:self.h.media(key,val)
        self.h.refresh()
    def set_source(self,source):
        self.ambient.close();self.ambient.offset=0
        self.forced=type(source)==int
        if self.forced:self.ambient.index=source
        else:
            native.preferred=source
            self.h.next['media']=0
        self.h.refresh()
    def tint(self):
        """One color from the current artwork, used for the glow and the player accents."""
        song=self.song();key=(song.get('title'),song.get('local'),self.h.art.cacheKey())
        if self.hue and self.hue[0]==key:return self.hue[1]
        if song.get('local'):c='#f07a3e'
        elif self.h.art.isNull():c=QColor.fromHsvF(sum(map(ord,song.get('title') or 'Drift'))%360/360,.52,.86).name()
        else:
            im=self.h.art.scaled(14,14,Qt.IgnoreAspectRatio,Qt.SmoothTransformation).toImage()
            px=sorted((im.pixelColor(x,y) for x in range(14) for y in range(14)),key=lambda q:-q.hsvSaturationF()*q.valueF())[:24]
            r,g,b=(sum(f(q) for q in px)/len(px) for f in (QColor.redF,QColor.greenF,QColor.blueF))
            q=QColor.fromRgbF(r,g,b)
            c=QColor.fromHsvF(max(0,q.hsvHueF()),min(.62,q.hsvSaturationF()),max(.82,q.valueF())).name()
        self.hue=(key,c);return c
    def picture(self):
        if not self.song().get('local'):return None if self.h.art.isNull() else self.h.art
        if not self.cover:
            from PySide6.QtGui import QImageReader
            from PySide6.QtCore import QSize
            reader=QImageReader(str(ROOT/'cover.png'));reader.setScaledSize(QSize(300,300))
            self.cover=QPixmap.fromImage(reader.read())
        return self.cover
    def popup(self,title,choices):
        q=QMenu()
        q.setTitle(title)
        for label,fn in choices:
            a=q.addAction(label)
            if fn:a.triggered.connect(lambda checked=False,f=fn:f())
            else:a.setEnabled(False)
        q.exec(QCursor.pos())
    def editor(self,title,detail,text='',multi=False):
        dlg=QDialog();dlg.setWindowTitle('Drift  ·  '+title);dlg.setWindowIcon(self.h.icon)
        dlg.resize(420,254 if multi else 158)
        l=QVBoxLayout(dlg);l.setContentsMargins(20,18,20,18);l.setSpacing(12)
        caption=QLabel(detail);caption.setWordWrap(True);l.addWidget(caption)
        field=QPlainTextEdit(text) if multi else QLineEdit(text)
        l.addWidget(field);field.setFocus()
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.accepted.connect(dlg.accept);buttons.rejected.connect(dlg.reject);l.addWidget(buttons)
        if dlg.exec():
            return (field.toPlainText() if multi else field.text()).strip()
    def switch(self,source):
        """Show this system player and play it; the one playing pauses. A Drift ambient track stops."""
        if self.forced:self.ambient.close();self.forced=False
        native.preferred=source
        self.h.media('switch',source);self.h.refresh()
    def source_choices(self):
        choices=[('Follow system player',lambda:self.set_source(''))]
        for src in native.sources:
            choices.append(((native.app_name(src) if hasattr(native,'app_name') else src)[:44],lambda s=src:self.switch(s)))
        choices.append(('Drift ambient tracks',None))
        choices.extend((s,lambda j=j:self.set_source(j)) for j,s in enumerate(tracks))
        if self.o['favorites']:
            choices.append(('Saved tracks (click to copy)',None))
            choices.extend((a[:60].replace('&','&&'),lambda a=a:QApplication.clipboard().setText(a)) for a in self.o['favorites'][:12])
        return choices
    def sources(self):self.popup('Playback source',self.source_choices())
    def file_icon(self,path):
        if path not in self.icons:self.icons[path]=QFileIconProvider().icon(QFileInfo(path)).pixmap(40,40)
        return self.icons[path]
    def edit_slot(self,j):
        def assign(value):
            if value is not None:
                self.o['shortcuts'][j]=value;self.h.save();self.h.refresh()
        def choose(folder):
            path=QFileDialog.getExistingDirectory(None,'Choose folder or Mac app') if folder else QFileDialog.getOpenFileName(None,'Choose application or file')[0]
            if path:assign(path)
        self.popup('Shortcut',[('Choose app or file…',lambda:choose(False)),('Choose folder…',lambda:choose(True)),('Remove shortcut',lambda:assign(''))])
    def rows(self,k):
        rows=self.h.clips if k=='Clipboard' else self.o[k.lower()]
        return [(j,r) for j,r in enumerate(rows) if self.search.lower() in r[0].lower() or k=='Tasks']
    def entry(self,kind,index=None,source=''):
        items=self.o[kind.lower()]
        if index is None and len(items)>=50:
            return QMessageBox.information(None,'Drift','Remove an item first. This list holds 50 entries.')
        task=kind=='Tasks'
        before=items[index] if index is not None else None
        initial=before[0] if before else source
        if task and before and before[1]:initial+=' at '+dt.datetime.fromtimestamp(before[1]).strftime('%H:%M')
        value=self.editor('Task' if task else 'Note','Add a reminder with “at 3pm” or “at 16:30”.' if task else 'Saved locally on this device.',initial,not task)
        if not value:return
        text,due=parse_task(value) if task else (value,time.time())
        row=[text,due,before[2] if before else False]
        if before:items[index]=row
        else:items.insert(0,row)
        self.search='';self.h.save()
    def remember(self):
        self.o['shelf']=self.h.files[:] if self.o['keepFiles'] else []
        self.h.save()
    def notice(self,title,body):
        self.inbox.insert(0,(title,body));self.inbox=self.inbox[:12]
        i=self.h.current()
        if i and not self.h.quiet and not self.h.full and self.h.idle<180:i.card(title,body,'Inbox',7)
    def heartbeat(self):
        h=self.h;o=self.o;t=h.timer;now=time.time()
        if t.total and t.label=='Focus':
            if o['autoPause'] and h.idle>180 and t.until:
                t.pause();self.autopaused=True;self.notice('Focus paused','Resume when you return')
            if t.until and self.focusstart and now-self.focusstart<5:
                date=dt.date.today().isoformat()
                o['focuslog'][date]=o['focuslog'].get(date,0)+now-self.focusstart
                if int(now)%30==0:h.save()
            self.focusstart=now if t.until else 0
        else:self.focusstart=0
        if self.autopaused and h.idle<5:
            self.autopaused=False
            if t.total and not t.until:t.pause()
            self.notice('Welcome back','Focus resumed · recent reminders')
        for row in o['tasks']:
            if row[1] and now>=row[1] and not row[2]:
                row[1]=0;self.notice('Task reminder',row[0]);h.save()
        if o['signals']:
            path=h.path.with_name('activity.json')
            try:
                stamp=path.stat().st_mtime
                if self.laststat!=stamp and now-stamp<600:
                    event=json.loads(path.read_text()) 
                    self.laststat=stamp
                    self.active=(str(event['title'])[:60],str(event['state'])[:55],now+12)
                    self.notice(*self.active[:2])
            except (OSError,ValueError,KeyError,TypeError):pass
        if self.active and now>self.active[2]:self.active=None
        if o['keepFiles'] and h.files!=o['shelf']:self.remember()
        if o['city'] and now>self.skytime:self.skytime=now+1800;self.fetch_weather()
    def complete(self):
        h=self.h;t=h.timer;h.act('cheer',6)
        if t.label=='Focus':
            self.o['daily']+=1
            h.save()
            if self.o['autoBreak']:
                n=15 if self.o['daily']%4==0 else self.o['breaklen']
                t.start(n*60,'Break');h.refresh()
                self.notice('Focus complete',f'{n}-minute break started')
                return
        self.notice(t.label+' complete','Take a moment to stretch')
        t.stop();h.refresh()
    def degrees(self,c):return f"{c*9/5+32 if self.o['unit']=='Fahrenheit' else c:.0f}°"
    def fetch_weather(self):
        city=self.o['city']
        if city:
            self.status='Checking forecast…'
            self.h.job('forecast',lambda:weather(city))
    def fetch_cover(self):
        """Look a cover up when the player sent none and the user switched this on."""
        song=self.h.track
        if not self.o['covers'] or not self.o['media'] or not song.get('title') or not self.h.art.isNull():return
        key=(song['title'],song.get('artist'))
        if key in self.covers:self.got_cover((key,self.covers[key]))
        else:self.h.job('cover',lambda:(key,find_cover(*key)))
    def got_cover(self,found):
        if not found:return
        key,data=found;self.covers[key]=data
        while len(self.covers)>30:self.covers.pop(next(iter(self.covers)))
        song=self.h.track
        if (song.get('title'),song.get('artist'))!=key:return self.fetch_cover()
        if data and self.h.art.isNull():
            self.h.art.loadFromData(data);self.hue=None
            for i in self.h.windows.values():i.fire('cover');i.keep(.6);i.refresh()
    def fetch_lyrics(self):
        song=self.song()
        if song.get('local'):return
        key=(song['title'],song.get('artist'))
        if self.lyric_key==key:return
        self.lyric_key=key;self.lines=[]
        self.status='Finding lyrics…'
        self.h.job('lyrics',lambda:(key,lyrics(song)))
    def action(self,i,k,x):
        h=self.h;o=self.o;t=h.timer
        if k=='Source':self.sources()
        elif k=='Find cover':h.change('covers',True)
        elif k=='Favorite':
            song=self.song();f=o['favorites']
            item=song['title']+' · '+song.get('artist','')
            if item in f:f.remove(item)
            else:f.insert(0,item)
        elif k=='Scrub':self.media('seek',self.song()['duration']*min(1,max(0,(x-166)/308)))
        elif k=='Output':
            QDesktopServices.openUrl(QUrl('ms-settings:sound' if WIN else 'x-apple.systempreferences:com.apple.preference.sound'))
        elif k=='Devices':
            QDesktopServices.openUrl(QUrl('ms-settings:bluetooth' if WIN else 'x-apple.systempreferences:com.apple.Bluetooth'))
        elif k.startswith('Shortcut '):
            j=int(k[-1])-1;path=o['shortcuts'][j]
            if path and Path(path).exists():QDesktopServices.openUrl(QUrl.fromLocalFile(path))
            else:self.edit_slot(j)
        elif k=='New reminder':self.entry('Tasks')
        elif k=='New':self.entry(i.panel)
        elif k=='Search':
            term=self.editor('Search','Filter this list. Clear the text to show all entries.',self.search)
            if term is not None:self.search=term;i.page=0
        elif k.startswith('row:'):
            _,action,group,j=k.split(':');j=int(j)
            rows=h.clips if group=='Clipboard' else o[group.lower()]
            if j>=len(rows):return True
            row=rows[j]
            if action=='done':row[2]=not row[2];self.h.act('cheer' if row[2] else 'tasks',2.5)
            if action=='edit':self.entry(group,j)
            if action=='copy':clips.put(row) if group=='Clipboard' else QApplication.clipboard().setText(row[0])
            if action=='note' and not clips.picture(row):self.entry('Notes',source=row[0])
            if action=='pin':row[2]=not row[2];rows.sort(key=lambda r:not r[2])
            if action=='remove':rows.pop(j)
            if action=='focus':self.focusTask=row[0];i.showpanel('Timer')
        elif k=='Focus task':
            self.popup('Focus on',[(row[0][:58],lambda s=row[0]:setattr(self,'focusTask',s)) for row in o['tasks'] if not row[2]]+[('Clear task',lambda:setattr(self,'focusTask',''))])
        elif k=='City':
            city=self.editor('Weather','Look up this city through Open-Meteo. Clear it to turn weather off.',o['city'])
            if city is not None:
                self.weather=None;o['city']=city;self.status='';self.fetch_weather()
        elif k=='Refresh':self.fetch_weather()
        elif k=='Clear notices':self.inbox.clear()
        elif k=='Clear alerts':h.feed.clear()
        elif k=='Open folder':QDesktopServices.openUrl(QUrl.fromLocalFile(str(h.path.parent)))
        elif k=='Lyrics' and not o['lyrics']:
            if QMessageBox.question(None,'Synced lyrics','Send the current artist, title and length to LRCLIB when opening Lyrics? You can turn this off in Features.')==QMessageBox.Yes:
                o['lyrics']=True;i.showpanel('Lyrics')
        else:return False
        h.save();h.refresh();return True
