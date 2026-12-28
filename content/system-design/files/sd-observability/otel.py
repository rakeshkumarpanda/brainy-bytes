# 7.1 Observability: seeing inside a running system
# Program "otel.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same idea with the real OpenTelemetry library. The shop never names a product that will store its data.
import logging

from opentelemetry import metrics, propagate, trace
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ParentBased, TraceIdRatioBased
from opentelemetry.trace import Status, StatusCode

# ---- set up once, when the program starts. In real life the exporters would send to a Collector.
box, reader = InMemorySpanExporter(), InMemoryMetricReader()
who = Resource.create({"service.name": "shop", "service.version": "4f2a9c1"})
provider = TracerProvider(resource=who, sampler=ParentBased(TraceIdRatioBased(1.0)))
provider.add_span_processor(SimpleSpanProcessor(box))
trace.set_tracer_provider(provider)
metrics.set_meter_provider(MeterProvider(metric_readers=[reader], resource=who))

# ---- the code of the shop. It uses only the API.
tracer = trace.get_tracer("shop.checkout")
seconds = metrics.get_meter("shop.checkout").create_histogram("http.server.request.duration", unit="s")


def pay(amount):
    with tracer.start_as_current_span("charge card", attributes={"payment.amount": amount}) as span:
        if amount > 500:
            span.set_status(Status(StatusCode.ERROR, "limit exceeded"))
            return "refused"
        return "paid"


def checkout(headers, amount):
    parent = propagate.extract(headers)                              # reads traceparent
    with tracer.start_as_current_span("POST /checkout", context=parent) as span:
        result = pay(amount)
        code = 200 if result == "paid" else 402
        span.set_attribute("http.response.status_code", code)
        seconds.record(0.12, {"http.route": "/checkout", "http.response.status_code": code})
        here = span.get_span_context()
        print(f"log: checkout {result} trace_id={here.trace_id:032x}")
        onward = {}
        propagate.inject(onward)                                     # writes traceparent for the next service
        return onward


sent = checkout({"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"}, 900)
print("same trace passed on:", sent["traceparent"].split("-")[1] == "4bf92f3577b34da6a3ce929d0e0e4736")
for s in box.get_finished_spans():
    print("span:", s.name, dict(s.attributes), s.status.status_code.name)
box.clear()
checkout({"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00"}, 40)
print("caller said not sampled, spans kept:", len(box.get_finished_spans()))
for m in reader.get_metrics_data().resource_metrics[0].scope_metrics[0].metrics:
    for point in m.data.data_points:
        print("metric:", m.name, dict(point.attributes), "count", point.count)
