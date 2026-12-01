from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse,unquote
import json
import argparse
ROOT=Path(__file__).resolve().parents[1];ASSETS=ROOT.parent/'web_map_data'
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT/'site'),**kwargs)
    def translate_path(self,path):
        part=unquote(urlparse(path).path)
        if part.startswith('/assets/'):
            target=(ASSETS/part[len('/assets/'):]).resolve()
            try:target.relative_to(ASSETS.resolve())
            except ValueError:return str(ROOT/'.does-not-exist')
            return str(target)
        return super().translate_path(path)
    def do_GET(self):
        if urlparse(self.path).path=='/data/config.json':
            body=json.dumps({'dataRoot':'/assets/'}).encode()
            self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body);return
        super().do_GET()
    def log_message(self,*args):pass
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8899);a=p.parse_args()
    print(f'Preview: http://127.0.0.1:{a.port}/',flush=True)
    ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
