// 7.1 Observability: seeing inside a running system
// Program "otel" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install @opentelemetry/api @opentelemetry/resources @opentelemetry/sdk-metrics @opentelemetry/sdk-trace-node.
// Run it with node otel.ts (Node.js 22.18 or newer).

// The same idea with the real OpenTelemetry library. The shop never names a product that will store its data.
import { type Attributes, context, metrics, propagation, SpanStatusCode, trace } from "@opentelemetry/api";
import { resourceFromAttributes } from "@opentelemetry/resources";
import { AggregationTemporality, DataPointType, InMemoryMetricExporter, MeterProvider, PeriodicExportingMetricReader } from "@opentelemetry/sdk-metrics";
import { InMemorySpanExporter, NodeTracerProvider, ParentBasedSampler, SimpleSpanProcessor, TraceIdRatioBasedSampler } from "@opentelemetry/sdk-trace-node";

// ---- set up once, when the program starts. In real life the exporters would send to a Collector.
const box = new InMemorySpanExporter();
const numbers = new InMemoryMetricExporter(AggregationTemporality.CUMULATIVE);
const who = resourceFromAttributes({ "service.name": "shop", "service.version": "4f2a9c1" });
new NodeTracerProvider({
  resource: who,
  sampler: new ParentBasedSampler({ root: new TraceIdRatioBasedSampler(1.0) }),
  spanProcessors: [new SimpleSpanProcessor(box)],
}).register();
const meters = new MeterProvider({ resource: who, readers: [new PeriodicExportingMetricReader({ exporter: numbers })] });
metrics.setGlobalMeterProvider(meters);

// ---- the code of the shop. It uses only the API.
const tracer = trace.getTracer("shop.checkout");
const seconds = metrics.getMeter("shop.checkout").createHistogram("http.server.request.duration", { unit: "s" });

function pay(amount: number): "paid" | "refused" {
  return tracer.startActiveSpan("charge card", { attributes: { "payment.amount": amount } }, (span) => {
    try {
      if (amount <= 500) return "paid";
      span.setStatus({ code: SpanStatusCode.ERROR, message: "limit exceeded" });
      return "refused";
    } finally {
      span.end();
    }
  });
}

type Headers = { traceparent?: string };

function checkout(headers: Headers, amount: number): Headers {
  const parent = propagation.extract(context.active(), headers);
  return tracer.startActiveSpan("POST /checkout", {}, parent, (span) => {
    const result = pay(amount);
    const code = result === "paid" ? 200 : 402;
    span.setAttribute("http.response.status_code", code);
    seconds.record(0.12, { "http.route": "/checkout", "http.response.status_code": code });
    console.log(`log: checkout ${result} trace_id=${span.spanContext().traceId}`);
    const onward: Headers = {};
    propagation.inject(context.active(), onward);
    span.end();
    return onward;
  });
}

const show = (attributes: Attributes) => JSON.stringify(attributes);

const sent = checkout({ traceparent: "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01" }, 900);
console.log("same trace passed on:", sent.traceparent?.split("-")[1] === "4bf92f3577b34da6a3ce929d0e0e4736");
for (const s of box.getFinishedSpans()) {
  console.log("span:", s.name, show(s.attributes), SpanStatusCode[s.status.code]);
}
box.reset();
checkout({ traceparent: "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00" }, 40);
console.log("caller said not sampled, spans kept:", box.getFinishedSpans().length);
await meters.forceFlush();
for (const m of numbers.getMetrics()[0].scopeMetrics[0].metrics) {
  if (m.dataPointType !== DataPointType.HISTOGRAM) continue;
  for (const point of m.dataPoints) {
    console.log("metric:", m.descriptor.name, show(point.attributes), "count", point.value.count);
  }
}
await meters.shutdown();
