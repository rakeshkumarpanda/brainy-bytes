"""Brainy Shop: a tiny practice web shop for the JMeter chapters of Brainy Bytes.

It needs only Python 3.8 or newer and no extra packages. Start it with

    python3 shop.py                      (listens on http://localhost:8080)
    python3 shop.py --port 9090 --workers 4 --work-ms 30

and point your JMeter test plans at it. Only ever load test servers you own, like this one on your own computer.

--workers   how many requests the shop can work on at the same time (default 8). Extra requests wait in a queue,
            so you can watch response time grow when the load passes this capacity.
--work-ms   how long each request keeps a worker busy, in milliseconds (default 20).

Pages and APIs
  GET  /                      home page (HTML) with product links
  GET  /login                 login form (HTML) with a hidden csrf token that changes on every visit
  POST /login                 form fields username, password, csrf. Sets the SESSION cookie and shows a welcome page
  GET  /account               needs the SESSION cookie
  POST /api/login             JSON {"username": "...", "password": "..."}  returns {"token": "...", "expiresIn": 3600}
  GET  /api/products          JSON list of products, optional ?q=word
  GET  /api/products/<id>     one product, or 404
  POST /api/cart              needs the header Authorization: Bearer <token>. JSON {"productId": 1, "qty": 2}
  POST /api/orders            needs the bearer token. JSON {"cartId": "..."}
  GET, PUT, PATCH, DELETE /api/cart/<cartId>   needs the bearer token. Read the cart, set qty with {"qty": 3}, or remove it
  GET  /api/admin/stats       needs HTTP Basic auth, user admin, password secret
  GET  /api/slow?ms=200       waits ms milliseconds, then answers
  GET  /api/stats             how many requests the shop has served
  GET  /health                {"status": "UP"}
  GET  /static/shop.css, /static/logo.svg   files the home page embeds, sent with Cache-Control: max-age=3600
  ANY  /echo                  JSON with the method, the headers and the body the shop received
Every user name works. The password for every user is  secret.
"""
import argparse
import base64
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

PRODUCTS = [
    {'id': 1, 'name': 'Blue Pen', 'price': 20, 'stock': 500},
    {'id': 2, 'name': 'Notebook', 'price': 55, 'stock': 300},
    {'id': 3, 'name': 'School Bag', 'price': 899, 'stock': 40},
    {'id': 4, 'name': 'Water Bottle', 'price': 249, 'stock': 120},
    {'id': 5, 'name': 'Geometry Box', 'price': 150, 'stock': 75},
    {'id': 6, 'name': 'Crayons', 'price': 99, 'stock': 210},
]
STATIC = {
    '/static/shop.css': ('text/css', 'body{font-family:sans-serif;margin:2rem}h1{color:#d22128}'),
    '/static/logo.svg': ('image/svg+xml', '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><circle cx="20" cy="20" r="18" fill="#d22128"/></svg>'),
}
LOCK = threading.Lock()
CSRF, SESSIONS, TOKENS, CARTS = set(), {}, {}, {}
STATS = {'requests': 0, 'orders': 0}
GATE = None
WORK = 0.02


class Shop(BaseHTTPRequestHandler):
    server_version = 'BrainyShop/1.0'
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype='application/json', headers=None):
        data = (json.dumps(body) if ctype == 'application/json' else body).encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype + '; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return self.rfile.read(n).decode() if n else ''

    def json_body(self):
        try:
            return json.loads(self.body() or '{}')
        except ValueError:
            return None

    def user(self):
        auth = self.headers.get('Authorization', '')
        return TOKENS.get(auth[7:]) if auth.startswith('Bearer ') else None

    def do_GET(self):
        self.handle_any('GET')

    def do_POST(self):
        self.handle_any('POST')

    def do_PUT(self):
        self.handle_any('PUT')

    def do_PATCH(self):
        self.handle_any('PATCH')

    def do_DELETE(self):
        self.handle_any('DELETE')

    def handle_any(self, method):
        with LOCK:
            STATS['requests'] += 1
        with GATE:  # only --workers requests are worked on at once, the rest wait here
            time.sleep(WORK)
            try:
                self.route(method)
            except BrokenPipeError:
                pass

    def route(self, method):
        u = urlparse(self.path)
        p, q = u.path.rstrip('/') or '/', parse_qs(u.query)
        if method == 'GET' and p == '/':
            links = ''.join(f'<li><a href="/api/products/{x["id"]}">{x["name"]}</a></li>' for x in PRODUCTS)
            return self.send(200, f'<!doctype html><title>Brainy Shop</title><link rel="stylesheet" href="/static/shop.css">'
                                  f'<img src="/static/logo.svg" alt="logo"><h1>Welcome to Brainy Shop</h1><ul>{links}</ul>', 'text/html')
        if method == 'GET' and p == '/login':
            tok = secrets.token_hex(8)
            with LOCK:
                CSRF.add(tok)
            return self.send(200, '<!doctype html><title>Login</title><form method="post" action="/login">'
                                  f'<input type="hidden" name="csrf" value="{tok}">'
                                  '<input name="username"><input name="password" type="password"><button>Login</button></form>', 'text/html')
        if method == 'POST' and p == '/login':
            f = {k: v[0] for k, v in parse_qs(self.body()).items()}
            with LOCK:
                ok = f.get('csrf') in CSRF
                CSRF.discard(f.get('csrf'))
            if not ok:
                return self.send(403, '<!doctype html><title>Error</title><p>Invalid csrf token</p>', 'text/html')
            if f.get('password') != 'secret':
                return self.send(401, '<!doctype html><title>Login</title><p>Wrong password</p>', 'text/html')
            sid = secrets.token_hex(12)
            SESSIONS[sid] = f.get('username', 'guest')
            return self.send(200, f'<!doctype html><title>Account</title><p>Welcome, {SESSIONS[sid]}</p>', 'text/html',
                             {'Set-Cookie': f'SESSION={sid}; Path=/; HttpOnly'})
        if method == 'GET' and p == '/account':
            sid = dict(c.strip().split('=', 1) for c in self.headers.get('Cookie', '').split(';') if '=' in c).get('SESSION')
            if sid not in SESSIONS:
                return self.send(302, '', 'text/html', {'Location': '/login'})
            return self.send(200, f'<!doctype html><title>Account</title><p>Hello {SESSIONS[sid]}, you have 0 orders.</p>', 'text/html')
        if method == 'POST' and p == '/api/login':
            b = self.json_body()
            if not b or b.get('password') != 'secret':
                return self.send(401, {'error': 'invalid credentials'})
            tok = secrets.token_hex(16)
            TOKENS[tok] = b.get('username', 'guest')
            return self.send(200, {'token': tok, 'expiresIn': 3600, 'user': TOKENS[tok]})
        if method == 'GET' and p == '/api/products':
            word = (q.get('q') or [''])[0].lower()
            return self.send(200, [x for x in PRODUCTS if word in x['name'].lower()])
        if method == 'GET' and p.startswith('/api/products/'):
            pid = p.rsplit('/', 1)[1]
            hit = [x for x in PRODUCTS if str(x['id']) == pid]
            return self.send(200, hit[0]) if hit else self.send(404, {'error': 'no such product'})
        if method == 'POST' and p == '/api/cart':
            who, b = self.user(), self.json_body()
            if not who:
                return self.send(401, {'error': 'missing or wrong bearer token'})
            if not b or not any(x['id'] == b.get('productId') for x in PRODUCTS):
                return self.send(400, {'error': 'unknown productId'})
            cid = 'C' + secrets.token_hex(4)
            CARTS[cid] = (who, b['productId'], int(b.get('qty', 1)))
            return self.send(201, {'cartId': cid, 'items': int(b.get('qty', 1))})
        if method == 'POST' and p == '/api/orders':
            who, b = self.user(), self.json_body()
            if not who:
                return self.send(401, {'error': 'missing or wrong bearer token'})
            if not b or b.get('cartId') not in CARTS:
                return self.send(400, {'error': 'unknown cartId'})
            with LOCK:
                STATS['orders'] += 1
                n = STATS['orders']
            return self.send(201, {'orderId': f'ORD-{n:05d}', 'status': 'PLACED'})
        if p.startswith('/api/cart/'):
            who, cid = self.user(), p.rsplit('/', 1)[1]
            if not who:
                return self.send(401, {'error': 'missing or wrong bearer token'})
            if cid not in CARTS or CARTS[cid][0] != who:
                return self.send(404, {'error': 'no such cart'})
            if method in ('PUT', 'PATCH'):
                b = self.json_body()
                if not b or not isinstance(b.get('qty'), int) or b['qty'] < 1:
                    return self.send(400, {'error': 'qty must be a whole number from 1'})
                CARTS[cid] = (who, CARTS[cid][1], b['qty'])
            elif method == 'DELETE':
                del CARTS[cid]
                return self.send(204, '', 'text/plain')
            elif method != 'GET':
                return self.send(405, {'error': 'method not allowed'})
            w, pid, qty = CARTS[cid]
            return self.send(200, {'cartId': cid, 'productId': pid, 'qty': qty})
        if method == 'GET' and p == '/api/admin/stats':
            if self.headers.get('Authorization', '') != 'Basic ' + base64.b64encode(b'admin:secret').decode():
                return self.send(401, {'error': 'admin login needed'}, headers={'WWW-Authenticate': 'Basic realm="BrainyShop"'})
            return self.send(200, dict(STATS, carts=len(CARTS), tokens=len(TOKENS)))
        if method == 'GET' and p == '/api/slow':
            ms = min(int((q.get('ms') or ['200'])[0]), 10000)
            time.sleep(ms / 1000)
            return self.send(200, {'waitedMs': ms})
        if method == 'GET' and p == '/api/stats':
            return self.send(200, dict(STATS))
        if method == 'GET' and p in STATIC:
            return self.send(200, STATIC[p][1], STATIC[p][0], {'Cache-Control': 'max-age=3600'})
        if p == '/echo':
            return self.send(200, {'method': method, 'headers': dict(self.headers.items()), 'body': self.body()})
        if method == 'GET' and p == '/health':
            return self.send(200, {'status': 'UP'})
        return self.send(404, {'error': 'not found'})


def main():
    global GATE, WORK
    ap = argparse.ArgumentParser(description='Brainy Shop practice server for JMeter')
    ap.add_argument('--port', type=int, default=8080)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--work-ms', type=int, default=20)
    a = ap.parse_args()
    GATE, WORK = threading.Semaphore(a.workers), a.work_ms / 1000
    srv = ThreadingHTTPServer(('127.0.0.1', a.port), Shop)
    srv.daemon_threads = True
    print(f'Brainy Shop is running on http://localhost:{a.port}  (workers={a.workers}, work-ms={a.work_ms}). Press Ctrl+C to stop.', flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('Stopped.')


if __name__ == '__main__':
    main()
