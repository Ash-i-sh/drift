"""Validate optional, data-only animation clips for imported PNG sprites."""
import json
import re

FILENAME = 'drift-actions.json'
MAX_BYTES = 65_536
MAX_ACTIONS = 25
MAX_SAMPLES = 128
POSES = {'idle','walk','hang','climb','drag','air','sit','front','side','reach','crouch','land','greet','fish','hat','map','puzzled','echo'}
SWORD_EFFECTS = ('crosscut','drawcut','vortex','inferno','asura','practice','weights',
                 'polish','toast','lost','nap','relay')
CHEF_EFFECTS = ('dinner','buffet','flambe','snackraid','diable','ifrit','concasse','tablekick',
                'trio','rivals','argument','skywalk','flambage','dodge','coffee','hearts','prep','shine')
NAVIGATOR_EFFECTS = ('smitten','thunder','squall','mirage','stolen','cyclone','wrongway','rain',
                     'gustsword','hoard','forecast','parasail','climatact','chart','siesta',
                     'berry','shopping','brush','compass')
SNIPER_EFFECTS = ('kabuto','firebird','greens','wolf','triple','sniperking','haki','candy',
                  'rubberlaunch','talltale','beetle','stray','treasurehit','kitchen','shipwright',
                  'workshop','banner','hide','balance','grapple')
DOCTOR_EFFECTS = ('monster','ballthief','invention','guardpoint','praise','heavylift',
                  'sleepyexam','gallop','raincold','horncharge','triage','kungfu',
                  'candyfloss','tinyride','brainpoint','hatdrop','hiding','fever','backpack','rumble')
FLEUR_EFFECTS = ('seis','headpats','lunchtrap','demonio','puppets','gigantesco','tickles',
                 'wings','cradle','cuerpo','wrongturn','heartcatch','chartroom','poneglyph',
                 'petaljump','stairs','cursorbloom','booknap','cafe','milfleur')
CYBORG_EFFECTS = ('superpose','cannonwork','strongright','misbutton','radical','roboeyes',
                  'shoulders','weaponsleft','shipyard','coupvent','crossedwires','general',
                  'skybridge','stoneface','hairdial','receipt','superchef','skywalksteel',
                  'gps','repair','notchweld','colacell','speakers','delivery','jetpack')
BROOK_EFFECTS = ('soulking','wigtheft','soulflight','skulltest','soulsolid','ampoverload',
                 'humming','iceduel','iceglide','ghostreader','scatterbones','ghoststorm',
                 'afropanic','milkservice','yohoho','campfire','milkheal','ghostvisit',
                 'hookedcane','serenade','midnightshow','crewjam','rebuild','spotlight','skulljuggle')
JINBE_EFFECTS = ('karate','bottomless','brickfist','splitwave','waterbullet','steamkick',
                 'whirlthrow','stormtide','waterguard','watersling','surfbreak','bubbleride',
                 'stillwater','readingpool','hightide','backfire','tiller','washaway',
                 'deepdive','lifeguard','splashdown','tidepool','lookout','currentride','fullsail')
EFFECTS = JINBE_EFFECTS + BROOK_EFFECTS + CYBORG_EFFECTS + FLEUR_EFFECTS + DOCTOR_EFFECTS + SNIPER_EFFECTS + NAVIGATOR_EFFECTS + CHEF_EFFECTS + SWORD_EFFECTS + ('impact','sleep','snack','cheer','balloon','barrage','angler','treasure','resolve','rocket','gust')
_OPTIONS = ('walk','effect','cue')
MAX_POSE_SAMPLES = 32  # Sequence cap in real.Parts.
_ID = re.compile(r'[a-z][a-z-]{0,17}')
FRAME_NUMBER = r'(?:0[1-9]|[1-8][0-9]|9[0-6])'
_FRAME = re.compile('frame-'+FRAME_NUMBER)


def _object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate JSON field.')
    return obj


def validate(clips, parts):
    """Check the internal parts.json form as well as every imported clip."""
    if not isinstance(clips,dict) or len(clips)>MAX_ACTIONS:
        raise ValueError(f'A sprite may have at most {MAX_ACTIONS} actions.')
    for key,clip in clips.items():
        if not isinstance(key,str) or not key.startswith('clip-') or not _ID.fullmatch(key[5:]):
            raise ValueError('Use 1–18 lowercase letters and hyphens for each action ID, starting with a letter.')
        if not isinstance(clip,dict) or clip.keys()-_OPTIONS!={'title','frames','ms'}:
            raise ValueError('Invalid sprite action fields.')
        title,frames,times = clip['title'],clip['frames'],clip['ms']
        if (not isinstance(title,str) or not 1<=len(title)<=48 or not title.isprintable()
                or title.strip()!=title or '<' in title or '>' in title):
            raise ValueError('Each sprite action needs a short plain-text title, up to 48 characters.')
        if (not isinstance(frames,list) or not isinstance(times,list)
                or not 1<=len(frames)<=MAX_SAMPLES or len(frames)!=len(times)):
            raise ValueError('Each sprite action needs 1–128 timed frames.')
        if any(not isinstance(k,str) or not _FRAME.fullmatch(k) or k not in parts for k in frames):
            raise ValueError('An action references a missing or empty sprite frame.')
        if any(type(ms) is not int or not 16<=ms<=1500 for ms in times):
            raise ValueError('Each frame must last 16–1500 milliseconds.')
        if not 200<=sum(times)<=12000:
            raise ValueError('Each action must last 200–12000 milliseconds.')
        if 'walk' in clip and (type(clip['walk']) is not int or not 8<=clip['walk']<=72):
            raise ValueError('Action walk distance must be an integer from 8 to 72 body units.')
        if 'effect' in clip:
            if clip['effect'] not in EFFECTS:
                raise ValueError('Unknown sprite effect. Choose one of '+', '.join(EFFECTS)+'.')
            if type(clip.get('cue')) is not int or not 0<=clip['cue']<len(frames):
                raise ValueError('Each effect needs a cue pointing to a sample, starting at zero.')
        elif 'cue' in clip:
            raise ValueError('A cue needs a sprite effect.')
    return clips


def parse(data, images):
    """Translate numbered samples. Keep anchor coordinates on the full-size source canvas."""
    if not 0<len(data)<=MAX_BYTES:
        raise ValueError('drift-actions.json must be between 1 byte and 64 KiB.')
    try:
        doc = json.loads(data.decode('utf-8-sig'),object_pairs_hook=_object)
    except (ValueError,RecursionError) as exc:
        raise ValueError('Use valid UTF-8 JSON with no duplicate fields in drift-actions.json.') from exc
    if (not isinstance(doc,dict) or doc.keys()-{'version','actions','anchors','poses','portrait'}
            or type(doc.get('version')) is not int or doc['version']!=1):
        raise ValueError('Expected version 1 with actions and optional anchors, poses or portrait in drift-actions.json.')
    actions = doc.get('actions')
    if not isinstance(actions,list) or not 1<=len(actions)<=MAX_ACTIONS:
        raise ValueError(f'Provide 1–{MAX_ACTIONS} actions in drift-actions.json.')
    clips = {}
    for entry in actions:
        if (not isinstance(entry,dict) or entry.keys()-_OPTIONS!={'id','title','frames'}
                or not isinstance(entry['id'],str)):
            raise ValueError('Use id, title, frames and optional walk, effect and cue fields for each action.')
        key = 'clip-'+entry['id']
        if key in clips:
            raise ValueError('Each sprite action ID must be unique.')
        samples = entry['frames']
        if not isinstance(samples,list) or not 1<=len(samples)<=MAX_SAMPLES:
            raise ValueError('Each sprite action needs 1–128 timed frames.')
        frames,times = [],[]
        for sample in samples:
            if (not isinstance(sample,list) or len(sample)!=2 or type(sample[0]) is not int
                    or sample[0] not in images):
                raise ValueError('Use [frame number, milliseconds] pairs that reference visible PNGs.')
            frames.append(f'frame-{sample[0]:02}')
            times.append(sample[1])
        options = {name:entry[name] for name in _OPTIONS if name in entry}
        clips[key] = dict(title=entry['title'],frames=frames,ms=times,**options)
    validate(clips,{f'frame-{frame:02}' for frame in images})

    entries = doc.get('anchors',{})
    source = {str(frame):img for frame,(img,_) in images.items()}
    if not isinstance(entries,dict) or entries.keys()-source.keys():
        raise ValueError('Each anchor must name an existing, visible PNG by its frame number.')
    anchors = {}
    for number,points in entries.items():
        if not isinstance(points,dict) or not points or points.keys()-{'foot','grip','carry'}:
            raise ValueError('Sprite frames support foot, grip and carry anchors only.')
        image = source[number]
        for point in points.values():
            # Positive range tests reject NaN, infinities and coordinates beyond the image.
            if (not isinstance(point,list) or len(point)!=2 or
                    any(type(n) not in (int,float) or not 0<=n<=limit
                        for n,limit in zip(point,(image.width(),image.height())))):
                raise ValueError('Use [x, y] anchors inside the original PNG.')
        anchors[int(number)] = points
    poses = doc.get('poses',{})
    if not isinstance(poses,dict) or poses.keys()-POSES:
        raise ValueError('Unknown sprite pose. Use one of '+', '.join(sorted(POSES))+'.')
    motion = {}
    for name,numbers in poses.items():
        if (not isinstance(numbers,list) or not 1<=len(numbers)<=MAX_POSE_SAMPLES
                or any(type(n) is not int or n not in images for n in numbers)):
            raise ValueError('Each pose needs 1–32 frame numbers that reference visible PNGs.')
        motion[name] = [f'frame-{n:02}' for n in numbers]

    portrait = None
    if 'portrait' in doc:
        pair = doc['portrait']
        if (not isinstance(pair,list) or len(pair)!=2
                or any(type(n) is not int or n not in images for n in pair)):
            raise ValueError('Use two visible PNG frame numbers for the open and closed portrait.')
        if images[pair[0]][0].size()!=images[pair[1]][0].size():
            raise ValueError('Use the same canvas dimensions for both portrait images.')
        portrait = tuple(pair)
    return clips,anchors,motion,portrait


def place(image, bottom, scale, floor, anchors):
    """Mirror source coordinates once, before the importer resamples large images."""
    w,h = image.width(),image.height()
    fx,fy = anchors.get('foot',(w/2,bottom))
    part = {'box':[(fx-w)*scale,floor-fy*scale,w*scale,h*scale]}
    for name in ('grip','carry'):
        if name in anchors:
            x,y = anchors[name]
            px,py = (fx-x)*scale,floor+(y-fy)*scale
            if max(abs(px),abs(py))>32:
                raise ValueError('Keep grip and carry anchors within 32 body units of the sprite origin.')
            part[name+'-x'],part[name+'-y'] = px,py
    return part
