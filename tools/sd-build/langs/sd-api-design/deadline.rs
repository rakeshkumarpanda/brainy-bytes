//@note The library is tonic. In a real project the crate tonic-prost-build writes the service from the contract, and here the few lines are written by hand. The deadline travels in the header grpc-timeout. A call whose time is over is a future that is dropped, so it stops at its next await by itself and does not have to ask. The guard Pieces only reports this. To forget a deadline in Rust, you have to start the call in a task of its own.
//@varies The warehouse stops in the middle of piece 3, because a dropped future does not wait for the next check. tonic calls the end of a deadline Cancelled, where the other libraries say DEADLINE_EXCEEDED.
// Three real gRPC services in a row. The caller gives a deadline, and it travels with the call.
use std::convert::Infallible;
use std::sync::{Mutex, PoisonError};
use std::task::{Context, Poll};
use std::time::{Duration, Instant};
use std::{env, error::Error};
use tonic::codegen::{BoxFuture, Service, http};
use tonic::transport::{Channel, Endpoint, Server};
use tonic::{Request, Response, Status, body::Body, server::NamedService};
use tonic_prost::ProstCodec;

//@ The contract as types. The attribute names the kind and the number of a field.
#[derive(Clone, prost::Message)]
struct StockRequest {
    #[prost(int32, tag = "1")]
    product: i32,
}

#[derive(Clone, prost::Message)]
struct StockReply {
    #[prost(int32, tag = "1")]
    pieces: i32,
}

static LOG: Mutex<Vec<String>> = Mutex::new(Vec::new());

fn say(who: &str, text: String) {
    LOG.lock().unwrap_or_else(PoisonError::into_inner).push(format!("  {who:9} {text}"));
}

fn about(time: Duration) -> String {
    format!("about {:.1} s", time.as_secs_f64())
}

/// The rest of the time as it stands in the header, for example 1798000u for microseconds. Without a deadline there is no header.
fn time_left(request: &Request<StockRequest>) -> Option<Duration> {
    let text = request.metadata().get("grpc-timeout")?.to_str().ok()?;
    let (number, unit) = text.split_at_checked(text.len().checked_sub(1)?)?;
    let number = number.parse().ok()?;
    match unit {
        "S" => Some(Duration::from_secs(number)),
        "m" => Some(Duration::from_millis(number)),
        "u" => Some(Duration::from_micros(number)),
        "n" => Some(Duration::from_nanos(number)),
        _ => None,
    }
}

/// Reports how far the work came, also when the call is dropped.
struct Pieces(u32);

impl Drop for Pieces {
    fn drop(&mut self) {
        match self.0 {
            5 => say("warehouse", "did all 5 pieces".into()),
            done => say("warehouse", format!("stops in piece {} of 5, the caller is gone", done + 1)),
        }
    }
}

// the last one: slow work in five pieces
async fn warehouse(request: Request<StockRequest>) -> Result<Response<StockReply>, Status> {
    //@ Without a deadline the header is missing.
    say("warehouse", time_left(&request).map_or("has no deadline at all".into(), |left| format!("has {} left", about(left))));
    let mut pieces = Pieces(0);
    for _ in 1..=5 {
        //@ Every await is a place where the call can end, because nobody is waiting any more.
        tokio::time::sleep(Duration::from_millis(200)).await;
        pieces.0 += 1;
    }
    Ok(Response::new(StockReply { pieces: 7 }))
}

// calls the warehouse, passes the deadline on or forgets it
async fn middle(request: Request<StockRequest>, warehouse: Channel, passes_on: bool) -> Result<Response<StockReply>, Status> {
    let begin = Instant::now();
    tokio::time::sleep(Duration::from_millis(200)).await; // its own work
    //@ The header says how much was left at the start, so the own work is subtracted.
    let left = time_left(&request).unwrap_or(Duration::MAX).saturating_sub(begin.elapsed());
    say("middle", format!("has {} left", about(left)));
    //@ Pass on the rest, or forget it.
    if passes_on {
        return check(warehouse, 5, Some(left)).await;
    }
    let call = tokio::spawn(check(warehouse, 5, None)); // a task of its own lives on when this call is dropped
    call.await.map_err(|error| Status::internal(error.to_string()))?
}

async fn check(line: Channel, product: i32, deadline: Option<Duration>) -> Result<Response<StockReply>, Status> {
    let mut client = tonic::client::Grpc::new(line);
    client.ready().await.map_err(|error| Status::unavailable(error.to_string()))?;
    let mut request = Request::new(StockRequest { product });
    if let Some(time) = deadline {
        request.set_timeout(time);
    }
    let path = http::uri::PathAndQuery::from_static("/shop.Stock/Check");
    client.unary(request, path, ProstCodec::<StockRequest, StockReply>::default()).await
}

/// One of the three services: the warehouse, or a middle that knows the line to it.
#[derive(Clone)]
enum Stock {
    Warehouse,
    Middle { warehouse: Channel, passes_on: bool },
}

impl NamedService for Stock {
    const NAME: &'static str = "shop.Stock";
}

// a message comes in and a message goes out
impl Service<Request<StockRequest>> for Stock {
    type Response = Response<StockReply>;
    type Error = Status;
    type Future = BoxFuture<Self::Response, Status>;

    fn poll_ready(&mut self, _: &mut Context<'_>) -> Poll<Result<(), Status>> {
        Poll::Ready(Ok(()))
    }

    fn call(&mut self, request: Request<StockRequest>) -> Self::Future {
        match self.clone() {
            Stock::Warehouse => Box::pin(warehouse(request)),
            Stock::Middle { warehouse, passes_on } => Box::pin(middle(request, warehouse, passes_on)),
        }
    }
}

// the same as HTTP: ProstCodec turns the bytes into messages and back
impl Service<http::Request<Body>> for Stock {
    type Response = http::Response<Body>;
    type Error = Infallible;
    type Future = BoxFuture<Self::Response, Infallible>;

    fn poll_ready(&mut self, _: &mut Context<'_>) -> Poll<Result<(), Infallible>> {
        Poll::Ready(Ok(()))
    }

    fn call(&mut self, request: http::Request<Body>) -> Self::Future {
        let service = self.clone();
        Box::pin(async move {
            let mut grpc = tonic::server::Grpc::new(ProstCodec::<StockReply, StockRequest>::default());
            Ok(grpc.unary(service, request).await)
        })
    }
}

async fn serve(service: Stock, port: u16) -> Result<Channel, Box<dyn Error>> {
    let address = format!("127.0.0.1:{port}");
    tokio::spawn(Server::builder().add_service(service).serve(address.parse()?));
    tokio::time::sleep(Duration::from_millis(50)).await; // the server opens its port
    Ok(Endpoint::from_shared(format!("http://{address}"))?.connect().await?)
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let port: u16 = env::var("SD_HTTP_PORT").unwrap_or("8601".into()).parse()?;
    let warehouse = serve(Stock::Warehouse, port).await?;
    let polite = serve(Stock::Middle { warehouse: warehouse.clone(), passes_on: true }, port + 1).await?;
    let careless = serve(Stock::Middle { warehouse, passes_on: false }, port + 2).await?;

    for (name, line, ms) in [
        ("deadline 2 s, passed on", &polite, 2000),
        ("deadline 0.7 s, passed on", &polite, 700),
        ("deadline 0.7 s, forgotten on the way", &careless, 700),
    ] {
        println!("{name}");
        let start = Instant::now();
        //@ The deadline of the whole journey.
        match check(line.clone(), 5, Some(Duration::from_millis(ms))).await {
            Ok(reply) => say("client", format!("gets {} pieces", reply.into_inner().pieces)),
            Err(status) => say("client", format!("gets {:?} after {}", status.code(), about(start.elapsed()))),
        }
        tokio::time::sleep(Duration::from_millis(1200)).await; // let the servers finish what they do
        let mut log = LOG.lock().unwrap_or_else(PoisonError::into_inner);
        println!("{}", log.drain(..).collect::<Vec<_>>().join("\n"));
    }

    let wire = prost::Message::encode_to_vec(&StockRequest { product: 5 });
    let hex: Vec<String> = wire.iter().map(|byte| format!("{byte:02x}")).collect();
    let json = r#"{"product":5}"#;
    println!("the request on the wire: {} ({} bytes), as JSON {json} ({} bytes)", hex.join(" "), wire.len(), json.len());
    Ok(())
}
