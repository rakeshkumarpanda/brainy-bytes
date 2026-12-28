//@note In Rust the current span stands in a Context, which this program hands on as an argument. The feature testing of opentelemetry_sdk brings the exporters that keep everything in memory.
// The same idea with the real OpenTelemetry library. The shop never names a product that will store its data.
use opentelemetry::metrics::{Histogram, MeterProvider};
use opentelemetry::propagation::TextMapPropagator;
use opentelemetry::trace::{Status, TraceContextExt, Tracer, TracerProvider};
use opentelemetry::{Context, KeyValue};
use opentelemetry_sdk::Resource;
use opentelemetry_sdk::metrics::data::{AggregatedMetrics, MetricData};
use opentelemetry_sdk::metrics::{InMemoryMetricExporter, PeriodicReader, SdkMeterProvider};
use opentelemetry_sdk::propagation::TraceContextPropagator;
use opentelemetry_sdk::trace::{InMemorySpanExporter, Sampler, SdkTracer, SdkTracerProvider};
use std::{collections::HashMap, error::Error};

type Headers = HashMap<String, String>;

/// The code of the shop. It uses only the API.
struct Shop {
    tracer: SdkTracer,
    seconds: Histogram<f64>,
    propagator: TraceContextPropagator,
}

impl Shop {
    fn pay(&self, parent: &Context, amount: i64) -> &'static str {
        let span = self
            .tracer
            .span_builder("charge card")
            .with_attributes([KeyValue::new("payment.amount", amount)])
            .start_with_context(&self.tracer, parent);
        let here = parent.with_span(span);
        let result = if amount > 500 {
            //@ Mark the span as failed, with a reason.
            here.span().set_status(Status::error("limit exceeded"));
            "refused"
        } else {
            "paid"
        };
        here.span().end();
        result
    }

    fn checkout(&self, headers: &Headers, amount: i64) -> Headers {
        //@ Reads traceparent from the headers.
        let parent = self.propagator.extract(headers);
        let span = self.tracer.start_with_context("POST /checkout", &parent);
        let here = parent.with_span(span);
        let result = self.pay(&here, amount);
        let code = KeyValue::new("http.response.status_code", if result == "paid" { 200 } else { 402 });
        here.span().set_attribute(code.clone());
        self.seconds.record(0.12, &[KeyValue::new("http.route", "/checkout"), code]);
        //@ The log line carries the trace id, so you can jump from one to the other.
        println!("log: checkout {result} trace_id={}", here.span().span_context().trace_id());
        let mut onward = Headers::new();
        //@ Writes traceparent for the next service.
        self.propagator.inject_context(&here, &mut onward);
        here.span().end();
        onward
    }
}

fn show<'a>(attributes: impl IntoIterator<Item = &'a KeyValue>) -> String {
    let parts: Vec<String> = attributes.into_iter().map(|a| format!("{}: {}", a.key, a.value)).collect();
    format!("{{{}}}", parts.join(", "))
}

fn caller(flags: &str) -> Headers {
    let header = format!("00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-{flags}");
    Headers::from([("traceparent".to_string(), header)])
}

fn main() -> Result<(), Box<dyn Error>> {
    // ---- set up once, when the program starts. In real life the exporters would send to a Collector.
    let (spans, numbers) = (InMemorySpanExporter::default(), InMemoryMetricExporter::default());
    //@ Who is speaking. These two fields are attached to everything.
    let who = Resource::builder()
        .with_service_name("shop")
        .with_attribute(KeyValue::new("service.version", "4f2a9c1"))
        .build();
    let tracers = SdkTracerProvider::builder()
        .with_resource(who.clone())
        //@ If the caller has decided about sampling, follow him. Otherwise draw, here with a chance of 100 percent.
        .with_sampler(Sampler::ParentBased(Box::new(Sampler::TraceIdRatioBased(1.0))))
        .with_simple_exporter(spans.clone())
        .build();
    let meters = SdkMeterProvider::builder()
        .with_resource(who)
        .with_reader(PeriodicReader::builder(numbers.clone()).build())
        .build();
    let shop = Shop {
        tracer: tracers.tracer("shop.checkout"),
        //@ A histogram with the agreed name, in seconds.
        seconds: meters.meter("shop.checkout").f64_histogram("http.server.request.duration").with_unit("s").build(),
        propagator: TraceContextPropagator::new(),
    };

    let sent = shop.checkout(&caller("01"), 900);
    let passed_on = sent.get("traceparent").and_then(|header| header.split('-').nth(1));
    println!("same trace passed on: {}", passed_on == Some("4bf92f3577b34da6a3ce929d0e0e4736"));
    for s in spans.get_finished_spans()? {
        println!("span: {} {} {:?}", s.name, show(&s.attributes), s.status);
    }
    spans.reset();
    shop.checkout(&caller("00"), 40);
    println!("caller said not sampled, spans kept: {}", spans.get_finished_spans()?.len());
    meters.force_flush()?;
    for resource in numbers.get_finished_metrics()? {
        for metric in resource.scope_metrics().flat_map(|scope| scope.metrics()) {
            if let AggregatedMetrics::F64(MetricData::Histogram(histogram)) = metric.data() {
                for point in histogram.data_points() {
                    println!("metric: {} {} count {}", metric.name(), show(point.attributes()), point.count());
                }
            }
        }
    }
    Ok(())
}
