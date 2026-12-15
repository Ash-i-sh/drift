"""Checks which player Drift shows, using stand-ins for the players Windows reports. No real player is touched.

    python build/media_test.py"""
import sys;sys.path.insert(0,'app')
import native
from types import SimpleNamespace as NS
class Done:
    def __init__(self,v):self.v=v
    def get(self):return self.v
class Player:
    """One app's entry in Windows' list of media players."""
    def __init__(self,app,title='',artist='',status=5,length=0):
        self.source_app_user_model_id=app;self.title,self.artist,self.status,self.length=title,artist,status,length;self.pressed=[]
    def try_get_media_properties_async(self):return Done(NS(title=self.title,artist=self.artist,thumbnail=None))
    def get_timeline_properties(self):return NS(position=NS(total_seconds=lambda:0.),end_time=NS(total_seconds=lambda:float(self.length)))
    def get_playback_info(self):return NS(playback_status=self.status,controls=NS(is_playback_position_enabled=bool(self.length)))
    def try_toggle_play_pause_async(self):self.pressed.append('play');return Done(True)
class Players:
    def __init__(self,current,*others):self.current,self.all=current,[p for p in (current,*others) if p]
    def get_current_session(self):return self.current
    def get_sessions(self):return list(self.all)
def show(current,*others,prefer=''):
    native.manager=Players(current,*others);native.preferred=prefer;native.artkey=None;return native.media()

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
# The chosen source is kept while it has something, and dropped when it is empty.
assert show(radio,song,prefer='Spotify.exe')['title']=='A song'
assert show(song,empty,prefer='Cosmotune.exe')['title']=='A song'
# A normal track still plays and pauses its own app.
native.manager=Players(song);native.media('play');assert song.pressed==['play']
print('All media player checks passed')
