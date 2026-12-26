# Go services 2.2: testing services. Checked against the standard library docs (net/http/httptest: NewRecorder,
# NewRequest, NewServer, testing: t.Run, t.Parallel, t.Helper, t.Cleanup, t.Skip, t.Context since Go 1.24, TestMain,
# testing/synctest.Test since Go 1.25,
# go test flags -run, -v, -race, -count, -cover, -short), Gin v1.12.0 (gin.SetMode(gin.TestMode), Engine.ServeHTTP),
# pgx v5.14.0 (pgxpool, ConnConfig.RuntimeParams search_path) and testcontainers-go v0.45.0 (shown only, the build machine has
# no Docker daemon). The story is from CrowdStrike's executive summary of its root cause analysis, 2024-08-06. Every
# test ran with go test on the build machine, the Postgres tests against a real PostgreSQL 16 server.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import versus, recap
from pykit import grow
from gakit import setup, lab
from gokit import chapter, task, see, gofile
from svckit import svcmod, SERVE_GO, gomod, fmt_go, story, fill, sol, spread, pg_version

chapter('go-svc-test')
K = Kit()

GIN = 'github.com/gin-gonic/gin v1.12.0'
PGX = 'github.com/jackc/pgx/v5 v5.14.0'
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
    if b.Title == "" || b.Year < 1450 || b.Year > 2026 {
        return Book{}, errors.New("the book breaks a rule of the table")
    }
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
        b, err := store.Create(c.Request.Context(), Book{Title: in.Title, Year: in.Year})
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
        b, err := store.Get(c.Request.Context(), id)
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
    "context"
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
    t.Cleanup(func() { pg.Terminate(context.Background()) }) // ctx is cancelled by then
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

LOOSE = STORE.replace("""    if b.Title == "" || b.Year < 1450 || b.Year > 2026 {
        return Book{}, errors.New("the book breaks a rule of the table")
    }
""", "")

RECORD = """
package main

import (
    "fmt"
    "log"
    "net/http"
    "net/http/httptest"

    "github.com/gin-gonic/gin"
)

func router() *gin.Engine {
    r := gin.New()
    r.GET("/books", func(c *gin.Context) {
        c.JSON(http.StatusOK, []string{"Learning Go", "Go in Action"})
        c.Header("X-Total", "2") // too late, the reply is on its way
    })
    return r
}

func main() {
    // a call without any network
    req := httptest.NewRequest("GET", "/books", nil)
    rec := httptest.NewRecorder()
    router().ServeHTTP(rec, req)
    fmt.Println("status and body:", rec.Code, rec.Body)
    fmt.Printf("rec.Header():          X-Total = %q\\n", rec.Header().Get("X-Total"))
    fmt.Printf("rec.Result().Header:   X-Total = %q\\n", rec.Result().Header.Get("X-Total"))

    // the same router behind a real port
    srv := httptest.NewServer(router())
    defer srv.Close()
    res, err := http.Get(srv.URL + "/books")
    if err != nil {
        log.Fatal(err)
    }
    defer res.Body.Close()
    fmt.Printf("a client on the port:  X-Total = %q\\n", res.Header.Get("X-Total"))
}
"""

SPEED = """
package main

import (
    "fmt"
    "net/http/httptest"
    "strings"
    "testing"
    "time"
)

func TestSpeed(t *testing.T) {
    measure := func(name string, s BookStore) {
        r := NewRouter(s)
        start := time.Now()
        for range 2000 {
            req := httptest.NewRequest("POST", "/books", strings.NewReader(`{"title":"Go","year":2015}`))
            rec := httptest.NewRecorder()
            r.ServeHTTP(rec, req)
            if rec.Code != 201 {
                t.Fatal(rec.Code, rec.Body)
            }
        }
        fmt.Printf("%s: %d microseconds for one call\\n", name, time.Since(start).Microseconds()/2000)
    }
    measure("memory fake", newMemStore())
    measure("PostgreSQL ", &PGStore{pool: newTestPool(t)})
}
"""

CONTRACT = """
package main

import (
    "errors"
    "testing"
)

// checkStore holds the promises that every BookStore must keep.
func checkStore(t *testing.T, s BookStore) {
    ctx := t.Context()
    b, err := s.Create(ctx, Book{Title: "Learning Go", Year: 2021})
    if err != nil {
        t.Fatal(err)
    }
    if got, err := s.Get(ctx, b.ID); err != nil || got != b {
        t.Errorf("Get after Create: got %+v, %v", got, err)
    }
    if _, err := s.Get(ctx, b.ID+1); !errors.Is(err, ErrNotFound) {
        t.Errorf("unknown id: got %v, want ErrNotFound", err)
    }
    if _, err := s.Create(ctx, Book{Title: "", Year: 2021}); err == nil {
        t.Error("a book without a title was accepted")
    }
}

func TestStores(t *testing.T) {
    t.Run("memory", func(t *testing.T) { checkStore(t, newMemStore()) })
    t.Run("postgres", func(t *testing.T) { checkStore(t, &PGStore{pool: newTestPool(t)}) })
}
"""

SHARED = """
package main

import (
    "os"
    "testing"

    "github.com/jackc/pgx/v5/pgxpool"
)

// one table for all tests, and nobody cleans up
func open(t *testing.T) *pgxpool.Pool {
    pool, err := pgxpool.New(t.Context(), os.Getenv("DATABASE_URL"))
    if err != nil {
        t.Fatal(err)
    }
    t.Cleanup(pool.Close)
    pool.Exec(t.Context(), "CREATE TABLE IF NOT EXISTS books (title text)")
    return pool
}

func TestShopStartsEmpty(t *testing.T) {
    var n int
    open(t).QueryRow(t.Context(), "SELECT count(*) FROM books").Scan(&n)
    if n != 0 {
        t.Fatalf("got %d books, want 0", n)
    }
}

func TestAddBook(t *testing.T) {
    if _, err := open(t).Exec(t.Context(), "INSERT INTO books VALUES ('Learning Go')"); err != nil {
        t.Fatal(err)
    }
}
"""

FLAKY = """
package main

import (
    "net/http"
    "net/http/httptest"
    "sync"
    "testing"

    "github.com/gin-gonic/gin"
)

func router() *gin.Engine {
    hits := 0
    r := gin.New()
    r.GET("/hello", func(c *gin.Context) {
        hits++ // every request runs in its own goroutine
        c.JSON(http.StatusOK, gin.H{"hits": hits})
    })
    return r
}

func TestManyGuests(t *testing.T) {
    gin.SetMode(gin.TestMode)
    r := router()
    var wg sync.WaitGroup
    for range 50 {
        wg.Go(func() {
            rec := httptest.NewRecorder()
            r.ServeHTTP(rec, httptest.NewRequest("GET", "/hello", nil))
            if rec.Code != http.StatusOK {
                t.Errorf("got %d", rec.Code)
            }
        })
    }
    wg.Wait()
}
"""

CLOCK = """
package main

import (
    "testing"
    "testing/synctest"
    "time"
)

type session struct{ until time.Time }

func newSession(d time.Duration) session { return session{time.Now().Add(d)} }
func (s session) valid() bool            { return time.Now().Before(s.until) }

func TestSessionEnds(t *testing.T) {
    synctest.Test(t, func(t *testing.T) {
        start := time.Now()
        s := newSession(15 * time.Minute)
        time.Sleep(14 * time.Minute)
        if !s.valid() {
            t.Error("ended too early")
        }
        time.Sleep(time.Minute)
        if s.valid() {
            t.Error("still valid after 15 minutes")
        }
        t.Log("time that passed for this test:", time.Since(start))
    })
}
"""

LONG_API = API.replace("""    case in.Year <""", """    case len([]rune(in.Title)) > 200:
        return "title is longer than 200 characters"
    case in.Year <""")
LONG_TEST = API_TEST.replace("""        {"broken JSON",""", """        {"title of 200 characters", `{"title":"` + strings.Repeat("\u00e9", 200) + `","year":2015}`, http.StatusCreated},
        {"title of 201 characters", `{"title":"` + strings.Repeat("\u00e9", 201) + `","year":2015}`, http.StatusUnprocessableEntity},
        {"a list instead of an object", `[{"title":"Go","year":2015}]`, http.StatusBadRequest},
        {"broken JSON",""")

QUIET = [(r'^=== (RUN|PAUSE|CONT).*\n', '')]

K.lesson('why', 'Which test finds which mistake', fill('''
<p>A bakery tries things at three moments. The baker tastes the dough, which costs him a second and happens for every bowl. Before the oven is filled, one roll is baked alone. And in the morning the first customer gets a warm roll and is asked how it is. Nobody would ask ten customers to find out whether the salt is missing. Nobody would open a shop after tasting only dough either.</p>
<p>Tests of a service work at three moments as well. Some call a function or a handler directly, thousands of times a day. Some talk to a real database. A few play a whole visit from the outside. The comparison fails in one point. A baker has a tongue that knows what is good, while a test only knows what you wrote down. It never finds a mistake in a wish that you did not express.</p>
<h3>Why clicking is not enough</h3>
<p>Imagine that you change the check of the year in the books API. You start the program, send one book with curl, and see 201. All fine. What you did not try is a book without a title, a year at the edge, broken JSON and a database that has gone away. Trying them all by hand takes ten minutes, and you would have to do it after every change, for ever. So nobody does it, and the mistakes are found by users.</p>
<p>In the worst case the trouble is silent. A reply with the wrong status does not crash anything. The mobile app shows an empty page, and you hear about it a week later in a review.</p>
<h3>A fast test and a true test</h3>
<p>There is a tension between two wishes. A test should be fast and simple, so that you run it all the time. And it should be true, which means it fails when the real thing would fail. A test that replaces the database is fast and less true. A test with a real database is truer and slower. How large the difference is can be measured. The next program sends 2000 books through the same router, first with a store in memory and then with PostgreSQL on the same machine.</p>
[[speed]]
<p>The memory needed about 5 microseconds for a call, and PostgreSQL about 143. That is nearly thirty times slower, and still quick. A thousand calls to the real database take a seventh of a second. So the speed of the queries is not the reason to avoid a database. The reason is the preparation: a server has to run, each test needs a clean table, and your colleague on the train needs both as well. With a database in another city each trip would cost milliseconds and the calculation changes again.</p>
<h3>Four levels</h3>
<p>From this follows a division of work that most teams arrive at sooner or later.</p>
[[levels]]
<p>Read the third column as advice. A wrong SQL statement can never be found on the second level, because there is no SQL. A forgotten check of the title could be found on every level, and it is cheapest on the second. So test each promise on the lowest level where it can break. Then a red test also tells you where to look, and that is worth as much as the red colour itself.</p>
<h3>The service needs a door for tests</h3>
<p>One decision in the code makes all of this possible, and it is easy at the beginning and annoying later. The function that builds the routes must not open the database itself. It gets the store from outside. In the project of this chapter the line is <code>func NewRouter(store BookStore) *gin.Engine</code>. In <code>main</code> we hand over the real store, and in a test whatever we like.</p>
<p>Passing in what a piece of code needs is called <b>dependency injection</b>. The name sounds like a framework, but in Go it is a parameter. If your handlers reach for a global variable named <code>db</code>, all tests share it, and you can never run two at once. Changing this is usually the first step when you add tests to an old service.</p>
<h3>A test has three parts</h3>
<p>Whatever the level, a readable test has the same three parts. First it prepares: it makes a store and puts a book in. Then it does one thing, the thing that it is about. Then it compares. If you find a second action after the comparison, there are usually two tests hiding in one. The name of the test says what is promised and not which function is called. <code>TestStoreErrorIsHidden</code> tells you more than <code>TestCreate3</code>, above all at six in the evening when it is red.</p>
<p>There is one more habit that costs a second. When you write a test for a mistake, let it fail first. Run it against the broken code and read the message. Only then repair the code. A test that has never been red may be testing nothing, for example because its name does not begin with <code>Test</code> and Go never calls it.</p>
<h3>What tests cost</h3>
<p>Tests are code. They have to be read, and they have to be changed when the program changes. A suite that checks each internal step breaks at each rewrite, even when the behaviour stayed the same, and then people begin to hate it. So check what a user of the API can see: status, body, headers, and what is stored afterwards. How the handler got there is its own business.</p>
<p>You can leave out tests for a script that you run once and look at. For code that will be thrown away after a demonstration they are a waste too, as long as it really is thrown away.</p>
<p>A common belief says that tests prove that a program is correct. They prove that some cases worked. Their real value lies in the future. They let you change something in half a year, when you have forgotten the details, and tell you within seconds what you broke.</p>
<p>To keep in mind: many quick tests with a store in memory, some with the real database, a few from the outside. Each promise is tested at the lowest level where it can break. And the router receives its store as a parameter.</p>
<h3>Set it up</h3>
<p>The tests need only Go. The ones with PostgreSQL skip themselves until you tell them where the database is, so you can start at once.</p>
[[setup]]
[[see]]
''', speed=svcmod('speed', dict(FILES, **{'speed_test.go': SPEED}), cmds=[['go', 'test', '-v', '-count=1', '-run', 'TestSpeed', '.']], pg=True, only=['speed_test.go'], sub=QUIET,
    notes={'speed_test.go': {'for range 2000': 'Many calls, so that the average is steady.',
                             'newMemStore()': 'A map in memory.',
                             'newTestPool(t)': 'An empty place in a real PostgreSQL. You will see how it works below.'}}, title='speed: the same handler with two stores'),
 levels=table(['Level', 'What runs', 'Finds', 'How many'], [
    ['A function', 'A check, a calculation', 'Mistakes in rules', 'Many'],
    ['The router with a store in memory', 'Routes, binding, checks, replies', 'Wrong status, missing checks, leaked errors', 'Many'],
    ['The store with PostgreSQL', 'SQL, rules of the tables, transactions', 'Typing errors in SQL, missing rules, wrong types', 'A few for each query'],
    ['The whole service from outside', 'The started program, a real client', 'Wrong wiring, settings, start and stop', 'A handful']]),
 setup=setup('tests with and without a database', [
    ('Every system', 'Put the files of the project below into one folder. Then <code>go mod tidy</code> and <code>go test ./...</code>.'),
    ('Windows', 'With PostgreSQL from the last chapter, in PowerShell: <code>$env:DATABASE_URL="postgres://postgres:yourpassword@localhost:5432/books?sslmode=disable"</code>. The race detector needs a C compiler, for example MinGW-w64 in PATH.'),
    ('macOS', '<code>createdb books</code>, then <code>export DATABASE_URL="postgres://localhost:5432/books?sslmode=disable"</code>. The race detector works with the Xcode command line tools.'),
    ('Linux', '<code>sudo -u postgres createdb books</code>, then export the address with your user and password. The race detector needs <code>gcc</code>.')]),
 see=see('golang', 'go-testing', 'Testing, tables and benchmarks', 'go test, subtests, helpers and benchmarks from the beginning. This chapter uses them on a service.')),
 kw=['test pyramid', 'levels of tests', 'handler tests', 'integration tests', 'end to end', 'dependency injection', 'NewRouter'])

K.lesson('recorder', 'Call a handler without a network', fill('''
<p>An actor who learns a part does not need a theatre. A friend sits on the sofa, reads the other lines and writes down what the actor says. Afterwards they compare the notes with the script. The lights, the tickets and the audience are missing, and for learning the text nobody misses them.</p>
<p>Go brings such a friend in the package <code>net/http/httptest</code>. It has two parts. <code>NewRequest</code> makes a request as if somebody had sent it. <code>NewRecorder</code> is the note taker. The handler believes that it writes to a client, while the recorder keeps the status, the headers and the body for you. The picture has a gap that we will fall into on purpose in a moment. The friend writes down also what the actor mumbles after the curtain has fallen, and the audience never hears that.</p>
<h3>Why this is possible at all</h3>
<p>If you had to start the server for each test, you would need a free port, you would wait until it listens, and you would have to stop it. Two tests on the same port would fight. All of this works, but it is slow and breaks for reasons that have nothing to do with your code.</p>
<p>In Go a handler is only a function with two arguments, a writer and a request. The whole Gin engine is one as well, through its method <code>ServeHTTP</code>. The server of the standard library calls this method for each request that arrives on a port. So a test can call it too. Everything runs, the search for the route, all middleware, the binding, the handler. Only the port is missing.</p>
<p>The pattern is four lines: make the request, make the recorder, call <code>ServeHTTP</code>, look at the result. In our project a small helper named <code>do</code> holds them.</p>
<h3>The note pad and the letter</h3>
<p>Now to the gap. A handler has a place where it collects headers, and it may change them until the first byte of the body leaves. After that a change has no effect for the client. Look at the order in the animation, first with the mistake, then without.</p>
[[viz]]
<p>In the first run the value was on the note pad and never in the letter. The test and the client saw different things. The next program shows the same with real code. The handler writes the list and adds the header one line too late. Then we ask in three ways.</p>
[[record]]
<p>The first line is what we expect, 200 and the list. <code>rec.Header()</code> finds the value 2. <code>rec.Result().Header</code> finds nothing, and the real client behind a port finds nothing either. A test that uses the first way is green while every user misses the header. This happens in real projects with paging, where the total number of rows is often sent like this.</p>
<p>The reason lies inside the recorder. <code>rec.Header()</code> returns the map of the handler itself, live, with everything that was ever put in. <code>rec.Result()</code> returns the copy that was made at the moment of the first byte. So make it a rule: for headers ask <code>rec.Result().Header</code>. For the status and the body <code>rec.Code</code> and <code>rec.Body</code> are fine.</p>
<h3>When you want the port after all</h3>
<p>Some things exist only with a real connection. Time limits of the server, a client that hangs up, large uploads, streams, the header <code>Content-Length</code>, all of this is the work of the HTTP server and not of your handler. For these, <code>httptest.NewServer</code> starts a real server on a free port of your own machine and gives you its address in <code>srv.URL</code>. It costs a little more, still far below a second. Always write <code>defer srv.Close()</code> next to it.</p>
[[table]]
<p>Our project uses both. Nearly all tests go through the recorder, and a single one, <code>TestOverHTTP</code>, starts a server. It proves that the router really works behind a port and that the <code>Content-Type</code> arrives as we think. One such test is enough, because it answers a question about the wiring, and the wiring is the same for all routes.</p>
<p>A request with a login needs one line more. Put the token into the header with <code>req.Header.Set("Authorization", "Bearer "+token)</code>. Make the token in the test with the same function that the login uses, and give it a secret that exists only in tests. So you can also produce a token that ended an hour ago, which no real login would ever give you.</p>
<h3>Look at the reply like a client</h3>
<p>When you compare a body, there are two ways. Comparing the text letter by letter is strict and simple, and it fails when a new field appears. Reading the JSON into a struct and comparing the fields is more relaxed. For normal replies take the second. For error replies the strict one is often better, since there you want to be sure that nothing else is in the text. You remember the refusal in the middleware chapter with the salaries behind it. Only a test of the full body finds that.</p>
<p>Do not forget to set <code>Content-Type</code> on the request when the handler decides by it. Gin's <code>ShouldBindJSON</code> does not look at it, but <code>ShouldBind</code> does. And a request from <code>NewRequest</code> comes from the address 192.0.2.1, which is reserved for examples. This is useful to know when you test a rate limit for each address.</p>
<p>Gin itself talks a lot while a program starts. In tests the line <code>gin.SetMode(gin.TestMode)</code> makes it quiet.</p>
<h3>What it costs and what it hides</h3>
<p>A test with a recorder costs almost nothing, and that is its power. What it hides is everything around the handler: the settings of the server, the encryption, the proxy in front. It also hides a panic in a surprising way. In a real server a panic ends one request. In a test without the Recovery middleware it ends the whole test program. That is good, since you see it at once.</p>
<p>Many people think that a handler test is a cheap copy of a real test, something for the lazy. It is the same code on the same path, minus the network. For ninety of a hundred questions about an API the network does not matter.</p>
<p>To keep in mind: request, recorder, <code>ServeHTTP</code>, compare. Ask <code>rec.Result()</code> for headers. Take <code>NewServer</code> when the connection itself is part of the question.</p>
''', viz=viz('gsvrec'),
 record=svcmod('record', {'go.mod': gomod('record', GIN), 'main.go': RECORD}, env={'GIN_MODE': 'release'}, only=['main.go'],
    notes={'main.go': {'c.Header("X-Total"': 'One line too late. c.JSON has already sent the headers.',
                       'httptest.NewRequest': 'A request without a network.',
                       'rec.Result().Header': 'The headers as they were when the first byte left.',
                       'httptest.NewServer': 'A real server on a free port of this machine.'}}, title='record: three ways to ask for one header'),
 table=table(['Question', 'Recorder', 'NewServer'], [
    ['Is the status right, is the body right', 'yes', 'yes, but not needed'],
    ['Does the middleware refuse', 'yes', 'yes, but not needed'],
    ['Does the client see this header', 'yes, with <code>rec.Result()</code>', 'yes'],
    ['What happens when the client hangs up', 'no', 'yes'],
    ['Do redirects and cookies work over several steps', 'by hand', 'yes, with a client that has a cookie jar']])),
 kw=['httptest', 'NewRecorder', 'NewRequest', 'ServeHTTP', 'rec.Result', 'rec.Header', 'NewServer', 'gin.TestMode', 'headers too late'])

K.lesson('table', 'One table for many cases', fill('''
<p>A driving examiner does not invent new questions for each person. He has a sheet with a list: parking, turning left, stopping on a hill. For each line he makes a tick or a cross. If a crash shows that nobody practises braking on ice, the sheet gets one line more, and from then on everybody is tested on it.</p>
<p>A <b>table test</b> is this sheet. Each row is a case with a name, an input and the wanted result, and one loop goes through all rows. The comparison is weak only in that the examiner gets tired and is kind on Fridays. The loop treats row 1 and row 100 exactly alike.</p>
<h3>Copies that drift apart</h3>
<p>The first test of a handler has twelve lines. The second one, for a missing title, is a copy with two changes. After ten cases there are a hundred and twenty lines, and nobody can say what is tested and what is not. Then the address changes from <code>/books</code> to <code>/v1/books</code>, and you edit ten places.</p>
<p>In a table only the differences remain. Each case is one line, and you read down the column to see what is covered. Adding a case costs ten seconds, so you do add it.</p>
<h3>Where to look for cases</h3>
<p>The hard question is which rows to write. Typical values rarely fail, since the author had them in mind. Mistakes sit at the borders. If the rule allows the years 1450 to 2026, there are four interesting numbers: 1449, 1450, 2026 and 2027, one on each side of each border. After the borders comes the empty input, then the missing one, then the kind of nonsense that real clients send.</p>
<p>In the animation a handler is tested with six cases. First everything passes. Then put a small mistake into the handler and see how many rows notice it.</p>
[[viz]]
<p>The mistake at the border was found by exactly one row. Without this row the suite would be green and the mistake would travel to production. The field for the pattern shows how to run only some rows, which is handy while you work on one of them.</p>
<h3>The table in our project</h3>
<p>Here are the handler, the test file and the run. Look first at the column of names in <code>TestCreateBook</code>. They are written as short sentences, because they will appear in the output when something breaks.</p>
[[tests]]
<p>Each row has its own line in the output, with the spaces turned into underscores. The order of the lines is mixed, because <code>t.Parallel()</code> lets the rows run at the same time. That is safe here for one reason only. Every row builds its own router with its own store, so they share nothing. We left out the lines that only say when a test started or paused.</p>
<p>In the middle you find a log line about a refused connection. It belongs to a test that makes the store fail on purpose. The next lesson explains it. The last test, <code>TestOverHTTP</code>, uses a real port, one of the handful from outside.</p>
<h3>A real failure</h3>
<p>Now somebody changes one character in the handler. Instead of less than 1450 it says less than or equal. It looks harmless in a review. This is what the suite says.</p>
[[buggy]]
<p>Read such a message from the inside to the outside. The name of the row says what the case was. Then comes what we got, 422, what we wanted, 201, and the body with the reason. You know the mistake without opening the test. Seven other rows passed, among them two with wrong years.</p>
<p>A good failure message is written before the failure. <code>t.Fatalf("got %d, want %d, body %s", ...)</code> takes no longer than <code>t.Fatal("wrong status")</code>, and it saves the reader from running the test again with more output. The helper <code>do</code> calls <code>t.Helper()</code>, so that Go reports the line of the test and not a line inside the helper.</p>
<p>Now a short experiment in your head. Remove the row with 1450 from the table. The suite is green, and the change goes out on Friday. On Monday a library writes that it cannot enter its Gutenberg Bible. You search the log and find a 422, which looks like a mistake of the client. An hour passes until somebody compares the rule with the code. One line in a table would have taken ten seconds.</p>
<h3>Fatal and Error</h3>
<p>There are two ways to fail. <code>t.Error</code> notes the failure and goes on, <code>t.Fatal</code> stops this test. Use Fatal when the rest makes no sense, for example when the request itself failed. Use Error for several independent checks, so that you see all of them in one run. Never call Fatal from another goroutine. It only ends the goroutine in which it stands, and the test runs on.</p>
[[story]]
<h3>When a table is too much</h3>
<p>A table is good when all cases go the same way and differ only in values. If the rows need fields such as <code>skipLogin</code> or <code>setupFunc</code>, and the loop is full of <code>if</code>, the cases are different stories. Then write separate tests with clear names. <code>TestCreateThenGet</code> in our file is one of these. It has two steps, and as a row it would be ugly.</p>
<p>Many people count the rows and feel safe with fifty. Fifty years between 1500 and 1550 test the same thing fifty times. Four numbers at the borders tell more. Ask of each new row which mistake only this row can find.</p>
<p>To keep in mind: a name, an input, a wanted result, one loop with <code>t.Run</code>. Both sides of each border, then empty, missing and broken. And a message that explains the failure without the code.</p>
''', viz=viz('gosvctable'),
 tests=svcmod('tests', FILES, cmds=[['go', 'vet', './...'], ['go', 'test', '-v', '-race', '-count=1', '-run', 'TestCreate|TestStoreError|TestOverHTTP', '.']], only=['api.go', 'api_test.go'], sub=QUIET,
    notes={'api.go': {'func (in bookIn) problem()': 'The rules in one place, easy to test alone too.',
                      'func NewRouter(store BookStore)': 'The store comes from outside, so a test can choose it.',
                      'log.Printf("create book': 'The details go to the log, the client gets two words.'},
           'api_test.go': {'gin.SetMode(gin.TestMode)': 'Keeps Gin quiet.',
                           't.Helper()': 'A failure is reported at the line that called do.',
                           'httptest.NewRecorder()': 'Keeps the status, headers and body.',
                           'tests := []struct {': 'The table. Each row is one case.',
                           't.Run(tc.name': 'Each row is a test of its own, with a name.',
                           't.Parallel()': 'Rows run at the same time. Each has its own store.',
                           'type failStore struct{}': 'A store that always fails. See the next lesson.',
                           'httptest.NewServer': 'A real port and a real client.'}},
    title='tests: the books API and its table'),
 buggy=svcmod('buggy', BUGGY, cmds=[['go', 'test', '-count=1', '.']], want_error=True, only=[],
    title='buggy: one character changed, one row fails'),
 story=story('Twenty fields expected, twenty-one sent', '19 July 2024, CrowdStrike', '<p>The security company CrowdStrike sent an update with new detection rules to Windows computers all over the world. The rules had 21 input fields, while the program on the computers expected 20. When it read the last one, it reached into memory that did not belong to it, and Windows crashed. Airlines, hospitals and banks stood still, and by 29 July about 99 percent of the machines were back.</p><p>In its report the company lists what it changed: a check of the number of fields before an update is built, a check of the bounds in the program itself, more automated tests, and a rollout in rings, so that a few machines try an update first. Twenty and twenty-one are the two sides of a border.</p>', 'https://crowdstrike.com/wp-content/uploads/2024/08/Executive-Summary_Root-Cause-Analysis_Channel-File-291.pdf')),
 kw=['table test', 't.Run', 't.Parallel', 't.Helper', 't.Fatal', 't.Error', 'edge cases', 'off by one', 'subtests', 'failure message'])

K.lesson('fakes', 'A stand in for the database', fill('''
<p>Before a fire drill the school does not set the kitchen on fire. Somebody presses the button, and everybody behaves as if it burned. The drill shows whether the doors open and whether the children know the way. With a real fire you could try this only once, and you could not choose the day.</p>
<p>A <b>fake</b> is something that behaves like the real store as far as the handler can tell, but is much simpler inside. It lets you choose the day of the fire. A database that refuses connections, a row that is missing, a disk that is full, you can have all of them in one line, as often as you like. The picture shows the limit as well. A drill never proves that the fire engine starts. For this somebody must try the real one.</p>
<h3>How a handler can be fooled</h3>
<p>If a handler holds a <code>*PGStore</code>, it accepts exactly this type and nothing else. Our handler holds an <b>interface</b> instead, named <code>BookStore</code>, with two methods. An interface is a list of abilities. Every type that has these methods fits, without saying so anywhere. Neither the real store nor the fake mentions the word BookStore.</p>
<p>In the animation the test chooses what stands behind the interface. The first two boxes never change.</p>
[[viz]]
<p>With the map the handler answered 201, with the failing store 500. The handler was the same in both cases, and it could not know the difference. This is the point where a design decision pays off. You need no special library and no trick with the running program.</p>
<h3>Two fakes for our store</h3>
<p>The first one is a map with a lock around it. It really stores books and finds them again, so a test can create a book and ask for it afterwards. The second one always fails. You have seen its log line in the last output.</p>
[[store]]
<p>What the failing one is good for shows the test <code>TestStoreErrorIsHidden</code>. The fake returns an error whose text contains the address of the database, 10.0.0.5. The test expects a 500, and then it looks into the body for this address. If a colleague ever writes <code>err.Error()</code> into the reply, this test fails. With a real database you would have to pull a cable to see the case.</p>
<p>The lock in the first fake is needed although it is only a test. Handlers run in several goroutines, and a Go map that is written by two at once ends the program.</p>
<h3>Keep the interface small</h3>
<p>The interface stands next to the handlers that use it, and it contains only what they call. This is different from other languages, where the author of the database code writes a large interface next to his class. In Go the user decides. If the handlers for reports need one method, give them an interface with one method. Then its fake is four lines long.</p>
<p>A large interface is a warning. With twenty methods each fake needs twenty methods too, most of them empty. People then reach for a tool that generates them, and the tests become harder to read.</p>
[[doubles]]
<h3>Be careful with mocks</h3>
<p>A generated <b>mock</b> works with a script. You write down that <code>Create</code> must be called once with these values, and that <code>Get</code> must not be called at all. The test then checks the inside of the handler. If you later rewrite it so that it asks once more, nothing changes for the user, and still ten tests turn red. After the third time people repair such tests without reading them, and then they protect nobody.</p>
<p>With a fake you check the result instead: the book is in the store, the status is 201. Use a mock or a spy when the call itself is the result, such as an email that must go out exactly once.</p>
<h3>Write the fake by hand</h3>
<p>A question that comes up in each team is where the fakes should live. Put them into the test file when only one package uses them. Our map stands in <code>store.go</code>, since the service can also run with it when you try something out and have no database. If several packages need it, make a small package such as <code>storetest</code>, and keep the contract from the next lesson in the same place.</p>
<p>And write them by hand as long as you can. A fake of twenty lines is read in a minute. If you want to know what a test means, you need nothing but these lines and the test. With a generated one you have to learn the language of a tool first.</p>
<h3>What else can be replaced</h3>
<p>The same idea works for everything that is slow, costs money or changes by itself. A payment service, the sending of emails, a random number, the time. Put a small interface or a function in front of it. For an HTTP service of somebody else there is an even simpler way: start an <code>httptest.NewServer</code> that answers like the real one, and give your client its address.</p>
<p>Do not wrap everything, though. A function that calculates a price from two numbers needs no interface, call it directly. Each interface is one more step for the reader who wants to know what really happens. If there is only one implementation and no test needs another, leave it out.</p>
<p>The price of a fake is that it can lie. It does what you believed about the database on the day when you wrote it. Our map would happily take a book without a title if nobody told it otherwise. A widespread belief is that a green suite with fakes means a working service. It means that the handlers work with your idea of a database. How to keep this idea honest is the subject of the next lesson.</p>
<p>To keep in mind: a small interface next to its user, a fake that works in memory, a second one that fails on purpose. Check results and not calls.</p>
''', viz=viz('gofake'),
 store=gofile('store.go', fmt_go(STORE), {}, title='store.go: the interface and the fake in memory'),
 doubles=table(['Name', 'What it does', 'Good for'], [
    ['Fake', 'Works, in a simpler way, such as a map', 'Most tests of handlers'],
    ['Stub', 'Always gives the same answer or error', 'Error paths, rare cases'],
    ['Spy', 'Remembers how it was called', 'An email went out once'],
    ['Mock', 'Checks a script of expected calls', 'Seldom, when the calls are the promise'],
    ['The real thing', 'PostgreSQL itself', 'SQL, rules, transactions']])),
 kw=['fake', 'interface', 'stub', 'spy', 'mock', 'BookStore', 'failing store', 'error path', 'small interfaces', 'test double'])

K.lesson('contract', 'Keep the fake honest', fill('''
<p>A museum shows a copy of an old vase, because the original is too precious for the light. Every few years an expert puts both side by side and compares height, colours and cracks. Without this visit the copy would slowly become the truth. A restorer would paint a leaf on it that the original never had, and in fifty years nobody would know.</p>
<p>Your fake is the copy. It was right on the day when it was written. Since then the real table has got a new rule, and nobody told the map. The expert with the two vases is a test that asks both stores the same questions. The comparison has a small flaw. A copy of a vase should be equal in everything, while a fake needs to be equal only in what the handlers rely on.</p>
<h3>A green suite and a broken evening</h3>
<p>Think of a colleague who removes the check of the title from the handler, because the database refuses empty titles anyway. All tests with the fake stay green. The map stores the book without a title and the handler says 201. In production PostgreSQL refuses, the handler does not know this error, and the user gets a 500. The tests did not only miss the mistake. They claimed that everything works.</p>
<h3>One list of promises, two stores</h3>
<p>The way out is short. Write down what every store must do, as a function that takes a <code>BookStore</code>. Then call it twice. Such a test is often called a <b>contract test</b>, because both sides signed the same paper. Here is the function, first with the simple fake from before somebody thought about rules.</p>
[[loose]]
<p>PostgreSQL kept all promises and the memory did not. It accepted a book without a title. Notice how precise this is. The message names the store and the promise. Now we have to decide who is right. Here the table is right, so the fake gets the same rule. In the project of this chapter it has three lines more for this, which you may have noticed in the last lesson.</p>
[[fixed]]
<p>Now both pass. From today on, whoever changes a rule in the table and adds a line to the contract gets a red test for the fake, and has to repair it. The handler tests can be trusted again, because the store below them is known to behave.</p>
<h3>What belongs into the contract</h3>
<p>Only the things that a handler relies on. In our case there are four of them. What was created can be found. The id is new. An unknown id gives <code>ErrNotFound</code> and not some other error. A book that breaks a rule is refused. The third one is the most valuable. The real store translates <code>pgx.ErrNoRows</code> into <code>ErrNotFound</code>, and if somebody forgets the translation, the handler answers 500 instead of 404. A fake alone would never show it.</p>
<p>What does not belong there: the exact text of an error, the speed, and the number of the first id. Our contract asks for the id after the last one, <code>b.ID+1</code>, and not for the number 2. So it also works on a table that has seen other tests before.</p>
<p>A contract grows from accidents. Each time the real store surprises you, write the surprise down as one more check. After a year it is the best description of your store, better than any comment, since it is tried out several times a day.</p>
<h3>A little trap in Go</h3>
<p>The contract compares two books with <code>got != b</code>. This works because the struct has only simple fields. As soon as a time is inside, this comparison becomes dangerous. PostgreSQL stores microseconds, while Go counts nanoseconds, so a time comes back slightly shorter than you sent it. The same moment may also carry another time zone. Then compare with <code>Equal</code>, and cut the time with <code>Truncate(time.Microsecond)</code> before you store it. The fake with its map would never show this difference, and that is one more reason to ask the real store.</p>
[[table]]
<h3>Do you still need the fake</h3>
<p>This is a fair question. If the real database is there anyway, all handler tests could use it. Some teams do that, and with a good helper it works well. The times that we measured allow it. Two reasons speak for the fake. The tests run without any preparation, also on a train. And only a fake can fail on command.</p>
<p>A sensible middle way is this. Error paths and checks of the input use fakes. The most important paths, such as creating and reading a book, run with both. When a fake becomes longer than a hundred lines, because it imitates sorting, searching and paging, throw it away and use the database. You would be writing a second database, and nobody tests that one.</p>
<h3>The same idea between two services</h3>
<p>Contracts help also where two teams meet. Your service calls the one of the payment team, and in your tests you use a fake of it. The payment team changes a field, their tests are green, your tests are green, and together nothing works. Both teams can agree on a file with example requests and replies. Your tests use it as the fake, and theirs check that the real service still answers like this. There are tools for it, but a folder with JSON files is a good start.</p>
<p>The cost is a second run of the same checks, and the discipline to add a line when a handler begins to rely on something new. You can do without a contract as long as the fake is only a stub that fails. It makes no promise, so it cannot break one.</p>
<p>Some people believe that a fake must be complete. It may refuse what it does not know. A fake that says loudly, this is not supported, is much better than one that quietly gives a wrong answer.</p>
<p>To keep in mind: write the promises once and check every store with them. When the two disagree, decide who is right and repair the other. And when a fake grows large, use the real thing.</p>
''', loose=svcmod('contract', dict(FILES, **{'store.go': LOOSE, 'contract_test.go': CONTRACT}), cmds=[['go', 'test', '-count=1', '-run', 'TestStores', '.']], pg=True, want_error=True, only=['contract_test.go'],
    notes={'contract_test.go': {'func checkStore(t *testing.T, s BookStore)': 'Takes any store. It does not know which one it is.',
                                'b.ID+1': 'An id that cannot exist yet, also when the table was used before.',
                                'errors.Is(err, ErrNotFound)': 'Handlers rely on exactly this error.',
                                't.Run("memory"': 'The same checks for both.'}}, title='contract: the simple fake breaks a promise'),
 fixed=svcmod('contract2', dict(FILES, **{'contract_test.go': CONTRACT}), cmds=[['go', 'test', '-v', '-count=1', '-run', 'TestStores', '.']], pg=True, only=[], sub=QUIET, title='contract2: the same checks after the fake learned the rule'),
 table=table(['Difference', 'In the map', 'In PostgreSQL'], [
    ['Time', 'Nanoseconds and the zone stay', 'Microseconds, and the zone may change'],
    ['Order of a list', 'Random in a Go map', 'Undefined without ORDER BY, often looks sorted'],
    ['Text with a zero byte', 'Is stored', 'Is refused'],
    ['Ids after a failed insert', 'Go on without a gap', 'May have a gap'],
    ['Two writers at once', 'One lock for all', 'Locks for rows, and transactions']])),
 kw=['contract test', 'fake drift', 'ErrNotFound', 'same checks for both stores', 'time precision', 'checkStore'])

K.lesson('real', 'Clean ground for every test', fill('''
<p>In a shared kitchen of a students' home everybody cooks well. Yet every evening somebody complains. One finds the pan full of onions, another one cannot find the salt, and a third throws away something that he took for leftovers. No recipe is wrong. The trouble is that each of them assumes an empty and clean kitchen, and nobody has one.</p>
<p>Tests on a database are such cooks. Each one is right alone, and they fail together. Most teams that gave up on database tests did not give up because of the speed. They gave up because the tests failed on some days, and nobody could say why. The comparison is too friendly in one respect. Students can talk to each other, while tests do not even know that the others exist.</p>
<h3>Green, and a minute later red</h3>
<p>The next program has two tests and one table. The first says that a new shop has no books. The second adds a book. We run the same command twice and change nothing in between.</p>
[[shared]]
<p>The first run is green. The second fails with one book where none was expected. It is the book that the second test left behind in the first run. On the computer of a colleague with a fresh database it is green again. He says that it works for him, and he is right. This kind of failure can eat a whole afternoon.</p>
<p>When tests run at the same time, it gets worse, because now they disturb each other within one run. Try it in the animation. Look first at what several tests do in one table, then give each its own place.</p>
[[viz]]
<p>With one table each test counted the rows of all others. With a schema for each test all were right, no matter how many ran. Look also at the case of a single test in one table. It passes today and leaves its rows for tomorrow.</p>
<h3>Three ways to clean ground</h3>
<p>The first way is a <b>schema</b> for each test. In PostgreSQL a schema is a folder for tables inside a database. Two schemas may both have a table named books. The setting <code>search_path</code> tells a connection in which folder to look. So the code of the store does not change at all, it says <code>books</code> and gets the one of its test.</p>
<p>The second way is a transaction that is never committed. The test begins one, gives it to the store, and rolls back at the end. This is very fast, since nothing has to be created. It fails when the code under test commits by itself, as the transfer of our bank does.</p>
<p>The third way is to empty all tables before each test. It is easy to understand, and it forbids running tests at the same time.</p>
[[ways]]
<h3>The helper</h3>
<p>Our project takes the first way. All of it is in one function, <code>newTestPool</code>. It makes a schema with a new name, opens a pool whose connections look into this schema, creates the table, and arranges the cleaning. A test only says what it needs and gets a pool to an empty place.</p>
[[pgtests]]
<p>All three tests ran at the same time, with the race detector watching, and none saw the rows of another. In <code>TestPGStore</code> the id is compared with 1. This is possible only because the table is really new. <code>TestPGCheckConstraint</code> goes around the handler on purpose and asks the database itself to refuse the year 1400. If somebody drops the rule in a migration, this is the test that notices.</p>
<p>The second command runs everything again, with the handler tests, and is green as well. You can repeat it a hundred times.</p>
<h3>Three details that are easy to miss</h3>
<p>The cleaning stands in <code>t.Cleanup</code>, which runs after the test, also when it failed. It uses <code>context.Background()</code>. With <code>t.Context()</code> it would not work, because this context is cancelled just before the cleanup functions run. The drop would fail quietly, and after a month your database has ten thousand schemas.</p>
<p>The second detail is the skip. Without <code>DATABASE_URL</code> the test calls <code>t.Skip</code> with a reason. Somebody without a database still gets a useful run. But a skipped test looks almost like a passed one. So on the build server a missing address must be an error, or one day a typing mistake in the settings turns off all database tests and everybody is happy.</p>
<p>And never let tests point to a database with real data. A helper that drops things should refuse to work when the name of the database does not contain the word test. Two lines of code are enough for it.</p>
<h3>Use the same database as in production</h3>
<p>SQLite needs no server, and it is tempting to use it only for the tests. But it has other types, other locks and other error codes. The test for the year would need other code than the real service. Then you test a service that you do not run. Take PostgreSQL, and take the same main version as in production.</p>
<p>If you do not want to install it, <b>Testcontainers</b> starts one in a container for the time of the tests. The file below shows how. It needs Docker. The machine that built this page has none, so this file was checked by eye against the source of the library and did not run here.</p>
[[tc]]
<h3>Test the migrations too</h3>
<p>The project keeps its table in a constant, to stay small. In a real service, let the helper run your goose files. Then each test run also proves that the migrations work from the first to the last. When there are many of them and this becomes slow, run them once into a template and copy it with <code>CREATE DATABASE test_7 TEMPLATE tmpl</code>. PostgreSQL then copies files instead of running statements.</p>
<p>The cost of all this is a helper of forty lines and a database on each machine that runs the tests. You can leave it out as long as your SQL is one or two trivial statements. The wrong belief here is that tests on a database are unreliable by nature. They are as reliable as the ground on which they start.</p>
<p>To keep in mind: every test makes its own place, fills it itself and cleans it up. It never relies on another test or on the order. The same database as in production, and never the one with real data.</p>
''', shared=svcmod('shared', {'go.mod': gomod('shared', PGX), 'shared_test.go': SHARED}, cmds=[['go', 'test', '-count=1', '.'], ['go', 'test', '-count=1', '.']], pg=True, want_error=True, only=['shared_test.go'],
    notes={'shared_test.go': {'CREATE TABLE IF NOT EXISTS': 'Both tests, and every later run, meet in this table.',
                              'if n != 0': 'True only on a fresh database.'}}, title='shared: the same command, twice'),
 viz=viz('gsviso'),
 ways=table(['Way', 'Good', 'Bad'], [
    ['A schema for each test', 'At the same time, and the code may commit', 'A few milliseconds for each test'],
    ['A transaction, rolled back', 'The fastest', 'Not for code that commits or needs two connections'],
    ['Empty the tables before each test', 'Easy', 'One test after the other'],
    ['A database for each test, from a template', 'Complete separation, real migrations', 'Slower than a schema']]),
 pgtests=svcmod('pgtests', FILES, cmds=[['go', 'test', '-v', '-race', '-count=1', '-run', 'TestPG|TestAPI', '.'], ['go', 'test', '-count=1', '.']], pg=True, only=['pgstore.go', 'pg_test.go'], sub=QUIET,
    notes={'pgstore.go': {'CHECK (year BETWEEN': 'The same rule as in the handler, for all other writers.',
                          'return Book{}, ErrNotFound': 'The translation that the contract checks.'},
           'pg_test.go': {'t.Skip(': 'Says why it did not run.',
                          'CREATE SCHEMA': 'A folder of its own for each test.',
                          'RuntimeParams["search_path"]': 'Every connection of this pool looks there first.',
                          't.Cleanup(': 'Runs after the test, also after a failure.',
                          'context.Background()': 't.Context() is cancelled already at this point.',
                          'TestPGCheckConstraint': 'The rule of the table is tested without the handler.'}},
    title='pgtests: three tests at once on a real PostgreSQL'),
 tc=gofile('containers_test.go', fmt_go(TC), {}, title='containers_test.go: shown only, it needs Docker')),
 kw=['test isolation', 'schema per test', 'search_path', 't.Cleanup', 't.Skip', 'rollback per test', 'Testcontainers', 'template database', 'SQLite'])

K.lesson('ci', 'Red must mean broken', fill('''
<p>In an office the fire alarm rings twice a week. The first time everybody ran out. The second time half of them did. After a month people close the door so that they can work in peace. The alarm is still loud and still correct on the day when it burns. It has only lost the one thing that made it useful, that somebody believes it.</p>
<p>A test that fails now and then without a reason is called <b>flaky</b>, and it does the same to your team. At first somebody looks into it. Later they press the button for another run. One day the red light was real, and they pressed the button anyway. The comparison is a little unfair to the tests. A fire alarm rings because of a toaster, while a flaky test nearly always has a real cause, and quite often it is a mistake in your program.</p>
<h3>Small rates add up</h3>
<p>One test that fails in five of a hundred runs seems harmless. See in the animation what happens when there are several of them.</p>
[[viz]]
<p>Five such tests leave the build green in about 77 of 100 runs. With twenty builds a day, four or five are red for nothing. So the question is never whether one flaky test matters. The question is what to do with it today: repair it, or take it out and write down who repairs it until when. A test that stays and is ignored is worse than none.</p>
<h3>Cause one: two goroutines, one variable</h3>
<p>The next program counts the visits of a page. The counter is a simple variable, and the handler adds one to it. The test sends 50 requests at the same time and checks that each gets a 200. It runs twice, the second time with the <b>race detector</b>.</p>
[[flaky]]
<p>The first run was green. The second one reports a data race. We cut out the lines inside of Gin and the later reports. Read it from the top. It names two goroutines, and both were in <code>flaky_test.go:16</code>, the line with <code>hits++</code>. One was reading while the other was writing. Adding one is three steps for the machine: read, add, write. When two do it at the same moment, one visit is lost. You know this from the deposits in the last chapter, only without a database.</p>
<p>The green run was not luck, the test simply did not look at the counter. The detector does not need a wrong result. It watches every access to memory and reports two that were not ordered by a lock. The repair is <code>atomic.Int64</code> or a mutex. Gin runs each request in its own goroutine, so every variable outside of a handler is in danger. A run with <code>-race</code> takes several times longer and needs more memory. That is fine for tests and too much for production.</p>
<h3>Cause two: the clock</h3>
<p>Suppose a login should end after 15 minutes. A test cannot wait that long. So somebody sets the time to 50 ms, sleeps for 60 ms and checks. On a busy build server the sleep takes 200 ms, another check comes too late, and the test is flaky. Since Go 1.25 there is a clean solution, the package <code>testing/synctest</code>.</p>
[[clock]]
<p>The log line says that 15 minutes have passed, and the whole test took no measurable time. Inside of <code>synctest.Test</code> the clock is a fake one. It stands still while your code works, and when all goroutines in there are waiting, it jumps to the next moment at which something happens. <code>time.Sleep</code>, timers and time limits all use it, and the code under test does not have to be changed. It has one limit. Everything must stay inside, so it cannot wait for a real network or a real database.</p>
<h3>Cause three: order</h3>
<p>A test that needs the rows of the test before it works only in this order. <code>go test -shuffle=on</code> mixes the order and prints the number with which you can repeat it. And when you suspect a test, let it run many times in a row, with <code>-race -count=50 -run TestName</code>. If it fails once in ten runs, you will see it about five times.</p>
[[flags]]
<h3>Coverage shows where nobody was</h3>
<p>Go can count which statements ran during the tests. We do this twice with our project, once with the database and once with <code>-short</code>, which makes the database tests skip themselves.</p>
[[cover]]
<p>The number falls from 63.3 to 54.4 percent, because the code of the real store was never touched in the second run. The rest that is missing even in the first run is mainly <code>main</code>, the start and stop of the server, and some branches for a broken database. No test comes there. This is the right way to use the number. Do not ask whether it is high enough. Look at what is missing, with <code>go tool cover -html</code>, and decide whether you can live with that.</p>
<p>The statements that did run are not proven right. A test that calls everything and compares nothing gives a high number too. If a team gets a target of 90 percent, it will write tests for simple getters, and the difficult error path stays dark.</p>
<h3>What runs when</h3>
<p>While you write, run the fast ones with <code>-short</code>. Before you share your work, run everything once. On the build server run <code>go vet</code>, then all tests with <code>-race</code> and <code>-count=1</code>, with a PostgreSQL next to them. The count switches off the memory of <code>go test</code>. Without it Go repeats an old green result when no file has changed, and it cannot know that the database is different today. In GitHub Actions a <code>services</code> entry with the image <code>postgres:16</code> starts one for the job.</p>
<p>Whether you stop a release because of a red test should not be a discussion. If red means broken, the answer is always yes. All the work of this lesson serves this one sentence. It costs time each week, and the return is that people trust the light. For a program that only you use, you can leave out the build server and still keep <code>-race</code>, since it finds what no reader sees.</p>
<p>To keep in mind: an unreliable test is a mistake somewhere, so find it or remove it. Race detector always on, a fake clock for time, no order between tests, and coverage as a map of dark places.</p>
''', viz=viz('gsvflaky'),
 flaky=svcmod('flaky', {'go.mod': gomod('flaky', GIN), 'flaky_test.go': FLAKY}, cmds=[['go', 'test', '-count=1', '.'], ['go', 'test', '-race', '-count=1', '.']], want_error=True, only=['flaky_test.go'],
    sub=[(r'(?s)(={18}\nWARNING.*?\n)={18}\n.*(?=--- FAIL)', r'\1==================\n(shortened: more reports of the same kind follow)\n'), (r'^  github\.com/gin.*\n.*\n', ''), (r'(?s)Goroutine \d+ \(.*?(?=={18})', ''), (r'(?s)\n\n(?===)', '\n'), (r'0x00c[0-9a-f]+', '0x00c000...')],
    notes={'flaky_test.go': {'hits++ //': 'Read, add, write. Two requests can do it at the same moment.',
                             'for range 50': 'Fifty guests at once.'}}, title='flaky: green, and wrong'),
 clock=svcmod('clock', {'go.mod': gomod('clock'), 'clock_test.go': CLOCK}, cmds=[['go', 'test', '-v', '-count=1', '.']], only=['clock_test.go'],
    notes={'clock_test.go': {'synctest.Test(': 'Inside this function the clock is a fake one.',
                             'time.Sleep(14 * time.Minute)': 'Returns at once, and the fake clock is 14 minutes further.'}}, title='clock: fifteen minutes in no time'),
 cover=svcmod('cover', FILES, cmds=[['go', 'test', '-cover', '-count=1', '.'], ['go', 'test', '-short', '-cover', '-count=1', '.']], pg=True, only=[], title='cover: with and without the database tests'),
 flags=table(['Command', 'When'], [
    ['<code>go test -short ./...</code>', 'All the time while you write'],
    ['<code>go test -run TestCreateBook/year ./...</code>', 'You work on some rows. The pattern matches parts of names, with underscores for spaces'],
    ['<code>go test -race -count=1 ./...</code>', 'Before you share your work, and on the build server'],
    ['<code>go test -race -count=50 -run TestName .</code>', 'You suspect one test'],
    ['<code>go test -shuffle=on ./...</code>', 'To find tests that need each other'],
    ['<code>go test -coverprofile=c.out ./...</code>, then <code>go tool cover -html=c.out</code>', 'To see the dark places']])),
 kw=['flaky test', 'race detector', '-race', 'testing/synctest', 'fake clock', '-shuffle', '-count=1', 'coverage', '-short', 'CI', 'data race'])

K.lesson('levels', 'Practice: a suite for your own service', f'''
<p>The ladder shows the subject at four depths. In the first task you find the rows for a border, in the second you write a store that fails on purpose. The lab gives your books API a complete suite, with a database and without.</p>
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
    // change the second store to failing{}
    fmt.Println(status(mem{1: "Go"}), status(mem{1: "Go"}))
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
<li><b>Easy.</b> A title may have at most 200 characters, not bytes. Add three rows to <code>TestCreateBook</code>: a title of 200 characters, one of 201, and a body that is a list instead of an object. Use a letter with an accent, so that counting bytes would fail. Then change the handler until all pass. A model solution is below.</li>
<li><b>Medium.</b> Add <code>List(ctx, limit)</code> to <code>BookStore</code>, to the fake and to the real store. Write the promises into the contract first: newest book first, never more than the limit, an empty list and not nil when there is nothing.</li>
<li><b>Hard.</b> Write a fuzz test named <code>FuzzCreateBook</code>. It sends random bodies to the router and accepts only the statuses 201, 400 and 422. Run it for a minute with <code>go test -fuzz=FuzzCreateBook -fuzztime=60s</code>. Then build a mistake into the handler: read <code>in.Title[0]</code> before the check for an empty title. See how long the fuzz test needs to find it, and look at the file that it stores.</li>
</ol>
{sol('Show the model solution for the easy task', '<p>The handler gets one more case. It counts with <code>len([]rune(title))</code>, since <code>len(title)</code> counts bytes and an accent takes two of them. Both sides of the border are rows of their own.</p>' + svcmod('longtitle', dict(FILES, **{'api.go': LONG_API, 'api_test.go': LONG_TEST}), cmds=[['go', 'test', '-v', '-count=1', '-run', 'TestCreateBook', '.']], only=[], sub=QUIET, title='longtitle: three rows more') + '<p>All eleven rows pass. The list became a 400, because it cannot be read into the struct at all.</p>')}
''', kw=['beginner', 'expert', 'lab', 'assignments', 'table task', 'fake task'])

K.lesson('recap', 'Chapter summary', f'''
<p>The router receives its store from outside, and from this one decision everything else follows. Most tests use a store in memory and take microseconds. A few ask the real database, each on its own clean ground. One list of promises keeps the two equal. And when a test turns red, it means that something is broken, because nothing else is allowed to make it red.</p>
{recap([
    '<b>Levels</b>: test each promise at the lowest level where it can break.',
    '<b>Recorder</b>: <code>NewRequest</code>, <code>NewRecorder</code>, <code>ServeHTTP</code>. Ask <code>rec.Result()</code> for headers. <code>NewServer</code> when the connection matters.',
    '<b>Table</b>: name, input, wanted result. Both sides of each border, then empty, missing, broken.',
    '<b>Fakes</b>: a small interface, a store in memory, a store that fails. Check results and not calls.',
    '<b>Contract</b>: the same checks for the fake and for PostgreSQL.',
    '<b>Clean ground</b>: a schema for each test, <code>t.Cleanup</code> with its own context, <code>t.Skip</code> with a reason.',
    '<b>Trust</b>: <code>-race -count=1</code>, a fake clock from <code>testing/synctest</code>, no flaky test stays.'],
    'Background jobs: workers, retries and an outbox.')}
''', kw=['summary'])

K.quiz('e', 'What does httptest.NewRecorder() give you?', ['A writer that keeps status, headers and body', 'A server on a free port', 'A video of the test', 'A copy of the database'], 0, 'The friend on the sofa.', 'The handler believes that it writes to a client. No port is opened. For a real port there is httptest.NewServer.')
K.quiz('e', 'What is one row of a table test?', ['One case with a name, an input and the wanted result', 'One row of the database', 'One goroutine', 'One line of the log'], 0, 'The sheet of the examiner.', 'The loop runs t.Run for each row. The word table has nothing to do with the database here.')
K.quiz('e', 'Why does NewRouter receive the store as a parameter?', ['So that a test can pass a fake one', 'Because Gin demands it', 'To save memory', 'To make requests faster'], 0, 'The door for tests.', 'With a global variable all tests would share one store. Gin knows nothing about stores, and the speed is the same.')
K.quiz('e', 'What does go test -race find?', ['Two goroutines that use the same memory without order', 'Slow tests', 'Tests that depend on their order', 'Queries without an index'], 0, 'hits++ in our counter.', 'The detector watches each access to memory. For the order of tests there is -shuffle=on.')
K.quiz('m', 'The years 1450 to 2026 are allowed. Which rows find a mistake at the lower border?', ['1449 and 1450', '1500 and 1600', '0 and 9999', '2026 and 2027'], 0, 'One on each side.', '1449 must be refused and 1450 accepted. The numbers 0 and 9999 are far away, so < and <= behave the same there. 2026 and 2027 belong to the upper border.')
K.quiz('m', 'A handler calls c.JSON and then c.Header("X-Total", "2"). Which check finds the mistake?', ['rec.Result().Header.Get("X-Total")', 'rec.Header().Get("X-Total")', 'rec.Code', 'rec.Body.Len()'], 0, 'Note pad or letter.', 'rec.Header() is the live map of the handler and contains the late value. rec.Result() has the copy from the moment of the first byte. Status and body are right in both cases.')
K.quiz('m', 'What can a failing fake show that a real database can hardly show?', ['How the handler behaves when the store breaks', 'Whether the SQL is right', 'Whether an index is used', 'How fast a query is'], 0, 'The fire drill.', 'With a fake the error comes on command, and you can check that the reply hides the details. The other three need the real PostgreSQL.')
K.quiz('m', 'A test is green on a fresh database and red in the second run. What is the likely cause?', ['It meets rows that an earlier run left behind', 'PostgreSQL is too slow', 'The race detector is off', 'The interface is too small'], 0, 'One book where none was expected.', 'The test assumes an empty table and nobody cleans up. Give each test its own schema or roll its transaction back.')
K.quiz('h', 'Why does the cleanup function use context.Background() and not t.Context()?', ['t.Context() is cancelled just before the cleanup runs', 'context.Background() is faster', 't.Context() works only in subtests', 'pgx accepts no other context'], 0, 'Who ends first.', 'With the cancelled context the DROP SCHEMA would fail, and without a check of the error nobody would notice. The schemas would pile up.')
K.quiz('h', 'All handler tests are green with the fake, and in production an empty title gives a 500. What was missing?', ['The same checks for the fake and for the real store', 'More rows with typical titles', 'A higher coverage', 'A mock with a script of calls'], 0, 'The copy of the vase.', 'The fake accepted what PostgreSQL refuses. A contract test shows this. Coverage was perhaps 100 percent already, since every line did run.')
K.quiz('h', 'A session must end after 15 minutes. What is a reliable test?', ['testing/synctest with its fake clock', 'time.Sleep(15 * time.Minute)', 'A limit of 50 ms and a sleep of 60 ms', 'No test, time cannot be tested'], 0, 'Fifteen minutes in no time.', 'The fake clock jumps when everybody waits, so nothing depends on the speed of the machine. Short real times are what makes such tests flaky on a busy server.')
K.quiz('x', 'Interview: a build is red in one of five runs, always because of another test. The team presses the button again. What do you do?', ['Treat each such test as a bug: repeat it with -race -count, repair it, or take it out with a date', 'Add an automatic second run and go on', 'Delete all tests with a database', 'Raise the coverage target'], 0, 'What red has to mean.', 'A second run hides real mistakes that happen seldom, such as a data race that also hits users. Deleting the database tests removes the symptom and also the only proof of the SQL.')
spread(K)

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
    title='Testing Go services: httptest, table tests, fakes and real Postgres', short='Testing services', badge='2.2', minutes=90,
    lead='Test a Gin service the way teams do: handler tests through httptest with table driven cases and edge rows, fakes behind small interfaces including a failing one, store tests on a real PostgreSQL with one schema per test, an end to end test on a real port, and the go test flags that belong in CI.',
    desc='Go testing web services tutorial: httptest NewRecorder NewRequest NewServer, Gin TestMode ServeHTTP, table driven tests t.Run t.Parallel edge cases, fakes stubs interfaces, failing fake error path, integration tests real PostgreSQL schema per test search_path t.Cleanup t.Skip, Testcontainers, go test -race -count=1 -run -short -cover',
    summary='httptest, table tests, fakes by interface and real Postgres tests for a Gin service.',
    keywords=['httptest', 'table tests', 'fakes', 'integration tests', 'PostgreSQL', 'go test', 'race detector'],
    recap='<p>Test handlers fast with fakes and tables, test the store on the real database with isolation per test, and run everything with -race in CI.</p>',
    added='2026-12-25')
