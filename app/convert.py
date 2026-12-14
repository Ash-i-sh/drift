"""Change the format or the size of photos and PDFs on the shelf. Originals are never touched, and everything stays on this computer."""
from core import *
import bridge,tempfile
from PySide6.QtCore import Qt,QBuffer,QByteArray,QIODevice,QStandardPaths
from PySide6.QtGui import QImage,QImageReader,QImageWriter,QPainter,QColor

photos={'.jpg','.jpeg','.png','.webp','.bmp','.gif','.heic','.heif','.hif','.tif','.tiff','.jfif','.ico'}
SMALL=2048
# What the menu offers: key, text, needs photos, needs PDFs
jobs=[('jpg','Photos as JPG',1,0),('png','Photos as PNG',1,0),('webp','Photos as WebP',1,0),('small','Smaller photos, good for email',1,0),('pdf','Photos as one PDF',1,0),
    ('pages','PDF pages as JPG',0,1),('slim','Smaller PDF, pages become pictures',0,1)]
def kinds(paths):
    """Photos and PDFs among these files."""
    ends=[(p,Path(p).suffix.lower()) for p in paths if Path(p).is_file()]
    return [p for p,e in ends if e in photos],[p for p,e in ends if e=='.pdf']
def choices(paths):
    a,b=kinds(paths);return [(k,text) for k,text,pic,doc in jobs if pic and a or doc and b]
def load(path):
    """One photo, turned the right way up."""
    reader=QImageReader(str(path));reader.setAutoTransform(True);reader.setDecideFormatFromContent(True)
    QImageReader.setAllocationLimit(1024);image=reader.read()
    if image.isNull():
        try:image=bridge.odd_photo(path)
        except bridge.Missing:raise
        except Exception as ex:raise bridge.Missing(f'{Path(path).name} could not be opened.') from ex
    if image.isNull():raise bridge.Missing(f'{Path(path).name} could not be opened.')
    return image
def flat(image):
    """JPG has no transparency, so clear areas turn white."""
    if not image.hasAlphaChannel():return image
    out=QImage(image.size(),QImage.Format_RGB32);out.fill(QColor('white'));p=QPainter(out);p.drawImage(0,0,image);p.end();return out
def fit(image,edge):
    return image.scaled(edge,edge,Qt.KeepAspectRatio,Qt.SmoothTransformation) if max(image.width(),image.height())>edge else image
def jpeg(image,quality):
    data=QByteArray();buf=QBuffer(data);buf.open(QIODevice.WriteOnly);w=QImageWriter(buf,b'jpg');w.setQuality(quality);w.setOptimizedWrite(True);ok=w.write(flat(image));buf.close()
    if not ok:raise OSError('Could not write the picture')
    return bytes(data)
def spot(source,tail,ending):
    """A free file name next to the original, or in Downloads when that folder is read only."""
    source=Path(source);folder=source.parent
    if not os.access(folder,os.W_OK):folder=Path(QStandardPaths.writableLocation(QStandardPaths.DownloadLocation))
    for n in range(1,1000):
        to=folder/f'{source.stem}{tail}{"" if n==1 else f" ({n})"}{ending}'
        if not to.exists():return to
    raise OSError('Too many files with this name')
def save(to,data):
    """Write completely or not at all."""
    tmp=to.with_name(to.name+'.drift')
    try:tmp.write_bytes(data);tmp.replace(to)
    finally:tmp.unlink(missing_ok=True)
    return str(to)
def pdf(pages):
    """A PDF from JPG data: rows of (bytes, pixel size, page size in points, grey). The JPGs go in unchanged."""
    out=[b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n'];marks=[]
    def add(body):
        marks.append(sum(map(len,out)));out.append(b'%d 0 obj\n'%len(marks)+body+b'\nendobj\n')
    count=len(pages);add(b'<</Type/Catalog/Pages 2 0 R>>');add(b'<</Type/Pages/Count %d/Kids[%s]>>'%(count,b' '.join(b'%d 0 R'%(3+3*j) for j in range(count))))
    for j,(data,(w,h),(pw,ph),grey) in enumerate(pages):
        n=3+3*j;add(b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 %.2f %.2f]/Resources<</XObject<</I %d 0 R>>>>/Contents %d 0 R>>'%(pw,ph,n+1,n+2))
        add(b'<</Type/XObject/Subtype/Image/Width %d/Height %d/ColorSpace/%s/BitsPerComponent 8/Filter/DCTDecode/Length %d>>stream\n'%(w,h,b'DeviceGray' if grey else b'DeviceRGB',len(data))+data+b'\nendstream')
        draw=b'q %.2f 0 0 %.2f 0 0 cm /I Do Q'%(pw,ph);add(b'<</Length %d>>stream\n'%len(draw)+draw+b'\nendstream')
    start=sum(map(len,out));out.append(b'xref\n0 %d\n0000000000 65535 f \n'%(len(marks)+1)+b''.join(b'%010d 00000 n \n'%m for m in marks)+b'trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n'%(len(marks)+1,start))
    return b''.join(out)
def sheet(image,quality=88,size=None):
    """One PDF page. Photos fit an A4 page in their own direction."""
    image=flat(fit(image,3000));w,h=image.width(),image.height()
    if not size:k=min(*((a/b) for a,b in zip((595,842) if h>=w else (842,595),(w,h))));size=(w*k,h*k)
    return jpeg(image,quality),(w,h),size,image.isGrayscale() and image.format()==QImage.Format_Grayscale8
def run(key,paths):
    """Do one job. Returns the new files and a sentence about the result."""
    pics,docs=kinds(paths);made=[];skipped=0;saved=0
    if key in ('jpg','png','webp'):
        for p in pics:
            if Path(p).suffix.lower() in (('.jpg','.jpeg','.jfif') if key=='jpg' else ('.'+key,)):skipped+=1;continue
            image=load(p)
            if key=='jpg':made.append(save(spot(p,'','.jpg'),jpeg(image,92)));continue
            data=QByteArray();buf=QBuffer(data);buf.open(QIODevice.WriteOnly);w=QImageWriter(buf,key.encode());w.setQuality(86 if key=='webp' else -1)
            if not w.write(image):raise bridge.Missing(f'{Path(p).name} could not be saved as {key.upper()}.')
            buf.close();made.append(save(spot(p,'','.'+key),bytes(data)))
        if not made:return [],f'Already {key.upper()}'
        return made,f'{len(made)} photo{"s"*(len(made)>1)} saved as {key.upper() if key!="webp" else "WebP"}'
    if key=='small':
        for p in pics:
            before=Path(p).stat().st_size;image=fit(load(p),SMALL);clear=image.hasAlphaChannel() and Path(p).suffix.lower() in ('.png','.webp','.ico')
            if clear:
                data=QByteArray();buf=QBuffer(data);buf.open(QIODevice.WriteOnly);w=QImageWriter(buf,b'webp');w.setQuality(82);w.write(image);buf.close();data=bytes(data)
            else:data=jpeg(image,80)
            if len(data)>before*.9:skipped+=1;continue
            saved+=before-len(data);made.append(save(spot(p,' (small)','.webp' if clear else '.jpg'),data))
        if not made:return [],'Already small'
        return made,f'{size(saved)} saved on {len(made)} photo{"s"*(len(made)>1)}'
    if key=='pdf':
        rows=[sheet(load(p)) for p in pics]
        return [save(spot(pics[0],'' if len(pics)==1 else f' and {len(pics)-1} more','.pdf'),pdf(rows))],f'{len(rows)} page{"s"*(len(rows)>1)} in one PDF'
    with tempfile.TemporaryDirectory() as d:
        for n,p in enumerate(docs):
            folder=Path(d)/str(n);folder.mkdir()
            rows=bridge.pdf_pages(p,folder,1800 if key=='pages' else 1300)
            if key=='pages':
                for j,(f,_) in enumerate(rows):made.append(save(spot(p,f' page {j+1}','.jpg'),jpeg(QImage(str(f)),88)))
                continue
            before=Path(p).stat().st_size;data=pdf([sheet(QImage(str(f)),62,points) for f,points in rows])
            if len(data)>before*.9:skipped+=1;continue
            saved+=before-len(data);made.append(save(spot(p,' (small)','.pdf'),data))
    if not made:return [],'Already small'
    return made,f'{len(made)} page{"s"*(len(made)>1)} saved as JPG' if key=='pages' else f'{size(saved)} saved'
def size(n):return f'{n/1e6:.1f} MB' if n>=1e6 else f'{max(1,round(n/1e3))} KB'
