// 5.2 Idiomatic design patterns
// Example "builder" from the lesson.
// From the Brainy Bytes Rust subject. Run it with: rustc main.rs && ./main  (or cargo run in a Cargo project)

#[derive(Debug)]
struct Request {
    url: String,
    method: String,
    timeout_secs: u64,
    retries: u8,
}

#[derive(Default)]
struct RequestBuilder {
    url: String,
    method: Option<String>,
    timeout_secs: Option<u64>,
    retries: Option<u8>,
}

impl RequestBuilder {
    fn new(url: &str) -> Self {
        RequestBuilder { url: url.to_string(), ..Default::default() }
    }
    fn method(mut self, m: &str) -> Self { self.method = Some(m.to_string()); self }
    fn timeout(mut self, s: u64) -> Self { self.timeout_secs = Some(s); self }
    fn retries(mut self, n: u8) -> Self { self.retries = Some(n); self }
    fn build(self) -> Result<Request, String> {
        if !self.url.starts_with("https://") {
            return Err(format!("{} is not https", self.url));
        }
        Ok(Request {
            url: self.url,
            method: self.method.unwrap_or_else(|| "GET".into()),
            timeout_secs: self.timeout_secs.unwrap_or(30),
            retries: self.retries.unwrap_or(0),
        })
    }
}

fn main() {
    let r = RequestBuilder::new("https://example.com/api").timeout(5).retries(3).build();
    println!("{r:?}");
    let plain = RequestBuilder::new("https://example.com").build().unwrap();
    println!("defaults: {} {} {}s {} retries", plain.method, plain.url, plain.timeout_secs, plain.retries);
    println!("{:?}", RequestBuilder::new("http://old.site").method("POST").build());
}
