//@note The library keeps the current span in a ThreadLocal. A span becomes the current one with makeCurrent, and the try block around it gives the old one back at its end.
// The same idea with the real OpenTelemetry library. The shop never names a product that will store its data.
import io.opentelemetry.api.OpenTelemetry;
import io.opentelemetry.api.common.AttributeKey;
import io.opentelemetry.api.common.Attributes;
import io.opentelemetry.api.metrics.DoubleHistogram;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.api.trace.StatusCode;
import io.opentelemetry.api.trace.Tracer;
import io.opentelemetry.api.trace.propagation.W3CTraceContextPropagator;
import io.opentelemetry.context.Context;
import io.opentelemetry.context.propagation.ContextPropagators;
import io.opentelemetry.context.propagation.TextMapGetter;
import io.opentelemetry.sdk.OpenTelemetrySdk;
import io.opentelemetry.sdk.metrics.SdkMeterProvider;
import io.opentelemetry.sdk.resources.Resource;
import io.opentelemetry.sdk.testing.exporter.InMemoryMetricReader;
import io.opentelemetry.sdk.testing.exporter.InMemorySpanExporter;
import io.opentelemetry.sdk.trace.SdkTracerProvider;
import io.opentelemetry.sdk.trace.export.SimpleSpanProcessor;
import io.opentelemetry.sdk.trace.samplers.Sampler;
import java.util.HashMap;
import java.util.Map;

public class Main {
    // ---- set up once, when the program starts. In real life the exporters would send to a Collector.
    static final InMemorySpanExporter box = InMemorySpanExporter.create();
    static final InMemoryMetricReader reader = InMemoryMetricReader.create();

    static OpenTelemetry setup() {
        //@ Who is speaking. These two fields are attached to everything.
        var who = Resource.create(Attributes.builder().put("service.name", "shop").put("service.version", "4f2a9c1").build());
        return OpenTelemetrySdk.builder()
            .setTracerProvider(SdkTracerProvider.builder()
                .setResource(who)
                //@ If the caller has decided about sampling, follow him. Otherwise draw, here with a chance of 100 percent.
                .setSampler(Sampler.parentBased(Sampler.traceIdRatioBased(1.0)))
                .addSpanProcessor(SimpleSpanProcessor.create(box)).build())
            .setMeterProvider(SdkMeterProvider.builder().setResource(who).registerMetricReader(reader).build())
            .setPropagators(ContextPropagators.create(W3CTraceContextPropagator.getInstance()))
            .build();
    }

    // ---- the code of the shop. It uses only the API.
    static class Shop {
        static final AttributeKey<String> ROUTE = AttributeKey.stringKey("http.route");
        static final AttributeKey<Long> STATUS = AttributeKey.longKey("http.response.status_code");

        static final TextMapGetter<Map<String, String>> READER = (headers, name) -> headers.get(name);

        private final OpenTelemetry telemetry;
        private final Tracer tracer;
        private final DoubleHistogram seconds;

        Shop(OpenTelemetry telemetry) {
            this.telemetry = telemetry;
            tracer = telemetry.getTracer("shop.checkout");
            //@ A histogram with the agreed name, in seconds.
            seconds = telemetry.getMeter("shop.checkout").histogramBuilder("http.server.request.duration").setUnit("s").build();
        }

        String pay(int amount) {
            Span span = tracer.spanBuilder("charge card").setAttribute("payment.amount", amount).startSpan();
            try {
                if (amount <= 500) return "paid";
                //@ Mark the span as failed, with a reason.
                span.setStatus(StatusCode.ERROR, "limit exceeded");
                return "refused";
            } finally {
                span.end();
            }
        }

        Map<String, String> checkout(Map<String, String> headers, int amount) {
            var propagator = telemetry.getPropagators().getTextMapPropagator();
            //@ Reads traceparent from the headers.
            Context parent = propagator.extract(Context.current(), headers, READER);
            Span span = tracer.spanBuilder("POST /checkout").setParent(parent).startSpan();
            try (var scope = span.makeCurrent()) {
                String result = pay(amount);
                long code = result.equals("paid") ? 200 : 402;
                span.setAttribute(STATUS, code);
                seconds.record(0.12, Attributes.of(ROUTE, "/checkout", STATUS, code));
                //@ The log line carries the trace id, so you can jump from one to the other.
                System.out.println("log: checkout " + result + " trace_id=" + span.getSpanContext().getTraceId());
                var onward = new HashMap<String, String>();
                //@ Writes traceparent for the next service.
                propagator.inject(Context.current(), onward, Map::put);
                return onward;
            } finally {
                span.end();
            }
        }
    }

    public static void main(String[] args) {
        var shop = new Shop(setup());
        var sent = shop.checkout(Map.of("traceparent", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"), 900);
        System.out.println("same trace passed on: "
            + sent.get("traceparent").split("-")[1].equals("4bf92f3577b34da6a3ce929d0e0e4736"));
        for (var s : box.getFinishedSpanItems()) {
            System.out.println("span: " + s.getName() + " " + s.getAttributes().asMap() + " " + s.getStatus().getStatusCode());
        }
        box.reset();
        shop.checkout(Map.of("traceparent", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00"), 40);
        System.out.println("caller said not sampled, spans kept: " + box.getFinishedSpanItems().size());
        for (var metric : reader.collectAllMetrics()) {
            for (var point : metric.getHistogramData().getPoints()) {
                System.out.println("metric: " + metric.getName() + " " + point.getAttributes().asMap() + " count " + point.getCount());
            }
        }
    }
}
