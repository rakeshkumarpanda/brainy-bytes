//@note In Go the current span travels in the context.Context, so each function takes a ctx as its first argument and hands it on.
// The same idea with the real OpenTelemetry library. The shop never names a product that will store its data.
package main

import (
	"context"
	"fmt"
	"log"
	"strings"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/codes"
	"go.opentelemetry.io/otel/metric"
	"go.opentelemetry.io/otel/propagation"
	sdkmetric "go.opentelemetry.io/otel/sdk/metric"
	"go.opentelemetry.io/otel/sdk/metric/metricdata"
	"go.opentelemetry.io/otel/sdk/resource"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
	"go.opentelemetry.io/otel/sdk/trace/tracetest"
	"go.opentelemetry.io/otel/trace"
)

// setup runs once, when the program starts. In real life the exporters would send to a Collector.
func setup() (*tracetest.InMemoryExporter, *sdkmetric.ManualReader) {
	box, reader := tracetest.NewInMemoryExporter(), sdkmetric.NewManualReader()
	//@ Who is speaking. These two fields are attached to everything.
	who := resource.NewSchemaless(attribute.String("service.name", "shop"), attribute.String("service.version", "4f2a9c1"))
	otel.SetTracerProvider(sdktrace.NewTracerProvider(
		sdktrace.WithResource(who),
		//@ If the caller has decided about sampling, follow him. Otherwise draw, here with a chance of 100 percent.
		sdktrace.WithSampler(sdktrace.ParentBased(sdktrace.TraceIDRatioBased(1.0))),
		sdktrace.WithSyncer(box),
	))
	otel.SetMeterProvider(sdkmetric.NewMeterProvider(sdkmetric.WithResource(who), sdkmetric.WithReader(reader)))
	otel.SetTextMapPropagator(propagation.TraceContext{})
	return box, reader
}

// Shop is the code of the shop. It uses only the API.
type Shop struct {
	tracer  trace.Tracer
	seconds metric.Float64Histogram
}

func (s *Shop) pay(ctx context.Context, amount int) string {
	_, span := s.tracer.Start(ctx, "charge card", trace.WithAttributes(attribute.Int("payment.amount", amount)))
	defer span.End()
	if amount > 500 {
		//@ Mark the span as failed, with a reason.
		span.SetStatus(codes.Error, "limit exceeded")
		return "refused"
	}
	return "paid"
}

func (s *Shop) checkout(headers propagation.MapCarrier, amount int) propagation.MapCarrier {
	//@ Reads traceparent from the headers.
	parent := otel.GetTextMapPropagator().Extract(context.Background(), headers)
	ctx, span := s.tracer.Start(parent, "POST /checkout")
	defer span.End()
	result := s.pay(ctx, amount)
	status := attribute.Int("http.response.status_code", 402)
	if result == "paid" {
		status = attribute.Int("http.response.status_code", 200)
	}
	span.SetAttributes(status)
	s.seconds.Record(ctx, 0.12, metric.WithAttributes(attribute.String("http.route", "/checkout"), status))
	//@ The log line carries the trace id, so you can jump from one to the other.
	fmt.Printf("log: checkout %s trace_id=%s\n", result, span.SpanContext().TraceID())
	onward := propagation.MapCarrier{}
	//@ Writes traceparent for the next service.
	otel.GetTextMapPropagator().Inject(ctx, onward)
	return onward
}

func show(attributes []attribute.KeyValue) string {
	parts := []string{}
	for _, a := range attributes {
		parts = append(parts, fmt.Sprintf("%s: %s", a.Key, a.Value.String()))
	}
	return "{" + strings.Join(parts, ", ") + "}"
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func main() {
	box, reader := setup()
	//@ A histogram with the agreed name, in seconds.
	seconds, err := otel.Meter("shop.checkout").Float64Histogram("http.server.request.duration", metric.WithUnit("s"))
	must(err)
	shop := &Shop{otel.Tracer("shop.checkout"), seconds}

	sent := shop.checkout(propagation.MapCarrier{"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"}, 900)
	fmt.Println("same trace passed on:", strings.Split(sent["traceparent"], "-")[1] == "4bf92f3577b34da6a3ce929d0e0e4736")
	for _, s := range box.GetSpans() {
		fmt.Println("span:", s.Name, show(s.Attributes), s.Status.Code)
	}
	box.Reset()
	shop.checkout(propagation.MapCarrier{"traceparent": "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00"}, 40)
	fmt.Println("caller said not sampled, spans kept:", len(box.GetSpans()))

	var data metricdata.ResourceMetrics
	must(reader.Collect(context.Background(), &data))
	for _, m := range data.ScopeMetrics[0].Metrics {
		if histogram, ok := m.Data.(metricdata.Histogram[float64]); ok {
			for _, point := range histogram.DataPoints {
				fmt.Println("metric:", m.Name, show(point.Attributes.ToSlice()), "count", point.Count)
			}
		}
	}
}
