"""Independent, static-only loopback origin for Shadow Dungeon."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
HOST='127.0.0.1:8766'
ROOT=Path(__file__).resolve().parent/'game'
class GameHandler(BaseHTTPRequestHandler):
 def do_GET(self):
  files={'/':('index.html','text/html'),'/game.js':('game.js','application/javascript'),'/game.css':('game.css','text/css')}
  if self.headers.get('Host')!=HOST or self.path not in files: self.send_error(404); return
  name,mime=files[self.path]; data=(ROOT/name).read_bytes(); self.send_response(200); self.send_header('Content-Type',mime+'; charset=utf-8'); self.send_header('Content-Length',str(len(data))); self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"); self.send_header('Cross-Origin-Opener-Policy','same-origin'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
 def log_message(self,*args): pass

def start_game():
 server=ThreadingHTTPServer(('127.0.0.1',8766),GameHandler); threading.Thread(target=server.serve_forever,daemon=True).start(); return server
