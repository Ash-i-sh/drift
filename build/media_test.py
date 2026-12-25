"""Checks which player Drift shows, using stand-ins for the players Windows reports. No real player is touched.

    python build/media_test.py"""
import sys;sys.path.insert(0,'app')
import native,time
from types import SimpleNamespace as NS
native.store_name=lambda aumid:None   # Never ask Windows for real app names here.
class Done:
    def __init__(self,v):self.v=v
    def get(self):return self.v
class Player:
    """One app's entry in Windows' list of media players."""
    def __init__(self,app,title='',artist='',status=5,length=0):
        self.source_app_user_model_id=app;self.title,self.artist,self.status,self.length=title,artist,status,length;self.pressed=[];self.at,self.told=0.,None
    def try_get_media_properties_async(self):return Done(NS(title=self.title,artist=self.artist,thumbnail=None))
    def get_timeline_properties(self):return NS(position=NS(total_seconds=lambda:float(self.at)),end_time=NS(total_seconds=lambda:float(self.length)),last_updated_time=self.told)
    def try_change_playback_position_async(self,at):self.pressed.append(('seek',at));return Done(True)
    def get_playback_info(self):return NS(playback_status=self.status,controls=NS(is_playback_position_enabled=bool(self.length)))
    def try_toggle_play_pause_async(self):self.pressed.append('play');return Done(True)
    def try_play_async(self):self.pressed.append('start');self.status=4;return Done(True)
    def try_pause_async(self):self.pressed.append('pause');self.status=5;return Done(True)
class Players:
    def __init__(self,current,*others):self.current,self.all=current,[p for p in (current,*others) if p]
    def get_current_session(self):return self.current
    def get_sessions(self):return list(self.all)
def show(current,*others,prefer=''):
    native.manager=Players(current,*others);native.preferred=prefer;native.artkey=None;native.last='';native.switched=None;return native.media()

# An app left open with nothing loaded is not a song: Drift falls back to its own ambient tracks.
empty=Player('Cosmotune.exe')
assert show(empty)=={},'an empty player must not show as Untitled'
assert native.sources==[],native.sources
# A real track in another app wins over the empty one Windows calls current.
song=Player('Spotify.exe','A song','A band',status=5,length=200)
got=show(empty,song);assert got['title']=='A song' and got['app']=='Spotify',got
assert native.sources==['Spotify.exe'],native.sources
# Of several, the one playing goes first.
radio=Player('Chrome','Radio','Station',status=4)
assert show(empty,song,radio)['title']=='Radio'
# Something playing without a name still counts, and is called by its app.
quiet=Player('Microsoft.ZuneMusic_8wekyb3d8bbwe!Microsoft.ZuneMusic',status=4)
got=show(quiet);assert got['playing'] and got['title']=='' and got['app']=='ZuneMusic',got
# The one playing is shown even when Windows calls a paused one current (a paused video in Brave, music in Cosmotune).
video=Player('Brave','A video','A channel',status=5);music=Player('Cosmotune.exe','A tune','A singer',status=4)
assert show(video,music)['title']=='A tune','the playing player must win over a paused current one'
# A pick wins among players that are playing; a paused pick gives way to one that plays.
both=Player('Spotify.exe','Other tune','Band',status=4)
assert show(music,both,prefer='Spotify.exe')['title']=='Other tune'
assert show(radio,song,prefer='Spotify.exe')['title']=='Radio'
# With nothing playing, the pick is shown, then Windows' current one.
song.status=5;assert show(video,song,prefer='Spotify.exe')['title']=='A song' and show(video,song)['title']=='A video'
# The clock. Windows keeps a position together with the time it was told, and many players tell it only once a song.
import playhead,datetime as dt
class Now:
    at=1000.
    def time(self):return dt.datetime(2026,12,23,12,tzinfo=dt.timezone.utc).timestamp()+self.at
    def monotonic(self):return self.at
now=playhead.time=Now();stamp=lambda ago:dt.datetime.fromtimestamp(now.time()-ago,dt.timezone.utc)
tune=Player('Cosmotune.exe','A tune','A singer',status=4,length=254);native.heads.clear()
def clock(p=tune):native.manager=Players(p);return round(native.media()['pos'],1)
tune.told=stamp(219.5);assert clock()==219.5,'the song is as far as the time since the player told its position'
now.at+=1.5;assert clock()==221.,'and goes on from there, not back to 0'
tune.status=5;assert clock()==221.;now.at+=60;assert clock()==221.,'a pause holds it, even when the player says nothing about it'
tune.status=4;assert clock()==221.;now.at+=2;assert clock()==223.,'and it goes on after the pause'
native.media('seek',30);assert clock()==30.;now.at+=1;assert clock()==31.,'a jump made in Drift counts, also when the player does not repeat it'
tune.at,tune.told=90,stamp(0);assert clock()==90.,'the word of the player wins'
tune.title='Next tune';assert clock()==0.,'a new song starts at 0, also before the player tells its position'
tune.at,tune.told=0,stamp(3);assert clock()==3.
native.media('seek',60);clock();now.at+=300;assert clock()==60.,'minutes on another player, or asleep, are not part of the song';now.at+=2;assert clock()==62.
native.media('seek',250);clock();now.at+=15;assert clock()==254.,'never past the end'
odd=Player('Old.exe','Old tune','Band',status=4,length=200);odd.told=dt.datetime(1601,1,1,tzinfo=dt.timezone.utc);assert clock(odd)==0.
now.at+=2;assert clock(odd)==2.,'a player without a usable time is counted by Drift itself'
odd.at,odd.told=50,stamp(-30);assert clock(odd)==50.,'a time in the future does not count'
paused=Player('Paused.exe','Held','Band',status=5,length=200);paused.at,paused.told=70,stamp(500);assert clock(paused)==70.
clock();assert clock(paused)==70. and clock()==254.,'every player keeps its own clock'
playhead.time=time;native.heads.clear()
# A pick that is empty is dropped.
assert show(song,empty,prefer='Cosmotune.exe')['title']=='A song'
# The players list: playing first, readable names, the shown one marked, empty ones left out, three at most.
got=show(video,empty,music,song)
assert [(a['id'],a['app'],a['playing'],a['shown']) for a in got['players']]==[('Cosmotune.exe','Cosmotune',True,True),('Brave','Brave',False,False),('Spotify.exe','Spotify',False,False)],got['players']
assert got['players'][0]['title']=='A tune' and got['players'][0]['artist']=='A singer'
extra=Player('Chrome','Fourth','Someone')
assert len(show(video,music,song,extra)['players'])==3
assert show(music)['players']==[{'id':'Cosmotune.exe','app':'Cosmotune','title':'A tune','artist':'A singer','playing':True,'shown':True}]
# Switching plays the chosen player and pauses the one that was playing.
video.pressed.clear();music.pressed.clear();video.status,music.status=5,4
native.manager=Players(video,music);native.preferred=''
got=native.media('switch','Brave')
assert music.pressed==['pause'] and video.pressed==['start'],(music.pressed,video.pressed)
assert native.preferred=='Brave' and got['title']=='A video' and got['playing'],got
# Switching to the one already playing presses nothing and only shows it.
video.pressed.clear();music.pressed.clear()
assert native.media('switch','Brave')['title']=='A video' and video.pressed==[] and music.pressed==[]
# A player that closed meanwhile cannot be switched to.
try:native.media('switch','Gone.exe');raise AssertionError('a missing player must fail')
except RuntimeError:pass
# Players that take a moment to report the change: the switch shows the target as playing at once, and the next readings keep it.
class Slow(Player):
    def try_play_async(self):self.pressed.append('start');return Done(True)
    def try_pause_async(self):self.pressed.append('pause');return Done(True)
tube=Slow('Brave','A video','A channel',status=5);tunes=Slow('Cosmotune.exe','A tune','A singer',status=4)
native.manager=Players(tube,tunes);native.preferred='';native.switched=None;native.last=''
got=native.media('switch','Brave')
assert got['title']=='A video' and got['playing'],got
assert [(a['id'],a['playing']) for a in got['players']][:2]==[('Brave',True),('Cosmotune.exe',False)],got['players']
assert native.media()['title']=='A video','a reading straight after a switch must not flick back'
native.switched=('Brave',time.monotonic()-10)
assert native.media()['title']=='A tune','once the moment has passed, what Windows reports counts again'
# A player that refuses to play leaves the others playing.
class Stuck(Player):
    def try_play_async(self):self.pressed.append('start');return Done(False)
stuck=Stuck('Brave','A video','A channel',status=5);music=Player('Cosmotune.exe','A tune','A singer',status=4)
native.manager=Players(stuck,music);native.preferred='';native.switched=None
try:native.media('switch','Brave');raise AssertionError('a refused play must fail')
except RuntimeError:pass
assert music.pressed==[] and music.status==4,'nothing pauses when the chosen player will not play'
# Pausing the shown player keeps it shown, even when Windows calls another one current.
video=Player('Brave','A video','A channel',status=5);music=Player('Cosmotune.exe','A tune','A singer',status=4)
assert show(video,music)['title']=='A tune'
music.status=5;assert native.media()['title']=='A tune','a pause must not flip to the paused video'
# The shown player is always in the row, even as the fourth.
a,b,c,d=(Player(n,n+' title','x',status=5) for n in ('One','Two','Three','Four'))
got=show(a,b,c,d,prefer='Four')
assert got['title']=='Four title' and [p['id'] for p in got['players']]==['One','Two','Four'] and got['players'][2]['shown'],got['players']
# Readable names: Windows' own name for Store apps, the package otherwise, and known browsers.
native.store_name=lambda aumid:'Media Player' if 'ZuneMusic' in aumid else None
native.known.clear()
assert native.app_name('Microsoft.ZuneMusic_8wekyb3d8bbwe!Microsoft.ZuneMusic')=='Media Player'
assert native.app_name('AppleInc.AppleMusicWin_nzyj5cx40ttqa!App')=='AppleMusicWin'
assert [native.app_name(n) for n in ('308046B0AF4A39CB','MSEdge','Chrome','Cosmotune.exe','C:\\Apps\\Odd:Player.exe')]==['Firefox','Edge','Chrome','Cosmotune','Odd:Player']
native.store_name=lambda aumid:None
# Ids with odd characters still work.
odd=Player('C:\\Apps\\Odd:Player.exe','Odd tune','Odd',status=5);native.manager=Players(music,odd);native.preferred=''
assert native.media('switch','C:\\Apps\\Odd:Player.exe')['title']=='Odd tune'
# A normal track still plays and pauses its own app.
song.pressed.clear();native.manager=Players(song);native.media('play');assert song.pressed==['play']
# The row of players in the media panel. Stand-ins again: the app never asks the real players here.
import os,time,tempfile
from pathlib import Path
sys.path.insert(0,'build')
from film import Film,finish
native.media=lambda action=None,value=0:{}
film=Film(size=(560,340),updates='Off',themeSync=False,claude=False,pet=False,media=True)
h=film.h;i=film.i;s=h.studio;asked=[]
h.media=lambda k,v=0:asked.append((k,v))
shots=Path(os.environ.get('DRIFT_SHOTS',tempfile.gettempdir()))
def players(*rows):return [dict(id=a,app=b,title=c,artist=d,playing=e,shown=f) for a,b,c,d,e,f in rows]
two=players(('Cosmotune.exe','Cosmotune','A tune','A singer',True,True),('Brave','Brave','A video with a long title that will not fit','A channel',False,False))
def track(rows):
    # As the app does when a reading arrives: store it, then let every notch resize.
    h.track=dict(title='A tune',artist='A singer',playing=True,app='Cosmotune',pos=42,duration=245,seek=True,players=rows,received=time.monotonic());h.refresh()
keys=lambda:{k for _,k in i.items}
track(two[:1]);film.open('Home');film.run(.6,False)
alone=i.wide('Home')[1]
assert not any(k.startswith('player:') for k in keys()),'one player needs no row'
track(two);film.run(.6,False)
assert i.wide('Home')[1]==alone+40,(i.wide('Home'),alone)
assert abs(i.ht-(alone+40))<2,('the open panel grows when a second player appears',i.ht,alone)
assert {'player:Cosmotune.exe','player:Brave'}<=keys(),sorted(keys())
film.still(shots/'players-two.png')
three=two+players(('Spotify.exe','Spotify','Another song','A band',False,False))
track(three);film.run(.4,False);film.still(shots/'players-three.png')
assert 'player:Spotify.exe' in keys()
# A tap switches to that player: Drift asks for it to be shown and played.
film.tap('player:Brave',keep=False);film.run(.2,False)
assert asked==[('switch','Brave')],asked
# During a Drift ambient track, a tap leaves the ambient track for the player.
asked.clear();s.forced=True;s.ambient.playing=True
film.tap('player:Spotify.exe',keep=False);film.run(.2,False)
assert asked==[('switch','Spotify.exe')] and not s.forced and not s.ambient.playing,(asked,s.forced,s.ambient.playing)
# Odd ids still reach the right player.
asked.clear();track(players(('C:\\Apps\\Odd:Player.exe','Odd','Odd tune','Odd',False,False))+two)
film.run(.3,False);film.tap('player:C:\\Apps\\Odd:Player.exe',keep=False)
assert asked==[('switch','C:\\Apps\\Odd:Player.exe')],asked
# A switch that fails keeps the players on screen and reads again at once.
track(two);h.next['media']=time.time()+99;i.hud=''
h.receive('switch',None,RuntimeError('Player closed'))
assert h.track.get('players')==two and h.next['media']==0 and i.hud=='Card',(h.track.get('players'),h.next['media'],i.hud)
i.hud=''
queued=[];keep=h.job;h.job=lambda k,fn:queued.append(k)
type(h).media(h,'switch','Brave');type(h).media(h,'play')
h.job=keep
assert queued==['switch','control'],queued
# Lyrics keep the row too, 40 px further down.
track(two);film.open('Lyrics');film.run(.4,False)
assert 'player:Brave' in keys() and i.wide('Lyrics')[1]==378+40,i.wide('Lyrics')
film.still(shots/'players-lyrics.png')
# The source menu names players the same way, and picking one switches to it.
native.sources=['Cosmotune.exe','Brave'];asked.clear()
menu=dict(s.source_choices())
assert 'Cosmotune' in menu and 'Brave' in menu,list(menu)
menu['Brave']();assert asked==[('switch','Brave')],asked
print('All media player checks passed')
finish(0)
