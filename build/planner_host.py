"""Builds the window of the planner with the compiler that is part of Windows.

    python build/planner_host.py [folder]        (no name: dist/planner-window)"""
import json,os,shutil,struct,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HOST=ROOT/'planner/host';NEEDS=('Microsoft.Web.WebView2.Core.dll','WebView2Loader.dll')
def tools():return Path(os.environ.get('DRIFT_TOOLS',ROOT/'toolchain')).resolve()/'webview2'
def smaller(data,sizes=(16,20,24,32,40,48,64)):
    """Drift's icon in every size the taskbar and the window list ask for. The file holds only the 128 px one, and Windows makes that one rough."""
    size,at=struct.unpack('<II',data[14:22]);big=data[at:at+size];side=struct.unpack('<i',big[4:8])[0];rows=big[40:40+side*side*4]
    def spans(n):
        # Which source pixels lie under each new one, and how much of each.
        step=side/n;out=[]
        for j in range(n):
            a,b=j*step,(j+1)*step;out.append([(k,min(b,k+1)-max(a,k)) for k in range(int(a),min(side,int(b-1e-9)+1))])
        return out
    def scaled(n):
        s=spans(n);out=bytearray()
        for ys in s:
            for xs in s:
                blue=green=red=alpha=area=0
                for y,h in ys:
                    for x,w in xs:
                        q=(y*side+x)*4;p=h*w;a=rows[q+3]*p;blue+=rows[q]*a;green+=rows[q+1]*a;red+=rows[q+2]*a;alpha+=a;area+=p
                out+=bytes((round(blue/alpha),round(green/alpha),round(red/alpha),round(alpha/area))) if alpha else bytes(4)
        mask=bytes((n+31)//32*4*n);return struct.pack('<IiiHHIIiiII',40,n,n*2,1,32,0,len(out)+len(mask),0,0,0,0)+bytes(out)+mask
    shots=[(n,scaled(n)) for n in sizes]+[(side,big)];head=struct.pack('<HHH',0,1,len(shots));at=6+16*len(shots)
    for n,b in shots:head+=struct.pack('<BBBBHHII',n&255,n&255,0,0,1,32,len(b),at);at+=len(b)
    return head+b''.join(b for _,b in shots)
def build(out):
    """DriftPlanner.exe and the two files of Microsoft it needs, in the folder out."""
    out=Path(out).resolve();box=tools();lost=[n for n in NEEDS if not (box/n).is_file()]
    if lost:raise SystemExit(f'The planner window needs {" and ".join(lost)} in {box}. They are in the package Microsoft.Web.WebView2 from nuget.org.')
    csc=next(Path(os.environ.get('WINDIR','C:/Windows'),'Microsoft.NET/Framework64').glob('v4*/csc.exe'));out.mkdir(parents=True,exist_ok=True);exe=out/'DriftPlanner.exe'
    version=json.loads((ROOT/'app/channel.json').read_text('utf-8-sig'))['version']
    with tempfile.TemporaryDirectory() as t:
        t=Path(t);(t/'planner.ico').write_bytes(smaller((ROOT/'app/Drift.ico').read_bytes()))
        (t/'Version.cs').write_text(f'[assembly: System.Reflection.AssemblyVersion("{version}")]\n','utf8')
        subprocess.run([str(csc),'/nologo','/optimize+','/warnaserror+','/target:winexe','/platform:x64','/win32icon:'+str(t/'planner.ico'),'/win32manifest:'+str(HOST/'Planner.manifest'),'/r:System.Windows.Forms.dll','/r:System.Drawing.dll','/r:'+str(box/NEEDS[0]),'/out:'+str(exe),str(HOST/'Planner.cs'),str(t/'Version.cs')],check=True)
    for n in NEEDS:shutil.copy(box/n,out/n)
    return [exe,*(out/n for n in NEEDS)]
if __name__=='__main__':
    for p in build(sys.argv[1] if len(sys.argv)>1 else ROOT/'dist/planner-window'):print(p.name,p.stat().st_size)
