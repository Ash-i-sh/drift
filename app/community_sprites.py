"""Import conventional Shimeji-ee PNG sets into Drift's local character library."""
from collections import defaultdict
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import tempfile
import zipfile

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
import sprite_clips

FRAME = re.compile(r'shime([1-9]|'+sprite_clips.FRAME_NUMBER+r')\.png', re.IGNORECASE)
MAX_SOURCE = 40_000_000
MAX_FRAME = 2_000_000
MAX_SETS = 16
MAX_FILES = 4096
MAX_PIXELS = 16_000_000
FOOT = 10


def supported_frame(name, authored):
    # A regular Shimeji folder may have unrelated files beyond the traditional
    # 46 frames. Keep those out of its identity, byte budget and image decoder.
    match = FRAME.fullmatch(name)
    return match and (authored or int(match[1])<=46)


def folder_frames(source):
    count = 0
    for directory, folders, names in os.walk(source, followlinks=False):
        directory = Path(directory)
        folders[:] = sorted(name for name in folders if not name.startswith('.'))
        if len(directory.relative_to(source).parts) >= 5:
            folders.clear()
        count += 1 + len(folders) + len(names)
        if count > MAX_FILES:
            raise ValueError('Choose a smaller folder containing the Shimeji images.')
        authored = any(name.lower()==sprite_clips.FILENAME for name in names)
        for name in sorted(names):
            sidecar = name.lower()==sprite_clips.FILENAME
            if supported_frame(name,authored) or sidecar:
                file = directory / name
                if file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(source):
                    yield PurePosixPath(file.relative_to(source).as_posix()), file.stat().st_size, lambda file=file: file.open('rb')
                elif sidecar:
                    raise ValueError('drift-actions.json must be a regular file inside the sprite folder.')


def zip_frames(archive):
    entries = archive.infolist()
    if len(entries) > MAX_FILES:
        raise ValueError('Choose a ZIP containing only the sprite packs you want to import.')
    def files():
        for entry in entries:
            path = PurePosixPath(entry.filename.replace('\\','/'))
            if not entry.is_dir() and '__MACOSX' not in path.parts:
                yield path,entry
    # An action file may follow its images in the archive. Opt in per folder.
    authored = {path.parent for path,_ in files() if path.name.lower()==sprite_clips.FILENAME}
    for path,entry in files():
        if not supported_frame(path.name,path.parent in authored) and path.name.lower()!=sprite_clips.FILENAME:
            continue
        if path.is_absolute() or '..' in path.parts or any(':' in part for part in path.parts):
            raise ValueError('The ZIP contains an invalid sprite path.')
        yield path, entry.file_size, lambda entry=entry: archive.open(entry)


def read_frame(data):
    if len(data)<24 or data[:16]!=b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR':
        raise ValueError('A sprite is not a valid PNG.')
    width,height=struct.unpack('>II',data[16:24])
    if not (1<=width<=1024 and 1<=height<=1024):
        raise ValueError('Each sprite must fit within 1024 by 1024 pixels.')
    image=QImage.fromData(data)
    if image.isNull() or (image.width(),image.height())!=(width,height):
        raise ValueError('A sprite could not be decoded.')
    return image.flipped(Qt.Horizontal).convertToFormat(QImage.Format_RGBA8888)


def visible_bounds(image):
    alpha=bytes(image.constBits())
    w,h,stride=image.width(),image.height(),image.bytesPerLine()
    top,left,bottom,right=h,w,0,0
    for y in range(h):
        row=alpha[y*stride+3:y*stride+w*4:4]
        ink=row.lstrip(b'\0')
        if ink:
            top=min(top,y)
            bottom=y+1
            left=min(left,w-len(ink))
            right=max(right,len(row.rstrip(b'\0')))
    return (left,top,right,bottom) if bottom else None


def display_name(path,source):
    name=path.name
    if not name or name.lower()=='img':
        name=source.stem if source.is_file() else source.name
    return ' '.join(re.sub(r'[\x00-\x1f\x7f]','',name).replace('_',' ').replace('-',' ').split())[:40] or 'Shimeji'


def write_actor(destination, source, parent, frames, sidecar=None):
    name=display_name(parent,source)
    slug=re.sub(r'[^a-z0-9]+','-',name.lower()).strip('-')[:22] or 'shimeji'
    digest=hashlib.sha256()
    images={}
    total=0
    for frame,(size,opener) in sorted(frames.items()):
        if not 0<size<=MAX_FRAME:
            raise ValueError('An individual sprite exceeds the 2 MB limit.')
        with opener() as stream:
            data=stream.read(MAX_FRAME+1)
        if len(data)!=size:
            raise ValueError('A sprite changed while Drift was reading it.')
        digest.update(bytes([frame]))
        digest.update(struct.pack('>I',size))
        digest.update(data)
        image=read_frame(data)
        total+=image.width()*image.height()
        if total>MAX_PIXELS:
            raise ValueError('The decoded sprites are too large for one character.')
        if bounds:=visible_bounds(image):
            images[frame]=(image,bounds)
    if 1 not in images:
        raise ValueError('The first sprite, shime1.png, must contain visible artwork.')
    clips,anchors,motion,portrait = {},{},{},None
    if sidecar is not None:
        size,opener = sidecar
        with opener() as stream:
            data = stream.read(sprite_clips.MAX_BYTES+1)
        if len(data)!=size:
            raise ValueError('drift-actions.json changed while Drift was reading it.')
        clips,anchors,motion,portrait = sprite_clips.parse(data,images)
        # Frame numbers start at 1. Zero marks metadata without changing old identities.
        digest.update(b'\x00')
        digest.update(struct.pack('>I',size))
        digest.update(data)
    key=f'import-{slug}-{digest.hexdigest()[:10]}'
    parts=destination/key/'parts'
    parts.mkdir(parents=True,exist_ok=True)
    # Keep one scale across every pose. Align each frame's feet to Drift's floor.
    idle,bounds=images[1]
    scale=min(24/idle.width(),25/(bounds[3]-bounds[1]),32/idle.height())
    metadata={}
    for frame,(image,(_,_,_,bottom)) in images.items():
        part=f'frame-{frame:02}'
        metadata[part]=sprite_clips.place(image,bottom,scale,FOOT,anchors.get(frame,{}))
        if max(image.width(),image.height())>256:
            image=image.scaled(256,256,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        if not image.save(str(parts/f'{part}.png'),'PNG'):
            raise OSError('Could not save an imported sprite.')
    if portrait:
        # Keep both complete canvases. Cropping transparent edges on each blink
        # would move the face as the visible bounds change.
        heads = [images[n][0] for n in portrait]
    else:
        left,top,right,bottom=bounds
        heads = [idle.copy(left,top,right-left,bottom-top)]
    for label,head in zip(('head','head-shut'),heads):
        small = head.scaled(96,96,Qt.KeepAspectRatio,Qt.SmoothTransformation)
        if not small.save(str(parts/(label+'.png')),'PNG'):
            raise OSError('Could not save the imported character portrait.')
    if not portrait:
        shutil.copyfile(parts/'head.png',parts/'head-shut.png')
    w,h=heads[0].width()*scale,heads[0].height()*scale
    info={'box':[-w/2,0,w,h]}
    if portrait:
        info['dedicated']=1
    metadata['head']=metadata['head-shut']=info
    doc={'parts':metadata}
    if clips:
        doc['clips']=clips
    if motion:
        doc['motion']=motion
    (parts/'parts.json').write_text(json.dumps(doc),encoding='utf-8')
    manifest=dict(id=key,name=name,version=1,collection='Imported sprites',body='sprite',
                  colors={'X':'#97dbcb'},head={'rows':['X']},parts='parts',scale=3.1,
                  role='Imported sprite',routine='Walk, swing, and drag your companion.',
                  tricks=['climb','swing','wave'])
    (parts.parent/'character.json').write_text(json.dumps(manifest,ensure_ascii=False),encoding='utf-8')
    return key,name


def install(source, root):
    source=Path(source).resolve(strict=True)
    root.mkdir(parents=True,exist_ok=True)
    with ExitStack() as stack:
        work=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='.sprite-import-',dir=root)))
        if source.is_dir():
            entries=folder_frames(source)
        elif source.suffix.lower()=='.zip' and source.stat().st_size<=MAX_SOURCE:
            entries=zip_frames(stack.enter_context(zipfile.ZipFile(source)))
        else:
            raise ValueError('Choose a sprite folder or a ZIP under 40 MB.')
        groups=defaultdict(dict)
        sidecars={}
        total=0
        for path,size,opener in entries:
            if path.parts and path.parts[0].startswith('.'):
                continue
            if path.name.lower()==sprite_clips.FILENAME:
                if path.parent in sidecars:
                    raise ValueError('Use only one drift-actions.json in each sprite folder.')
                if not 0<size<=sprite_clips.MAX_BYTES:
                    raise ValueError('drift-actions.json must be between 1 byte and 64 KiB.')
                sidecars[path.parent]=(size,opener)
            else:
                number=int(FRAME.fullmatch(path.name).group(1))
                if number in groups[path.parent]:
                    raise ValueError('The pack contains two files for the same sprite frame.')
                groups[path.parent][number]=(size,opener)
            total+=size
            if total>MAX_SOURCE or len(groups)>MAX_SETS or len(sidecars)>MAX_SETS:
                raise ValueError('Import up to 16 characters or 40 MB of sprite images at a time.')
        if any(1 not in groups.get(parent,{}) for parent in sidecars):
            raise ValueError('Place drift-actions.json next to its shime1.png.')
        ready=[(parent,frames) for parent,frames in groups.items() if 1 in frames]
        if not ready:
            raise ValueError('No Shimeji sprites found. The folder or ZIP must contain shime1.png.')
        actors=dict(write_actor(work,source,parent,frames,sidecars.get(parent)) for parent,frames in ready)
        added=[]
        try:
            for key in actors:
                target=root/key
                if target.is_symlink() or target.exists() and not (target/'character.json').is_file():
                    raise OSError('An existing file is blocking the character folder.')
                if not target.exists():
                    (work/key).rename(target)
                    added.append(target)
        except OSError:
            for target in added:
                shutil.rmtree(target,ignore_errors=True)
            raise
    return actors
