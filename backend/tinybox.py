"""Local authenticated bridge for Android. No public listener."""
import argparse
import hmac
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from dashboard import ROOT, Dashboard, COMMANDS, SpotifyCommandTimeout, spotify_for_startup
from settings import config

def create_server(dashboard, port=8765):
    path=ROOT/".bridge-key"
    if not path.exists():
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"w") as f:f.write(secrets.token_hex(24))
    key=path.read_text().strip()
    if len(key)!=48:raise RuntimeError("Invalid bridge key file")
    class Handler(BaseHTTPRequestHandler):
        def reply(self,code,data):
            body=json.dumps(data).encode()
            self.send_response(code);self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
        def allowed(self):
            if hmac.compare_digest(self.headers.get("Authorization",""),"Bearer "+key):return True
            self.reply(401,{"error":"unauthorized"});return False
        def do_GET(self):
            if not self.allowed():return
            if self.path!="/packets":return self.reply(404,{"error":"not found"})
            packets=dashboard.packets()
            delay = dashboard.next_refresh_delay()
            self.reply(200, {"packets": packets, "next_poll_ms": int(max(1, min(25, delay)) * 1000)})
        def do_POST(self):
            if not self.allowed():return
            if self.path!="/command":return self.reply(404,{"error":"not found"})
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=256:raise ValueError()
                body=json.loads(self.rfile.read(n))
                cmd=body.get("command")
                if not isinstance(cmd,str) or cmd not in COMMANDS:raise ValueError()
            except (ValueError,AttributeError,TypeError):
                return self.reply(400,{"error":"invalid request"})
            try:
                dashboard.command(cmd)
                print("Button:",cmd,flush=True);self.reply(200,{"ok":True})
            except SpotifyCommandTimeout as e:
                print(str(e),flush=True);self.reply(504,{"error":str(e)})
            except Exception as e:
                print("Command failed:",type(e).__name__,flush=True);self.reply(502,{"error":"command failed"})
        def setup(self):
            super().setup();self.connection.settimeout(15)
        def log_message(self,*args):pass
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(dashboard):
    with create_server(dashboard) as server:
        print("TinyBox backend: http://127.0.0.1:8765", flush=True)
        print("Bridge key saved in", ROOT / ".bridge-key", flush=True)
        server.serve_forever()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--spotify", action=argparse.BooleanOptionalAction, help="Override automatic Spotify setup")
    args=parser.parse_args()
    settings = config()
    dashboard = Dashboard(spotify_for_startup(args.spotify, settings), settings)
    dashboard.start_background()
    try:
        serve(dashboard)
    finally:
        dashboard.close()
