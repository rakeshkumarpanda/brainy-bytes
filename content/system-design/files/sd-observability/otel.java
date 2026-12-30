// 7.1 Observability: seeing inside a running system
// Program "otel" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of io.opentelemetry:opentelemetry-sdk and io.opentelemetry:opentelemetry-sdk-testing (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" otel.java (Java 21 or newer).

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
        var who = Resource.create(Attributes.builder().put("service.name", "shop").put("service.version", "4f2a9c1").build());
        return OpenTelemetrySdk.builder()
            .setTracerProvider(SdkTracerProvider.builder()
                .setResource(who)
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
            seconds = telemetry.getMeter("shop.checkout").histogramBuilder("http.server.request.duration").setUnit("s").build();
        }

        String pay(int amount) {
            Span span = tracer.spanBuilder("charge card").setAttribute("payment.amount", amount).startSpan();
            try {
                if (amount <= 500) return "paid";
                span.setStatus(StatusCode.ERROR, "limit exceeded");
                return "refused";
            } finally {
                span.end();
            }
        }

        Map<String, String> checkout(Map<String, String> headers, int amount) {
            var propagator = telemetry.getPropagators().getTextMapPropagator();
            Context parent = propagator.extract(Context.current(), headers, READER);
            Span span = tracer.spanBuilder("POST /checkout").setParent(parent).startSpan();
            try (var scope = span.makeCurrent()) {
                String result = pay(amount);
                long code = result.equals("paid") ? 200 : 402;
                span.setAttribute(STATUS, code);
                seconds.record(0.12, Attributes.of(ROUTE, "/checkout", STATUS, code));
                System.out.println("log: checkout " + result + " trace_id=" + span.getSpanContext().getTraceId());
                var onward = new HashMap<String, String>();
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
