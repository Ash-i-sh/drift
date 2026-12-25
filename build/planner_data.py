"""How large the planner's page is.   python build/planner_data.py   Fails above 12 MB in the package."""
import sys,zlib;from pathlib import Path
WEB=Path(__file__).resolve().parents[1]/'planner'/'web';LIMIT=12
READY={'.webp','.jpg','.png','.woff2','.mp3','.ogg'}   # these do not get smaller in a package
def sizes(folder=WEB):
    """[(name, bytes in the package)] of every file that ships."""
    return [(p.relative_to(folder).as_posix(),len(data) if p.suffix in READY else len(zlib.compress(data,9))) for p in sorted(Path(folder).rglob('*')) if p.is_file() for data in (p.read_bytes(),)]
def main():
    rows=sizes();total=sum(n for _,n in rows)
    for name,n in rows:
        if n>40000:print(f'{n/1e6:7.2f} MB  {name}')
    print(f'{total/1e6:7.2f} MB  together, packed (limit {LIMIT})')
    if total>LIMIT*1e6:print('FAIL the planner is too large for the package');return 1
    return 0
if __name__=='__main__':sys.exit(main())
