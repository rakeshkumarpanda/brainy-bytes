# Real world Rust 4.3: web servers and HTTP. Follows the axum 0.8 docs (Router, route, get and post, path
# parameters written {name} since 0.8, extractors Path, Query, Json and State, handlers returning impl
# IntoResponse, Result with (StatusCode, String), JSON rejections: 400 for bad syntax and 422 for data that does not
# fit, axum::serve with tokio::net::TcpListener), the axum testing example (tower::ServiceExt::oneshot), the reqwest
# docs, and MDN for HTTP methods and status codes. Cloudflare's September 2022 post How we built Pingora describes
# replacing NGINX with a Rust proxy on Tokio that serves over one trillion requests a day with far less CPU and
# memory. Outputs below are real runs with rustc 1.100.1, axum 0.8, tokio 1 and tower 0.5.
from cvkit import ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from rskit import RKit, chapter, run, files, talk, compiler, mem, show, term, setup, lab, stack, local

chapter('rs-web')
K = RKit()
WEB = {'axum': '0.8', 'tokio': '{ version = "1", features = ["full"] }', 'tower': '{ version = "0.5", features = ["util"] }',
       'http-body-util': '0.1', 'serde': '{ version = "1", features = ["derive"] }', 'serde_json': '1'}

TEST_HELPER = r'''
// a helper that sends one request to the app without any network, the way axum's own tests do
async fn send(app: &Router, method: &str, uri: &str, body: &str) {
    let req = Request::builder()
        .method(method)
        .uri(uri)
        .header("content-type", "application/json")
        .body(Body::from(body.to_string()))
        .unwrap();
    let res = app.clone().oneshot(req).await.unwrap();
    let status = res.status();
    let bytes = res.into_body().collect().await.unwrap().to_bytes();
    println!("{method} {uri} -> {status} {}", String::from_utf8_lossy(&bytes));
}
'''

K.code('hello', r'''
use axum::{body::Body, extract::Path, http::Request, routing::get, Router};
use http_body_util::BodyExt;
use tower::ServiceExt;

async fn home() -> &'static str {
    "Welcome to the brainy shop"
}

async fn hello(Path(name): Path<String>) -> String {   // {name} from the URL
    format!("Hello, {name}!")
}

fn app() -> Router {
    Router::new()
        .route("/", get(home))
        .route("/hello/{name}", get(hello))
}
''' + TEST_HELPER + r'''
#[tokio::main]
async fn main() {
    let app = app();
    send(&app, "GET", "/", "").await;
    send(&app, "GET", "/hello/Asha", "").await;
    send(&app, "GET", "/nothing-here", "").await;
    send(&app, "POST", "/", "").await;
}
''', deps=WEB, trace=False)

K.code('todos', r'''
use std::sync::{Arc, Mutex};
use axum::{body::Body, extract::{Path, State}, http::{Request, StatusCode}, routing::get, Json, Router};
use http_body_util::BodyExt;
use serde::{Deserialize, Serialize};
use tower::ServiceExt;

#[derive(Serialize, Clone)]
struct Todo { id: u32, title: String, done: bool }

#[derive(Deserialize)]
struct NewTodo { title: String }

type Db = Arc<Mutex<Vec<Todo>>>;                  // shared by every request

async fn list(State(db): State<Db>) -> Json<Vec<Todo>> {
    Json(db.lock().unwrap().clone())
}

async fn create(State(db): State<Db>, Json(new): Json<NewTodo>) -> (StatusCode, Json<Todo>) {
    let mut todos = db.lock().unwrap();
    let todo = Todo { id: todos.len() as u32 + 1, title: new.title, done: false };
    todos.push(todo.clone());
    (StatusCode::CREATED, Json(todo))
}

async fn one(State(db): State<Db>, Path(id): Path<u32>) -> Result<Json<Todo>, (StatusCode, String)> {
    db.lock().unwrap().iter().find(|t| t.id == id).cloned().map(Json)
        .ok_or((StatusCode::NOT_FOUND, format!("no todo with id {id}")))
}

fn app() -> Router {
    let db: Db = Arc::new(Mutex::new(Vec::new()));
    Router::new()
        .route("/todos", get(list).post(create))
        .route("/todos/{id}", get(one))
        .with_state(db)
}
''' + TEST_HELPER + r'''
#[tokio::main]
async fn main() {
    let app = app();
    send(&app, "POST", "/todos", r#"{"title": "learn axum"}"#).await;
    send(&app, "POST", "/todos", r#"{"title": "drink water"}"#).await;
    send(&app, "GET", "/todos", "").await;
    send(&app, "GET", "/todos/2", "").await;
    send(&app, "GET", "/todos/9", "").await;
    send(&app, "GET", "/todos/abc", "").await;
    send(&app, "POST", "/todos", r#"{"name": "oops"}"#).await;
    send(&app, "POST", "/todos", r#"{"title": "#).await;
}
''', deps=WEB, trace=False)

K.code('server', r'''
use axum::{routing::get, Router};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};

#[tokio::main]
async fn main() {
    let app = Router::new().route("/", get(|| async { "Hello from a real socket" }));
    let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();   // port 0: any free port
    let addr = listener.local_addr().unwrap();
    println!("listening on 127.0.0.1 (a free port was picked)");
    tokio::spawn(async move { axum::serve(listener, app).await.unwrap() });

    // a tiny client: write a raw HTTP request and read the answer
    let mut stream = TcpStream::connect(addr).await.unwrap();
    stream.write_all(b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n").await.unwrap();
    let mut reply = String::new();
    stream.read_to_string(&mut reply).await.unwrap();
    println!("status line: {}", reply.lines().next().unwrap());
    println!("body: {}", reply.split("\r\n\r\n").nth(1).unwrap());
}
''', deps=WEB, trace=False)

K.lesson('why', 'How the web works, and why Rust', f'''
{talk('Every time an app loads your messages or a shop shows its products, a client sends an HTTP request to a server and gets a response back. The request says what it wants with a method like GET (read something) or POST (create something) and a path like /todos. The response carries a status code, like 200 for OK or 404 for not found, and a body, often JSON. A web server is a program that waits for requests and answers them, thousands at once.')}
{scene('Cloudflare’s Pingora', '<p>Cloudflare sits in front of millions of websites. For years its main proxy was NGINX, written in C. In September 2022 the team wrote that they had replaced it with Pingora, their own proxy written in Rust on Tokio. It served over one trillion requests a day while using far less CPU and memory, and Rust’s safety meant whole classes of crash were gone. Discord, Dropbox, Figma and AWS also run Rust services.</p>')}
{table(['Status', 'Meaning', 'When'], [
    ['200 OK', 'It worked', 'A normal GET'],
    ['201 Created', 'Something new was made', 'A successful POST'],
    ['400 Bad Request', 'The request is broken', 'JSON that is not valid'],
    ['404 Not Found', 'No such thing', 'Unknown path or id'],
    ['405 Method Not Allowed', 'Right path, wrong method', 'POST where only GET exists'],
    ['422 Unprocessable Entity', 'Valid JSON, wrong shape', 'A required field missing'],
    ['500 Internal Server Error', 'The server failed', 'A bug or a crash'],
])}
''', kw=['HTTP', 'request', 'response', 'GET', 'POST', 'status code', 'Pingora', 'web server'])

K.lesson('axum', 'Your first axum app', f'''
{talk('axum is the most used Rust web framework, built by the Tokio team. You create a Router and attach routes: a path plus a method plus a handler. A handler is just an async function. Its arguments are extractors, which pull pieces out of the request, like Path for parts of the URL. Whatever it returns becomes the response. The example sends requests straight into the router without a network, the same way you would test it.')}
{setup('an axum project', [
    ('Create it', '<code>cargo new shop-api</code> then <code>cd shop-api</code>'),
    ('Add crates', '<code>cargo add axum tokio --features tokio/full</code> and <code>cargo add serde --features derive</code>'),
    ('For tests', '<code>cargo add --dev tower --features util</code> and <code>cargo add --dev http-body-util</code>'),
    ('Run', '<code>cargo run</code>, then open <code>http://localhost:3000</code> in a browser'),
])}
{run('hello')}
{viz('rsaxum')}
''', kw=['axum', 'Router', 'route', 'handler', 'extractor', 'Path', 'get', 'post', 'oneshot'])

K.lesson('json', 'A JSON API with shared state', f'''
{talk('Real APIs read JSON, keep data, and answer with JSON. The Json extractor reads the request body into a struct with serde, and returning Json writes one. State gives every handler the same shared data, here an Arc of Mutex around a Vec, exactly the pattern from the shared state chapter. A handler that can fail returns a Result, and the error side becomes an error response.')}
{run('todos')}
{steps('What happened to each request', [
    'The two POSTs read JSON into NewTodo, add a Todo with the next id, and answer 201 Created.',
    'GET /todos returns the whole list as JSON with 200 OK.',
    'GET /todos/9 finds nothing, so the handler returns Err and the client sees 404 with our message.',
    'GET /todos/abc cannot turn abc into a u32, so axum answers 400 before our handler even runs.',
    'A body without a title is valid JSON with the wrong shape: 422. A cut off body is not JSON at all: 400.'])}
{note('In a real service the Vec would be a database, which is the next chapter. Hold a std Mutex only briefly and never across an .await.', 'tip')}
''', kw=['Json', 'State', 'Arc<Mutex>', 'REST API', 'StatusCode', '201 Created', '404', '422', 'with_state'])

K.lesson('serve', 'Serving for real, and calling other APIs', f'''
{talk('To serve real traffic, bind a TcpListener to an address and port, and hand it to axum serve. This example uses port 0 so the operating system picks any free port, then connects to itself with a tiny raw client so you can see the actual bytes of HTTP. In your own project you would bind to 0.0.0.0 port 3000 and open the browser.')}
{local('server', 'It opens a network socket on your machine. It finishes by itself after one request.')}
{show('Calling another API with reqwest', 'use serde::Deserialize;\n\n#[derive(Deserialize, Debug)]\nstruct Ip {\n    origin: String,\n}\n\n#[tokio::main]\nasync fn main() -> Result<(), reqwest::Error> {\n    let ip: Ip = reqwest::get("https://httpbin.org/ip").await?.json().await?;\n    println!("my public address is {}", ip.origin);\n    Ok(())\n}', {1: 'serde reads the reply into a struct.', 9: 'reqwest::get sends a GET request. .json() parses the body with serde.', 10: 'This needs the internet, so run it on your own computer with cargo add reqwest --features json.'})}
{stack([
    ['axum', 'Web framework from the Tokio team', 'Most new projects'],
    ['actix-web', 'Very fast, mature framework', 'High throughput services'],
    ['reqwest', 'HTTP client', 'Calling other APIs'],
    ['tower-http', 'Ready made middleware: CORS, compression, tracing, timeouts', 'Any axum app'],
    ['tonic', 'gRPC services', 'Service to service calls'],
])}
{ladder(
    '<p>A client sends a request with a method and path, the server answers with a status and a body.</p>',
    '<p>axum Router maps paths and methods to async handlers. Extractors (Path, Query, Json, State) read the request.</p>',
    '<p>Return Result to send error codes. axum rejects bad input with 400 or 422 for you. Test with oneshot, no network needed.</p>',
    '<p>Add middleware with tower layers (timeouts, tracing, auth), graceful shutdown with serve(...).with_graceful_shutdown, and run it behind a reverse proxy with TLS.</p>')}
''', kw=['TcpListener', 'axum::serve', 'port', 'reqwest', 'HTTP client', 'actix-web', 'tower-http', 'middleware'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>HTTP</b>: method plus path in, status plus body out.',
    '<b>axum</b>: Router, route, async handlers, extractors.',
    '<b>Json and State</b> read bodies and share data. Return Result for error codes.',
    'axum answers <b>400, 404, 405 and 422</b> for bad requests before your code runs.',
    'Serve with <b>TcpListener and axum::serve</b>. Call other APIs with <b>reqwest</b>.'],
    'Real world Rust 4.4: databases.')}
{files('Three tasks without crates: match a route pattern, parse a query string, and pick the right status code.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which HTTP method is used to read data?', ['POST', 'GET', 'DELETE', 'PUT'], 1, 'GET.', 'POST creates.')
K.quiz('e', 'What does status 404 mean?', ['OK', 'Not found', 'Server error', 'Created'], 1, 'Not found.', 'Unknown path or id.')
K.quiz('e', 'What is a handler in axum?', ['A database', 'An async function that answers a request', 'A port', 'A crate'], 1, 'Async fn.', 'Attached with route.')
K.quiz('m', 'Which extractor reads {id} from /todos/{id}?', ['Json', 'Path', 'State', 'Query'], 1, 'Path.', 'Query reads ?a=1.')
K.quiz('m', 'What status should a successful POST that creates something return?', ['200', '201', '204', '302'], 1, '201 Created.', 'Return (StatusCode::CREATED, Json(x)).')
K.quiz('m', 'POST to a path that only has GET. What does axum answer?', ['404', '405', '500', '200'], 1, 'Method not allowed.', 'The path exists, the method does not.')
K.quiz('m', 'How do handlers share one list of todos?', ['Global variables', 'State with an Arc<Mutex<...>>', 'Cookies', 'They cannot'], 1, 'State.', 'with_state(db).')
K.quiz('h', 'Valid JSON but a required field is missing. Which status does axum’s Json extractor give?', ['400', '404', '422', '500'], 2, 'Unprocessable.', '400 is for JSON that does not parse.')
K.quiz('h', 'How can you test routes without opening a port?', ['You cannot', 'Call the Router with tower::ServiceExt::oneshot', 'Use println!', 'Use curl'], 1, 'oneshot.', 'Fast and reliable tests.')
K.quiz('h', 'Which crate is the usual HTTP client?', ['axum', 'reqwest', 'serde', 'clap'], 1, 'reqwest.', 'With the json feature.')
K.quiz('x', 'Which server did Cloudflare replace with its Rust proxy Pingora?', ['Apache', 'NGINX', 'IIS', 'Caddy'], 1, 'NGINX.', 'Written up in September 2022.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Two todos were created. What id does the next one get?', '3', 'len + 1.', ['There are 2.', '2 + 1.', eq('3')], check=3)
K.calc('e', 'In the todos example, how many requests got a 4xx status?', '4', 'Count 400, 404 and 422.', ['/todos/9 is 404.', '/todos/abc 400, missing title 422, cut off body 400.', eq('4')], check=4)
K.calc('m', 'A server answers each request in 2 ms on one core and has 8 cores. Best case requests per second?', '4000', '500 per core.', ['1000 ms / 2 ms = 500.', '500 × 8.', eq('4000')], check=4000)
K.calc('m', 'Ports go from 0 to 65535. How many port numbers is that?', '65536', '16 bits.', ['2 to the power 16.', 'Port 0 means pick any.', eq('65536')], check=65536)
K.calc('h', 'One trillion requests a day is about how many per second? Round to the nearest million. (86400 seconds a day)', '12', 'Divide.', ['10 to the 12 / 86400.', 'About 11.57 million, rounds to 12.', eq('about 12 million per second')], check=12)
K.calc('h', 'A page makes 3 API calls of 120, 80 and 200 ms. How many ms if they run with join instead of one by one?', '200', 'The longest.', ['One by one is 400.', 'Together, the slowest decides.', eq('200 ms')], check=200)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('route', 'e', 'Match a route',
         '<p>Write <code>matches(pattern: &amp;str, path: &amp;str) -&gt; Option&lt;Vec&lt;String&gt;&gt;</code>. Split both on <code>/</code>. Parts like <code>{id}</code> match any one part and are captured. Other parts must be equal. Return the captured values, or None if it does not match.</p>',
         '''
fn matches(pattern: &str, path: &str) -> Option<Vec<String>> {
    todo!()
}
''', [('matches("/todos/{id}", "/todos/42")', 'Some(["42"])'), ('matches("/todos/{id}", "/users/42")', 'None'), ('matches("/a/{x}/b/{y}", "/a/1/b/2")', 'Some(["1", "2"])'), ('matches("/todos", "/todos/1")', 'None')],
         '''
fn matches(pattern: &str, path: &str) -> Option<Vec<String>> {
    let p: Vec<&str> = pattern.split('/').collect();
    let q: Vec<&str> = path.split('/').collect();
    if p.len() != q.len() {
        return None;
    }
    let mut caps = Vec::new();
    for (a, b) in p.iter().zip(&q) {
        if a.starts_with('{') && a.ends_with('}') {
            caps.push(b.to_string());
        } else if a != b {
            return None;
        }
    }
    Some(caps)
}
''', 'Split both, compare lengths, then zip the parts.', '<p>Real routers like axum’s matchit build a tree of routes so finding a match stays fast with thousands of routes.</p>')
K.assign('query', 'm', 'Parse a query string',
         '<p>Write <code>parse_query(q: &amp;str) -&gt; Vec&lt;(String, String)&gt;</code> for text like <code>page=2&amp;sort=new</code>. Split on &amp; then on the first =. A key with no = gets an empty value. Replace + with a space in values. Skip empty pieces.</p>',
         '''
fn parse_query(q: &str) -> Vec<(String, String)> {
    todo!()
}
''', [('parse_query("page=2&sort=new")', '[("page", "2"), ("sort", "new")]'), ('parse_query("q=rust+web&debug")', '[("q", "rust web"), ("debug", "")]'), ('parse_query("")', '[]')],
         '''
fn parse_query(q: &str) -> Vec<(String, String)> {
    q.split('&')
        .filter(|p| !p.is_empty())
        .map(|p| match p.split_once('=') {
            Some((k, v)) => (k.to_string(), v.replace('+', " ")),
            None => (p.to_string(), String::new()),
        })
        .collect()
}
''', 'split on &amp;, filter empty, split_once on =, and replace + in the value.', '<p>In axum the Query extractor does this with serde, including percent decoding like %20.</p>')
K.assign('status', 'h', 'Pick the status code',
         '<p>Write <code>status(method: &amp;str, path_known: bool, method_allowed: bool, body_ok: Option&lt;bool&gt;, created: bool) -&gt; u16</code>. Rules in order: unknown path gives 404, wrong method gives 405, body_ok Some(false) gives 422, otherwise a POST that created something gives 201, everything else 200.</p>',
         '''
fn status(method: &str, path_known: bool, method_allowed: bool, body_ok: Option<bool>, created: bool) -> u16 {
    todo!()
}
''', [('status("GET", false, true, None, false)', '404'), ('status("POST", true, false, None, false)', '405'), ('status("POST", true, true, Some(false), false)', '422'), ('status("POST", true, true, Some(true), true)', '201'), ('status("GET", true, true, None, false)', '200')],
         '''
fn status(method: &str, path_known: bool, method_allowed: bool, body_ok: Option<bool>, created: bool) -> u16 {
    match (path_known, method_allowed, body_ok) {
        (false, _, _) => 404,
        (_, false, _) => 405,
        (_, _, Some(false)) => 422,
        _ if method == "POST" && created => 201,
        _ => 200,
    }
}
''', 'One match on a tuple, with the rules in order and a guard for 201.', '<p>The order matters: a match arm list reads exactly like the rules, top to bottom.</p>')

K.must('HTTP', 'Method and path in, status and body out. GET reads, POST creates.')
K.must('axum', 'Router::new().route(path, get(handler)). Handlers are async functions.')
K.must('Extractors', 'Path, Query, Json and State pull data out of the request.')
K.must('Errors', 'Return Result with (StatusCode, String). axum gives 400, 404, 405 and 422 automatically.')
K.must('Serve and test', 'TcpListener plus axum::serve for real, oneshot for tests. reqwest for calling APIs.')

T = K.topic(
    slug='rs-web', topic='rs-web', step=(2, 'Services', 'rs-r2', 'Web servers, databases and Rust in the browser.', 'Advanced'),
    title='Web servers with axum', short='Web', badge='4.3', minutes=60,
    lead='Understand HTTP, build a JSON API with axum using routes, extractors and shared state, return the right status codes, serve on a real port and call other APIs with reqwest.',
    desc='Rust web, HTTP, axum, Router, route, handler, extractor, Path, Query, Json, State, StatusCode, 201, 404, 405, 422, TcpListener, axum::serve, tower oneshot, reqwest, actix-web, Pingora',
    summary='HTTP, axum routes, JSON, state and status codes.',
    keywords=['axum', 'HTTP', 'web', 'Router', 'Json', 'reqwest'],
    recap='<p>An axum app is a Router of async handlers. Extractors read the request, return values become responses, and bad input gets the right error code automatically.</p>',
    added='2026-12-03')
