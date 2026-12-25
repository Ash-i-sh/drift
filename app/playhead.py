"""How far a song is, from what its player tells Windows.

Windows keeps a position together with the time it was told. Some players tell it again every few seconds, others
only when a song starts. So the time since then counts, and pauses and jumps the player says nothing about are kept here."""
import time
class Playhead:
    def __init__(self):self.song=self.told=None;self.pos=0.;self.at=0.;self.going=False;self.back=-9.
    def read(self,song,pos,stamp,playing,length=0,rate=1.):
        """song tells one track from the next, stamp is when the player told its position (a datetime, or nothing)."""
        now=time.monotonic();told=(pos,stamp);first=self.song is None;there=pos+(self.age(stamp,length) if playing else 0.)*rate
        if told!=self.told:
            # Some players tell where the next song is a moment before they tell its title. Then the song before seems to jump back, or to begin.
            if pos<2 or song==self.song and there<self.pos+(now-self.at)*rate*self.going-2:self.back=now
            elif song!=self.song:self.back=-9.
            self.pos=there
        elif song!=self.song and not first:self.pos=there if now-self.back<3.2 else 0.
        elif self.going and now-self.at<20:self.pos+=(now-self.at)*rate   # Longer means another player was on, or the computer slept.
        self.song,self.told,self.at,self.going=song,told,now,playing
        self.pos=max(0.,min(self.pos,length) if length else self.pos)
        return self.pos
    def jump(self,pos):self.pos=pos;self.at=time.monotonic()
    @staticmethod
    def age(stamp,length):
        try:gone=time.time()-stamp.timestamp()
        except Exception:return 0.   # Nothing told, or a date before computers.
        # Longer ago than the song lasts means the player never keeps this up to date.
        return gone if 0<gone<=(length or 21600) else 0.
