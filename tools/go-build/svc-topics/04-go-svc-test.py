# Go services 2.2: testing services. Checked against the standard library docs (net/http/httptest: NewRecorder,
# NewRequest, NewServer, testing: t.Run, t.Parallel, t.Helper, t.Cleanup, t.Skip, t.Context since Go 1.24, TestMain,
# go test flags -run, -v, -race, -count, -cover, -short), Gin v1.12.0 (gin.SetMode(gin.TestMode), Engine.ServeHTTP),
# pgx v5.13.0 (pgxpool, ConnConfig.RuntimeParams search_path) and testcontainers-go (shown only, the build machine has
# no Docker daemon). The story is from CrowdStrike's executive summary of its root cause analysis, 2024-08-06. Every
# test ran with go test on the build machine, the Postgres tests against a real PostgreSQL 16 server.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import versus, recap
from pykit import grow
from cykit import talk
from gakit import setup, lab
from gokit import chapter, task, see, gofile
from svckit import svcmod, SERVE_GO, gomod, fmt_go, story, pg_version

chapter('go-svc-test')
K = Kit()

GIN = 'github.com/gin-gonic/gin v1.12.0'
PGX = 'github.com/jackc/pgx/v5 v5.13.0'
PGV = pg_version()

STORE = """
package main

import (
    "context"
    "errors"
    "sync"
)

type Book struct {
    ID    int64  `json:"id"`
    Title string `json:"title"`
    Year  int    `json:"year"`
}

var ErrNotFound = errors.New("book not found")

// BookStore is all the handlers know about storage. Tests plug in a fake, main plugs in Postgres.
type BookStore interface {
    Create(ctx context.Context, b Book) (Book, error)
    Get(ctx context.Context, id int64) (Book, error)
}

// memStore is a fake: a map behind a mutex. Good for handler tests.
type memStore struct {
    mu    sync.Mutex
    books map[int64]Book
    next  int64
}

func newMemStore() *memStore { return &memStore{books: map[int64]Book{}} }

func (m *memStore) Create(_ context.Context, b Book) (Book, error) {
    m.mu.Lock()
    defer m.mu.Unlock()
    m.next++
    b.ID = m.next
    m.books[b.ID] = b
    return b, nil
}

func (m *memStore) Get(_ context.Context, id int64) (Book, error) {
    m.mu.Lock()
    defer m.mu.Unlock()
    b, ok := m.books[id]
    if !ok {
        return Book{}, ErrNotFound
    }
    return b, nil
}
"""

PGSTORE = """
package main

import (
    "context"
    "errors"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
)

const schema = `CREATE TABLE IF NOT EXISTS books (
    id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title text NOT NULL CHECK (title <> ''),
    year  int  NOT NULL CHECK (year BETWEEN 1450 AND 2026)
)`

// PGStore keeps books in PostgreSQL.
type PGStore struct{ pool *pgxpool.Pool }

func (s *PGStore) Create(ctx context.Context, b Book) (Book, error) {
    err := s.pool.QueryRow(ctx, "INSERT INTO books (title, year) VALUES ($1, $2) RETURNING id", b.Title, b.Year).Scan(&b.ID)
    return b, err
}

func (s *PGStore) Get(ctx context.Context, id int64) (Book, error) {
    var b Book
    err := s.pool.QueryRow(ctx, "SELECT id, title, year FROM books WHERE id = $1", id).Scan(&b.ID, &b.Title, &b.Year)
    if errors.Is(err, pgx.ErrNoRows) {
        return Book{}, ErrNotFound
    }
    return b, err
}
"""

API = """
package main

import (
    "errors"
    "log"
    "net/http"
    "strconv"
    "strings"

    "github.com/gin-gonic/gin"
)

type bookIn struct {
    Title string `json:"title"`
    Year  int    `json:"year"`
}

func (in bookIn) problem() string {
    switch {
    case strings.TrimSpace(in.Title) == "":
        return "title is required"
    case in.Year < 1450 || in.Year > 2026:
        return "year must be between 1450 and 2026"
    }
    return ""
}

// NewRouter builds the whole HTTP API on top of any BookStore.
func NewRouter(store BookStore) *gin.Engine {
    r := gin.New()
    r.Use(gin.Recovery())
    r.POST("/books", func(c *gin.Context) {
        var in bookIn
        if err := c.ShouldBindJSON(&in); err != nil {
            c.JSON(http.StatusBadRequest, gin.H{"error": "bad JSON"})
            return
        }
        if p := in.problem(); p != "" {
            c.JSON(http.StatusUnprocessableEntity, gin.H{"error": p})
            return
        }
        b, err := store.Create(c, Book{Title: in.Title, Year: in.Year})
        if err != nil {
            log.Printf("create book: %v", err)
            c.JSON(http.StatusInternalServerError, gin.H{"error": "internal error"})
            return
        }
        c.Header("Location", "/books/"+strconv.FormatInt(b.ID, 10))
        c.JSON(http.StatusCreated, b)
    })
    r.GET("/books/:id", func(c *gin.Context) {
        id, err := strconv.ParseInt(c.Param("id"), 10, 64)
        if err != nil {
            c.JSON(http.StatusBadRequest, gin.H{"error": "id must be a number"})
            return
        }
        b, err := store.Get(c, id)
        switch {
        case errors.Is(err, ErrNotFound):
            c.JSON(http.StatusNotFound, gin.H{"error": "not found"})
        case err != nil:
            log.Printf("get book: %v", err)
            c.JSON(http.StatusInternalServerError, gin.H{"error": "internal error"})
        default:
            c.JSON(http.StatusOK, b)
        }
    })
    return r
}
"""

MAIN = """
package main

import (
    "context"
    "log"
    "os"

    "github.com/jackc/pgx/v5/pgxpool"
)

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    if _, err := pool.Exec(ctx, schema); err != nil {
        log.Fatal(err)
    }
    serve(NewRouter(&PGStore{pool: pool}))
}
"""

API_TEST = """
package main

import (
    "context"
    "encoding/json"
    "errors"
    "net/http"
    "net/http/httptest"
    "strings"
    "testing"

    "github.com/gin-gonic/gin"
)

func init() { gin.SetMode(gin.TestMode) }

// do sends one request to the router and returns the recorded reply.
func do(t *testing.T, h http.Handler, method, path, body string) *httptest.ResponseRecorder {
    t.Helper()
    req := httptest.NewRequest(method, path, strings.NewReader(body))
    req.Header.Set("Content-Type", "application/json")
    rec := httptest.NewRecorder()
    h.ServeHTTP(rec, req)
    return rec
}

func TestCreateBook(t *testing.T) {
    tests := []struct {
        name string
        body string
        want int
    }{
        {"good book", `{"title":"Go","year":2015}`, http.StatusCreated},
        {"empty title", `{"title":"","year":2015}`, http.StatusUnprocessableEntity},
        {"spaces only title", `{"title":"   ","year":2015}`, http.StatusUnprocessableEntity},
        {"year too old", `{"title":"Old","year":1400}`, http.StatusUnprocessableEntity},
        {"year 1450 is the first allowed", `{"title":"Bible","year":1450}`, http.StatusCreated},
        {"year 2027 is in the future", `{"title":"Soon","year":2027}`, http.StatusUnprocessableEntity},
        {"missing year", `{"title":"No year"}`, http.StatusUnprocessableEntity},
        {"broken JSON", `{"title":`, http.StatusBadRequest},
    }
    for _, tc := range tests {
        t.Run(tc.name, func(t *testing.T) {
            t.Parallel()
            rec := do(t, NewRouter(newMemStore()), "POST", "/books", tc.body)
            if rec.Code != tc.want {
                t.Fatalf("got %d, want %d, body %s", rec.Code, tc.want, rec.Body)
            }
        })
    }
}

func TestCreateThenGet(t *testing.T) {
    r := NewRouter(newMemStore())
    rec := do(t, r, "POST", "/books", `{"title":"Learning Go","year":2021}`)
    if got := rec.Header().Get("Location"); got != "/books/1" {
        t.Fatalf("Location = %q, want /books/1", got)
    }
    rec = do(t, r, "GET", "/books/1", "")
    var b Book
    if err := json.Unmarshal(rec.Body.Bytes(), &b); err != nil || b.Title != "Learning Go" {
        t.Fatalf("got %d %s", rec.Code, rec.Body)
    }
    if rec := do(t, r, "GET", "/books/2", ""); rec.Code != http.StatusNotFound {
        t.Fatalf("missing book: got %d, want 404", rec.Code)
    }
}

// failStore is a fake that always fails, to test the error path.
type failStore struct{}

func (failStore) Create(context.Context, Book) (Book, error) {
    return Book{}, errors.New("dial tcp 10.0.0.5:5432: connection refused")
}
func (failStore) Get(context.Context, int64) (Book, error) { return Book{}, errors.New("timeout") }

func TestStoreErrorIsHidden(t *testing.T) {
    rec := do(t, NewRouter(failStore{}), "POST", "/books", `{"title":"Go","year":2015}`)
    if rec.Code != http.StatusInternalServerError {
        t.Fatalf("got %d, want 500", rec.Code)
    }
    if strings.Contains(rec.Body.String(), "10.0.0.5") {
        t.Fatalf("the reply leaks the database address: %s", rec.Body)
    }
}

// TestOverHTTP starts a real HTTP server on a free local port and uses a real client.
func TestOverHTTP(t *testing.T) {
    srv := httptest.NewServer(NewRouter(newMemStore()))
    defer srv.Close()
    res, err := http.Post(srv.URL+"/books", "application/json", strings.NewReader(`{"title":"Go","year":2015}`))
    if err != nil {
        t.Fatal(err)
    }
    defer res.Body.Close()
    if res.StatusCode != http.StatusCreated || res.Header.Get("Content-Type") != "application/json; charset=utf-8" {
        t.Fatalf("got %d %q", res.StatusCode, res.Header.Get("Content-Type"))
    }
}
"""

PG_TEST = """
package main

import (
    "context"
    "errors"
    "fmt"
    "net/http"
    "os"
    "testing"
    "time"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgxpool"
)

// newTestPool gives each test its own empty schema on the real database, and drops it at the end.
func newTestPool(t *testing.T) *pgxpool.Pool {
    t.Helper()
    url := os.Getenv("DATABASE_URL")
    if url == "" || testing.Short() {
        t.Skip("needs DATABASE_URL, and not -short")
    }
    ctx := t.Context()
    admin, err := pgx.Connect(ctx, url)
    if err != nil {
        t.Fatal(err)
    }
    defer admin.Close(ctx)
    name := fmt.Sprintf("test_%d", time.Now().UnixNano())
    if _, err := admin.Exec(ctx, "CREATE SCHEMA "+name); err != nil {
        t.Fatal(err)
    }

    cfg, err := pgxpool.ParseConfig(url)
    if err != nil {
        t.Fatal(err)
    }
    cfg.ConnConfig.RuntimeParams["search_path"] = name
    pool, err := pgxpool.NewWithConfig(ctx, cfg)
    if err != nil {
        t.Fatal(err)
    }
    t.Cleanup(func() {
        pool.Close()
        c, err := pgx.Connect(context.Background(), url)
        if err == nil {
            c.Exec(context.Background(), "DROP SCHEMA "+name+" CASCADE")
            c.Close(context.Background())
        }
    })
    if _, err := pool.Exec(ctx, schema); err != nil {
        t.Fatal(err)
    }
    return pool
}

func TestPGStore(t *testing.T) {
    t.Parallel()
    s := &PGStore{pool: newTestPool(t)}
    ctx := t.Context()
    b, err := s.Create(ctx, Book{Title: "Learning Go", Year: 2021})
    if err != nil || b.ID != 1 {
        t.Fatalf("create: %v %+v", err, b)
    }
    got, err := s.Get(ctx, b.ID)
    if err != nil || got != b {
        t.Fatalf("get: %v %+v", err, got)
    }
    if _, err := s.Get(ctx, 42); !errors.Is(err, ErrNotFound) {
        t.Fatalf("missing: got %v, want ErrNotFound", err)
    }
}

func TestPGCheckConstraint(t *testing.T) {
    t.Parallel()
    s := &PGStore{pool: newTestPool(t)}
    // the handler checks the year, but the database must refuse it too, in case another caller forgets
    if _, err := s.Create(t.Context(), Book{Title: "Old", Year: 1400}); err == nil {
        t.Fatal("the database accepted year 1400")
    }
}

func TestAPIWithPostgres(t *testing.T) {
    t.Parallel()
    r := NewRouter(&PGStore{pool: newTestPool(t)})
    if rec := do(t, r, "POST", "/books", `{"title":"Go","year":2015}`); rec.Code != http.StatusCreated {
        t.Fatalf("got %d %s", rec.Code, rec.Body)
    }
    if rec := do(t, r, "GET", "/books/1", ""); rec.Code != http.StatusOK {
        t.Fatalf("got %d %s", rec.Code, rec.Body)
    }
}
"""

TC = """
//go:build containers

package main

import (
    "testing"

    "github.com/testcontainers/testcontainers-go/modules/postgres"
)

// Run with: go test -tags containers ./...   (needs Docker)
func TestWithContainer(t *testing.T) {
    ctx := t.Context()
    pg, err := postgres.Run(ctx, "postgres:16-alpine",
        postgres.WithDatabase("books"),
        postgres.BasicWaitStrategies(),
    )
    if err != nil {
        t.Fatal(err)
    }
    t.Cleanup(func() { pg.Terminate(ctx) })
    url, err := pg.ConnectionString(ctx, "sslmode=disable")
    if err != nil {
        t.Fatal(err)
    }
    t.Setenv("DATABASE_URL", url)
    // ... the same tests as pg_test.go
}
"""

FILES = {'go.mod': gomod('books', GIN, PGX), 'store.go': STORE, 'pgstore.go': PGSTORE, 'api.go': API,
         'serve.go': SERVE_GO, 'main.go': MAIN, 'api_test.go': API_TEST, 'pg_test.go': PG_TEST}
BUGGY = dict(FILES, **{'api.go': API.replace('in.Year < 1450 || in.Year > 2026', 'in.Year <= 1450 || in.Year > 2026')})

K.lesson('why', 'What to test in a service, and where', f'''
{talk('A car factory checks parts on the bench, then the engine on a stand, then a few whole cars on a test track. Each level catches different faults, and the cheap checks run most often. A Go service is the same. Most tests call one handler through httptest with a fake store: they take microseconds and need nothing installed. Fewer tests run the real store against a real PostgreSQL, because only that proves the SQL, the constraints and the transactions. A handful start a real HTTP server and send real requests. The table below is the shape most teams use. You learned table tests and benchmarks in the testing chapter, so this one is about services.')}
{see('golang', 'go-testing', 'Testing, tables and benchmarks', 'go test, table tests, subtests, helpers, coverage and benchmarks. This chapter applies them to a Gin service with a database.')}
{table(['Level', 'What runs', 'Needs', 'How many'], [
    ['Unit', 'One function: validation, a mapper, a helper', 'Nothing', 'Many'],
    ['Handler', 'The router and handlers through httptest.NewRecorder, with a fake store', 'Nothing', 'Many, one table per endpoint'],
    ['Store integration', 'The real store against PostgreSQL', 'A database', 'A few per query or constraint'],
    ['End to end', 'httptest.NewServer or the real binary, with a real client', 'Sometimes a database', 'A handful of key journeys']])}
{note('A test that needs a database must say so and skip cleanly when there is none. Here those tests call t.Skip when DATABASE_URL is empty or when you run go test -short.', 'tip')}
{setup('running these tests on your computer', [
    ('Every system', 'Go 1.27, then the files of the project below in one folder, <code>go mod tidy</code> and <code>go test ./...</code>. The Postgres tests skip themselves until you set DATABASE_URL.'),
    ('Windows', 'Install PostgreSQL with the EDB installer, then in PowerShell: <code>$env:DATABASE_URL="postgres://postgres:yourpassword@localhost:5432/books?sslmode=disable"</code>. The race detector needs a C compiler on Windows (for example MinGW-w64 in PATH).'),
    ('macOS', '<code>brew install postgresql@16</code>, <code>brew services start postgresql@16</code>, <code>createdb books</code>, then <code>export DATABASE_URL=postgres://localhost:5432/books?sslmode=disable</code>.'),
    ('Linux', 'Install postgresql from your package manager, <code>sudo -u postgres createdb books</code>, then export DATABASE_URL as on macOS with the postgres user. The race detector needs gcc, which most distributions have.')])}
''', kw=['test pyramid', 'service tests', 'handler tests', 'integration tests', 'end to end', 'what to test'])

K.lesson('table', 'Handler tests: httptest and a table', f'''
{talk('A teacher checks a pile of homework against one answer sheet. A table test is that answer sheet. Each row is a name, a request body and the status you want. The loop calls t dot Run for each row, so each case passes or fails on its own and has its own name in the output. The handler is reached through httptest: NewRequest builds a request, NewRecorder plays the part of the network and records the reply, and ServeHTTP runs the whole Gin router, middleware included. No port is opened. Notice the cases at the edges: a title made of spaces, year 1450 exactly, year 2027. Bugs live at edges. In the animation, put an off by one bug into the handler and see which single row catches it.')}
{viz('gosvctable')}
{svcmod('tests', FILES, cmds=[['go', 'vet', './...'], ['go', 'test', '-v', '-race', '-count=1', './...']], pg=True,
    notes={'store.go': {'type BookStore interface': 'The seam: handlers depend on this interface, not on Postgres.',
                        'type memStore struct': 'A fake: real behaviour, kept in memory.'},
           'api.go': {'func NewRouter(store BookStore)': 'The store comes in from outside, so a test chooses which one.'},
           'api_test.go': {'gin.SetMode(gin.TestMode)': 'Quiet Gin output in tests.',
                           't.Helper()': 'Failures point at the test line, not inside do.',
                           'httptest.NewRecorder()': 'Records status, headers and body without any network.',
                           'tests := []struct {': 'The table: one row per case.',
                           't.Run(tc.name': 'A subtest per row, with its own name and result.',
                           't.Parallel()': 'Rows run at the same time. Each has its own store, so they share nothing.',
                           'type failStore struct{}': 'A fake that always fails, to test the error path on purpose.',
                           'strings.Contains(rec.Body.String(), "10.0.0.5")': 'Prove the reply does not leak internals.',
                           'httptest.NewServer': 'A real HTTP server on a free local port, closed by the test.'},
           'pg_test.go': {'t.Skip(': 'No database, no failure: the test says why it skipped.',
                          'CREATE SCHEMA': 'Each test gets its own empty schema, so parallel tests never see each other\u2019s rows.',
                          'RuntimeParams["search_path"]': 'Every connection of this pool uses that schema.',
                          't.Cleanup(': 'Drop the schema after the test, pass or fail.',
                          't.Context()': 'A context that is cancelled when the test ends (Go 1.24 and newer).',
                          'TestPGCheckConstraint': 'The database rule is tested too, not only the Go rule.'}},
    title='tests: vet, then go test -v -race on fakes and on a real PostgreSQL')}
<p>Read the output from the top. Each row of the table is its own <code>--- PASS</code> line with its name. The <code>-race</code> flag ran everything under the race detector, which matters because Gin handles every request in its own goroutine. <code>-count=1</code> turns off the test cache, so the database tests really ran against PostgreSQL {PGV} on the build machine.</p>
''', kw=['httptest', 'NewRecorder', 'NewRequest', 'ServeHTTP', 'table test', 't.Run', 't.Parallel', '-race', 'gin.TestMode'])

K.lesson('fail', 'When a test fails', f'''
{talk('Here is the same project with one character changed in the handler: less than or equal instead of less than in the year check. It looks harmless. Seven rows of the table still pass. Only the row for year 1450 exactly fails, with a message that names the case, the status it got and the one it wanted. That is the whole value of edge cases in a table. The Postgres tests still pass, because the bug is in the Go rule, not in the database. Without the edge row, this bug would have shipped.')}
{svcmod('buggy', BUGGY, cmds=[['go', 'test', '-count=1', './...']], pg=True, want_error=True,
    notes={'api.go': {'in.Year <= 1450': 'The bug: 1450 is refused although it is allowed.'}},
    title='buggy: an off by one bug, caught by one row')}
{story('One field more than the code expected', '19 July 2024, CrowdStrike', '<p>A content update for CrowdStrike\u2019s Falcon sensor on Windows gave a template 21 input fields, while the sensor code expected 20. The mismatch caused an out of bounds memory read and crashed the machines. CrowdStrike\u2019s root cause analysis lists the fixes: a check of the field count at build time, bounds checks in the code that reads the content, more automated tests for every template type, and staged rollouts so an update reaches a few machines first.</p><p>Three habits from this chapter match those fixes: test the edges (20 and 21, not only typical values), let the code that reads input check its bounds, and test the real thing in a small ring before everyone gets it.</p>', 'https://crowdstrike.com/wp-content/uploads/2024/08/Executive-Summary_Root-Cause-Analysis_Channel-File-291.pdf')}
''', kw=['failing test', 'edge case', 'off by one', 'test output', 'go test FAIL'])

K.lesson('fakes', 'Fakes by interface', f'''
{talk('A pilot learns in a flight simulator before flying a real plane. A fake is the simulator of your store. Because the handlers only know the BookStore interface, a test can hand them a memory fake for speed, a failing fake to test errors that are hard to cause with a real database, or the real PostgreSQL store to prove the SQL. Keep interfaces small and define them where they are used, next to the handlers. A big interface with twenty methods makes every fake twenty methods long.')}
{viz('gofake')}
{table(['Kind of test double', 'What it does', 'Use it for'], [
    ['Fake', 'Works for real, in a simpler way (a map instead of a database)', 'Most handler tests'],
    ['Stub', 'Returns fixed answers or errors', 'Error paths, timeouts, rare cases'],
    ['Spy', 'Records how it was called', 'Checking that a side effect happened once'],
    ['Mock (generated, such as with gomock)', 'Checks a script of expected calls', 'Rarely. It ties tests to the inside of the code'],
    ['The real thing', 'PostgreSQL itself', 'SQL, constraints, transactions, locks']])}
{versus('Fakes', ['Microseconds per test', 'Nothing to install', 'Can fail on purpose', 'Can drift from the real store'],
        'Real PostgreSQL', ['Milliseconds per test', 'Needs a server or a container', 'Hard to make it fail on purpose', 'Proves the real SQL and constraints'])}
{note('Run the same test table against both stores when you can: a function that takes a BookStore and checks Create and Get, called once with newMemStore() and once with a PGStore. Then the fake cannot drift from the real store without a test noticing.', 'tip')}
''', kw=['fakes', 'interfaces', 'test doubles', 'stub', 'spy', 'mock', 'gomock', 'small interfaces'])

K.lesson('real', 'Tests on a real database', f'''
{talk('Tests on a real database are only trusted when they are repeatable. Three rules make them so. First, every test starts from a known empty state: here each test makes its own schema and drops it in Cleanup. Another common way is to run each test inside a transaction and roll it back at the end. Second, tests never depend on each other or on the order they run in, so they can run in parallel. Third, the database is the same kind as production: PostgreSQL for PostgreSQL, never SQLite as a stand in, because types, constraints and locks differ. On a laptop or in CI, Testcontainers can start a throwaway PostgreSQL in Docker for each test run. The build machine of this site has no Docker, so that file is shown here but was not run.')}
{table(['Way to isolate tests', 'How', 'Good for'], [
    ['A schema per test', '<code>CREATE SCHEMA</code>, <code>search_path</code>, <code>DROP SCHEMA ... CASCADE</code> in Cleanup', 'Parallel tests, code that commits'],
    ['A transaction per test, rolled back', 'Begin in the test, pass the tx as the store\u2019s connection, Rollback in Cleanup', 'Speed, when the code under test does not commit itself'],
    ['A database per package', 'Create from a template database in TestMain', 'Slow migrations: run them once into the template'],
    ['A container per run', 'Testcontainers, shown below', 'CI and laptops with Docker']])}
{gofile('containers_test.go', fmt_go(TC), {4: 'A build tag keeps this test out of normal runs.', 13: 'Start PostgreSQL 16 in Docker and wait until it accepts connections.', 20: 'Stop the container when the test ends.', 25: 'Point the normal tests at the container.'}, title='containers_test.go: Testcontainers, shown only (the build machine has no Docker)')}
{deep('migrations in tests', '<p>Run your real migrations in tests, not a copy of the schema. With goose embedded as in the data chapter, a <code>TestMain</code> can run <code>Up</code> once into a template database, and each test can then <code>CREATE DATABASE test_x TEMPLATE tmpl</code>, which copies the files and takes a fraction of the time of running every migration again. A test that runs every migration Up, then Down, then Up again catches broken Down files before production does.</p>')}
''', kw=['integration tests', 'real PostgreSQL', 'schema per test', 'transaction rollback per test', 'Testcontainers', 'TestMain', 'template database'])

K.lesson('ci', 'Flags, coverage and CI', f'''
{talk('A test suite is only useful if it runs on every change. In CI, run go vet, then go test with the race detector, with the test cache off, and with a real PostgreSQL service next to the job. Locally, use go test dash short for a fast loop, and dash run with a pattern to pick one test or one row of a table. Coverage tells you which lines never ran. It does not tell you that the tests check the right things, so read it as a map of blind spots, not as a score.')}
{table(['Command', 'What it does'], [
    ['<code>go test ./...</code>', 'Every package. Results are cached when nothing changed'],
    ['<code>go test -run TestCreateBook/year ./...</code>', 'Only rows of the table whose names match. Spaces in names become underscores'],
    ['<code>go test -short ./...</code>', 'Skips tests that check <code>testing.Short()</code>, such as the Postgres ones here'],
    ['<code>go test -race -count=1 ./...</code>', 'Race detector on, cache off. Use in CI'],
    ['<code>go test -cover ./...</code>', 'Percent of statements run by the tests'],
    ['<code>go test -coverprofile=c.out ./... &amp;&amp; go tool cover -html=c.out</code>', 'A page that colours every line that ran and every line that did not'],
    ['<code>go test -shuffle=on ./...</code>', 'Random order, to find tests that depend on each other']])}
{svcmod('cover', FILES, cmds=[['go', 'test', '-cover', '-count=1', './...'], ['go', 'test', '-short', '-count=1', '-v', '-run', 'TestPG', './...']], pg=True,
    title='cover: coverage with the database, then -short skipping it')}
{scene('a flaky test before a release', '<p>A test passes on laptops and fails one time in ten in CI. Running it with <code>-race -count=50</code> shows a data race: two parallel rows of a table shared one memStore, and a counter was read without the mutex. The fix was one store per row, as in this chapter, and the race detector now runs on every pull request.</p>')}
''', kw=['go test flags', '-run', '-short', '-race', '-count=1', '-cover', 'coverprofile', 'CI', 'flaky tests'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Test one handler with httptest.NewRecorder and check the status code.</p>',
        '<p>Write a table test per endpoint with edge cases, fakes behind small interfaces, a failing fake for the error path, and -race in CI.</p>',
        '<p>Test the real store on PostgreSQL with one schema or transaction per test, run migrations in tests, use httptest.NewServer for end to end checks.</p>',
        '<p>Run contract tests between services, fuzz request parsing, test migrations up and down, and roll out in stages so production is the last test, not the first.</p>')}
{grow('One handler test.', 'A test suite for one service.', 'Testing across services and releases.')}
{task('table', 'e', 'Your own table', '<p>Complete the table so the loop tests <code>valid</code> on years 1449, 1450, 2026 and 2027. It must print <code>4 cases, 2 valid</code>.</p>', fmt_go("""
package main

import "fmt"

func valid(year int) bool { return year >= 1450 && year <= 2026 }

func main() {
    cases := []struct {
        year int
        want bool
    }{
        {1450, true},
    }
    n, ok := 0, 0
    for _, c := range cases {
        n++
        if valid(c.year) {
            ok++
        }
        if valid(c.year) != c.want {
            fmt.Println("FAIL", c.year)
        }
    }
    fmt.Printf("%d cases, %d valid\\n", n, ok)
}
"""), fmt_go("""
package main

import "fmt"

func valid(year int) bool { return year >= 1450 && year <= 2026 }

func main() {
    cases := []struct {
        year int
        want bool
    }{
        {1449, false},
        {1450, true},
        {2026, true},
        {2027, false},
    }
    n, ok := 0, 0
    for _, c := range cases {
        n++
        if valid(c.year) {
            ok++
        }
        if valid(c.year) != c.want {
            fmt.Println("FAIL", c.year)
        }
    }
    fmt.Printf("%d cases, %d valid\\n", n, ok)
}
"""), '4 cases, 2 valid\n', 'One row just outside and one just inside each edge.')}
{task('fake', 'm', 'A fake behind an interface', '<p>Write <code>failing</code>, a type whose <code>Get</code> always returns an error, so that <code>status</code> prints <code>200 500</code>.</p>', fmt_go("""
package main

import (
    "errors"
    "fmt"
)

type Store interface{ Get(id int) (string, error) }

type mem map[int]string

func (m mem) Get(id int) (string, error) {
    v, ok := m[id]
    if !ok {
        return "", errors.New("missing")
    }
    return v, nil
}

type failing struct{}

func status(s Store) int {
    if _, err := s.Get(1); err != nil {
        return 500
    }
    return 200
}

func main() {
    fmt.Println(status(mem{1: "Go"}), status(mem{}))
}
"""), fmt_go("""
package main

import (
    "errors"
    "fmt"
)

type Store interface{ Get(id int) (string, error) }

type mem map[int]string

func (m mem) Get(id int) (string, error) {
    v, ok := m[id]
    if !ok {
        return "", errors.New("missing")
    }
    return v, nil
}

type failing struct{}

func (failing) Get(int) (string, error) { return "", errors.New("disk full") }

func status(s Store) int {
    if _, err := s.Get(1); err != nil {
        return 500
    }
    return 200
}

func main() {
    fmt.Println(status(mem{1: "Go"}), status(failing{}))
}
"""), '200 500\n', 'Give failing a Get method with the same signature as the interface, then pass failing{} to status.')}
{lab('a test suite for your books API', '<ol><li>Add <code>NewRouter(store)</code> to the books API from the earlier labs, if it does not have one yet.</li><li>Write one table test per endpoint, with at least two edge cases each. Use a memory fake.</li><li>Add a failing fake and prove that every 500 reply hides the real error.</li><li>Test the Postgres store with one schema per test, and run the same Create and Get checks against both stores.</li><li>Add a test for the Auth middleware from the middleware chapter: no token, expired token, wrong role, right role.</li><li>Run <code>go test -race -cover -count=1 ./...</code> and write down the coverage. Find one uncovered line that matters and test it.</li></ol>')}
<h3>Assignments</h3>
<ol class="go-assign">
<li><b>Easy.</b> Add rows to <code>TestCreateBook</code> for a title of 500 characters and for a body that is a JSON array. Decide the right status for each first, then make the handler pass.</li>
<li><b>Medium.</b> Change <code>newTestPool</code> to run each test inside a transaction that is rolled back, instead of a schema. Which of the tests in pg_test.go still work, and why.</li>
<li><b>Hard.</b> Write a fuzz test, <code>FuzzCreateBook</code>, that sends random bodies to the router and checks that the status is always one of 201, 400 or 422 and never 500. Run it for a minute and fix what it finds.</li>
</ol>
''', kw=['beginner', 'expert', 'lab', 'assignments', 'table task', 'fake task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Levels</b>: many handler tests with fakes, fewer store tests on real PostgreSQL, a few end to end tests.',
    '<b>httptest</b>: NewRequest, NewRecorder, router.ServeHTTP for handlers. NewServer for a real port and client.',
    '<b>Tables</b>: one row per case, <code>t.Run</code>, <code>t.Parallel</code> with nothing shared, edge rows on both sides of each limit.',
    '<b>Fakes</b>: small interfaces where they are used, a memory fake, a failing fake for error paths, the same checks against the real store.',
    '<b>Real database</b>: same engine as production, one schema or transaction per test, Cleanup, Skip without DATABASE_URL. Testcontainers where Docker exists.',
    '<b>CI</b>: go vet, <code>go test -race -count=1</code>, coverage as a map of blind spots.'],
    'Go services 2.3 and on: background jobs, operations, and the same service in chi and Echo.')}
''', kw=['summary'])

K.quiz('e', 'What does httptest.NewRecorder() do?', ['Starts a server', 'Records the status, headers and body a handler writes, without a network', 'Records the screen', 'Logs requests'], 1, 'A fake response writer.', 'Then call router.ServeHTTP(rec, req).')
K.quiz('e', 'In a table test, what is each row?', ['A database row', 'One case: a name, an input and the wanted result', 'A log line', 'A goroutine'], 1, 'One case.', 'The loop runs t.Run for each row.')
K.quiz('e', 'Why do handlers take a BookStore interface instead of *PGStore?', ['Speed', 'So tests can plug in a fake store', 'Go requires it', 'For JSON'], 1, 'A seam for tests.', 'main passes the real store.')
K.quiz('e', 'What does go test -race add?', ['Speed', 'The race detector, which reports unsafe concurrent memory access', 'Random order', 'Coverage'], 1, 'Data races.', 'Use it in CI.')
K.quiz('m', 'The year rule allows 1450 to 2026. Which pair of rows catches an off by one bug at the low edge?', ['2000 and 2010', '1449 and 1450', '0 and 9999', '2026 and 2026'], 1, 'Both sides of the edge.', 'Just outside and just inside.')
K.quiz('m', 'Why give every parallel table row its own memStore?', ['Speed', 'So rows share no state and cannot affect each other or race', 'The store needs it', 'Gin needs it'], 1, 'Nothing shared.', 'Shared state makes parallel tests flaky.')
K.quiz('m', 'Why use a failing fake?', ['To save time', 'To test the error path on purpose, which is hard to cause with a real database', 'To skip tests', 'To make CI fail'], 1, 'Errors on demand.', 'Check that 500 replies hide internals.')
K.quiz('m', 'What does t.Cleanup do in newTestPool?', ['Runs before the test', 'Runs after the test, pass or fail, to drop the schema and close the pool', 'Deletes the test', 'Formats code'], 1, 'After the test.', 'Like defer, but tied to the test.')
K.quiz('h', 'Why not test a PostgreSQL store against SQLite to save time?', ['SQLite is slower', 'Types, constraints, locks and SQL dialects differ, so passing tests prove little', 'SQLite has no SQL', 'Go cannot use SQLite'], 1, 'Same engine as production.', 'Use a local server or a container.')
K.quiz('h', 'Why do the Postgres tests call t.Skip when DATABASE_URL is empty?', ['To hide failures', 'So go test still works with no database, and says clearly why those tests did not run', 'Postgres needs it', 'For speed only'], 1, 'Honest skips.', 'CI sets DATABASE_URL, so they run there.')
K.quiz('h', 'Coverage is 92 percent. What does that prove?', ['The code is correct', 'Only that 92 percent of statements ran during the tests, not that results were checked', 'There are no bugs', 'Tests are fast'], 1, 'Ran, not checked.', 'Read it as a map of blind spots.')
K.quiz('x', 'Interview: how would you test a Go service that uses PostgreSQL?', ['Only end to end tests', 'Handler tests with fakes behind small interfaces, store tests on real Postgres with isolation per test, a few end to end tests, all with -race in CI', 'Mock every SQL call', 'Manual testing'], 1, 'Layers.', 'Fast where possible, real where it matters.')

K.calc('e', 'A table has 8 rows. One row fails. How many PASS lines for rows does go test -v print?', '7', 'All but one.', ['8 rows run.', '1 fails.', eq('8 - 1 = 7')], check=7)
K.calc('e', 'A rule allows years 1450 to 2026. You test one value just outside and one just inside each edge. How many rows?', '4', 'Two per edge.', ['Low edge: 1449 and 1450.', 'High edge: 2026 and 2027.', eq('2 + 2 = 4')], check=4)
K.calc('m', '300 handler tests take 0.05 ms each with fakes. How many ms in total?', '15', 'Count times time.', ['300 tests.', '0.05 ms each.', eq('300 &times; 0.05 = 15 ms')], check=15)
K.calc('m', '6 tests run with t.Parallel on a machine with 4 CPUs (GOMAXPROCS 4) and each takes 100 ms of CPU. About how many ms for all of them?', '200', 'Two rounds.', ['4 run at once.', '6 tests need 2 rounds.', eq('2 &times; 100 = 200 ms')], check=200)
K.calc('h', 'Code has 400 statements and the tests run 340 of them. What is the coverage in percent?', '85', 'Run over total.', ['340 / 400 = 0.85.', 'Times 100.', eq('85 percent')], check=85)
K.calc('h', 'A flaky test fails 1 time in 10. With -count=20, about how many failures do you expect?', '2', 'Rate times runs.', ['1 in 10 is 0.1.', '20 runs.', eq('0.1 &times; 20 = 2')], check=2)

K.must('httptest', 'req := httptest.NewRequest(m, path, body), rec := httptest.NewRecorder(), router.ServeHTTP(rec, req), check rec.Code, rec.Header(), rec.Body. NewServer for a real port.')
K.must('Tables', 'tests := []struct{name, body string, want int}, for each: t.Run(tc.name, func(t){t.Parallel() ...}). Edge rows on both sides of each limit.')
K.must('Fakes', 'Small interface where it is used (BookStore). memStore fake, failStore for errors, the same checks against the real store.')
K.must('Real database', 'Skip without DATABASE_URL or with -short. A schema or transaction per test, t.Cleanup. Same engine as production. Testcontainers needs Docker.')
K.must('Commands', 'go vet ./..., go test -race -count=1 ./..., -run Test/row_name, -short, -cover, -coverprofile, -shuffle=on.')

T = K.topic(
    slug='go-svc-test', topic='go-svc-test', step=(2, 'Data and tests', 'go-s2', 'A real Postgres data layer, then tests you can trust.', 'Advanced'),
    title='Testing Go services: httptest, table tests, fakes and real Postgres', short='Testing services', badge='2.2', minutes=70,
    lead='Test a Gin service the way teams do: handler tests through httptest with table driven cases and edge rows, fakes behind small interfaces including a failing one, store tests on a real PostgreSQL with one schema per test, an end to end test on a real port, and the go test flags that belong in CI.',
    desc='Go testing web services tutorial: httptest NewRecorder NewRequest NewServer, Gin TestMode ServeHTTP, table driven tests t.Run t.Parallel edge cases, fakes stubs interfaces, failing fake error path, integration tests real PostgreSQL schema per test search_path t.Cleanup t.Skip, Testcontainers, go test -race -count=1 -run -short -cover',
    summary='httptest, table tests, fakes by interface and real Postgres tests for a Gin service.',
    keywords=['httptest', 'table tests', 'fakes', 'integration tests', 'PostgreSQL', 'go test', 'race detector'],
    recap='<p>Test handlers fast with fakes and tables, test the store on the real database with isolation per test, and run everything with -race in CI.</p>',
    added='2026-12-25')
