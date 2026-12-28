//@note HTTP is only text on a socket, so this program reads and writes it by hand. A real server in Rust uses the crate axum or hyper. A handler returns a Result, and one place turns every Problem into an answer.
// A small REST API for orders, with real status codes and errors in the format of RFC 9457.
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::io::{self, BufRead, BufReader, Read, Write};
use std::net::{TcpListener, TcpStream};
use std::{env, error::Error, thread};

#[derive(Clone, Serialize)]
struct Order {
    id: u32,
    cups: i64,
    state: &'static str,
}

#[derive(Serialize)]
struct Mistake {
    field: &'static str,
    problem: &'static str,
}

//@ Every expected error of this API is returned as one of these.
#[derive(Default, Serialize)]
struct Problem {
    r#type: String,
    title: &'static str,
    status: u16,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    errors: Vec<Mistake>,
    #[serde(skip_serializing_if = "Option::is_none")]
    detail: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    state: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    instance: Option<String>,
}

fn problem(status: u16, kind: &str, title: &'static str) -> Problem {
    Problem { r#type: format!("https://shop.example/problems/{kind}"), title, status, ..Problem::default() }
}

/// The status, the body and the address of something new.
type Answer = Result<(u16, Option<Order>, Option<String>), Problem>;

#[derive(Deserialize)]
struct NewOrder {
    #[serde(default)]
    cups: i64,
    town: Option<String>,
}

struct Shop {
    orders: BTreeMap<u32, Order>,
}

impl Shop {
    fn find(&self, path: &str) -> Result<Order, Problem> {
        let number = path.strip_prefix("/orders/").and_then(|text| text.parse::<u32>().ok());
        let order = number.and_then(|number| self.orders.get(&number)).cloned();
        //@ The address is well formed, but there is nothing behind it.
        let missing = || Problem { instance: Some(path.into()), ..problem(404, "no-such-order", "There is no such order") };
        order.ok_or_else(missing)
    }

    // POST /orders makes a new order
    fn create(&mut self, body: &[u8]) -> Answer {
        //@ The text cannot even be read.
        let data: NewOrder = serde_json::from_slice(body).map_err(|_| problem(400, "not-json", "The body is not valid JSON"))?;
        let mut errors = vec![];
        if !(1..=20).contains(&data.cups) {
            errors.push(Mistake { field: "cups", problem: "must be a whole number from 1 to 20" });
        }
        if data.town.is_none() {
            errors.push(Mistake { field: "town", problem: "is missing" });
        }
        if !errors.is_empty() {
            //@ The text can be read, but its content makes no sense. All mistakes come in one answer.
            return Err(Problem { errors, ..problem(422, "invalid-order", "The order has mistakes") });
        }
        let id = self.orders.keys().max().map_or(1, |last| last + 1);
        let order = Order { id, cups: data.cups, state: "new" };
        self.orders.insert(id, order.clone());
        //@ Something new exists now, and Location says where.
        Ok((201, Some(order), Some(format!("/orders/{id}"))))
    }

    fn delete(&mut self, path: &str) -> Answer {
        let order = self.find(path)?;
        if order.state == "paid" {
            //@ The request is fine, but the present state forbids it.
            let refused = problem(409, "already-paid", "A paid order cannot be deleted");
            return Err(Problem { detail: Some("Ask for a refund."), state: Some("paid"), ..refused });
        }
        self.orders.remove(&order.id);
        //@ It worked, and there is nothing to say.
        Ok((204, None, None))
    }

    fn handle(&mut self, method: &str, path: &str, body: &[u8]) -> Answer {
        match method {
            "GET" => self.find(path).map(|order| (200, Some(order), None)),
            "POST" => self.create(body),
            "DELETE" => self.delete(path),
            _ => Ok((405, None, None)),
        }
    }
}

fn reason(status: u16) -> &'static str {
    match status {
        200 => "OK",
        201 => "Created",
        204 => "No Content",
        400 => "Bad Request",
        404 => "Not Found",
        409 => "Conflict",
        422 => "Unprocessable Content",
        _ => "Error",
    }
}

/// Reads one request, lets the shop answer it, and turns every Problem into an answer.
fn serve(line: TcpStream, shop: &mut Shop) -> Result<(), Box<dyn Error>> {
    let mut reader = BufReader::new(&line);
    let mut first = String::new();
    reader.read_line(&mut first)?;
    let mut words = first.split(' ');
    let (method, path) = (words.next().unwrap_or(""), words.next().unwrap_or(""));
    let mut length = 0;
    for header in reader.by_ref().lines() {
        let header = header?;
        if let Some(value) = header.strip_prefix("Content-Length: ") {
            length = value.parse()?;
        }
        if header.is_empty() {
            break;
        }
    }
    let mut body = vec![0; length];
    reader.read_exact(&mut body)?;

    let (status, headers, text) = match shop.handle(method, path, &body) {
        Ok((status, None, _)) => (status, String::new(), String::new()),
        Ok((status, Some(order), location)) => {
            let location = location.map_or(String::new(), |at| format!("Location: {at}\r\n"));
            (status, format!("Content-Type: application/json\r\n{location}"), serde_json::to_string(&order)?)
        }
        //@ The media type of RFC 9457.
        Err(p) => (p.status, "Content-Type: application/problem+json\r\n".to_string(), serde_json::to_string(&p)?),
    };
    let length = text.len();
    write!(&line, "HTTP/1.1 {status} {}\r\n{headers}Content-Length: {length}\r\nConnection: close\r\n\r\n{text}", reason(status))?;
    Ok(())
}

fn call(port: u16, method: &str, path: &str, body: &str) -> io::Result<()> {
    let mut line = TcpStream::connect(("127.0.0.1", port))?;
    write!(line, "{method} {path} HTTP/1.1\r\nHost: shop\r\nContent-Length: {}\r\n\r\n{body}", body.len())?;
    let mut answer = String::new();
    line.read_to_string(&mut answer)?;
    let (head, text) = answer.split_once("\r\n\r\n").ok_or(io::ErrorKind::UnexpectedEof)?;
    let mut headers = head.lines();
    let status = headers.next().unwrap_or("").trim_start_matches("HTTP/1.1 ");
    let location = headers.find_map(|h| h.strip_prefix("Location: ")).map_or(String::new(), |at| format!(", Location {at}"));
    println!("{method} {path}\n   {status}{location}");
    if !text.is_empty() {
        println!("   {text}");
    }
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let listener = TcpListener::bind(("127.0.0.1", port))?;
    thread::spawn(move || {
        let mut shop = Shop { orders: BTreeMap::from([(1, Order { id: 1, cups: 2, state: "paid" })]) };
        for line in listener.incoming().flatten() {
            if let Err(error) = serve(line, &mut shop) {
                eprintln!("a request failed: {error}");
            }
        }
    });
    call(port, "GET", "/orders/1", "")?;
    call(port, "POST", "/orders", r#"{"cups": 3, "town": "Pune"}"#)?;
    call(port, "GET", "/orders/2", "")?;
    call(port, "POST", "/orders", r#"{"cups": 500}"#)?;
    call(port, "POST", "/orders", "{cups: 3")?;
    call(port, "DELETE", "/orders/1", "")?;
    call(port, "DELETE", "/orders/2", "")?;
    call(port, "DELETE", "/orders/2", "")?;
    Ok(())
}
