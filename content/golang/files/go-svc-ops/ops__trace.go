package main

import (
	"context"
	"fmt"
	"os"
	"slices"
	"strings"
	"sync"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/propagation"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
	"go.opentelemetry.io/otel/trace"
)

// printer is a small exporter. It collects the finished spans and prints them as a tree at the end.
// A real service sends them to a collector with otlptracehttp.
type printer struct {
	mu    sync.Mutex
	spans []sdktrace.ReadOnlySpan
}

func (p *printer) ExportSpans(_ context.Context, s []sdktrace.ReadOnlySpan) error {
	p.mu.Lock()
	defer p.mu.Unlock()
	p.spans = append(p.spans, s...)
	return nil
}

func (p *printer) Shutdown(context.Context) error {
	slices.SortFunc(p.spans, func(a, b sdktrace.ReadOnlySpan) int { return a.StartTime().Compare(b.StartTime()) })
	var show func(parent trace.SpanID, id trace.TraceID, depth int)
	show = func(parent trace.SpanID, id trace.TraceID, depth int) {
		for _, s := range p.spans {
			if s.Parent().SpanID() == parent && s.SpanContext().TraceID() == id {
				ms := float64(s.EndTime().Sub(s.StartTime()).Microseconds()) / 1000
				name := strings.Repeat("  ", depth) + s.Name()
				fmt.Fprintf(os.Stdout, "  %-50.50s %6.1f ms\n", name, ms)
				show(s.SpanContext().SpanID(), id, depth+1)
			}
		}
	}
	n := 0
	for _, s := range p.spans {
		if !s.Parent().IsValid() && strings.HasPrefix(s.Name(), "POST /transfers") {
			n++
			fmt.Println("trace", n)
			show(trace.SpanID{}, s.SpanContext().TraceID(), 0)
		}
	}
	return nil
}

// startTracing sets the global tracer. Call the returned function at the very end of main.
func startTracing() func(context.Context) error {
	tp := sdktrace.NewTracerProvider(sdktrace.WithBatcher(&printer{}))
	otel.SetTracerProvider(tp)
	otel.SetTextMapPropagator(propagation.TraceContext{})
	return tp.Shutdown
}

// traceOf writes the trace of ctx into a text such as 00-<trace id>-<span id>-01.
func traceOf(ctx context.Context) string {
	c := propagation.MapCarrier{}
	otel.GetTextMapPropagator().Inject(ctx, c)
	return c["traceparent"]
}

// withTrace goes the other way: ctx belongs to that trace from now on.
func withTrace(ctx context.Context, parent string) context.Context {
	return otel.GetTextMapPropagator().Extract(ctx, propagation.MapCarrier{"traceparent": parent})
}
