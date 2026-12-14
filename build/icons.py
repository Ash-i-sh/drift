"""Write website/icons.js with only the Phosphor icons the page uses."""
import re,json
from pathlib import Path
names=set(re.findall(r'data-icon="([\w-]+)"',Path('website/index.html').read_text('utf8')))
names|={n for n in re.findall(r"'([a-z][a-z-]*)'",Path('website/notch.js').read_text('utf8')) if any(((Path(__import__('os').environ.get('DRIFT_TOOLS','toolchain'))/'icons/assets')/k/f'{n}.svg').exists() for k in ('regular','fill'))}
names=sorted(names);out={}
for n in names:out[n]=((Path(__import__('os').environ.get('DRIFT_TOOLS','toolchain'))/'icons/assets')/('fill' if n.endswith('-fill') else 'regular')/f'{n}.svg').read_text('utf8').strip().replace('<svg ','<svg aria-hidden="true" ')
Path('website/icons.js').write_text('// Phosphor Icons, MIT. See assets/Phosphor-license.txt\nconst icons='+json.dumps(out)+'\n','utf8',newline='\n');print(len(names),'icons')
