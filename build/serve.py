"""Local website preview with range requests, which browsers need to seek in videos. python build/serve.py"""
import http.server,os,re
from functools import partial
from pathlib import Path
class Web(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
    def end_headers(self):self.send_header('Cache-Control','no-store');self.send_header('Accept-Ranges','bytes');super().end_headers()
    def do_GET(self):
        m=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range') or '');path=Path(self.translate_path(self.path))
        if not m or not path.is_file():return super().do_GET()
        size=path.stat().st_size;a=int(m[1]);b=min(int(m[2] or size-1),size-1)
        if a>b:self.send_error(416);return
        self.send_response(206);self.send_header('Content-Type',self.guess_type(str(path)));self.send_header('Content-Range',f'bytes {a}-{b}/{size}');self.send_header('Content-Length',str(b-a+1));self.end_headers()
        with path.open('rb') as f:
            f.seek(a)
            try:self.wfile.write(f.read(b-a+1))
            except OSError:pass
http.server.ThreadingHTTPServer(('127.0.0.1',8737),partial(Web,directory=str(Path(__file__).resolve().parent.parent/'website'))).serve_forever()
