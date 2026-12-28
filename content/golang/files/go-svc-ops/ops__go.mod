module example.com/bank

go 1.27

require (
	github.com/gin-gonic/gin v1.12.0
	github.com/jackc/pgx/v5 v5.14.0
	github.com/pressly/goose/v3 v3.30.2
	github.com/riverqueue/river v0.51.3
	github.com/riverqueue/river/riverdriver/riverpgxv5 v0.51.3
	github.com/prometheus/client_golang v1.25.0
	go.opentelemetry.io/otel v1.48.0
	go.opentelemetry.io/otel/sdk v1.48.0
	go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin v0.73.0
	github.com/exaring/otelpgx v0.14.0
)
