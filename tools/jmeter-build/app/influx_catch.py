"""A tiny stand in for InfluxDB 1.x, for learning only.

It listens on http://127.0.0.1:8086, answers 204 to every POST (like /write?db=jmeter) and appends each body JMeter's
Backend Listener sends to a text file, so you can read the real InfluxDB line protocol without installing InfluxDB.

    python3 influx_catch.py lines.txt
"""
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

OUT = sys.argv[1] if len(sys.argv) > 1 else 'lines.txt'


class Catch(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n).decode()
        with open(OUT, 'a', encoding='utf-8') as f:
            f.write('#POST ' + self.path + '\n' + body + ('' if body.endswith('\n') else '\n'))
        self.send_response(204)
        self.end_headers()


if __name__ == '__main__':
    print(f'Catching InfluxDB writes on http://127.0.0.1:8086 into {OUT}. Press Ctrl+C to stop.', flush=True)
    HTTPServer(('127.0.0.1', 8086), Catch).serve_forever()
