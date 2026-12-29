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
<h3>The counter at the lost property office</h3>
<p>You go to the counter at the lost property office and say: &ldquo;I would like to have the umbrella with the number 2.&rdquo; The person looks on the shelf, comes back and says: &ldquo;Here you are.&rdquo; Or: &ldquo;There is no number 2.&rdquo; Or: &ldquo;This is the counter for bicycles.&rdquo; After that you leave, and the person has forgotten you. When you come back tomorrow, you have to give the number again.</p>
<p>The web works in exactly the same way. A browser or an app sends a request, a server answers, and that is that. A request has a verb and a place, <code>GET /umbrellas/2</code>. The verb says what you want: GET to look at something, POST to hand something in, PUT and PATCH to change something, DELETE to throw something away. The answer has a number that says how it went, and usually some content.</p>
<p>Remember the forgetting. Every request stands on its own. If the server should know who you are, you have to show it each time, for instance with a slip that you were given when you logged in.</p>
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
<h3>The numbers and their first digit</h3>
<p>You do not have to learn them all. The first digit says whose turn it is. 2 means it worked. 4 means that you, the one asking, did something wrong, so asking in the same way again will not help. 5 means that we, the server, have a problem, and it might work later.</p>
<p>This difference is more important than it looks. Programs decide on the basis of it whether they try again. If your server answers a wrong input with 500, somebody will send the same wrong input again every ten seconds for days. If it answers a crash with 200 and writes &ldquo;error&rdquo; in the text, nobody notices that something is broken.</p>
<h3>Why Rust for this</h3>
<p>A server runs for months and is asked by many at the same time. Memory that gets lost adds up. A crash hits everyone. And for each request it should need as little as possible. A small service in Rust often needs 10 to 20 megabytes of memory, where others need several hundred. If you run 40 of them, then you notice this on the bill.</p>
<p>For a website with 200 visitors a day none of this matters. There you choose the language that you know best.</p>
<h3>What a request really looks like</h3>
<p>It is surprising how simple it is when you look at it. A few lines of text go through the cable. The first one says <code>GET /umbrellas/2 HTTP/1.1</code>. Below it come lines with a name and a value, the headers: which server is meant, which language I would like to have, here is my slip. Then an empty line, and after that perhaps some content. The answer looks the same, only the first line says <code>HTTP/1.1 200 OK</code>.</p>
<p>You could type this by hand, and further down in the chapter the example does precisely that. Newer versions of the protocol pack the same thing more tightly and send several at once through one line. For you as the author of a handler nothing changes.</p>
<p>The best friend for trying it out is <code>curl</code>. <code>curl -i http://localhost:3000/hello/Asha</code> shows you the answer with all the lines. When a website behaves strangely, looking at this is quicker than any guess.</p>
''', kw=['HTTP', 'request', 'response', 'GET', 'POST', 'status code', 'Pingora', 'web server'])

K.lesson('axum', 'Your first axum app', f'''
<h3>The board in the entrance hall</h3>
<p>In the entrance hall of an office building there is a board: &ldquo;Repairs, room 12. Parking, room 14.&rdquo; Whoever comes in looks at it and goes to the right door. If something is not on it, you are told &ldquo;we do not have that here&rdquo;.</p>
<p>In <code>axum</code> this board is called a router. Each line connects a path and a verb with a function. This function is called a handler.</p>
{setup('an axum project', [
    ('Create it', '<code>cargo new shop-api</code> then <code>cd shop-api</code>'),
    ('Add crates', '<code>cargo add axum tokio --features tokio/full</code> and <code>cargo add serde --features derive</code>'),
    ('For tests', '<code>cargo add --dev tower --features util</code> and <code>cargo add --dev http-body-util</code>'),
    ('Run', '<code>cargo run</code>, then open <code>http://localhost:3000</code> in a browser'),
])}
{run('hello')}
<h3>Four visitors</h3>
<p>The first one goes to <code>/</code> and is greeted. The second one goes to <code>/hello/Asha</code>. In the board it says <code>/hello/{{name}}</code>, and what stands in this place is passed to the function as <code>name</code>. The third asks for something that is not on the board, 404. The fourth comes with POST, although there is only GET at this door, 405.</p>
<p>You only wrote the first two. The other two answers are given by axum itself.</p>
<p>The example does not open any network. It hands the requests directly to the board, as in a rehearsal without an audience. This is also how you will write tests, and it takes thousandths of a second.</p>
<h3>The inputs decide what is fetched</h3>
<p>Look at <code>async fn hello(Path(name): Path&lt;String&gt;)</code>. The function does not say how to get the name out of the address. It only says that it wants one. axum sees the type <code>Path&lt;String&gt;</code> and fetches it.</p>
<p>This is called an extractor. <code>Path</code> takes something out of the address, <code>Query</code> takes what comes after the question mark, <code>Json</code> takes the content, <code>State</code> takes what all share. You put into the brackets what you need. The types do the work, and here you see once again what traits can do.</p>
<p>And with the answer it is the same. You give back a text, a <code>Json</code>, a number with a text, or a <code>Result</code>. Everything that knows how to become an answer may stand there.</p>
{viz('rsaxum')}
<h3>Following one request</h3>
<p>In the animation you choose the verb and the path. Take <code>/todos/2</code>: the board finds the line <code>/todos/{{id}}</code>, the 2 is taken out and turned into a number, the handler looks in the list and gives back the entry.</p>
<p>Then try the path <code>/todos/abc</code>. The board fits, but &ldquo;abc&rdquo; cannot become a number. The answer is 400, and your function was never called. So inside it you can rely on having a real number.</p>
<p>Try the other suggestions too, and pay attention each time to how far the request gets. The earlier it is stopped, the less can go wrong.</p>
<h3>Two kinds of additional information</h3>
<p>An address can carry a question at the end: <code>/boats?at=15:00&amp;seats=4</code>. This is suited to filters and page numbers, things that may be missing. In axum you make a small struct out of them with <code>at: Option&lt;String&gt;</code> and <code>seats: Option&lt;u8&gt;</code>, and write <code>Query(q): Query&lt;Filter&gt;</code> in the brackets.</p>
<p>As a rule: what names a thing belongs in the path, <code>/boats/7</code>. What narrows down a list belongs behind the question mark. And what is long or secret belongs in the content. Addresses are written down everywhere, in the log, in the history of the browser. A password in an address is a password on a postcard.</p>
<p>The order in the brackets matters in one case: <code>Json</code> has to be the last one, because it uses up the content, and that can only be read once. If you put it first, the message is long and does not say it clearly. There is the attribute <code>#[axum::debug_handler]</code> that you can write above the function, and it then tells you in one sentence what is wrong.</p>
''', kw=['axum', 'Router', 'route', 'handler', 'extractor', 'Path', 'get', 'post', 'oneshot'])

K.lesson('json', 'A JSON API with shared state', f'''
<h3>The shared shelf</h3>
<p>A server with only fixed answers is a poster. Most of them have something that changes: a list, a stock, bookings. All the requests share it, and they come at the same time.</p>
{run('todos')}
{steps('What happened to each request', [
    'The two POSTs read JSON into NewTodo, add a Todo with the next id, and answer 201 Created.',
    'GET /todos returns the whole list as JSON with 200 OK.',
    'GET /todos/9 finds nothing, so the handler returns Err and the client sees 404 with our message.',
    'GET /todos/abc cannot turn abc into a u32, so axum answers 400 before our handler even runs.',
    'A body without a title is valid JSON with the wrong shape: 422. A cut off body is not JSON at all: 400.'])}
<h3>What is new in it</h3>
<p>The list lies in an <code>Arc&lt;Mutex&lt;Vec&lt;Todo&gt;&gt;&gt;</code>. You can read that by now: many owners, one at a time, a list. <code>with_state</code> gives it to the board, and each handler that has a <code>State</code> in its brackets gets a key.</p>
<p>There are two structs, <code>NewTodo</code> and <code>Todo</code>. In the first one there is only the title, because that is all that somebody may send. The number and whether it is done are determined by the server. If you used one struct for both, a visitor could send along <code>"id": 1</code> or, with other data, <code>"is_admin": true</code>. The rule is therefore: one type for what comes in, one for what is stored, and if necessary a third for what goes out.</p>
<p><code>one</code> gives back a <code>Result</code>. If it is there, the entry goes out with 200. If not, 404 with a sentence. The question mark that you know works here too.</p>
<h3>400 or 422</h3>
<p>The two lines at the end are similar and yet different. One is <code>{{"name": "oops"}}</code>. That is correct JSON, only the title is missing, so 422, the shape is not right. The other one stops in the middle, and that is no JSON at all, 400. For both there is a message with line and column, which you know from <code>serde</code>.</p>
{note('In a real service the Vec would be a database, which is the next chapter. Hold a std Mutex only briefly and never across an .await.', 'tip')}
<h3>Not everything that arrives should be believed</h3>
<p>axum checks the shape. The sense is up to you. A title with 0 characters is allowed, one with 2 million as well. axum refuses content of more than 2 megabytes by default, and that is a good start. In addition check in the handler what makes sense: not empty, not longer than 200 characters. Give back 422 with a sentence that says what is wrong.</p>
<p>And think about who is allowed to do what. In this example everyone may read each entry. As soon as there are several users, <code>one</code> has to ask not only &ldquo;does number 9 exist&rdquo; but &ldquo;does number 9 belong to the person who is asking&rdquo;. Forgetting this is one of the most common mistakes in web programs, and no type will point it out to you.</p>
<h3>One place for all the errors</h3>
<p>With three handlers you can write the error answers individually. With thirty there are thirty slightly different ones. So make an enum for it, <code>AppError</code>, with variants such as <code>NotFound</code>, <code>NotAllowed</code>, <code>Invalid(String)</code> and <code>Internal</code>. In a single place you say how each one becomes an answer: which number, which text.</p>
<p>After that a handler gives back <code>Result&lt;Json&lt;Todo&gt;, AppError&gt;</code>, and inside you use the question mark. For errors of the database you write a <code>From</code> once, and they become <code>Internal</code>.</p>
<p>Here an important decision is made in one place: what the visitor gets to see. For <code>Internal</code> it is only &ldquo;something went wrong&rdquo; and a number. The full text with the name of the table goes into your log, next to the same number. If somebody calls and reads out the number, you find the line in ten seconds, and nobody outside has learned anything about your database.</p>
''', kw=['Json', 'State', 'Arc<Mutex>', 'REST API', 'StatusCode', '201 Created', '404', '422', 'with_state'])

K.lesson('serve', 'Serving for real, and calling other APIs', f'''
<h3>Opening the shop</h3>
<p>Up to now it was a rehearsal. Now the door is opened. A server chooses a number, the port, and waits at this door for visitors.</p>
{local('server', 'It opens a network socket on your machine. It finishes by itself after one request.')}
{show('Calling another API with reqwest', 'use serde::Deserialize;\n\n#[derive(Deserialize, Debug)]\nstruct Ip {\n    origin: String,\n}\n\n#[tokio::main]\nasync fn main() -> Result<(), reqwest::Error> {\n    let ip: Ip = reqwest::get("https://httpbin.org/ip").await?.json().await?;\n    println!("my public address is {}", ip.origin);\n    Ok(())\n}', {1: 'serde reads the reply into a struct.', 9: 'reqwest::get sends a GET request. .json() parses the body with serde.', 10: 'This needs the internet, so run it on your own computer with cargo add reqwest --features json.'})}
<h3>The other direction</h3>
<p>Your program can also be the visitor. With <code>reqwest</code> you ask somebody else&rsquo;s server, and <code>.json()</code> turns the answer into your struct. Two things are missing in this short example that you should always add: a time limit, since by default it waits for as long as it takes, and a look at the status number, with <code>error_for_status()</code>. Without the second one you try to read a page with &ldquo;500&rdquo; on it as JSON, and the message that you get does not help you.</p>
<p>Create the client once and keep it. It holds the connections open. If you create a new one for each question, each time a new handshake takes place, and with a server far away this quickly costs a tenth of a second.</p>
{stack([
    ['axum', 'Web framework from the Tokio team', 'Most new projects'],
    ['actix-web', 'Very fast, mature framework', 'High throughput services'],
    ['reqwest', 'HTTP client', 'Calling other APIs'],
    ['tower-http', 'Ready made middleware: CORS, compression, tracing, timeouts', 'Any axum app'],
    ['tonic', 'gRPC services', 'Service to service calls'],
])}
<h3>What goes round it</h3>
<p>Between the door and the handler you can put things through which every request passes: write into the log, look for the slip with the login, measure how long it takes, stop after ten seconds. This is called middleware. With axum these come from the package <code>tower-http</code>, and each one is a line, <code>.layer(TraceLayer::new_for_http())</code>.</p>
<p>The order counts. What is added last is the outermost one and sees the request first. If you put the time limit on the inside and the slow login check on the outside, it does not count towards the limit.</p>
<h3>How much can it take</h3>
<p>A small example with a computer with 8 cores. A handler that only gives back a text manages several hundred thousand per second. That is a nice number and completely uninteresting, for in reality each request asks a database. If this takes 5 thousandths of a second and there are 20 connections, then at most 20 divided by 0.005 come through, thus 4,000 per second, no matter how fast Rust is.</p>
<p>So when somebody asks &ldquo;how much can the server take&rdquo;, look first for the narrowest place. It is nearly never the framework.</p>
<h3>Closing properly</h3>
<p>When a new version is put in place, the old one gets the signal to stop. With <code>axum::serve(listener, app).with_graceful_shutdown(signal)</code> it lets the open requests finish and does not take any new ones. Without this a few visitors will see an error with every update, and nobody can explain it.</p>
<h3>Asking twice</h3>
<p>A guest presses &ldquo;book&rdquo;, and the telephone loses the connection. Did it work or not. The guest presses again. Now there are two bookings.</p>
<p>With GET this does not matter, since looking twice changes nothing. DELETE and PUT are harmless too: gone is gone, and setting the same value twice gives the same result. POST is the one that needs care. The usual way out is that the page thinks up a random number for each booking and sends it along. If the same number comes a second time, the server gives back the answer from before and does not book anything new. That is two or three lines with a map, and it saves you the most unpleasant kind of telephone call.</p>
<h3>A second example: the boat hire at Lake Bled</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Neža and a brother hire out rowing boats on a lake in Slovenia. There are 22 boats. The list hangs on a nail, and in the hut there is a telephone. In summer people call: &ldquo;Is there still one for three o&rsquo;clock?&rdquo;</p>
<p>Neža builds a small service in Rust. <code>GET /boats?at=15:00</code> says which are free. <code>POST /bookings</code> books one. At first it is only for the two of them, on the telephone in the hut.</p>
<p>In the first week it is noticed that a booking without a name is possible. The type said <code>String</code>, and an empty text is one. In the second week somebody books for the year 2062, a mistyped digit, and the service says 201. After this there are three lines in the handler: the name not empty, the time within the next 30 days, at most four hours.</p>
<p>Then Neža puts a page on the web on which guests can book themselves. On the first Saturday two families are standing at boat 7. The handler had asked whether it was free, let go of the lock, and then booked. You know this story from the chapter on locks. Now both are under the same lock, and the second one gets a 409, &ldquo;has just been taken&rdquo;, with a list of those that are still free.</p>
<p>In July a guest writes that they can see other people&rsquo;s bookings. They had simply changed the number at the end of the address, <code>/bookings/118</code> to <code>/bookings/117</code>. There were the name and the telephone number of another guest. Neža turns off the page the same evening. The next day each booking has, in place of the number, a long random word, and the handler also checks it.</p>
<p>In autumn they look at the numbers. On the best day 1,400 requests came, about one every 30 seconds during opening hours. The computer in the hut, an old laptop, had not once reached one per cent. &ldquo;We could have written it in anything,&rdquo; says the brother. That is true. But it has been running since May without anybody having to restart it, and the memory has stayed at 11 megabytes.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>A client sends a request with a method and path, the server answers with a status and a body.</p>',
    '<p>axum Router maps paths and methods to async handlers. Extractors (Path, Query, Json, State) read the request.</p>',
    '<p>Return Result to send error codes. axum rejects bad input with 400 or 422 for you. Test with oneshot, no network needed.</p>',
    '<p>Add middleware with tower layers (timeouts, tracing, auth), graceful shutdown with serve(...).with_graceful_shutdown, and run it behind a reverse proxy with TLS.</p>')}
<h3>A wrong belief: the framework makes my service safe</h3>
<p>Rust prevents crashes from wrong memory access. axum refuses wrong shapes. Neither knows that guest 118 must not see the booking of guest 117. That is a rule of your shop, and it is only there if you write it down. For each handler ask a single question: who may call this, and how do I check it. If the answer is &ldquo;everyone&rdquo;, then write that down as well.</p>
''', kw=['TcpListener', 'axum::serve', 'port', 'reqwest', 'HTTP client', 'actix-web', 'tower-http', 'middleware'])

K.lesson('recap', 'Chapter summary', f'''
<p>Something for today: go to a counter, in a shop, at an office, in a library, and listen to two conversations. Write each one as a request and an answer: verb, place, number, content. Also notice what was refused and with which reason. &ldquo;You need a form for that&rdquo; is a 422, &ldquo;you have to go to window 4&rdquo; is a 404, and &ldquo;the computer is not working right now&rdquo; is a 503.</p>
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
