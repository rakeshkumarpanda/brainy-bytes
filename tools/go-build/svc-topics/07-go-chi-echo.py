# Go services 3.3: the same bank on net/http, chi, Echo and Gin. Checked against the module sources on proxy.golang.org: chi v5.5.0
# (Use after a route panics, Route, Group, With, Mount, r.PathValue, middleware.GetHead, RealIP deprecated, no dependencies),
# Echo v5.5.0 (*echo.Context, (c, err) order, StatusCode, HTTPStatusCoder, PathParam, Bind order, StartConfig with 10 s and 30 s read
# timeout, WrapMiddleware, support dates of v4 in API_CHANGES_V5 and README), Gin v1.12.0, the Go 1.27.5 ServeMux. Stories: Gorilla, post of
# Matt Silverlock on golang-nuts (12 December 2021) and gorilla.github.io (17 July 2023). Every program ran on the build machine.
# The archive date of Gorilla was not confirmed at a primary source and is left out.
from cvkit import Kit, ladder, note, table, viz, eq
from coreaikit import versus, recap
from pykit import grow
from gakit import setup, lab
from gokit import chapter, task, see
from svckit import goserve, svcmod, gomod, fmt_go, story, fill, sol, spread
from svcbank import GIN, PGX, GOOSE, RIVER, RIVERPG, SQLC, bank_files

chapter('go-chi-echo')
K = Kit()

CHI = 'github.com/go-chi/chi/v5 v5.5.0'
ECHO = 'github.com/labstack/echo/v5 v5.5.0'
CORE = """
package main

import (
    "context"
    "errors"
    "net/http"
    "sync"
)

type Account struct {
    ID      int64  `json:"id"`
    Owner   string `json:"owner"`
    Balance int64  `json:"balance"`
}

type Transfer struct {
    ID     int64 `json:"id"`
    From   int64 `json:"from"`
    To     int64 `json:"to"`
    Amount int64 `json:"amount"`
}

var (
    ErrNotFound  = errors.New("account not found")
    ErrFunds     = errors.New("insufficient funds")
    ErrKeyReused = errors.New("this key was used for another transfer")
)

// Bank is everything that the web layer may ask for. It knows nothing about HTTP.
type Bank interface {
    Account(ctx context.Context, id int64) (Account, error)
    Transfer(ctx context.Context, key string, t Transfer) (done Transfer, replay bool, err error)
}

// problem checks a transfer before the bank sees it.
func (t Transfer) problem() string {
    if t.From <= 0 || t.To <= 0 || t.Amount <= 0 || t.From == t.To {
        return "from, to and a positive amount are required"
    }
    return ""
}

// statusOf is the only place that knows which error means which status.
func statusOf(err error) (int, string) {
    switch {
    case errors.Is(err, ErrNotFound):
        return http.StatusNotFound, err.Error()
    case errors.Is(err, ErrFunds), errors.Is(err, ErrKeyReused):
        return http.StatusUnprocessableEntity, err.Error()
    }
    return http.StatusInternalServerError, "internal error"
}

// memBank keeps the money in memory, for tests and for this page.
type memBank struct {
    mu    sync.Mutex
    money map[int64]*Account
    done  map[string]Transfer
}

func newMemBank() *memBank {
    return &memBank{done: map[string]Transfer{}, money: map[int64]*Account{1: {1, "asha", 100}, 2: {2, "ravi", 50}}}
}

func (b *memBank) Account(_ context.Context, id int64) (Account, error) {
    b.mu.Lock()
    defer b.mu.Unlock()
    if a, ok := b.money[id]; ok {
        return *a, nil
    }
    return Account{}, ErrNotFound
}

func (b *memBank) Transfer(_ context.Context, key string, t Transfer) (Transfer, bool, error) {
    b.mu.Lock()
    defer b.mu.Unlock()
    if old, ok := b.done[key]; ok {
        t.ID = old.ID
        if t != old {
            return Transfer{}, false, ErrKeyReused
        }
        return old, true, nil
    }
    from, to := b.money[t.From], b.money[t.To]
    if from == nil || to == nil {
        return Transfer{}, false, ErrNotFound
    }
    if from.Balance < t.Amount {
        return Transfer{}, false, ErrFunds
    }
    from.Balance -= t.Amount
    to.Balance += t.Amount
    t.ID = int64(len(b.done) + 1)
    b.done[key] = t
    return t, false, nil
}
"""

STD = """
package main

import (
    "crypto/rand"
    "encoding/json"
    "log/slog"
    "net/http"
    "strconv"
)

func writeJSON(w http.ResponseWriter, status int, v any) {
    w.Header().Set("Content-Type", "application/json")
    w.WriteHeader(status)
    if err := json.NewEncoder(w).Encode(v); err != nil {
        slog.Warn("reply not written", "err", err)
    }
}

func writeProblem(w http.ResponseWriter, status int, text string) {
    writeJSON(w, status, map[string]string{"error": text})
}

func readJSON(w http.ResponseWriter, r *http.Request, v any) bool {
    r.Body = http.MaxBytesReader(w, r.Body, 1<<20)
    if err := json.NewDecoder(r.Body).Decode(v); err != nil {
        writeProblem(w, http.StatusBadRequest, "the body is not readable JSON")
        return false
    }
    return true
}

// api has the handlers in the form of the standard library.
type api struct{ bank Bank }

func (a api) getAccount(w http.ResponseWriter, r *http.Request) {
    id, err := strconv.ParseInt(r.PathValue("id"), 10, 64)
    if err != nil {
        writeProblem(w, http.StatusBadRequest, "id must be a number")
        return
    }
    acc, err := a.bank.Account(r.Context(), id)
    if err != nil {
        status, text := statusOf(err)
        writeProblem(w, status, text)
        return
    }
    writeJSON(w, http.StatusOK, acc)
}

func (a api) postTransfer(w http.ResponseWriter, r *http.Request) {
    key := r.Header.Get("Idempotency-Key")
    if key == "" {
        writeProblem(w, http.StatusBadRequest, "send an Idempotency-Key header")
        return
    }
    var in Transfer
    if !readJSON(w, r, &in) {
        return
    }
    if p := in.problem(); p != "" {
        writeProblem(w, http.StatusUnprocessableEntity, p)
        return
    }
    t, replay, err := a.bank.Transfer(r.Context(), key, in)
    if err != nil {
        status, text := statusOf(err)
        writeProblem(w, status, text)
        return
    }
    if replay {
        w.Header().Set("Idempotent-Replayed", "true")
    }
    writeJSON(w, http.StatusCreated, t)
}

// requestID and recoverer are middleware in the standard form: a handler goes in and a handler comes out.
func requestID(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        id := r.Header.Get("X-Request-ID")
        if id == "" {
            id = rand.Text()
        }
        w.Header().Set("X-Request-ID", id)
        next.ServeHTTP(w, r)
    })
}

func recoverer(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        defer func() {
            if v := recover(); v != nil {
                slog.Error("panic", "value", v)
                writeProblem(w, http.StatusInternalServerError, "internal error")
            }
        }()
        next.ServeHTTP(w, r)
    })
}

func newStd(bank Bank) http.Handler {
    a := api{bank}
    mux := http.NewServeMux()
    mux.HandleFunc("GET /accounts/{id}", a.getAccount)
    mux.HandleFunc("POST /transfers", a.postTransfer)
    return requestID(recoverer(mux))
}
"""

CHIGO = """
package main

import (
    "net/http"

    "github.com/go-chi/chi/v5"
)

// newChi uses the same handlers and the same middleware as newStd. Only the router is another one.
func newChi(bank Bank) http.Handler {
    a := api{bank}
    r := chi.NewRouter()
    r.Use(requestID, recoverer)
    r.NotFound(func(w http.ResponseWriter, _ *http.Request) {
        writeProblem(w, http.StatusNotFound, "no such page")
    })
    r.Get("/accounts/{id:[0-9]+}", a.getAccount)
    r.Route("/transfers", func(r chi.Router) {
        r.Post("/", a.postTransfer)
    })
    return r
}
"""

ECHOGO = """
package main

import (
    "errors"
    "log/slog"
    "net/http"

    "github.com/labstack/echo/v5"
    "github.com/labstack/echo/v5/middleware"
)

type echoAPI struct{ bank Bank }

func (a echoAPI) getAccount(c *echo.Context) error {
    id, err := echo.PathParam[int64](c, "id")
    if err != nil {
        return echo.NewHTTPError(http.StatusBadRequest, "id must be a number")
    }
    acc, err := a.bank.Account(c.Request().Context(), id)
    if err != nil {
        return err // the error handler below knows what to do
    }
    return c.JSON(http.StatusOK, acc)
}

func (a echoAPI) postTransfer(c *echo.Context) error {
    key := c.Request().Header.Get("Idempotency-Key")
    if key == "" {
        return echo.NewHTTPError(http.StatusBadRequest, "send an Idempotency-Key header")
    }
    var in Transfer
    if err := c.Bind(&in); err != nil {
        return echo.NewHTTPError(http.StatusBadRequest, "the body is not readable JSON")
    }
    if p := in.problem(); p != "" {
        return echo.NewHTTPError(http.StatusUnprocessableEntity, p)
    }
    t, replay, err := a.bank.Transfer(c.Request().Context(), key, in)
    if err != nil {
        return err
    }
    if replay {
        c.Response().Header().Set("Idempotent-Replayed", "true")
    }
    return c.JSON(http.StatusCreated, t)
}

// onError is the only place where an error becomes a reply.
func onError(c *echo.Context, err error) {
    if r, _ := echo.UnwrapResponse(c.Response()); r != nil && r.Committed {
        return // the reply has begun, nothing can be changed any more
    }
    status, text := statusOf(err) // errors of the bank
    var he *echo.HTTPError
    if errors.As(err, &he) { // errors that a handler made
        status, text = he.Code, he.Message
    } else if code := echo.StatusCode(err); code != 0 { // errors of the router, such as 404 and 405
        status, text = code, http.StatusText(code)
    }
    if status == http.StatusInternalServerError {
        slog.Error("request failed", "err", err)
    }
    c.JSON(status, map[string]string{"error": text})
}

func newEcho(bank Bank) http.Handler {
    a := echoAPI{bank}
    e := echo.New()
    e.HTTPErrorHandler = onError
    e.Use(middleware.RequestID(), middleware.Recover(), middleware.BodyLimit(1<<20))
    e.GET("/accounts/:id", a.getAccount)
    e.POST("/transfers", a.postTransfer)
    return e
}
"""

GINGO = """
package main

import (
    "net/http"
    "strconv"

    "github.com/gin-gonic/gin"
)

func newGin(bank Bank) http.Handler {
    r := gin.New()
    r.Use(gin.WrapF(func(http.ResponseWriter, *http.Request) {}), gin.Recovery())
    fail := func(c *gin.Context, status int, text string) { c.JSON(status, gin.H{"error": text}) }
    r.Use(func(c *gin.Context) {
        id := c.GetHeader("X-Request-ID")
        if id == "" {
            id = "made-by-gin"
        }
        c.Header("X-Request-ID", id)
    })
    r.GET("/accounts/:id", func(c *gin.Context) {
        id, err := strconv.ParseInt(c.Param("id"), 10, 64)
        if err != nil {
            fail(c, http.StatusBadRequest, "id must be a number")
            return
        }
        acc, err := bank.Account(c.Request.Context(), id)
        if err != nil {
            status, text := statusOf(err)
            fail(c, status, text)
            return
        }
        c.JSON(http.StatusOK, acc)
    })
    r.POST("/transfers", func(c *gin.Context) {
        key := c.GetHeader("Idempotency-Key")
        if key == "" {
            fail(c, http.StatusBadRequest, "send an Idempotency-Key header")
            return
        }
        c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 1<<20)
        var in Transfer
        if err := c.ShouldBindJSON(&in); err != nil {
            fail(c, http.StatusBadRequest, "the body is not readable JSON")
            return
        }
        if p := in.problem(); p != "" {
            fail(c, http.StatusUnprocessableEntity, p)
            return
        }
        t, replay, err := bank.Transfer(c.Request.Context(), key, in)
        if err != nil {
            status, text := statusOf(err)
            fail(c, status, text)
            return
        }
        if replay {
            c.Header("Idempotent-Replayed", "true")
        }
        c.JSON(http.StatusCreated, t)
    })
    return r
}
""".replace("r.Use(gin.WrapF(func(http.ResponseWriter, *http.Request) {}), gin.Recovery())", "r.Use(gin.Recovery())")

CONTRACT = """
package main

import (
    "encoding/json"
    "net/http"
    "net/http/httptest"
    "reflect"
    "strings"
    "testing"
)

var routers = []struct {
    name string
    make func(Bank) http.Handler
}{{"stdlib", newStd}, {"chi", newChi}, {"echo", newEcho}, {"gin", newGin}}

// The promises of our API. They name no router.
var contract = []struct {
    name, method, path, key, body string
    status                        int
    want                          string
}{
    {"an account", "GET", "/accounts/1", "", "", 200, `{"id":1,"owner":"asha","balance":100}`},
    {"no such account", "GET", "/accounts/9", "", "", 404, `{"error":"account not found"}`},
    {"no key", "POST", "/transfers", "", `{"from":1,"to":2,"amount":30}`, 400, `{"error":"send an Idempotency-Key header"}`},
    {"broken JSON", "POST", "/transfers", "k0", `{"from":`, 400, `{"error":"the body is not readable JSON"}`},
    {"amount zero", "POST", "/transfers", "k0", `{"from":1,"to":2,"amount":0}`, 422, `{"error":"from, to and a positive amount are required"}`},
    {"a transfer", "POST", "/transfers", "k1", `{"from":1,"to":2,"amount":30}`, 201, `{"id":1,"from":1,"to":2,"amount":30}`},
    {"the same again", "POST", "/transfers", "k1", `{"from":1,"to":2,"amount":30}`, 201, `{"id":1,"from":1,"to":2,"amount":30}`},
    {"moved only once", "GET", "/accounts/1", "", "", 200, `{"id":1,"owner":"asha","balance":70}`},
    {"too much", "POST", "/transfers", "k2", `{"from":1,"to":2,"amount":500}`, 422, `{"error":"insufficient funds"}`},
}

func TestContract(t *testing.T) {
    for _, r := range routers {
        t.Run(r.name, func(t *testing.T) {
            h := r.make(newMemBank()) // one bank for all steps, they build on each other
            for _, c := range contract {
                req := httptest.NewRequest(c.method, c.path, strings.NewReader(c.body))
                req.Header.Set("Content-Type", "application/json")
                if c.key != "" {
                    req.Header.Set("Idempotency-Key", c.key)
                }
                rec := httptest.NewRecorder()
                h.ServeHTTP(rec, req)
                if rec.Code != c.status || !sameJSON(rec.Body.String(), c.want) {
                    t.Errorf("%s: got %d %s, want %d %s", c.name, rec.Code, rec.Body, c.status, c.want)
                }
                if rec.Result().Header.Get("X-Request-ID") == "" {
                    t.Errorf("%s: no X-Request-ID", c.name)
                }
            }
        })
    }
}

func sameJSON(a, b string) bool {
    var x, y any
    return json.Unmarshal([]byte(a), &x) == nil && json.Unmarshal([]byte(b), &y) == nil && reflect.DeepEqual(x, y)
}
"""

EDGES = """
package main

import (
    "fmt"
    "net/http"
    "net/http/httptest"
    "strings"

    "github.com/gin-gonic/gin"
)

func main() {
    gin.SetMode(gin.ReleaseMode)
    routers := []struct {
        name string
        h    http.Handler
    }{{"stdlib", newStd(newMemBank())}, {"chi", newChi(newMemBank())}, {"echo", newEcho(newMemBank())}, {"gin", newGin(newMemBank())}}

    for _, q := range [][2]string{{"GET", "/nothing"}, {"DELETE", "/transfers"}, {"GET", "/accounts/1/"}, {"GET", "/accounts/1/notes"}, {"HEAD", "/accounts/1"}, {"GET", "/accounts/abc"}, {"GET", "//accounts/1"}} {
        fmt.Println(q[0], q[1])
        for _, r := range routers {
            rec := httptest.NewRecorder()
            r.h.ServeHTTP(rec, httptest.NewRequest(q[0], "http://bank.test"+q[1], nil))
            res := rec.Result()
            extra := ""
            for _, k := range []string{"Allow", "Location"} {
                if v := res.Header.Get(k); v != "" {
                    extra += " " + k + ": " + v
                }
            }
            fmt.Printf("  %-7s %d %s%s\\n", r.name, rec.Code, strings.TrimSpace(rec.Body.String()), extra)
        }
    }

    fmt.Println("POST /transfers with JSON, but without saying so")
    for _, r := range routers {
        req := httptest.NewRequest("POST", "/transfers", strings.NewReader(`{"from":1,"to":2,"amount":30}`))
        req.Header.Set("Content-Type", "application/x-www-form-urlencoded") // what curl -d sends
        req.Header.Set("Idempotency-Key", "k9")
        rec := httptest.NewRecorder()
        r.h.ServeHTTP(rec, req)
        fmt.Printf("  %-7s %d %s\\n", r.name, rec.Code, strings.TrimSpace(rec.Body.String()))
    }
}
"""

BENCH = """
package main

import (
    "context"
    "net/http"
    "net/http/httptest"
    "testing"

    "github.com/gin-gonic/gin"
)

func init() { gin.SetMode(gin.ReleaseMode) }

type nullWriter struct{ h http.Header }

func (w *nullWriter) Header() http.Header         { return w.h }
func (w *nullWriter) Write(p []byte) (int, error) { return len(p), nil }
func (w *nullWriter) WriteHeader(int)             {}

func BenchmarkGetAccount(b *testing.B) {
    for _, r := range routers {
        b.Run(r.name, func(b *testing.B) {
            h := r.make(newMemBank())
            req := httptest.NewRequestWithContext(context.Background(), "GET", "/accounts/1", nil)
            req.Header.Set("X-Request-ID", "bench")
            w := &nullWriter{h: http.Header{}}
            b.ReportAllocs()
            for b.Loop() {
                h.ServeHTTP(w, req)
            }
        })
    }
}
"""

ORDER = """
package main

import (
    "fmt"
    "net/http"
    "net/http/httptest"

    "github.com/go-chi/chi/v5"
)

func guard(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        if r.Header.Get("X-Key") != "staff" {
            http.Error(w, "staff only", http.StatusUnauthorized)
            return
        }
        next.ServeHTTP(w, r)
    })
}

func ok(text string) http.HandlerFunc {
    return func(w http.ResponseWriter, r *http.Request) { fmt.Fprintf(w, "%s, id=%s", text, r.PathValue("id")) }
}

func ask(h http.Handler, path, key string) {
    req := httptest.NewRequest("GET", path, nil)
    req.Header.Set("X-Key", key)
    rec := httptest.NewRecorder()
    h.ServeHTTP(rec, req)
    fmt.Printf("GET %-22s key=%-6q %d %q\\n", path, key, rec.Code, rec.Body.String())
}

func main() {
    r := chi.NewRouter()
    r.Get("/accounts/{id}", ok("account"))
    r.Group(func(r chi.Router) { // a corridor without a prefix
        r.Use(guard)
        r.Get("/reports/{id}", ok("report"))
    })
    r.With(guard).Get("/accounts/{id}/notes", ok("notes")) // for one route
    ask(r, "/accounts/7", "")
    ask(r, "/reports/3", "")
    ask(r, "/reports/3", "staff")
    ask(r, "/accounts/7/notes", "")

    fmt.Println("and now Use after a route:")
    defer func() { fmt.Println("panic:", recover()) }()
    late := chi.NewRouter()
    late.Get("/report", ok("report"))
    late.Use(guard)
}
"""

V4 = """
package main

import (
    "net/http"

    "github.com/labstack/echo/v5"
)

// This is how handlers looked for Echo v4. Only the import path was changed.
func hello(c echo.Context) error {
    c.Logger().Infof("hello %s", c.Param("name"))
    return c.JSON(http.StatusOK, map[string]string{"hello": c.Param("name")})
}

func main() {
    e := echo.New()
    e.HTTPErrorHandler = func(err error, c echo.Context) {
        c.String(http.StatusInternalServerError, err.Error())
    }
    e.GET("/hello/:name", hello)
    e.Logger.Fatal(e.Start(":8080"))
}
"""

TRAP = """
package main

import (
    "errors"
    "fmt"
    "net/http"
    "net/http/httptest"

    "github.com/labstack/echo/v5"
)

// oldStyle was right in v4, where every error of the router was an *echo.HTTPError.
func oldStyle(c *echo.Context, err error) {
    code := http.StatusInternalServerError
    if he, ok := err.(*echo.HTTPError); ok {
        code = he.Code
    }
    c.String(code, http.StatusText(code))
}

func newStyle(c *echo.Context, err error) {
    code := echo.StatusCode(err) // works for every error that carries a status
    if code == 0 {
        code = http.StatusInternalServerError
    }
    c.String(code, http.StatusText(code))
}

func main() {
    for _, h := range []struct {
        name string
        f    echo.HTTPErrorHandler
    }{{"old style", oldStyle}, {"new style", newStyle}} {
        e := echo.New()
        e.HTTPErrorHandler = h.f
        e.GET("/own", func(c *echo.Context) error { return echo.NewHTTPError(http.StatusTeapot, "tea only") })
        e.GET("/wrapped", func(c *echo.Context) error {
            return fmt.Errorf("while making tea: %w", echo.NewHTTPError(http.StatusTeapot, "tea only"))
        })
        e.GET("/bug", func(c *echo.Context) error { return errors.New("disk full") })
        for _, path := range []string{"/own", "/wrapped", "/no-such-page", "/bug"} {
            rec := httptest.NewRecorder()
            e.ServeHTTP(rec, httptest.NewRequest("GET", path, nil))
            fmt.Printf("%-10s %-14s %d\\n", h.name, path, rec.Code)
        }
    }
}
"""

MOVE = """
package main

import (
    "fmt"
    "net/http"
    "net/http/httptest"

    "github.com/gin-gonic/gin"
    "github.com/go-chi/chi/v5"
)

func old() http.Handler { // the service as it is today
    r := gin.New()
    for _, p := range []string{"/accounts/:id", "/transfers/:id", "/reports/:id"} {
        r.GET(p, func(c *gin.Context) { c.String(http.StatusOK, "gin  answers "+c.Request.URL.Path) })
    }
    return r
}

func main() {
    gin.SetMode(gin.ReleaseMode)
    front := chi.NewRouter()
    // routes that have moved already
    front.Get("/accounts/{id}", func(w http.ResponseWriter, r *http.Request) {
        fmt.Fprint(w, "chi  answers "+r.URL.Path)
    })
    // everything else goes to the old router
    front.Mount("/", old())

    for _, path := range []string{"/accounts/1", "/transfers/1", "/reports/1", "/nothing"} {
        rec := httptest.NewRecorder()
        front.ServeHTTP(rec, httptest.NewRequest("GET", path, nil))
        fmt.Println(rec.Code, rec.Body)
    }
}
"""
MUX = """
package main

import (
    "fmt"
    "net/http"
    "net/http/httptest"
)

func main() {
    mux := http.NewServeMux()
    page := func(w http.ResponseWriter, r *http.Request) {}
    for _, p := range []string{
        "GET /accounts/{id}",
        "GET /accounts/me",
        "POST /accounts",
        "GET /files/{path...}",
        "GET /{$}",
        "/",
    } {
        mux.HandleFunc(p, page)
    }
    for _, q := range [][2]string{
        {"GET", "/accounts/7"}, {"GET", "/accounts/me"}, {"DELETE", "/accounts/7"}, {"GET", "/files/2026/dec/a.pdf"}, {"GET", "/"}, {"GET", "/other"},
    } {
        _, pattern := mux.Handler(httptest.NewRequest(q[0], q[1], nil))
        fmt.Printf("%-6s %-22s goes to %s\\n", q[0], q[1], pattern)
    }

    defer func() { fmt.Println("panic:", recover()) }()
    mux.HandleFunc("GET /{kind}/me", page)
}
"""

HEAD = """
package main

import (
    "fmt"
    "io"
    "log/slog"
    "net/http"
    "net/http/httptest"

    "github.com/go-chi/chi/v5"
    "github.com/go-chi/chi/v5/middleware"
    "github.com/labstack/echo/v5"
)

func main() {
    r := chi.NewRouter()
    r.Use(middleware.GetHead)
    r.Get("/accounts/{id}", func(w http.ResponseWriter, r *http.Request) { io.WriteString(w, "asha") })

    e := echo.NewWithConfig(echo.Config{Router: echo.NewRouter(echo.RouterConfig{AutoHandleHEAD: true}), Logger: slog.Default()})
    e.GET("/accounts/:id", func(c *echo.Context) error { return c.String(http.StatusOK, "asha") })

    for _, s := range []struct {
        name string
        h    http.Handler
    }{{"chi", r}, {"echo", e}} {
        srv := httptest.NewServer(s.h) // a real server, because it also cuts the body of a HEAD reply
        res, err := http.Head(srv.URL + "/accounts/1")
        if err != nil {
            panic(err)
        }
        body, _ := io.ReadAll(res.Body)
        fmt.Printf("%-5s HEAD %d, Content-Length %s, body of %d bytes\\n", s.name, res.StatusCode, res.Header.Get("Content-Length"), len(body))
        res.Body.Close()
        srv.Close()
    }
}
"""

PGBANK = """
package main

import (
    "context"
    "errors"

    "github.com/jackc/pgx/v5"
    "github.com/jackc/pgx/v5/pgconn"
)

// pgBank gives the bank of the last chapters the shape that the web layer asks for.
type pgBank struct{ s *Server }

func (b pgBank) Account(ctx context.Context, id int64) (Account, error) {
    a, err := b.s.q.GetAccount(ctx, id)
    return Account{ID: a.ID, Owner: a.Owner, Balance: a.Balance}, plain(err)
}

func (b pgBank) Transfer(ctx context.Context, key string, t Transfer) (Transfer, bool, error) {
    d, replay, err := b.s.Transfer(ctx, key, t.From, t.To, t.Amount)
    return Transfer{ID: d.ID, From: d.FromID, To: d.ToID, Amount: d.Amount}, replay, plain(err)
}

// plain turns the errors of the database into the errors of the bank.
func plain(err error) error {
    var pg *pgconn.PgError
    switch {
    case errors.Is(err, pgx.ErrNoRows):
        return ErrNotFound
    case errors.Is(err, errKeyReused):
        return ErrKeyReused
    case errors.As(err, &pg) && pg.Code == "23503": // a foreign key without its row
        return ErrNotFound
    case errors.As(err, &pg) && pg.Code == "23514": // CHECK (balance >= 0)
        return ErrFunds
    }
    return err
}
"""

CHI_MAIN = """
package main

import (
    "context"
    "embed"
    "io/fs"
    "log"
    "os"
    "time"

    "example.com/bank/db"
    "github.com/jackc/pgx/v5/pgxpool"
    "github.com/jackc/pgx/v5/stdlib"
    "github.com/pressly/goose/v3"
)

//go:embed migrations/*.sql
var migrations embed.FS

func migrate(ctx context.Context, pool *pgxpool.Pool) error {
    sub, err := fs.Sub(migrations, "migrations")
    if err != nil {
        return err
    }
    p, err := goose.NewProvider(goose.DialectPostgres, stdlib.OpenDBFromPool(pool), sub)
    if err != nil {
        return err
    }
    _, err = p.Up(ctx)
    return err
}

func main() {
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        log.Fatal(err)
    }
    defer pool.Close()
    if err := migrate(ctx, pool); err != nil {
        log.Fatal("migrations: ", err)
    }
    q := db.New(pool)
    jobs, err := newJobs(ctx, pool, &ReceiptWorker{q: q, send: logMail})
    if err != nil {
        log.Fatal("jobs: ", err)
    }
    for _, a := range []db.CreateAccountParams{{Owner: "asha", Balance: 100}, {Owner: "ravi", Balance: 50}} {
        if _, err := q.CreateAccount(ctx, a); err != nil {
            log.Print("account: ", err) // exists already from an earlier start
        }
    }
    if err := jobs.Start(ctx); err != nil {
        log.Fatal("jobs: ", err)
    }

    serve(newChi(pgBank{&Server{pool: pool, q: q, jobs: jobs}})) // newStd or newEcho would fit as well

    stop, cancel := context.WithTimeout(context.Background(), 10*time.Second)
    defer cancel()
    if err := jobs.Stop(stop); err != nil {
        log.Print("jobs: ", err)
    }
}
"""

DBCOST = """
package main

import (
    "context"
    "log/slog"
    "net/http/httptest"
    "os"
    "testing"

    "example.com/bank/db"
    "github.com/jackc/pgx/v5/pgxpool"
)

func BenchmarkGetAccount(b *testing.B) {
    slog.SetLogLoggerLevel(slog.LevelError)
    ctx := context.Background()
    pool, err := pgxpool.New(ctx, os.Getenv("DATABASE_URL"))
    if err != nil {
        b.Fatal(err)
    }
    defer pool.Close()
    if err := migrate(ctx, pool); err != nil {
        b.Fatal(err)
    }
    q := db.New(pool)
    q.CreateAccount(ctx, db.CreateAccountParams{Owner: "asha", Balance: 100})

    for _, c := range []struct {
        name string
        bank Bank
    }{{"memory", newMemBank()}, {"postgres", pgBank{&Server{pool: pool, q: q}}}} {
        b.Run(c.name, func(b *testing.B) {
            h := newChi(c.bank)
            for b.Loop() {
                rec := httptest.NewRecorder()
                h.ServeHTTP(rec, httptest.NewRequest("GET", "/accounts/1", nil))
                if rec.Code != 200 {
                    b.Fatal(rec.Code, rec.Body)
                }
            }
        })
    }
}
"""

ECHOMAIN = """
package main

import (
    "context"
    "log/slog"
    "net/http"
    "os"
    "os/signal"
    "syscall"
    "time"

    "github.com/labstack/echo/v5"
)

func main() {
    ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
    defer stop()

    e := newEcho(newMemBank())
    sc := echo.StartConfig{
        Address:         ":" + os.Getenv("PORT"),
        HideBanner:      true,
        GracefulTimeout: 5 * time.Second,
        BeforeServeFunc: func(s *http.Server) error {
            s.ReadHeaderTimeout = 5 * time.Second
            return nil
        },
    }
    if err := sc.Start(ctx, e); err != nil {
        slog.Error("server", "err", err)
        os.Exit(1)
    }
    slog.Info("stopped cleanly")
}
"""

JSONERR = """
package main

import (
    "fmt"
    "net/http"
    "net/http/httptest"
    "strings"
    "testing"
)

// probe is a ResponseWriter that keeps the status and the headers and drops the text.
type probe struct {
    head   http.Header
    status int
}

func (p *probe) Header() http.Header         { return p.head }
func (p *probe) Write(b []byte) (int, error) { return len(b), nil }
func (p *probe) WriteHeader(status int)      { p.status = status }

// jsonErrors answers in JSON when no pattern of the mux fits.
func jsonErrors(mux *http.ServeMux) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        h, pattern := mux.Handler(r)
        if pattern != "" {
            mux.ServeHTTP(w, r)
            return
        }
        p := &probe{head: http.Header{}}
        h.ServeHTTP(p, r) // the mux knows if it is a 404 or a 405
        if allow := p.head.Get("Allow"); allow != "" {
            w.Header().Set("Allow", allow)
        }
        writeProblem(w, p.status, strings.ToLower(http.StatusText(p.status)))
    })
}

func TestJSONErrors(t *testing.T) {
    mux := http.NewServeMux()
    mux.HandleFunc("GET /accounts/{id}", api{newMemBank()}.getAccount)
    h := jsonErrors(mux)
    for _, c := range []struct{ method, path, want, allow string }{
        {"GET", "/accounts/1", `200 {"id":1,"owner":"asha","balance":100}`, ""},
        {"GET", "/nothing", `404 {"error":"not found"}`, ""},
        {"DELETE", "/accounts/1", `405 {"error":"method not allowed"}`, "GET, HEAD"},
    } {
        rec := httptest.NewRecorder()
        h.ServeHTTP(rec, httptest.NewRequest(c.method, c.path, nil))
        got := fmt.Sprintf("%d %s", rec.Code, strings.TrimSpace(rec.Body.String()))
        if got != c.want || rec.Header().Get("Allow") != c.allow {
            t.Errorf("%s %s: got %s, Allow %q", c.method, c.path, got, rec.Header().Get("Allow"))
        }
        t.Log(c.method, c.path, got, rec.Header().Get("Allow"))
    }
}
"""

FOUR = {'go.mod': gomod('web', GIN, CHI, ECHO), 'core.go': CORE, 'std.go': STD, 'chi.go': CHIGO, 'echo.go': ECHOGO, 'gin.go': GINGO}
STUB = 'package main\n\nfunc main() {}\n'
REL = {'GIN_MODE': 'release'}


def real_bank(**more):
    f = bank_files(CHI)
    del f['errors.go']  # its statusOf lives in core.go now
    f.update({'go.mod': gomod('bank', PGX, GOOSE, RIVER, RIVERPG, CHI), 'core.go': CORE, 'std.go': STD, 'chi.go': CHIGO, 'pgbank.go': PGBANK, 'main.go': CHI_MAIN})
    f.update({k.replace('_go', '.go'): v for k, v in more.items()})
    return f


def one(name, title, notes):
    """The contract test for one router, with only the file of this router shown."""
    return svcmod('c' + name, dict(FOUR, **{'main.go': STUB, 'contract_test.go': CONTRACT}), env=REL, cmds=[f"go test -v -count=1 -run 'TestContract/{name}' ."],
                  only=[('std' if name == 'stdlib' else name) + '.go'], notes=notes, title=title)

K.lesson('why', 'One kitchen, several counters', fill('''
<p>A good restaurant has one kitchen. In front of it there is a counter for guests who sit down, a window for people who take the food home, and a phone for orders. The three look different, and each has its own habits. The soup is the same soup. If the owner replaces the window, no cook has to learn anything new.</p>
<p>Our bank has a kitchen as well. It moves money, checks keys and writes jobs. In front of it stands a counter, and until now this counter was always Gin. In this chapter we build the same counter four times: with the standard library alone, with <b>chi</b>, with <b>Echo</b> and with Gin. A counter in this sense is a <b>router</b>, the part that looks at the method and the path of a request and calls the right function. A <b>framework</b> is a router that brings more along, such as reading JSON, writing replies and handling errors.</p>
<p>In one respect the picture is too kind. A real window does not change how the soup tastes. A router has small habits that reach the client, for example what it says to a wrong method. We measure these habits later in the chapter.</p>
<h3>Why you should know more than one</h3>
<p>There is no single router for Go, as there is Rails for Ruby. You will meet Gin in one company, chi in the next one and plain <code>net/http</code> in a third. Somebody who knows only the words of Gin feels lost there. Somebody who has seen that all of them do the same five things needs an afternoon.</p>
<p>The second reason is the length of life. A service often lives for ten years, and a library sometimes does not. The next story is about a router that very many Go programs once used.</p>
[[story]]
<p>Nobody did anything wrong in this story. Free software depends on people who have time, and lives change. What you can decide is how much of your code would have to change. If the word Gin stands in every file, a move is a new project. If it stands in one file, it is a week.</p>
<h3>The kitchen without a word about HTTP</h3>
<p>So we first cut the bank free. The file below has the types, the errors and one <b>interface</b> called <code>Bank</code>. It asks for only two abilities, read an account and make a transfer. There is no request in it, no JSON writing and no router. The file also holds a small bank in memory for tests, and one function that translates errors into status codes.</p>
[[contract]]
<p>Read the interface once more. <code>Account</code> takes a context and a number and returns an account or an error. It does not return a 404. A kitchen does not know that the guest at the window hears the word 404. The function <code>statusOf</code> does this translation, and all four counters call it. When a new error appears, you change one place.</p>
<p>One line in <code>core.go</code> imports <code>net/http</code>, for the names of the status codes. In a bigger project <code>statusOf</code> would live in a package for the web layer, and the kitchen would import nothing of the web at all. For one page of code, a single file is easier to follow.</p>
<h3>The promise is a table</h3>
<p>The second file is a test, and it is the heart of the chapter. It lists nine requests with the answers that our clients expect. This list is the <b>contract</b> of the API. No router is named in it. The test builds each of the four counters, gives each a fresh bank and plays the nine requests in order. The steps build on each other. The transfer is sent twice with the same key, and then the balance must be 70 and not 40, which is the promise from the chapter about jobs.</p>
<p>All four pass. This is possible because each of the four fits into the same socket. The standard library defines an interface <code>http.Handler</code> with one method, <code>ServeHTTP</code>. A chi router is such a handler, an Echo is one, and a Gin engine is one too. The test does not need to know more. The same socket is the reason why you can put one router inside another, and we will use this to move.</p>
[[table]]
<h3>What this separation costs</h3>
<p>You write an interface and a few lines that translate. For a tool with three routes that you will delete next year this is too much. Put the query into the handler and be happy. The line between kitchen and counter pays when several people work on the service, when tests should run without a database, or when something other than HTTP must reach the bank too, for example a worker or a command line tool.</p>
<p>A common belief is that you should hide the framework behind your own interface, with your own <code>Context</code> and your own <code>Router</code> type, so that it can be exchanged with one switch. Such a layer copies all abilities of the framework and is worse than the original at each of them. Do not hide the router. Keep it thin. The handlers may use Gin or Echo openly, as long as they only read, call the bank and write.</p>
<p>To keep in mind: the rules of the bank belong into code that knows no HTTP, and the promises to the clients belong into a test that knows no router.</p>
[[setup]]
[[see]]
''',
 story=story('The router that lost its last keeper', 'December 2021 to July 2023, Gorilla', '<p>For years <code>gorilla/mux</code> was the usual choice for Go programs that needed more than the simple mux of that time. On 12 December 2021 its last maintainer, Matt Silverlock, wrote to the Go mailing list. He no longer had the time to look after the project and asked for people who would take over. If nobody came within about six months, he would probably archive the code, which means that it stays readable and nobody repairs it any more.</p><p>On 17 July 2023 <a href="https://gorilla.github.io/blog/2023-07-17-project-status-update" target="_blank" rel="noopener">a new group announced</a> that the project was alive again. The new keepers all worked at Red Hat, and they said clearly that the company was not taking it over. Services with Gorilla had kept running in all that time. What their owners could not know was who would close the next security hole. The Go project itself added methods and names in patterns to its own mux in version 1.22, in February 2024, so many programs need no outside router for this today.</p>', 'https://groups.google.com/g/golang-nuts/c/ocHDmSQfNeM'),
 contract=svcmod('contract', dict(FOUR, **{'main.go': STUB, 'contract_test.go': CONTRACT}), env=REL, cmds=['go vet . && go test -v -count=1 .'], only=['core.go', 'contract_test.go'],
    notes={'core.go': {'type Bank interface': 'The whole kitchen, as the web layer sees it.', 'func statusOf(err error)': 'The only place that knows errors and status codes.',
                       'type memBank struct': 'A bank for tests. The real one with PostgreSQL comes in the last lesson.'},
           'contract_test.go': {'var routers': 'Four functions with the same shape: a bank goes in, an http.Handler comes out.', 'var contract': 'The promises. No router is named.',
                                'h := r.make(newMemBank())': 'Each router gets its own fresh bank.', 'h.ServeHTTP(rec, req)': 'The common socket of all four.'}}, title='contract: nine promises, four routers'),
 table=table(['The job', 'Standard library', 'chi', 'Echo', 'Gin'], [
    ['Find the function', 'ServeMux', 'chi.Mux', 'its own router', 'its own router'],
    ['Form of a handler', '(w, r)', '(w, r)', '(c) error', '(c)'],
    ['Read JSON', 'by hand', 'by hand', 'c.Bind', 'c.ShouldBindJSON'],
    ['Group of routes', 'by hand', 'Route, Group', 'Group', 'Group'],
    ['Where errors go', 'you write the reply', 'you write the reply', 'one error handler', 'you write the reply, or c.Error']]),
 setup=setup('what you need for this chapter', [
    ('Windows', 'Go 1.27 from the earlier chapters. PostgreSQL is needed only for the last lesson.'),
    ('macOS', 'Nothing new. <code>brew upgrade go</code> if your Go is older than 1.25.'),
    ('Linux', 'Nothing new. Check with <code>go version</code>. Echo v5.5.0 asks for Go 1.25 or later, chi v5.5.0 for Go 1.24.'),
    ('Libraries', '<code>go get github.com/go-chi/chi/v5@v5.5.0 github.com/labstack/echo/v5@v5.5.0 github.com/gin-gonic/gin@v1.12.0</code>. Mind the <code>/v5</code> at the end of the two paths.')]),
 see=see('golang', 'go-gin', 'Gin: routing, binding, validation and errors', 'The first counter of the bank, with all the words of Gin.') + see('golang', 'go-http', 'HTTP servers with net/http', 'Handlers and the mux from the beginning. Optional.') + see('golang', 'go-interfaces', 'Interfaces', 'Why four different types fit into one socket. Optional.')),
 kw=['chi', 'Echo', 'Gin', 'net/http', 'router comparison', 'http.Handler', 'contract test', 'hexagonal', 'Gorilla mux', 'interface'])

K.lesson('std', 'The counter that comes with Go', fill('''
<p>When you rent a flat, there is a stove in it. It has four plates and an oven. Many people buy a bigger one at once, because a serious cook needs a serious stove. After a year they have used two plates. Others begin to cook, and buy something only when they notice what is missing.</p>
<p>The stove of Go is the package <code>net/http</code>. Its router is called <b>ServeMux</b>, or mux for short. For a long time it had only one plate. It could compare the beginning of a path and nothing else, so everybody needed a library for <code>/accounts/7</code>. Since Go 1.22 the mux knows methods and names inside a path. The picture is weak in one respect. A stove that you leave behind costs nothing, while code that you write around the mux stays with you and must be kept.</p>
<h3>What a pattern can say</h3>
<p>A pattern is a text such as <code>GET /accounts/{id}</code>. The method comes first, then a space, then the path. A name in braces stands for exactly one part between two slashes. In the handler you read it with <code>r.PathValue("id")</code>. Two special forms exist. <code>{path...}</code> at the end takes all the rest, and <code>{$}</code> means that the path ends here. You need the second one because a pattern that ends with a slash fits everything below it. The pattern <code>/</code> is therefore a net that catches every request that nobody else wanted.</p>
[[viz]]
<p>The animation shows the order of the questions. First the path, then the method, and among those that are left the most exact one wins. Try the DELETE on a known path. Without the pattern <code>/</code> the mux says 405, and the header <code>Allow</code> tells which methods would work. With the pattern <code>/</code> this service is gone, because the net catches the DELETE as well. This is a small trap when somebody adds a page for everything unknown.</p>
<p>Now the real mux. The program registers six patterns and asks it who would get six requests. Then it registers one more pattern that does not go together with the others.</p>
[[mux]]
<p>The request for <code>/accounts/me</code> fits two patterns and goes to the exact one, although the general one was registered first. In the mux the order never matters. The DELETE went to <code>/</code>, as in the animation. The last lines are the interesting ones. <code>GET /{kind}/me</code> and <code>GET /files/{path...}</code> both fit the path <code>/files/me</code>, and neither is more exact than the other. A silent choice would be a mistake that you find in production. The mux stops the program at the start and explains the reason in four lines.</p>
<h3>The parts that you write yourself</h3>
<p>A mux only finds the function. Reading a body, writing JSON and answering with an error are your work. In our bank this is about twenty lines, and you write them once.</p>
[[std]]
<p>Go through <code>getAccount</code> slowly. The number is taken from the path as text and turned into an integer. If this fails, the handler writes a problem and returns. The <code>return</code> is important, since writing a reply does not end the function. Then the bank is asked, with the context of the request, so that the query stops when the client leaves. If the bank returns an error, <code>statusOf</code> translates it. At the end the account goes out as JSON.</p>
<p>In <code>writeJSON</code> the order of the three steps matters. First the headers, then the status, then the body. After <code>WriteHeader</code> the headers are on their way, and later changes are ignored without a word. In <code>readJSON</code> the first line limits the body to one megabyte. Without it a client could send a gigabyte, and the program would try to read all of it.</p>
<h3>Middleware is a function around a function</h3>
<p>Middleware in Gin was a function that called <code>c.Next()</code>. The standard form looks different and does the same. A function receives the next handler and returns a new one. The new one does something, calls the next one, and does something afterwards. Look at <code>requestID</code>. It sets a header and then calls <code>next.ServeHTTP</code>. If it did not call it, the request would end here, and this is how a check for a login refuses somebody.</p>
<p>The last line of <code>newStd</code> puts the parts together: <code>requestID(recoverer(mux))</code>. You read it from outside to inside. The request passes requestID first, then recoverer, then the mux. The answer comes back in the other order. For three pieces this is clear. For ten pieces a small helper that takes a list is easier to read, and you write one in the practice part.</p>
<p>Follow one request by hand. <code>GET /accounts/9</code> arrives without an ID. First requestID makes a new one and puts it into the reply headers. Then recoverer sets its safety net and calls the mux. The mux finds that <code>GET /accounts/{id}</code> fits and stores <code>9</code> under the name <code>id</code>. The handler turns the text into the number 9 and asks the bank, which has only the accounts 1 and 2 and returns <code>ErrNotFound</code>. <code>statusOf</code> makes 404 of it, and <code>writeProblem</code> sends the text <code>account not found</code>. Now the functions end from inside to outside. The recoverer finds no panic and does nothing. This is the second line of the contract, and the ID is in the reply although the handler knows nothing about it.</p>
<p>The form <code>func(http.Handler) http.Handler</code> is a common standard in the Go world. Libraries for tracing, compression, CORS and logins offer it. All of them fit here and in chi without any change.</p>
<h3>What is missing, honestly</h3>
<p>The mux has no groups, so a check for all routes under <code>/admin</code> needs a second mux or a wrapper for each route. Its own answers for 404 and 405 are plain text and not JSON. The model solution at the end of this chapter repairs this in about twenty-five lines. There is no check of the values, so you call a method such as <code>problem()</code>. And it cannot say in a pattern that the id must be a number.</p>
<p>In return there is nothing to update. The promise of Go 1 says that code for the standard library continues to compile, and security repairs come with Go itself.</p>
<p>Many people believe that the standard mux is only for examples and that a real service needs a framework. The nine promises of our bank say something else. The file is longer than the one for Gin, but every line in it is plain Go, and a new colleague has nothing to look up.</p>
<p>To keep in mind: method, path and names are built in since Go 1.22, the most exact pattern wins, conflicts stop the program at the start, and about twenty lines of helpers belong to you.</p>
''', viz=viz('gsvmux'),
 mux=svcmod('mux', {'go.mod': gomod('mux'), 'main.go': MUX}, notes={'main.go': {'"GET /{$}"': 'Only the front page itself.', '"/",': 'A net for everything else, with any method.', 'mux.Handler(httptest': 'Asks the mux without running the handler.', 'mux.HandleFunc("GET /{kind}/me"': 'Overlaps with /files/{path...}, and neither is more exact.'}}, title='mux: who gets the request'),
 std=one('stdlib', 'std.go: the whole web layer without a library', {'std.go': {'func writeJSON(': 'Header, status, body, in this order.', 'http.MaxBytesReader(': 'A body above 1 MB is refused.', 'r.PathValue("id")': 'The part of the path with the name id.', 'func requestID(next': 'Middleware: a handler goes in, a handler comes out.', 'return requestID(recoverer(mux))': 'The first one is outside.'}})),
 kw=['ServeMux', 'Go 1.22 routing', 'PathValue', 'pattern precedence', 'middleware', 'http.HandlerFunc', '405', 'Allow', 'MaxBytesReader', 'JSON helpers'])

K.lesson('chi', 'chi: a better router and nothing else', fill('''
<p>Some people keep an old kitchen and replace only the drawers. The stove stays, the plates stay, the recipes stay. But now each drawer has compartments, and you find the spoon without looking. Guests notice nothing. The cook notices it every day.</p>
<p>chi is such a set of drawers. It is a router for the standard library. It adds groups, nested routes and patterns with rules, and it leaves everything else as it was. A handler has the form <code>(w, r)</code>, and middleware has the form from the last lesson. The comparison hides one thing. Drawers cannot be combined freely with other furniture, while a chi router is an ordinary <code>http.Handler</code> and fits anywhere where a handler fits.</p>
<h3>The smallest change that is possible</h3>
<p>In our bank the move from the mux to chi is one function. The handlers, the helpers and the middleware in <code>std.go</code> are not touched at all.</p>
[[chi]]
<p>Compare it with <code>newStd</code>. <code>Use</code> takes the middleware as a list, and the first one is the outer one. <code>NotFound</code> sets the answer for unknown pages, so our 404 is JSON now. <code>r.Get</code> and <code>r.Post</code> have the method in their name. The pattern <code>{id:[0-9]+}</code> has a rule after the colon, a regular expression. A path such as <code>/accounts/abc</code> does not fit, and the client gets a 404 before any handler runs.</p>
<p>The handler still calls <code>r.PathValue("id")</code>, a method of the standard library. chi writes the values it found into the request, so the same function works behind both routers. In older code you will see <code>chi.URLParam(r, "id")</code>. It does the same and ties the handler to chi, so for new code prefer <code>PathValue</code>.</p>
<h3>Three ways to give middleware to some routes</h3>
<p>The real reason to take chi is the next program. A bank has open pages, pages for staff, and one page here or there with a special rule. The program has a guard that asks for a key and lays it around some routes.</p>
[[order]]
<p><code>Group</code> opens a corridor without a prefix. Everything that is registered inside it passes the guard, and the account page outside does not. That is why <code>/accounts/7</code> answered 200 without a key and <code>/reports/3</code> answered 401. <code>Route</code>, which you saw in the file above, is the same with a prefix. <code>With</code> is for one single route. The notes of the account are protected, while the account itself is open, although one path begins with the other.</p>
<p>Look at the last line of the output. The program tried to add the guard after a route was registered, and chi stopped with a panic. In the chapter about Gin middleware you saw the other behaviour. There a route that was registered before <code>Use</code> kept its old list, and it stayed open without any warning. chi prefers a crash at the start. For a rule that protects something this is the better choice, because a program that does not start is noticed and an open door is not.</p>
<p>It has a consequence for how you write the file. All <code>Use</code> lines stand at the top, before the first route. If a middleware is only for some routes, open a group.</p>
<h3>How the search works</h3>
<p>Imagine a list of 200 routes. To compare each request with 200 patterns would work and would be slow. chi keeps the routes in a tree in which common beginnings are stored once. The router walks down along the letters of the path and leaves out all branches that cannot fit. This kind of tree is called a <b>radix tree</b>, and Gin and Echo use one too. So the time depends on the length of the path much more than on the number of routes.</p>
<p>Take the three routes of the last program and the request <code>/reports/3</code>. All routes begin with a slash, so the slash is stored once, at the top. Below it there are two branches, <code>accounts/</code> and <code>reports/</code>. The next letter of the request is an r, so the branch with the accounts is left out with one look, together with both routes in it. The rest of the word fits, and what remains is <code>3</code>. A name in braces takes it, and <code>id</code> is now 3. The path is used up and the method GET is known here, so the handler is found. With 100 more routes under <code>/accounts</code> this search would have taken exactly the same steps.</p>
<p>For each request chi needs a small object that holds the values from the path. It takes the object from a pool and gives it back afterwards, so little new memory is needed. It also hangs this object into the context of the request, and for that the request is copied once. You will see this copy in the measurement later.</p>
<h3>What comes in the box</h3>
<p>The package <code>chi/middleware</code> has ready pieces: a request ID, a recoverer, a time limit, compression, a throttle. They are in the standard form, so you can use them with the mux as well. The module itself needs no other module, and this makes a review of its code possible. The router is less than two thousand lines long.</p>
[[table]]
<p>Read the documentation of a piece before you add it. One of them, <code>RealIP</code>, is marked as outdated. It believed headers in which the client itself can write any address. If you count failed logins by address, a person who tries passwords could wear a new address for each try. The newer functions with <code>ClientIP</code> in their name want to know which of your own machines set the header, and they leave the request unchanged.</p>
<h3>When chi is not enough or too much</h3>
<p>chi does not read JSON, does not check values and does not know what an error is. You keep the helpers from the last lesson. If your team writes fifty handlers a month, you may miss the comfort of <code>c.Bind</code>. On the other side, a service with six routes and one middleware for all gains nothing from chi. The mux does it.</p>
<p>People sometimes say that chi is a framework for beginners who will later need a real one. It is the other way round in many teams. They leave a framework for chi because they want to see each step in plain Go, and they accept a few more lines for it.</p>
<p>To keep in mind: chi changes how routes are arranged and nothing about how handlers are written. Use before routes, Group for a rule, Route for a prefix, With for a single door.</p>
''', chi=one('chi', 'chi.go: the same handlers behind another router', {'chi.go': {'r.Use(requestID, recoverer)': 'The middleware of the last lesson, unchanged.', 'r.NotFound(': 'Our own answer for unknown pages, in JSON.', '{id:[0-9]+}': 'Only digits fit. Anything else is a 404.', 'r.Route("/transfers"': 'A nested router with a prefix.'}}),
 order=svcmod('order', {'go.mod': gomod('order', CHI), 'main.go': ORDER}, notes={'main.go': {'r.Group(func(r chi.Router)': 'The r inside hides the r outside. Routes on it pass the guard.', 'r.With(guard).Get(': 'The guard for this one route.', 'late.Use(guard)': 'Too late. chi panics at the start.'}}, title='order: a guard for some doors'),
 table=table(['Word', 'What it opens', 'Use it for'], [
    ['r.Use(mw)', 'Middleware for all routes of this router', 'Request ID, recoverer, logs'],
    ['r.Group(func(r))', 'A corridor without a prefix', 'All routes that need a login'],
    ['r.Route("/admin", func(r))', 'A corridor with a prefix', 'One area of the API'],
    ['r.With(mw).Get(...)', 'One door', 'A stricter limit for one route'],
    ['r.Mount("/old", h)', 'Any http.Handler under a prefix', 'Another router, a file server, pprof']])),
 kw=['chi', 'chi.NewRouter', 'Route', 'Group', 'With', 'Mount', 'radix tree', 'chi middleware', 'RealIP', 'PathValue', 'regular expression pattern'])

K.lesson('echo', 'Echo: handlers that return their errors', fill('''
<p>In some shops every seller settles complaints alone. One gives the money back, one offers a voucher, one shrugs. In other shops the seller says: please come to the desk at the door. At the desk one person knows the rules, writes everything down and treats all people alike. The sellers have an easier day as well.</p>
<p>Echo is a shop with a desk. In the standard library and in Gin each handler writes its own error reply. In Echo a handler has the form <code>func(c *echo.Context) error</code>. If something goes wrong, it returns the error and is finished. One function, the <b>error handler</b>, turns every error into a reply. A desk needs a person who can be ill. The function is always there, but it must be written carefully, since every mistake in it touches all routes at once.</p>
<h3>The mistake that this form prevents</h3>
<p>Remember the most common mistake with Gin. A handler writes a 400 with <code>c.JSON</code> and forgets the <code>return</code>. The function runs on, and the money moves although the client saw an error. The compiler cannot help, because the code is correct Go.</p>
<p>With Echo the natural way to report a problem is <code>return echo.NewHTTPError(400, "...")</code>. The return is part of the sentence, so it cannot be forgotten. And a function that promises an error must return something on every path, which the compiler does check.</p>
<h3>The bank with Echo</h3>
<p>The next file is the same web layer in this form, and the contract test runs against it again. While you read, count how often a handler writes an error reply. The number is zero.</p>
[[echo]]
<p>Compare <code>getAccount</code> with the one from the standard library. <code>echo.PathParam[int64]</code> takes the text and turns it into a number in one step. The type stands in brackets, and a wrong text gives an error. Then the bank is asked. If it fails, the handler says <code>return err</code> and nothing more. It does not know which status this will be, and it does not need to.</p>
<p>In <code>postTransfer</code> the method <code>c.Bind</code> fills the struct from the request. It uses the tags of the struct and looks at the header <code>Content-Type</code> to find out how the body is written. We will see in a later lesson that this second part surprises people who test with curl.</p>
<h3>At the desk</h3>
<p>The function <code>onError</code> has four parts. First it asks if a reply has already begun. A handler may have sent half a file before its disk failed. The status 200 is then on its way, and a second reply would only add rubbish to the end of the file. So the function leaves.</p>
<p>Then it looks for the meaning of the error. The errors of the bank go through <code>statusOf</code>, as in all counters. An error that a handler made with <code>NewHTTPError</code> carries its own status and text. And errors of the router, such as an unknown page, carry a status too, which <code>echo.StatusCode</code> finds. Everything else is a fault of ours. It becomes a 500, its text goes to the log, and the client reads only <code>internal error</code>. A text such as <code>connection to 10.0.0.7 refused</code> helps nobody outside except somebody who looks for a way in.</p>
[[viz]]
<p>Take the case with the unknown page in the animation. No handler of yours runs. The router makes the error, and it travels the same road as all others, so your 404 has the same form as your 400. This is a real advantage of the desk. In the standard library you need extra code for it.</p>
<p>Now switch the error handler to the old way. It uses a <b>type assertion</b>, the form <code>err.(*echo.HTTPError)</code>, which looks only at the outermost error. When somebody has put a text around the error with <code>%w</code>, the assertion says no, and the client gets a 500 for a mistake of his own. <code>errors.As</code> opens one envelope after the other. The next lesson shows this with a real program.</p>
<h3>Middleware in Echo</h3>
<p>Echo has its own form for middleware too. A function takes the next handler and returns a new one, just like in the standard form, but the handler is Echo's. The pattern is <code>func(next echo.HandlerFunc) echo.HandlerFunc</code>. Inside you call <code>err := next(c)</code>, and now you hold the error of the handler in your hand before any reply was sent. A middleware for logs or traces can look at it.</p>
<p>The box of Echo is large. We used three pieces, for the request ID, for panics and for the size of the body. There are also CORS, CSRF, a rate limiter, a proxy and secure headers. And if you own middleware in the standard form, <code>echo.WrapMiddleware</code> turns it into one for Echo. <code>echo.WrapHandler</code> does the same for a handler, for example the one for <code>/metrics</code>.</p>
<h3>Starting and stopping</h3>
<p>Echo can start its own server. The struct <code>StartConfig</code> takes the address, and <code>Start</code> takes a context. When the context ends, Echo stops accepting new requests and waits for the running ones.</p>
[[main]]
<p>The server answered, and after the signal it wrote that it stopped cleanly. The unknown page came back as JSON with the text <code>Not Found</code>, made by our desk. Without <code>GracefulTimeout</code> Echo waits up to 10 seconds. It also sets a limit of 30 seconds for reading a request. We add our stricter limit for the headers in <code>BeforeServeFunc</code>, where you get the real <code>http.Server</code> and can change everything.</p>
<h3>The price</h3>
<p>Your handlers now speak Echo. A function with <code>*echo.Context</code> runs nowhere else, so moving away means to write each handler again. That is why ours are so thin. The error road has a price as well. When you read a handler, you do not see what the client will get. You must know the desk. For a new colleague, one look at <code>onError</code> has to come first.</p>
<p>A widespread belief is that returning errors makes error handling automatic. It makes the road automatic. What each error means is still a decision, and the function that decides is yours. The standard one of Echo does not know that <code>insufficient funds</code> is a 422, and it would send a 500.</p>
<p>To keep in mind: return the error, never write it in the handler, and let one function with <code>errors.As</code> and <code>echo.StatusCode</code> decide what the client sees.</p>
''', echo=one('echo', 'echo.go: errors go to one desk', {'echo.go': {'echo.PathParam[int64](c, "id")': 'Text from the path, already as a number.', 'return err // the error': 'No status here. The desk decides.', 'c.Bind(&in)': 'Looks at Content-Type to choose how to read.', 'func onError(': 'The desk. Every error of every route ends here.', 'r.Committed': 'A reply that has begun cannot be replaced.', 'errors.As(err, &he)': 'Finds the HTTPError inside other errors too.'}}),
 viz=viz('gsvecho'),
 main=goserve('echomain', {'go.mod': gomod('web', ECHO), 'core.go': CORE, 'echo.go': ECHOGO, 'main.go': ECHOMAIN}, [{'path': '/accounts/1'}, {'path': '/nothing', 'note': 'The error comes from the router, and the reply from our desk.'}], only=['main.go'],
    notes={'main.go': {'GracefulTimeout:': 'How long running requests may take after the signal.', 'BeforeServeFunc:': 'The real http.Server, for all other settings.', 'sc.Start(ctx, e)': 'Returns when ctx has ended and the requests are done.'}}, title='echomain: a server with a clean stop')),
 kw=['Echo', 'echo.Context', 'HTTPErrorHandler', 'NewHTTPError', 'Bind', 'PathParam', 'StartConfig', 'GracefulTimeout', 'WrapMiddleware', 'central error handling'])

K.lesson('v5', 'Echo v4 to v5: what a big version change really means', fill('''
<p>A town renames its streets. The post office publishes a list, and for most letters this is enough. The letters with a street that no longer exists come back at once, and you correct them. The dangerous ones are the letters with a name that still exists and now means another street. They arrive, at the wrong house.</p>
<p>A change from one big version of a library to the next is like this. Most differences are found by the compiler, and they are only work. A few are not found by it, because the old code still compiles and does something else. The picture is a little unfair to the compiler. A post office cannot check every letter in one minute, and the compiler does exactly that.</p>
<h3>Why you will meet both versions</h3>
<p>Echo v5.0.0 was released on 18 January 2026. Before that v4 was the current version for years, so most examples on the internet, most books and most services show v4. The project says that v4 receives bug fixes until the end of 2026 and security fixes until the end of 2027. So there is time to move and also a date at which you should be done.</p>
<p>In Go a new big version has another import path, <code>github.com/labstack/echo/v5</code>. For the compiler v4 and v5 are two different libraries. This has a good side. No update can push you into v5 by accident, and both can live in one program while you move. It has a tiring side too. The path stands in every file that uses Echo.</p>
<h3>What the compiler finds</h3>
<p>The next program is written in the style of v4. Only the path was changed. We build it and read what the compiler says.</p>
[[v4]]
<p>There are four complaints for a program of twenty lines, and each stands for a decision of the authors.</p>
<p>The first one says that <code>Infof</code> does not exist. In v4 the logger was an interface of Echo. In v5 it is the <code>*slog.Logger</code> of the standard library, so you write <code>c.Logger().Info("hello", "name", name)</code>. All that you learned about slog in the last chapter works here.</p>
<p>The second one is about the error handler. The order of the two parameters was swapped. The context comes first now, as in most Go functions. The third one is the change that touches the most lines. <code>echo.Context</code> was an interface and is now a struct, so every handler takes the pointer <code>*echo.Context</code>. A search for <code>echo.Context</code> and a replacement do most of this work. Take care not to put a second star where one is already.</p>
<p>The fourth one is again the logger. An slog logger has no <code>Fatal</code>. You write the error and call <code>os.Exit(1)</code>, or you use <code>StartConfig</code> from the last lesson.</p>
<p>When you ask why an interface became a struct, the reason is growth. If a public interface gets a new method, every type of other people that implements it stops compiling. A struct can get new methods at any time. The price is that you can no longer put your own context type in its place. Code that did this needs another way, for example <code>c.Set</code> and <code>c.Get</code> or the context of the request.</p>
<h3>What the compiler does not find</h3>
<p>Now the letter that arrives at the wrong house. In v4 every error of the router was of the type <code>*echo.HTTPError</code>. So many services have an error handler that asks for exactly this type. In v5 the ready errors such as <code>echo.ErrNotFound</code> have another type inside. The old question still compiles after you have swapped the parameters. It just gets another answer.</p>
[[trap]]
<p>Read the two halves next to each other. With the old style an unknown page gives a 500. Nothing in the program is broken, and still each stranger who tries a wrong address makes your error numbers rise. Somebody gets woken by the alarm from the last chapter. With <code>echo.StatusCode</code> the same request gives a 404.</p>
<p>Follow the unknown page through both functions. The router finds no route and returns <code>echo.ErrNotFound</code>. The old function asks if this is an <code>*echo.HTTPError</code>. In v5 it is a smaller private type that holds only the number 404, so <code>ok</code> is false. The variable <code>code</code> keeps its first value, 500, and this goes out. The new function does not ask for a type. It asks if anything in the error has a method <code>StatusCode</code>, the small type has one, and it says 404.</p>
<p>The second row of each half is a mistake that is older than v5. An error that was wrapped with <code>%w</code> was never found by the type assertion. The new style finds it. The last row is the same in both halves and should be. A full disk is our fault, and 500 is the right answer.</p>
<h3>How to do such a move</h3>
<p>The order matters more than the tools. First write the contract test from the first lesson against the old version, and add requests for unknown pages, wrong methods and broken bodies. These are the cases that nobody thinks about, because no handler of yours is involved. Then change the import path, swap and replace until the compiler is quiet, and run the test. What is red now is the list of streets that changed their meaning.</p>
[[table]]
<p>Read the file <code>API_CHANGES_V5.md</code> in the project once from top to bottom before you begin. It is long, and half an hour with it is shorter than one night with a surprise. And check each middleware from other people. A package that was written for v4 does not fit v5, and it needs a version of its own.</p>
<h3>When you should wait</h3>
<p>If a service will be switched off next summer, leave it on v4, which gets security fixes until the end of 2027. If a middleware that you need has no version for v5 yet, wait or write it yourself when it is small. For a new service there is nothing to think about. Take v5.</p>
<p>It is often said that a program that compiles after an upgrade is upgraded. The compiler checks shapes. It cannot know what your error handler means. The old handler above has the correct shape and gives the wrong answer, and only a test that asks for an unknown page can see it.</p>
<p>To keep in mind: write the tests before the move, let the compiler find the renamed things, and let the contract find the things that kept their name and changed their meaning.</p>
''', v4=svcmod('v4', {'go.mod': gomod('v4', ECHO), 'main.go': V4}, cmds=[['go', 'build', '.']], want_error=True, notes={'main.go': {'func hello(c echo.Context)': 'v5 wants *echo.Context.', 'func(err error, c echo.Context)': 'v5 wants the context first.', 'e.Logger.Fatal(': 'The logger is an slog.Logger now, and that has no Fatal.'}}, title='v4: old code with the new import path'),
 trap=svcmod('trap', {'go.mod': gomod('trap', ECHO), 'main.go': TRAP}, notes={'main.go': {'err.(*echo.HTTPError)': 'Looks only at the outermost error, and only for this one type.', 'code := echo.StatusCode(err)': 'Looks through all wrapped errors for anything with a status.', 'fmt.Errorf("while making tea: %w"': 'An envelope around the error.'}}, title='trap: compiles, and answers 500'),
 table=table(['v4', 'v5', 'Who finds it'], [
    ['func(c echo.Context) error', 'func(c *echo.Context) error', 'The compiler'],
    ['HTTPErrorHandler: (err, c)', '(c, err)', 'The compiler'],
    ['c.Logger().Infof(...)', 'slog: c.Logger().Info(msg, "key", value)', 'The compiler'],
    ['err.(*echo.HTTPError) finds a 404', 'echo.StatusCode(err)', 'Only a test'],
    ['e.Shutdown(ctx) by hand', 'StartConfig with a context', 'The compiler']])),
 kw=['Echo v5', 'Echo v4', 'migration', 'major version', 'import path', 'echo.StatusCode', 'errors.As', 'type assertion', 'breaking changes', 'slog'])

K.lesson('compare', 'Where the four differ, and what speed is worth', fill('''
<p>Four people learn the same recipe from the same book. The cake looks alike on all four tables. Then you ask what they do if the oven is too hot or an egg is missing, and each has another habit. The book did not say anything about it. As a guest you notice such habits only on a bad day.</p>
<p>Our contract is the book. It has nine lines, and all four routers keep them. But clients also send requests that nobody wrote down. They use a wrong method, add a slash at the end, or forget a header. Then the habit of the router decides. Unlike a cook, a router has the same habit every time, so we can simply ask it.</p>
<h3>Eight questions that nobody wrote down</h3>
<p>The program sends eight requests that are not in the contract to all four routers. For each one it prints the status, the body and the headers <code>Allow</code> and <code>Location</code>. Every router stands in front of the same bank, so each difference that you see comes from the web layer.</p>
[[edges]]
<p>Take the DELETE first. The path exists and the method is wrong. The right answer in HTTP is 405 with a list of methods that work. Three of the four give it. Gin says 404 as long as you do not set <code>HandleMethodNotAllowed</code> to true, and a client who reads 404 believes that the address is wrong.</p>
<p>Then the slash at the end. The standard library and chi say that <code>/accounts/1/</code> is another path and answer 404. Gin sends the client to the address without the slash. That is friendly for a person in a browser, but a program may not follow it. Echo gives the last name in a pattern everything that is left, so the id was <code>1/</code>, and our check for a number refused it with 400. If the id had been a text, this slash would have reached the bank. The next request shows the same. <code>/accounts/1/notes</code> is no route of ours, and three routers say 404. In Echo it reached the handler for one account, with the id <code>1/notes</code>, and only the check for a number stopped it. So with Echo, always check the last value of a path.</p>
<p>HEAD is the question of a program that wants only the headers, for example a link checker or some balancers. The standard mux lets GET patterns answer it. The recorder in our test shows the body, and a real server drops it. The other three refuse, with 405 or 404. If a health check of your platform uses HEAD, this difference switches your service off on the day of the move. chi and Echo have a switch for it.</p>
[[head]]
<p>Two small ones follow. The path <code>/accounts/abc</code> gives 404 with chi, because our pattern there allows only digits, and 400 with the others, because their handler complains. And for two slashes at the beginning the standard mux tidies the path and sends the client to the clean address with a 307. The other three do not know such a page.</p>
<p>The last question comes from daily life. When you type <code>curl -d '{...}'</code>, curl labels the body as a form and not as JSON. Three routers do not care, because our code reads JSON from the body without looking at the label. Echo believes the label, reads a form, finds no fields and leaves the struct empty. The client gets the message that an amount is required, although he sent one. Neither side is wrong. Send <code>-H 'Content-Type: application/json'</code>, and in a move from Gin to Echo look at what your clients really send.</p>
<p>None of these habits is a reason to choose or refuse a router. They are a reason to put the ones that your clients use into the contract before you move.</p>
<h3>The race that everybody asks about</h3>
<p>Comparisons of Go frameworks often begin with a chart of requests per second. We make our own. The same request for one account goes through all four, with the bank in memory, so only router, middleware and JSON are measured.</p>
[[bench]]
<p>The second column is the number of runs, the third is the time for one request in nanoseconds. All four are close to a microsecond or below, and a microsecond is a millionth of a second. In our run chi was the slowest with about 1,000 ns. It copies the request once to put its values into the context, and you can see this in the bytes. Repeat the run on your machine, and the order of the first three may change, because their distance is smaller than the noise.</p>
<p>Now the same handler with the real bank from the last lesson. The database runs on the same machine, so this is the best case for it. There is no network between them.</p>
[[db]]
<p>With the bank in memory the request took about 4 microseconds, more than before, because this test makes a new request and a recorder in each round. With PostgreSQL it took about 60. The whole difference between the slowest and the fastest router was about 0.4 microseconds. That is less than one percent of this request, and the query was as short as a query can be.</p>
[[viz]]
<p>Move the time of a query to 1,000 microseconds, which is one millisecond and normal for a database on another machine. The router falls to a tenth of a percent. Then set the queries to 0. Now the router is everything, and in this case speed would matter. Such services exist, for example a small cache or a counter for clicks.</p>
<h3>How to read other people's numbers</h3>
<p>Charts on the web often measure a handler that writes a short text and does nothing else. The result is true and answers a question that you do not have. Before you believe a chart, look for three things. Which versions were measured, did the handler do any real work, and did the author publish the code. Then compare the winner's lead with the time of one of your own queries.</p>
<p>One more number is worth a look, the column with the allocations. Each one is a piece of memory that the garbage collector has to clean up later. Between 5 and 10 pieces per request there is no practical difference. If your own handler makes 500, look there.</p>
<p>The common belief is that a fast framework makes a fast service. A service is slow because of a missing index, a query in a loop or a wait for another service. The trace from the last chapter shows you which. Changing the router for speed is like buying light shoelaces for a long walk with a full backpack.</p>
<p>To keep in mind: compare habits before speed. The habits reach your clients, and the speed difference is lost in the first query.</p>
''', edges=svcmod('edges', dict(FOUR, **{'main.go': EDGES}), only=['main.go'], notes={'main.go': {'for _, k := range []string{"Allow", "Location"}': 'The two headers that explain a 405 and a redirect.', '"application/x-www-form-urlencoded"': 'The label that curl -d puts on every body.'}}, title='edges: eight unwritten questions'),
 head=svcmod('head', {'go.mod': gomod('head', CHI, ECHO), 'main.go': HEAD}, notes={'main.go': {'r.Use(middleware.GetHead)': 'chi: a HEAD without its own route goes to the GET route.', 'AutoHandleHEAD: true': 'Echo: the same as a setting of the router.'}}, title='head: the switch for HEAD'),
 bench=svcmod('bench', dict(FOUR, **{'main.go': STUB, 'contract_test.go': CONTRACT, 'bench_test.go': BENCH}), env=REL, cmds=['go test -run=NONE -bench=. .'], only=['bench_test.go'], notes={'bench_test.go': {'type nullWriter struct': 'Throws the reply away, so that no recorder is measured.', 'for b.Loop()': 'Go chooses how often, until the time is stable.'}}, title='bench: four routers, one request'),
 db=svcmod('dbcost', real_bank(db_test_go=DBCOST), pg=True, pre=SQLC, cmds=['go test -run=NONE -bench=. .'], only=['db_test.go'], notes={'db_test.go': {'{"postgres", pgBank{': 'The adapter comes in the next lesson.', 'h := newChi(c.bank)': 'The same router for both banks.'}}, title='dbcost: memory against PostgreSQL'),
 viz=viz('gsvcost')),
 kw=['benchmark', 'router performance', 'Gin vs Echo vs chi', '405', 'trailing slash', 'HEAD', 'Content-Type', 'HandleMethodNotAllowed', 'AutoHandleHEAD', 'nanoseconds'])

K.lesson('choose', 'Choosing one, and moving without closing the shop', fill('''
<p>A bakery wants to move to the other side of the street. It could close for a month, carry everything over and hope that the new ovens work. The clever owner rents the new shop, puts a table in front and sells the bread there first. The cakes still come from the old side. Each week one thing moves. If the new oven burns the rolls, they come from the old one again tomorrow.</p>
<p>You can move a service like this, because every router is an <code>http.Handler</code>. In programming the method has a name, the <b>strangler pattern</b>, after a kind of fig tree that grows around an old tree until it stands alone. The bakery has one trouble that you do not have. It pays two rents, while two routers in one program cost a few megabytes in the file and nothing else that a guest would notice.</p>
<h3>First the question whether to move at all</h3>
<p>If your service runs well on Gin, stay. The last lesson showed that you gain no speed. A move costs days, and the clients get nothing for it. Good reasons are different ones. The library is no longer maintained. A security problem is not repaired. Your team keeps five services in three styles and wants one. Or half of your handlers fight against the framework.</p>
<p>For a new service the choice is open, and four questions settle it in most cases.</p>
[[table]]
<p>If you still hesitate after the table, begin with the standard library. Moving from there to chi takes minutes, as you saw. A move to Echo or Gin later is not harder than starting with them, as long as the handlers are thin. And ask your colleagues. A router that three of them know already is better than one with a nicer page.</p>
<h3>One route at a time</h3>
<p>The new router stands in front. It has routes for everything that has moved, and one last line gives all other requests to the old router. Here chi stands in front of a Gin engine.</p>
[[move]]
<p>The account was answered by chi, transfers and reports by Gin, and the unknown page by Gin as well. <code>Mount("/", old())</code> is the table in front of the shop. It takes any handler. The path in the request is not changed by it, so the old router sees the same address as before. To move the next route you add one line above. To take it back you delete this line.</p>
[[viz]]
<p>Try the case with a mistake in the last move. The contract test finds it, one line disappears, and the old handler answers again. This is only possible because the old code was not deleted in the same step. Keep it until the new route has run for a week.</p>
<p>Three things need attention while two routers live together. Middleware can run twice, for example two loggers for each request, so move the common pieces to the front first and take them out behind. Rules for a login must exist on both sides, or a door is open for a while. And the metrics by route must keep their names, otherwise your curves break. A line in the contract test for a request without a login is worth more than all care.</p>
<h3>The real bank behind chi</h3>
<p>Until now the four counters stood in front of a bank in memory. The real one from the last two chapters has PostgreSQL, the outbox and the workers. Its method <code>Transfer</code> has another shape, and it returns errors of the database. A small type in between makes it fit. Such a piece is called an <b>adapter</b>, like the plug that you take on a journey.</p>
[[real]]
<p>The first two requests carry the same key. The answers are the same, and the second one has the header <code>Idempotent-Replayed</code>. In the end Asha has 70 rupees, so the money moved once. A transfer to account 99 gives a 404, and 500 rupees give a 422. In the log you find the mail, sent by the worker once. All this is the behaviour of the earlier chapters, and no line of the bank was changed for it.</p>
<p>Look at the function <code>plain</code>. It translates four errors. PostgreSQL reports a missing account as code 23503, a foreign key without its row. It reports too little money as 23514, a broken CHECK. The web layer should know neither of these numbers, so the adapter turns them into <code>ErrNotFound</code> and <code>ErrFunds</code>. Everything unknown passes through unchanged and becomes a 500.</p>
<p>In <code>main</code> one line decides about the router: <code>serve(newChi(...))</code>. Write <code>newStd</code> or <code>newEcho</code> there, and the bank runs behind another counter.</p>
<h3>The limits of the method</h3>
<p>This works inside one program. If the old service is written in another language, the front must be a proxy that sends requests over the network, and then two programs share one database. The method also needs an end. A half finished move is worse than none, because every newcomer must learn two styles. Write a date next to the last line, and delete the old router when nothing passes through it. A counter in the metrics tells you when this is so.</p>
<p>Many believe that a rewrite from scratch is cleaner and quicker than such a slow move. It looks quicker because you see only the routes that you remember. The old code contains a hundred small decisions that somebody made for a reason. When you move one route at a time, you meet them one at a time.</p>
<p>To keep in mind: choose by habits, people and upkeep. Put the new router in front, move one route per step, keep the way back until it is boring, and then finish the job.</p>
[[see]]
''', table=table(['If this is true', 'Then take', 'Because'], [
    ['Few routes, a small team, a long life', 'net/http', 'Nothing to update, and everybody can read it'],
    ['Many routes with different rules, plain handlers', 'chi', 'Groups and nesting, and all handlers stay standard'],
    ['Many JSON handlers, one form for all errors', 'Echo v5', 'Handlers return errors, large box of middleware'],
    ['The team knows Gin, or you need its rules for fields', 'Gin', 'Binding with checks in the tags, many examples']]),
 move=svcmod('move', {'go.mod': gomod('move', GIN, CHI), 'main.go': MOVE}, notes={'main.go': {'func old() http.Handler': 'The old service. Nothing in it is changed.', 'front.Mount("/", old())': 'Everything without a route of its own goes there.'}}, title='move: chi in front, Gin behind'),
 viz=viz('gsvmove'),
 real=goserve('real', real_bank(), [
    {'m': 'POST', 'path': '/transfers', 'h': {'Idempotency-Key': '8f14e45f'}, 'body': '{"from":1,"to":2,"amount":30}'},
    {'m': 'POST', 'path': '/transfers', 'h': {'Idempotency-Key': '8f14e45f'}, 'body': '{"from":1,"to":2,"amount":30}', 'show': ['Idempotent-Replayed'], 'note': 'The same key. The old answer comes back.'},
    {'m': 'POST', 'path': '/transfers', 'h': {'Idempotency-Key': 'c9f0f895'}, 'body': '{"from":1,"to":99,"amount":30}', 'note': 'PostgreSQL said 23503, the adapter said ErrNotFound.'},
    {'m': 'POST', 'path': '/transfers', 'h': {'Idempotency-Key': '45c48cce'}, 'body': '{"from":1,"to":2,"amount":500}'},
    {'path': '/accounts/1'}], pg=True, setup=SQLC, only=['pgbank.go', 'main.go'],
    notes={'pgbank.go': {'type pgBank struct': 'The plug between the real bank and the web layer.', 'func plain(err error) error': 'No code of PostgreSQL gets past this function.'},
           'main.go': {'serve(newChi(pgBank{': 'The only line that knows which router is used.'}}, title='real: PostgreSQL, jobs and chi'),
 see=see('golang', 'go-svc-jobs', 'Background jobs', 'The outbox and the key that this bank still uses.') + see('golang', 'go-grpc', 'gRPC services', 'A counter of another kind for the same kitchen. Optional.') + '<p>The System Design course has a chapter about the design of APIs and one about data migrations, where the slow move is described for whole systems and their tables. You can read them later. Nothing here depends on them.</p>'),
 kw=['choose a router', 'strangler pattern', 'Mount', 'migration', 'adapter', 'chi in front of Gin', 'rollback', 'foreign key 23503', 'check violation 23514'])

K.lesson('levels', 'Practice: exchange the counter', f'''
<p>The ladder shows the subject at four depths. The two tasks run in the browser. In the first you write the helper that puts middleware together, in the second the comparison of a pattern with a path. The lab moves a service of your own.</p>
{ladder('<p>Write a handler with net/http and read a number from the path.</p>',
        '<p>Build the same API with two routers and prove with one test that both keep the promises.</p>',
        '<p>Move a running service from one router to another, route by route, with a way back.</p>',
        '<p>Choose for several teams, write down why, watch the health of the libraries you depend on, and keep the cost of leaving small.</p>')}
{grow('One router, handlers that do everything.', 'A core without HTTP and a contract test.', 'Several services that can change their web layer without fear.')}
{task('chain', 'e', 'A list of middleware', '<p>Complete <code>chain</code>. The first middleware in the list must be the outer one. The program must print <code>id log auth page auth log id</code>.</p>', fmt_go("""
package main

import "fmt"

type handler func()

func mw(name string) func(handler) handler {
    return func(next handler) handler {
        return func() {
            fmt.Print(name, " ")
            next()
            fmt.Print(" ", name)
        }
    }
}

func chain(h handler, list ...func(handler) handler) handler {
    for _, m := range list {
        h = m(h)
    }
    return h
}

func main() {
    page := func() { fmt.Print("page") }
    chain(page, mw("id"), mw("log"), mw("auth"))()
    fmt.Println()
}
"""), fmt_go("""
package main

import "fmt"

type handler func()

func mw(name string) func(handler) handler {
    return func(next handler) handler {
        return func() {
            fmt.Print(name, " ")
            next()
            fmt.Print(" ", name)
        }
    }
}

func chain(h handler, list ...func(handler) handler) handler {
    for i := len(list) - 1; i >= 0; i-- {
        h = list[i](h)
    }
    return h
}

func main() {
    page := func() { fmt.Print("page") }
    chain(page, mw("id"), mw("log"), mw("auth"))()
    fmt.Println()
}
"""), 'id log auth page auth log id\n', 'What is wrapped last is outside. So begin with the end of the list. Echo does the same in its function applyMiddleware.')}
{task('match', 'm', 'A pattern and a path', '<p>Complete <code>match</code>. It returns the values of the names in braces and whether the path fits. The program must print <code>true 7</code>, <code>false </code> and <code>false </code> on three lines.</p>', fmt_go("""
package main

import (
    "fmt"
    "strings"
)

func match(pattern, path string) (map[string]string, bool) {
    a := strings.Split(pattern, "/")
    b := strings.Split(path, "/")
    vals := map[string]string{}
    for i := range a {
        if i < len(b) && strings.HasPrefix(a[i], "{") {
            vals[strings.Trim(a[i], "{}")] = b[i]
        }
    }
    return vals, true
}

func main() {
    for _, path := range []string{"/accounts/7", "/accounts/7/notes", "/reports/7"} {
        vals, ok := match("/accounts/{id}", path)
        fmt.Println(ok, vals["id"])
    }
}
"""), fmt_go("""
package main

import (
    "fmt"
    "strings"
)

func match(pattern, path string) (map[string]string, bool) {
    a := strings.Split(pattern, "/")
    b := strings.Split(path, "/")
    if len(a) != len(b) {
        return nil, false
    }
    vals := map[string]string{}
    for i := range a {
        if strings.HasPrefix(a[i], "{") {
            vals[strings.Trim(a[i], "{}")] = b[i]
        } else if a[i] != b[i] {
            return nil, false
        }
    }
    return vals, true
}

func main() {
    for _, path := range []string{"/accounts/7", "/accounts/7/notes", "/reports/7"} {
        vals, ok := match("/accounts/{id}", path)
        fmt.Println(ok, vals["id"])
    }
}
"""), 'true 7\nfalse \nfalse \n', 'Both must have the same number of parts, and each fixed part must be equal. Reading from a nil map is allowed in Go and gives the empty text.')}
{lab('move your books to chi', '<ol><li>Take the books API from the chapter about tests. Write down eight requests with their answers, among them an unknown page, a wrong method and a broken body.</li><li>Turn the list into a contract test and run it against Gin.</li><li>Put a chi router in front with <code>Mount("/", old)</code>. Run the test. Everything must still be green.</li><li>Move <code>GET /books/{id}</code>. Run the test again.</li><li>Move the rest one by one and commit after each route.</li><li>Look at the answers for the unknown page and the wrong method. Decide which form your clients need, and set <code>NotFound</code> and <code>MethodNotAllowed</code>.</li><li>Delete the last line with the old router, run <code>go mod tidy</code> and look at how many lines leave <code>go.sum</code>.</li></ol>')}
<h3>Assignments</h3>
<ol class="go-assign">
<li><b>Easy.</b> The mux of the standard library answers 404 and 405 in plain text. Write a wrapper <code>jsonErrors(mux)</code> that answers in JSON and keeps the header Allow. A model solution is below.</li>
<li><b>Medium.</b> Run the contract test against the real bank too. Make the function that creates the bank a second list, so that each of the four routers is tested with memory and with PostgreSQL. Each run needs empty tables.</li>
<li><b>Hard.</b> Move the bank with settings, metrics and traces from the last chapter to Echo v5. The names of the metrics and the route labels must stay the same. Write a test that compares the labels before and after.</li>
</ol>
{sol('Show the model solution for the easy task', '<p>The method <code>mux.Handler</code> tells which pattern would get a request. When the pattern is empty, nobody fits, and the handler that comes back is the one that would write the 404 or 405. We let it write into a probe that keeps only the status and the headers, and then we send our own reply.</p>' + svcmod('jsonerr', {'go.mod': gomod('web'), 'core.go': CORE, 'std.go': STD, 'main.go': STUB, 'jsonerr_test.go': JSONERR}, cmds=['go test -v -count=1 .'], only=['jsonerr_test.go'], title='jsonerr: JSON for 404 and 405') + '<p>The list in Allow comes from the mux itself, so it is right even when you add a route later. In a real project the wrapper stands in <code>std.go</code> and not in the test file.</p>')}
''', kw=['beginner', 'expert', 'lab', 'assignments', 'middleware chain', 'pattern matching', 'jsonErrors'])

K.lesson('recap', 'Chapter summary, and the end of the module', f'''
<p>The bank began this module as a few routes in Gin. It got middleware, a database with safe transfers, tests, jobs that survive a crash, and a panel for the night. In this chapter it lost its dependence on one router. Four counters keep the same nine promises, and a small test proves it on each change.</p>
<p>If you take only one habit from the seven chapters, take this order: first the rule in plain Go, then the promise in a test, and the library at the very end.</p>
{recap([
    '<b>Core</b>: an interface without HTTP, and one function that knows which error is which status.',
    '<b>net/http</b>: methods and names in patterns, the most exact one wins, conflicts panic at the start.',
    '<b>chi</b>: standard handlers with Route, Group, With and Mount. Use must come before routes.',
    '<b>Echo</b>: handlers return errors, one error handler replies. Use <code>errors.As</code> and <code>echo.StatusCode</code>.',
    '<b>v4 to v5</b>: the compiler finds new shapes, only a test finds new meanings.',
    '<b>Habits</b>: 405, slash at the end, HEAD and Content-Type differ between routers. The speed hardly matters next to one query.',
    '<b>Moving</b>: the new router in front, one route per step, and a date for the end.'],
    'You have finished Go services. A good next step is to build a small service of your own from the empty folder, with your own contract.')}
''', kw=['summary'])

K.quiz('e', 'What do chi, Echo and Gin routers have in common with the mux of the standard library?', ['All of them are an http.Handler', 'All of them have the same handler form', 'All of them read JSON for you', 'All of them return errors from handlers'], 0, 'The common socket.', 'Each has a method ServeHTTP(w, r). That is why one test can drive all four, and why one can be mounted in another. The form of the handlers differs.')
K.quiz('e', 'How do you read id from GET /accounts/{id} with the standard library?', ['r.PathValue("id")', 'r.URL.Query().Get("id")', 'c.Param("id")', 'mux.Vars(r)["id"]'], 0, 'Since Go 1.22.', 'PathValue is a method of the request. Query reads what stands after the question mark, c.Param is Gin or Echo, and mux.Vars is Gorilla.')
K.quiz('e', 'What does a handler in Echo do when the bank reports an error?', ['It returns the error', 'It writes a 500 and goes on', 'It calls panic', 'It writes the error to the log and returns nil'], 0, 'The desk at the door.', 'The central error handler turns it into a reply. If the handler returned nil, the client would get an empty 200.')
K.quiz('e', 'Where should the rule stand that a transfer needs enough money?', ['In the bank, which knows nothing about HTTP', 'In the middleware', 'In each handler', 'In the pattern of the route'], 0, 'The kitchen.', 'Then every counter and every worker gets the same rule. The handler only translates the answer into a status.')
K.quiz('m', 'The mux has GET /accounts/{id} first and GET /accounts/me second. Who gets GET /accounts/me?', ['/accounts/me, because it is more exact', '/accounts/{id}, because it was registered first', 'Both, one after the other', 'Nobody, the program panics'], 0, 'The order does not matter.', 'The mux compares how exact the patterns are. It panics only when two patterns overlap and neither is more exact.')
K.quiz('m', 'In chi you call Use after the first route. What happens?', ['The program panics at the start', 'The route stays without the middleware and nobody is told', 'The middleware is added to all routes', 'The middleware runs twice'], 0, 'A crash is better than an open door.', 'chi refuses. The silent gap is what Gin does. For a rule that protects a route, the panic is the safer behaviour.')
K.quiz('m', 'You want a guard for one single route in chi. What do you write?', ['r.With(guard).Get(...)', 'r.Use(guard) before all routes', 'r.Mount(guard)', 'guard(r)'], 0, 'One door.', 'With gives an inline router with one more middleware. Use would protect every route of this router, and guard(r) would wrap everything.')
K.quiz('m', 'curl -d with JSON works with the Gin service and gives 422 with the Echo service. Why?', ['curl labels the body as a form, and Bind believes the label', 'Echo cannot read JSON', 'The key is missing', 'Echo refuses requests from curl'], 0, 'Look at Content-Type.', 'Bind chooses the reader by Content-Type. The form has no matching fields, so the struct stays empty and our check complains. Send application/json.')
K.quiz('h', 'After the move to Echo v5 unknown pages give 500 instead of 404, and everything compiled. What is the likely cause?', ['The error handler still asks for the type *echo.HTTPError', 'The router lost its routes', 'v5 has no 404', 'The recover middleware is missing'], 0, 'Same name, new meaning.', 'The ready errors of the router have another type in v5. echo.StatusCode finds the status in all of them, also inside wrapped errors.')
K.quiz('h', 'A router needs 500 ns more than another one. Your request takes 2 ms. How much do you gain by changing?', ['0.025 percent', '2.5 percent', '25 percent', 'Half of the time'], 0, 'Nanoseconds and milliseconds.', '2 ms are 2,000,000 ns. 500 of them are 0.025 percent. One saved query is worth far more.')
K.quiz('h', 'chi stands in front of Gin with Mount("/", old). You find a mistake in a route that moved yesterday. What is the quickest safe step?', ['Delete the line of this route, so that Gin answers again', 'Restore the whole service from last month', 'Move the remaining routes quickly', 'Switch off the contract test'], 0, 'The way back.', 'The old handler is still there and takes over at the next deploy. All other routes stay where they are.')
K.quiz('x', 'Interview: how do you choose a router for a new Go service that should live for ten years?', ['Start from the needs: groups, binding, what the team knows and how well it is maintained. Keep handlers thin and promises in a test, so that the choice can be changed', 'Take the winner of the newest benchmark', 'Write your own router, then nobody can abandon it', 'Hide a framework behind your own interfaces for Router and Context'], 0, 'The choice matters less than the cost of changing it.', 'Speed hardly differs next to a database. A router of your own must be maintained by you. A layer that copies a whole framework costs more than a later move.')
spread(K)

K.calc('e', 'A router needs 800 ns, and a request does 3 queries of 400 microseconds each. How many microseconds does the request take?', '1200.8', 'Turn ns into microseconds.', ['800 ns = 0.8 microseconds.', '3 &times; 400 = 1,200 microseconds.', eq('1,200 + 0.8 = 1,200.8')], check=1200.8)
K.calc('e', 'A contract has 9 requests. You test 4 routers with 2 kinds of bank. How many requests does the test send?', '72', 'Multiply all.', ['4 routers with 2 banks are 8 combinations.', 'Each combination plays all 9 requests.', eq('8 &times; 9 = 72')], check=72)
K.calc('m', 'Router A needs 1,000 ns, router B 600 ns. A request takes 80 microseconds with A. How many percent shorter is it with B?', '0.5', 'First the difference.', ['1,000 - 600 = 400 ns = 0.4 microseconds.', 'Divide by the whole request.', eq('0.4 / 80 = 0.005 = 0.5 percent')], check=0.5)
K.calc('m', 'A service has 24 routes. The team moves 3 routes a week and keeps the old handler of a route for 1 week more. After how many weeks can the old router be deleted?', '9', 'The last route also waits.', ['24 / 3 = 8 weeks until all routes have moved.', 'The last ones stay for 1 more week.', eq('8 + 1 = 9')], check=9)
K.calc('h', 'An endpoint without a database takes 5 microseconds of processor time, of which the router has 1. A new router takes 0.5. How many more requests per second does one processor core handle? (Round to a whole number.)', '22222', 'Requests per second before and after.', ['Before: 1,000,000 / 5 = 200,000.', 'After: 1,000,000 / 4.5 = 222,222.', eq('222,222 - 200,000 = 22,222')], check=22222)
K.calc('h', 'A shop gets 50,000 requests a day. 2 percent have a slash at the end. After a move these get 404, and each client tries 2 more times. How many failed requests appear a day?', '3000', 'Each one fails three times.', ['50,000 &times; 0.02 = 1,000 requests with a slash.', 'Each is sent 1 + 2 = 3 times.', eq('1,000 &times; 3 = 3,000')], check=3000)

K.must('ServeMux', '"GET /accounts/{id}", r.PathValue("id"), "/files/{path...}", "GET /{$}". The most exact pattern wins. GET also takes HEAD. Overlap without a winner panics.')
K.must('Standard middleware', 'func(next http.Handler) http.Handler. Call next.ServeHTTP(w, r), or do not and refuse. Works in net/http and chi, in Echo through echo.WrapMiddleware.')
K.must('chi', 'chi.NewRouter(), Use first, then routes. Route(prefix, fn), Group(fn), With(mw).Get, Mount(prefix, handler), NotFound, MethodNotAllowed.')
K.must('Echo v5', 'func(c *echo.Context) error. echo.PathParam[int64](c, "id"), c.Bind(&v), c.JSON, echo.NewHTTPError(code, text), e.HTTPErrorHandler = func(c, err).')
K.must('Error handler', 'If r.Committed return. errors.As for *echo.HTTPError, echo.StatusCode(err) for all others, 0 means 500. Text of a 500 only into the log.')
K.must('Move', 'Contract test first. New router in front, front.Mount("/", old). One route per deploy. Keep the old handler for a while. Set a date for the end.')

T = K.topic(
    slug='go-chi-echo', topic='go-chi-echo', step=(3, 'Jobs and operation', 'go-s3v', 'Background work that survives a crash, and a service you can look into.', 'Advanced'),
    title='chi and Echo: the same Go service on net/http, chi, Echo v5 and Gin', short='chi and Echo', badge='3.3', minutes=95,
    lead='Build one web layer four times and let a single contract test prove that all four keep the same promises. You learn the patterns of the standard mux, groups in chi, returned errors in Echo v5, the traps of a move from Echo v4, what router speed is really worth, and how to move a running service from one router to another without closing it.',
    desc='Go router comparison tutorial: net/http ServeMux Go 1.22 patterns PathValue, chi Route Group With Mount middleware, Echo v5 handler returns error HTTPErrorHandler StatusCode Bind StartConfig, Echo v4 to v5 migration, Gin vs Echo vs chi benchmark, contract test for APIs, strangler pattern migration, adapter for PostgreSQL',
    summary='One bank behind four routers, one contract test, and a safe way to move from one router to the next.',
    keywords=['chi', 'Echo', 'net/http', 'router comparison', 'Echo v5 migration', 'contract test', 'strangler pattern'],
    recap='<p>Keep the rules free of HTTP and the promises in a test. Then the router is a small choice: the standard library for few routes, chi for groups, Echo or Gin for comfort, and a move is one route at a time.</p>',
    added='2026-12-26')
