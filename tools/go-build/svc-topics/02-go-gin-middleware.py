# Go services 1.2: Gin middleware and auth. Checked against the Gin v1.12.0 source (context.go: Next, Abort,
# AbortWithStatusJSON, IsAborted, Set and GetString, FullPath, ClientIP and SetTrustedProxies in gin.go, recovery.go:
# CustomRecoveryWithWriter), golang-jwt/jwt v5.4.0 (parser_option.go: WithValidMethods, WithIssuer, WithAudience,
# WithExpirationRequired, WithLeeway, errors.go: ErrTokenExpired), gin-contrib/cors v1.7.12 (config.go: 403 for an origin
# that is not allowed, 204 for a preflight by default), golang.org/x/time/rate v0.16.0 (NewLimiter, Allow, Reserve,
# Delay, Cancel), RFC 6750 (WWW-Authenticate for bearer tokens), RFC 9110 (401 and 403), RFC 6585 (429 Too Many
# Requests), the CORS part of the Fetch standard, and the OWASP API Security Top 10 2023 (API1 broken object level
# authorization). Stories: Cloudflare's post of 2025-11-18, GitHub's post of 2018-03-01, GitHub advisory
# GHSA-mh63-6h87-95cp (CVE-2025-30204, 2025-03-21). Every server ran with go run on the build machine.
import base64
import hashlib
import hmac
import json

from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import versus, recap
from pykit import grow
from gakit import setup, lab
from gokit import chapter, task, see
from svckit import goserve, svcmod, SERVE_GO, gomod, fmt_go, story, fill, sol, spread

chapter('go-gin-middleware')
K = Kit()

GIN = 'github.com/gin-gonic/gin v1.12.0'
JWT = 'github.com/golang-jwt/jwt/v5 v5.4.0'
CORS = 'github.com/gin-contrib/cors v1.7.12'
RATE = 'golang.org/x/time v0.16.0'
SECRET = 'dev-only-secret-not-for-production-1234'
ENV = {'GIN_MODE': 'release', 'JWT_SECRET': SECRET}


def b64(d):
    return base64.urlsafe_b64encode(d).rstrip(b'=').decode()


def make_jwt(claims, key=SECRET, alg='HS256'):
    """A token made here in Python, to send tokens the server never issued (expired, wrong key, alg none)."""
    head = b64(json.dumps({'alg': alg, 'typ': 'JWT'}, separators=(',', ':')).encode())
    body = b64(json.dumps(claims, separators=(',', ':')).encode())
    if alg == 'none':
        return f'{head}.{body}.'
    sig = hmac.new(key.encode(), f'{head}.{body}'.encode(), hashlib.sha256).digest()
    return f'{head}.{body}.{b64(sig)}'


BASE_CLAIMS = {'role': 'admin', 'sub': 'asha', 'iss': 'https://auth.example.com', 'aud': ['orders-api']}
EXPIRED = make_jwt(dict(BASE_CLAIMS, iat=1700000000, exp=1700000900))
FORGED = make_jwt(dict(BASE_CLAIMS, iat=1700000000, exp=4102444800), key='a-guess-at-the-secret')
NONE = make_jwt(dict(BASE_CLAIMS, iat=1700000000, exp=4102444800), alg='none')

MW = """
package main

import (
    "crypto/rand"
    "encoding/hex"
    "io"
    "log/slog"
    "net/http"
    "regexp"
    "time"

    "github.com/gin-gonic/gin"
)

const headerID = "X-Request-Id"

var goodID = regexp.MustCompile(`^[A-Za-z0-9-]{8,64}$`)

// RequestID keeps a safe incoming id or makes a new one, stores it in the context and sends it back.
func RequestID() gin.HandlerFunc {
    return func(c *gin.Context) {
        id := c.GetHeader(headerID)
        if !goodID.MatchString(id) {
            b := make([]byte, 8)
            rand.Read(b)
            id = hex.EncodeToString(b)
        }
        c.Set("request_id", id)
        c.Header(headerID, id)
        c.Next()
    }
}

// Logger writes one JSON line per request, after the handlers ran.
func Logger(log *slog.Logger) gin.HandlerFunc {
    return func(c *gin.Context) {
        start := time.Now()
        c.Next()
        log.Info("request",
            "id", c.GetString("request_id"),
            "method", c.Request.Method,
            "route", c.FullPath(),
            "status", c.Writer.Status(),
            "took", time.Since(start).String(),
        )
    }
}

// Recovery turns a panic into a 500 reply and logs it once, with the request id.
func Recovery(log *slog.Logger) gin.HandlerFunc {
    return gin.CustomRecoveryWithWriter(io.Discard, func(c *gin.Context, err any) {
        log.Error("panic", "id", c.GetString("request_id"), "error", err)
        c.AbortWithStatusJSON(http.StatusInternalServerError, gin.H{
            "title":      "Internal Server Error",
            "status":     500,
            "request_id": c.GetString("request_id"),
        })
    })
}
"""

MW_MAIN = """
package main

import (
    "log/slog"
    "net/http"
    "os"

    "github.com/gin-gonic/gin"
)

func main() {
    log := slog.New(slog.NewJSONHandler(os.Stdout, nil))

    r := gin.New()
    r.Use(RequestID(), Logger(log), Recovery(log))

    r.GET("/orders/:id", func(c *gin.Context) {
        c.JSON(http.StatusOK, gin.H{"order": c.Param("id"), "request_id": c.GetString("request_id")})
    })
    r.GET("/boom", func(c *gin.Context) {
        var counts map[string]int
        counts["x"]++ // writing to a nil map panics
    })
    serve(r)
}
"""

AUTH = """
package main

import (
    "crypto/subtle"
    "errors"
    "log"
    "net/http"
    "os"
    "strings"
    "time"

    "github.com/gin-gonic/gin"
    "github.com/golang-jwt/jwt/v5"
)

const (
    issuer   = "https://auth.example.com"
    audience = "orders-api"
)

var secret = []byte(os.Getenv("JWT_SECRET"))

func init() {
    if len(secret) < 32 {
        log.Fatal("JWT_SECRET must be set, at least 32 bytes")
    }
}

type Claims struct {
    Role string `json:"role"`
    jwt.RegisteredClaims
}

// demo users only. Real passwords are stored as Argon2id or bcrypt hashes.
var users = map[string]struct{ pass, role string }{
    "asha": {"asha-pass", "admin"},
    "ravi": {"ravi-pass", "user"},
}

func Login(c *gin.Context) {
    var in struct {
        User string `json:"user" binding:"required"`
        Pass string `json:"pass" binding:"required"`
    }
    if err := c.ShouldBindJSON(&in); err != nil {
        c.JSON(http.StatusBadRequest, gin.H{"error": "user and pass are required"})
        return
    }
    u, ok := users[in.User]
    if !ok || subtle.ConstantTimeCompare([]byte(u.pass), []byte(in.Pass)) != 1 {
        c.JSON(http.StatusUnauthorized, gin.H{"error": "wrong user or password"})
        return
    }
    now := time.Now()
    claims := Claims{Role: u.role, RegisteredClaims: jwt.RegisteredClaims{
        Subject:   in.User,
        Issuer:    issuer,
        Audience:  jwt.ClaimStrings{audience},
        IssuedAt:  jwt.NewNumericDate(now),
        ExpiresAt: jwt.NewNumericDate(now.Add(15 * time.Minute)),
    }}
    tok, err := jwt.NewWithClaims(jwt.SigningMethodHS256, claims).SignedString(secret)
    if err != nil {
        c.AbortWithStatus(http.StatusInternalServerError)
        return
    }
    c.JSON(http.StatusOK, gin.H{"token": tok, "expires_in": 900})
}

var parser = jwt.NewParser(
    jwt.WithValidMethods([]string{jwt.SigningMethodHS256.Alg()}),
    jwt.WithIssuer(issuer),
    jwt.WithAudience(audience),
    jwt.WithExpirationRequired(),
    jwt.WithLeeway(30*time.Second),
)

// Auth checks the bearer token. On success the user and role go into the context.
func Auth() gin.HandlerFunc {
    return func(c *gin.Context) {
        raw, ok := strings.CutPrefix(c.GetHeader("Authorization"), "Bearer ")
        if !ok || len(raw) > 4096 {
            c.Header("WWW-Authenticate", `Bearer realm="orders-api"`)
            c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": "missing bearer token"})
            return
        }
        var cl Claims
        _, err := parser.ParseWithClaims(raw, &cl, func(t *jwt.Token) (any, error) { return secret, nil })
        if err != nil {
            msg := "invalid token"
            if errors.Is(err, jwt.ErrTokenExpired) {
                msg = "token expired"
            }
            c.Header("WWW-Authenticate", `Bearer error="invalid_token"`)
            c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": msg})
            return
        }
        c.Set("user", cl.Subject)
        c.Set("role", cl.Role)
        c.Next()
    }
}

// RequireRole lets the request through only for one role.
func RequireRole(role string) gin.HandlerFunc {
    return func(c *gin.Context) {
        if c.GetString("role") != role {
            c.AbortWithStatusJSON(http.StatusForbidden, gin.H{"error": "needs role " + role})
            return
        }
        c.Next()
    }
}
"""

AUTH_MAIN = """
package main

import (
    "net/http"

    "github.com/gin-gonic/gin"
)

func main() {
    r := gin.New()
    r.Use(gin.Recovery())
    r.POST("/login", Login)

    api := r.Group("/api", Auth())
    {
        api.GET("/me", func(c *gin.Context) {
            c.JSON(http.StatusOK, gin.H{"user": c.GetString("user"), "role": c.GetString("role")})
        })
        api.GET("/users/:owner/orders", func(c *gin.Context) {
            owner := c.Param("owner")
            if owner != c.GetString("user") && c.GetString("role") != "admin" {
                c.AbortWithStatusJSON(http.StatusForbidden, gin.H{"error": "not your orders"})
                return
            }
            c.JSON(http.StatusOK, gin.H{"owner": owner, "orders": []int{7, 9}})
        })
        admin := api.Group("/admin", RequireRole("admin"))
        admin.DELETE("/orders/:id", func(c *gin.Context) { c.Status(http.StatusNoContent) })
    }
    serve(r)
}
"""

CORS_MAIN = """
package main

import (
    "net/http"
    "time"

    "github.com/gin-contrib/cors"
    "github.com/gin-gonic/gin"
)

func main() {
    r := gin.New()
    r.Use(gin.Recovery())
    r.Use(cors.New(cors.Config{
        AllowOrigins:     []string{"https://shop.example.com"},
        AllowMethods:     []string{"GET", "POST", "DELETE"},
        AllowHeaders:     []string{"Authorization", "Content-Type"},
        ExposeHeaders:    []string{"X-Request-Id"},
        AllowCredentials: true,
        MaxAge:           10 * time.Minute,
    }))
    r.GET("/api/cart", func(c *gin.Context) {
        c.JSON(http.StatusOK, gin.H{"items": 2})
    })
    serve(r)
}
"""

LIMIT = """
package main

import (
    "math"
    "net/http"
    "strconv"
    "sync"
    "time"

    "github.com/gin-gonic/gin"
    "golang.org/x/time/rate"
)

type client struct {
    lim  *rate.Limiter
    seen time.Time
}

// limiters holds one token bucket per client IP.
type limiters struct {
    mu sync.Mutex
    m  map[string]*client
    r  rate.Limit
    b  int
}

func (l *limiters) get(ip string) *rate.Limiter {
    l.mu.Lock()
    defer l.mu.Unlock()
    now := time.Now()
    if len(l.m) > 10000 { // forget clients that were quiet for 3 minutes
        for k, v := range l.m {
            if now.Sub(v.seen) > 3*time.Minute {
                delete(l.m, k)
            }
        }
    }
    cl, ok := l.m[ip]
    if !ok {
        cl = &client{lim: rate.NewLimiter(l.r, l.b)}
        l.m[ip] = cl
    }
    cl.seen = now
    return cl.lim
}

// RateLimit allows r requests a second per client, with bursts of up to b.
func RateLimit(r rate.Limit, b int) gin.HandlerFunc {
    l := &limiters{m: map[string]*client{}, r: r, b: b}
    return func(c *gin.Context) {
        lim := l.get(c.ClientIP())
        if !lim.Allow() {
            res := lim.Reserve()
            wait := res.Delay()
            res.Cancel()
            c.Header("Retry-After", strconv.Itoa(int(math.Ceil(wait.Seconds()))))
            c.AbortWithStatusJSON(http.StatusTooManyRequests, gin.H{"error": "too many requests"})
            return
        }
        c.Next()
    }
}
"""

LIMIT_MAIN = """
package main

import (
    "net/http"

    "github.com/gin-gonic/gin"
)

func main() {
    r := gin.New()
    r.Use(gin.Recovery())
    r.SetTrustedProxies(nil) // nothing sits in front of this server, so ClientIP is the real peer address
    r.Use(RateLimit(1, 3))

    r.GET("/api/items", func(c *gin.Context) {
        c.JSON(http.StatusOK, gin.H{"items": []string{"pen", "book"}})
    })
    serve(r)
}
"""

NORETURN = """
package main

import (
    "net/http"

    "github.com/gin-gonic/gin"
)

func salaries(c *gin.Context) {
    if c.GetHeader("X-Role") != "boss" {
        c.AbortWithStatusJSON(http.StatusForbidden, gin.H{"error": "only for the boss"})
        // the return is missing here
    }
    c.JSON(http.StatusOK, gin.H{"asha": 90000, "ravi": 85000})
}

func main() {
    r := gin.New()
    r.GET("/salaries", salaries)
    serve(r)
}
"""

PEEK = """
package main

import (
    "encoding/base64"
    "fmt"
    "strings"

    "github.com/golang-jwt/jwt/v5"
)

func main() {
    key := []byte("dev-only-secret-not-for-production-1234")
    tok, _ := jwt.NewWithClaims(jwt.SigningMethodHS256, jwt.MapClaims{"sub": "ravi", "role": "user"}).SignedString(key)
    parts := strings.Split(tok, ".")
    fmt.Println("the token has", len(parts), "parts")

    // anybody can read it, no key is needed
    head, _ := base64.RawURLEncoding.DecodeString(parts[0])
    body, _ := base64.RawURLEncoding.DecodeString(parts[1])
    fmt.Println("header:", string(head))
    fmt.Println("claims:", string(body))

    // change one word and keep the old signature
    forged := strings.Replace(string(body), "user", "admin", 1)
    parts[1] = base64.RawURLEncoding.EncodeToString([]byte(forged))
    fmt.Println("changed to:", forged)

    give := func(*jwt.Token) (any, error) { return key, nil }
    for _, t := range []string{tok, strings.Join(parts, ".")} {
        _, err := jwt.Parse(t, give, jwt.WithValidMethods([]string{"HS256"}))
        fmt.Println("check:", err)
    }
}
"""

BLIND = """
package main

import (
    "log"
    "net/http"

    "github.com/gin-gonic/gin"
)

func logger(c *gin.Context) {
    c.Next()
    log.Printf("%s %s %d", c.Request.Method, c.Request.URL.Path, c.Writer.Status())
}

func auth(c *gin.Context) {
    if c.GetHeader("Authorization") == "" {
        c.AbortWithStatus(http.StatusUnauthorized)
    }
}

func ok(c *gin.Context) { c.Status(http.StatusOK) }

func main() {
    r := gin.New()
    good := r.Group("/good", logger, auth)
    good.GET("/orders", ok)
    blind := r.Group("/blind", auth, logger)
    blind.GET("/orders", ok)
    serve(r)
}
"""

FAKE_MAIN = '\n'.join(ln for ln in LIMIT_MAIN.split('\n') if 'SetTrustedProxies' not in ln)

BODYTEST = """
package main

import (
    "net/http/httptest"
    "testing"
)

func TestSalariesAreClosed(t *testing.T) {
    rec := httptest.NewRecorder()
    router().ServeHTTP(rec, httptest.NewRequest("GET", "/salaries", nil))
    if rec.Code != 403 {
        t.Errorf("status %d, want 403", rec.Code)
    }
    if got, want := rec.Body.String(), `{"error":"only for the boss"}`; got != want {
        t.Errorf("body %s", got)
    }
}
"""

REL = {'GIN_MODE': 'release'}

K.lesson('onion', 'Middleware: work around the handler', fill('''
<p>To reach an office on the top floor you pass several people. The porter writes your name and the time into a book. One floor up somebody checks your badge. In front of the last door a third person asks whether this badge is good for this room. Then you have your meeting, and on the way out you pass the same people in the opposite order. The porter sees you last and writes down when you left. If the second person had sent you away, the meeting would never have happened, and still the porter would have noted your visit.</p>
<p>These people are <b>middleware</b>. In Gin a middleware is a function that runs before the handler, after it, or both. The meeting is your handler. The way in and the way out matter equally, and this is the part that beginners miss. A log line needs the final status, and the status is known only on the way out. The picture has one flaw. The people in the building are different persons who work at the same time, while middleware functions run one after the other in a single goroutine.</p>
<h3>What it saves you</h3>
<p>Think of twenty handlers. Each should check the login, write a log line and survive a crash. Without middleware each handler begins with the same fifteen lines. On the day when you add a header to all replies, you edit twenty places and forget one. The forgotten one is the interesting one, because it could be the check of the login.</p>
<p>So we pull the common lines out into functions of their own. Now the question is how such a function can do something before and after the handler. It needs a way to say, let the others work now, and come back to me. In Gin that is the call <code>c.Next()</code>. And it needs a way to say, nobody after me shall run. That is <code>c.Abort()</code>, or the more practical <code>c.AbortWithStatusJSON</code>, which writes a reply as well.</p>
<h3>Watch the way in and the way out</h3>
<p>The animation has a chain of five middleware functions and a handler that deletes an order. Play it first with a valid admin token. Then choose a normal user and watch two things: how deep the request gets, and who still works on the way back.</p>
[[viz]]
<p>With the admin token all six boxes opened, and then they closed from the inside to the outside. With the normal user the fifth function said no. The handler stayed closed, but the logger still wrote its line with 403, because it was waiting inside its call to <code>c.Next()</code>. This is why a logger stands outside. It sees everything that happens further in, good or bad.</p>
<h3>A counter and a list</h3>
<p>How does Gin do it. The list of functions of a route is a slice, as you saw when we looked at groups. The Context holds a number called the index, which starts at minus one. <code>Next</code> adds one to it and calls the function at that place, in a loop, until the end of the list is reached. When a middleware calls <code>c.Next()</code> itself, the rest of the list runs inside this call. That is the whole trick, and in the practice lesson you will write it in eight lines.</p>
<p>Two consequences follow. A middleware that does nothing after the handler need not call <code>c.Next()</code> at all, since the loop goes on by itself when the function returns. And <code>c.Abort()</code> is only a number. It sets the index to 63, which lies behind every possible list, so the loop ends. It does not jump out of your function. Go has no way for one function to end the function that called it.</p>
<h3>The missing return</h3>
<p>This last sentence sounds like a detail for experts. See what it does in practice. The handler below shows salaries to the boss only. It checks a role and refuses all others. One line is missing.</p>
[[noreturn]]
<p>Read the reply twice. The status is 403 Forbidden, and the first half of the body says only for the boss. Directly behind it stand the salaries of Asha and Ravi. The refusal was written, then the function simply went on and wrote the secret after it. A test that checks only the status would be green. In a browser the user would see the message and never notice, but anyone who looks at the raw reply gets it all.</p>
<p>So make it one habit with two words: abort, return. In a middleware the damage is of another kind. There the code after the check might store the user or count a payment, although the request was refused. Some teams use a linter for this, a program that searches code for known mistakes. A test that compares the whole body finds it as well.</p>
<h3>Passing notes along the chain</h3>
<p>Middleware often learns something that the handler needs, such as the name of the user. The Context carries a small map for this. <code>c.Set("user", name)</code> puts a note in, and <code>c.GetString("user")</code> reads it. If nobody stored it, you get empty text and no error. This is convenient and a little dangerous, since a spelling mistake in the key looks like an anonymous user. Use constants for the keys. And treat the empty value as not logged in, never as allowed.</p>
[[table]]
<p>To choose between them, ask when your code has to work. Before and after: call <code>c.Next()</code> in the middle. Only before: just return. Refuse: abort with a reply, then return.</p>
<h3>What it costs</h3>
<p>A middleware function costs almost nothing in time, a function call and what you do inside. The real costs are for the reader. Someone who opens a handler cannot see that five other functions take part. If the chain changes data in silence, a mistake takes hours to find. So keep middleware for things that are true for many routes and that have nothing to do with the business: identity, logs, limits, safety. A rule such as an order over 500 needs a second signature belongs into the handler, or better into the code below it, where it can be read and tested.</p>
<p>Many people picture the chain as a line of filters through which a request falls once. The better picture is an onion, or the building from the start. Each layer is passed twice, and whoever stands outside sees more.</p>
<p>To keep in mind: middleware wraps the handler, <code>c.Next()</code> goes one layer deeper and comes back, <code>c.Abort</code> stops the way in and never your own function. So always write <code>return</code> behind it.</p>
[[see]]
''', viz=viz('ginonion'), see=see('golang', 'go-http', 'HTTP servers with net/http', 'Middleware as func(http.Handler) http.Handler in the standard library. Gin keeps a list and an index instead.'),
 noreturn=goserve('noreturn', {'go.mod': gomod('noreturn', GIN), 'serve.go': SERVE_GO, 'main.go': NORETURN}, [
    {'path': '/salaries', 'note': 'Status 403, and yet the salaries are in the body.'}], env=REL, only=['main.go'],
    notes={'main.go': {'c.AbortWithStatusJSON': 'Writes the refusal and moves the index to the end. It does not leave this function.',
                       'c.JSON(http.StatusOK': 'Runs for everybody. The status was already chosen, so only the body grows.'}}, title='noreturn: a refusal that goes on talking'),
 table=table(['Call', 'What happens', 'Typical use'], [
    ['<code>c.Next()</code>', 'Runs the rest of the chain now, then comes back here', 'Logs, metrics, timing, anything that needs the status'],
    ['return without <code>c.Next()</code>', 'Gin goes on with the next function by itself', 'Middleware that only prepares something'],
    ['<code>c.Abort()</code>', 'Moves the index past the end. Functions further in do not run', 'Stop after you wrote a reply yourself'],
    ['<code>c.AbortWithStatusJSON(code, v)</code>', 'Writes the reply and aborts', 'Failed login, rate limits, bad input'],
    ['<code>c.IsAborted()</code>', 'Tells an outer function that somebody stopped the chain', 'Logs and metrics']])),
 kw=['middleware', 'gin.HandlerFunc', 'c.Next', 'c.Abort', 'AbortWithStatusJSON', 'missing return', 'onion', 'IsAborted', 'c.Set'])

K.lesson('basics', 'Request ids, logs and a net for crashes', fill('''
<p>You send a parcel, and it does not arrive. At the post office you say that it was brown and that you brought it on Tuesday. Nobody can help you. Then you find the receipt with a number on it. The clerk types it in and sees each station: accepted at 10:12, sorted at 14:30, and since then lying in the wrong depot. The parcel is the same as before. The number made the difference.</p>
<p>A request in your service is such a parcel. A customer writes that the order failed around noon. At noon there were four thousand requests in the log. A <b>request id</b> is the number on the receipt, a short random text that belongs to exactly one request. It stands in every log line of this request, and the customer sees it in the reply. The comparison fails in one point: the post office needs the number to deliver, while your service works without it and only you suffer on the bad day.</p>
<h3>Three helpers that belong together</h3>
<p>First, <b>RequestID</b> gives the number. If the caller has sent one already, perhaps another service of your company, we keep it, so that the logs of both can be read side by side. But the text comes from outside, and it will be written into our log. Someone could send a line break and a faked entry. So we accept only letters, digits and dashes, from 8 to 64 of them, and make a new id otherwise.</p>
<p>Second, <b>Logger</b> writes one line for each request, on the way out, when the status is known. It writes JSON with the package <code>log/slog</code>, because log programs can search fields much better than sentences. One field deserves attention. We log <code>c.FullPath()</code>, which is the pattern of the route, <code>/orders/:id</code>, and not the path that was sent. Ten thousand orders then count as one route, and you can ask how slow this route is. Raw paths would give you ten thousand groups of one.</p>
<p>Third, <b>Recovery</b>. In Go a serious programming error, such as writing to a map that was never created, causes a <b>panic</b>. It ends the running function, then the one that called it, and so on upwards. The standard server catches a panic in a handler, so the program survives, but it only closes the connection. The client sees a network error and no answer. Our middleware catches it earlier with <code>recover</code>, logs it and sends a proper 500 with the request id.</p>
<h3>Read it in action</h3>
<p>We send five requests: a normal one, one with a good id from outside, one with a dangerous id, one to a handler that panics, and one more to prove that the server is still alive.</p>
[[basics]]
<p>In the first reply the id appears twice, in the header <code>X-Request-Id</code> and in the body. It has 16 characters, because it was made of 8 random bytes and each byte takes two characters in this notation. The second request kept its own id, <code>checkout-7f3a9c21</code>. The third tried to send a quotation mark and a script tag, and it got a fresh id instead.</p>
<p>Now the interesting pair. The handler for <code>/boom</code> writes to a map that does not exist. The client received a 500 with a title and an id, and nothing about maps. In the log you find two lines with this same id. One has the level ERROR and the true reason, <code>assignment to entry in nil map</code>. The other is the ordinary line of the request with status 500. If a customer reads you the id over the telephone, you find both within seconds. The last request was answered as if nothing had happened.</p>
<h3>Why this order</h3>
<p>The line <code>r.Use(RequestID(), Logger(log), Recovery(log))</code> has an order that can be explained step by step. The id must exist before anyone writes a log line, so it comes first. Recovery stands inside the logger. A panic runs outwards through the calls until somebody catches it. If Logger stood inside Recovery, the panic would run through the middle of Logger, and the code after its <code>c.Next()</code> would be skipped. You would have the error without the request line, and your count of failed requests would be too low.</p>
<p>There is something that Recovery cannot do, and it surprises even experienced people. It catches panics only in its own goroutine. If your handler starts a goroutine and that one panics, no middleware is above it. The whole program ends, with all requests in it. A goroutine that you start yourself needs its own <code>recover</code> at the top.</p>
<h3>What to log, and what never</h3>
<p>Log the method, the route, the status, the time and the id. Do not log bodies, passwords, tokens or full card numbers. A log is copied to more places than any database, it is kept for months and many people may read it. Be careful with the query as well, because some clients put secrets there. The default logger of Gin prints the whole path with the query, and this is a good reason to write your own.</p>
<p>The price of logging grows with the traffic. One line of about 200 bytes for each request sounds like nothing. At 1,000 requests a second that is 200 kilobytes a second, and a day has 86,400 seconds, so you store about 17 gigabytes a day. Many teams keep all errors and only a part of the good requests.</p>
[[story]]
<h3>When the caller is another service</h3>
<p>An id helps only if it travels. When your handler calls another service, put the id into the header of that call. The modern form of this idea is called tracing. It uses a standard header named <code>traceparent</code> and records how long each step took. The chapter on operating a service shows it. A plain request id is the first step, and it already solves most questions of a support team.</p>
<p>One wrong belief is that Recovery makes panics harmless. It keeps the server alive, but the work of that request was cut at an unknown place. Perhaps the money was taken and the order was not saved. So treat each panic in the log as a bug to repair today, and use transactions for steps that belong together.</p>
<p>To keep in mind: give each request an id, log one line on the way out with the pattern of the route, and catch panics inside the logger. The client gets the id, and the log gets the reason.</p>
''', basics=goserve('basics', {'go.mod': gomod('basics', GIN), 'serve.go': SERVE_GO, 'mw.go': MW, 'main.go': MW_MAIN}, [
    {'path': '/orders/7', 'note': 'A new id was made and sent back in X-Request-Id.'},
    {'path': '/orders/7', 'h': {'X-Request-Id': 'checkout-7f3a9c21'}, 'note': 'A caller that already has an id keeps it, so the logs of both services line up.'},
    {'path': '/orders/7', 'h': {'X-Request-Id': 'x"><script>'}, 'note': 'An id that does not match the safe pattern is replaced.'},
    {'path': '/boom', 'note': 'The handler panicked. Recovery answered 500 with the id that support needs.'},
    {'path': '/orders/8', 'note': 'The server is still up after the panic.'}],
    only=['mw.go', 'main.go'], notes={'mw.go': {'goodID = regexp.MustCompile': 'Only letters, digits and dashes, 8 to 64 characters.',
                     'rand.Read(b)': '8 random bytes from crypto/rand, written as 16 characters.',
                     'c.Set("request_id", id)': 'A note in the Context, for this request only.',
                     'c.FullPath()': 'The pattern of the route, such as /orders/:id.',
                     'c.Writer.Status()': 'The status that the inner functions wrote. Known only after c.Next() returned.',
                     'CustomRecoveryWithWriter(io.Discard': 'Our own reply and one log line, instead of the long stack that Gin prints.'},
           'main.go': {'r.Use(RequestID(), Logger(log), Recovery(log))': 'Outermost first.',
                       'counts["x"]++': 'A real bug: a write to a nil map panics.'}},
    env=REL, title='basics: request id, JSON log and recovery'),
 story=story('One panic in a proxy, a large part of the web down', '18 November 2025, Cloudflare', '<p>A change of permissions in a database made a query return double rows, and a file of features for the bot detection roughly doubled in size. The software that read it had a limit of 200 features, against about 60 in use, and it panicked when the limit was passed. Visitors saw 5xx errors. The impact began at 11:28 UTC, most of it was over at 14:30 and everything was normal at 17:06.</p><p>A net for crashes keeps one bad request from ending a process. It cannot help when a bad input reaches every request. A limit needs a planned answer, such as keeping the last good file, and an alarm.</p>', 'https://blog.cloudflare.com/18-november-2025-outage/')),
 kw=['request id', 'X-Request-Id', 'slog', 'Logger', 'Recovery', 'panic', 'CustomRecovery', 'c.Set', 'c.FullPath', 'log fields'])

K.lesson('jwt', 'Who are you: signed tokens', fill('''
<p>At a festival you show your ticket and your passport once, at the gate. You get a wristband. For the rest of the day the people at the stages look only at the band. They do not telephone the gate, and they do not ask for your name. The band is hard to copy, it has a colour that shows where you may go, and tomorrow it is worth nothing.</p>
<p>A login works in the same way. Checking a password is slow on purpose and needs the database, so we want to do it once and not for each request. After the login the server hands out a wristband, and the client shows it with each request. The usual form of this band is the <b>JSON Web Token</b>, short JWT. The picture has one weak spot, and it is important. A real band can be cut off at the exit. A token cannot be taken back so easily. It stays valid until its time is over, so the time should be short.</p>
<h3>What is inside a token</h3>
<p>A JWT is three pieces of text with dots between them. The first is a small header that names the method of signing. The second holds the <b>claims</b>, which are statements such as this is ravi, his role is user, valid until 12:15. The third is the <b>signature</b>. The server computes it from the first two pieces and a secret key. Whoever changes a single letter in the claims would need the key to compute the new signature.</p>
<p>The first two pieces look like nonsense, and many people conclude that they are secret. Let us look inside without any key. Then we play a bad guest, turn user into admin and keep the old signature.</p>
[[peek]]
<p>The claims were readable for everybody. They are written in base64, which is an alphabet and no lock. So never put anything into a token that the user may not read. The second half of the output shows what the token is good for. The untouched token passed, <code>nil</code> means no error. The changed one failed with signature is invalid. A token hides nothing and proves who wrote it.</p>
<h3>The checks, in their order</h3>
<p>A good signature is still not enough. The token may be too old, or it may be a real token for another service of the same company. In the animation you can build tokens with single faults and see which check stops them. Try the token that expired 20 seconds ago, too.</p>
[[viz]]
<p>First the method. The header of the token says how it was signed, and the header comes from the stranger. There is even an official method named <code>none</code>, which means no signature at all. If a server believed the header, everyone could write their own tokens. So we state which method we accept. Then the signature, and only then the claims, because before that moment nothing in the token can be believed. The 20 seconds were forgiven, since clocks on two machines never agree exactly. This small allowance is called <b>leeway</b>.</p>
<h3>The middleware</h3>
<p>Now the full program. <code>Login</code> checks the password and signs a token for 15 minutes. <code>Auth</code> is the middleware that reads the header, lets the library check the token and puts the user into the Context. We send good requests and five bad ones.</p>
[[auth]]
<p>Both logins gave a token. The wrong password got 401 with the words wrong user or password. The message does not say which of the two was wrong, otherwise strangers could find out who has an account. The request without a token received 401 too, with a header <code>WWW-Authenticate</code> that tells the client which kind of proof is expected.</p>
<p>With his real token Ravi is known by name and role. After that come the three bad guests. The first token was signed with the right key but ended in November 2023, and the reply says token expired, so that an honest app knows it has to log in again. The second was signed with a guessed key, the third used the method none. Both get only invalid token. A guest who tries things out does not deserve hints.</p>
<p>Look at the parser at the top of the file once more. The options are the security of the whole chapter. Without <code>WithValidMethods</code> the token takes part in choosing its own check. Without <code>WithExpirationRequired</code> a token that has no end would be good for ever, since the library checks the time only when it is there. Without <code>WithAudience</code> a token made for the photo service would open the order service. And the program refuses to start when the secret is shorter than 32 bytes. With an empty key it would happily sign and accept everything.</p>
<h3>What this program leaves out</h3>
<p>The users with their passwords stand in the code. This is only for the example. Real passwords are stored as a slow hash, made with Argon2id or bcrypt, so that a stolen table is of little use. There is a second, finer point. The program answers a little faster for an unknown user than for a known one with a wrong password, because the comparison is skipped. With a slow hash this difference becomes large enough to measure. The remedy is to compute a hash also for unknown users.</p>
[[story]]
<h3>The price of a wristband</h3>
<p>The advantage of a token is that no database is needed to check it. The cost is the other side of the same coin. If you block Ravi at 12:01, his token from 12:00 works until 12:15. This is why access tokens live for minutes. A second token, the <b>refresh token</b>, lives longer, is stored in the database and can be deleted. The client uses it to fetch a new short token. If blocking has to work at once, for example in a bank, use plain sessions in a database or in Redis, and pay one lookup for each request.</p>
<p>The secret is the other cost. With HS256 the same key signs and checks. Each service that can check tokens can also create them. One service alone is fine. With ten services one careless team can forge tokens for all. Then you sign with a private key and give the others only the public key, with a method such as RS256 or EdDSA. In most companies a separate login product issues the tokens, through the standards OAuth 2.0 and OpenID Connect, and your Gin service only checks them with a public key.</p>
<p>A frequent mistake in conversations is the sentence, our tokens are encrypted, so we can put the salary inside. You have seen that five lines of Go read them. The word signed means that nobody can change it. It says nothing about who can read it.</p>
<p>To keep in mind: a token is readable and signed. State the method, demand an end, check for whom it was made, and keep its life short. The middleware turns it into a user in the Context, or into 401.</p>
[[see]]
''', viz=viz('gsvjwt'), see=see('zero-trust', 'zt-jwt', 'JSON Web Tokens', 'How a JWT is built, signed and checked, and the attacks against weak checks. An optional read with more depth.'),
 peek=svcmod('peek', {'go.mod': gomod('peek', JWT), 'main.go': PEEK}, only=['main.go'],
    notes={'main.go': {'SignedString(key)': 'Compute the signature and join the three pieces.',
                       'RawURLEncoding.DecodeString': 'Turn the alphabet back into plain text. No key is involved.',
                       'strings.Replace': 'The bad guest changes his role.',
                       'jwt.Parse(t, give': 'Check the signature with the key. An error of nil means that it fits.'}}, title='peek: read a token, change it, and get caught'),
 auth=goserve('auth', {'go.mod': gomod('auth', GIN, JWT), 'serve.go': SERVE_GO, 'auth.go': AUTH, 'main.go': AUTH_MAIN}, [
    {'m': 'POST', 'path': '/login', 'body': '{"user": "asha", "pass": "asha-pass"}', 'save': {'ADMIN': 'token'}, 'note': 'Asha is an admin. The token is saved as $ADMIN.'},
    {'m': 'POST', 'path': '/login', 'body': '{"user": "ravi", "pass": "ravi-pass"}', 'save': {'USER': 'token'}, 'note': 'Ravi is a normal user, saved as $USER.'},
    {'m': 'POST', 'path': '/login', 'body': '{"user": "ravi", "pass": "guess"}', 'note': 'The same reply for a wrong user and a wrong password.'},
    {'path': '/api/me', 'note': 'No token: 401 and a WWW-Authenticate header, as RFC 6750 asks.'},
    {'path': '/api/me', 'h': {'Authorization': 'Bearer {USER}'}, 'note': 'A valid token. Auth put the user and the role into the Context.'},
    {'path': '/api/me', 'h': {'Authorization': 'Bearer ' + EXPIRED}, 'note': 'A token that expired in November 2023, made with the right key.'},
    {'path': '/api/me', 'h': {'Authorization': 'Bearer ' + FORGED}, 'note': 'Signed with a guessed key. The signature check fails.'},
    {'path': '/api/me', 'h': {'Authorization': 'Bearer ' + NONE}, 'note': 'Method none and no signature. WithValidMethods refuses it.'}],
    only=['auth.go', 'main.go'], notes={'auth.go': {'jwt.RegisteredClaims': 'The standard claims: subject, issuer, audience, expiry and the time of issue.',
                       'subtle.ConstantTimeCompare': 'Compares in a time that does not depend on how many letters are right. Real systems compare password hashes.',
                       'now.Add(15 * time.Minute)': 'A short life limits the damage of a stolen token.',
                       'jwt.WithValidMethods': 'Accept only HS256.',
                       'jwt.WithExpirationRequired()': 'A token without an end is refused.',
                       'len(raw) > 4096': 'Refuse huge headers before looking at them.',
                       'len(secret) < 32': 'Refuse to start without a real secret.',
                       'errors.Is(err, jwt.ErrTokenExpired)': 'The one reason that we tell the client.',
                       'c.Set("role", cl.Role)': 'Later functions read the role from the Context.'}},
    env=ENV, title='auth: login, the Auth middleware and five bad requests'),
 story=story('A header full of dots', '21 March 2025, advisory for golang-jwt', '<p>The library that we use here published the advisory GHSA-mh63-6h87-95cp. It split a token at its dots without a limit. A request with the word Bearer and very many dots made it reserve a large amount of memory, growing with the length of the header. The severity was rated high. The versions 5.2.2 and 4.5.2 repaired it.</p><p>Three habits help against this kind of problem. Keep the library up to date, this page uses v5.4.0. Look at the length of a token before you parse it, as our middleware does. And let <code>http.Server</code> limit the size of all headers, which it does at about one megabyte unless you set <code>MaxHeaderBytes</code> lower.</p>', 'https://github.com/advisories/GHSA-mh63-6h87-95cp')),
 kw=['JWT', 'golang-jwt', 'Bearer token', 'Auth middleware', 'WithValidMethods', 'ErrTokenExpired', 'WWW-Authenticate', 'alg none', 'claims', 'refresh token', 'leeway'])

K.lesson('roles', 'What may you do: roles and owners', fill('''
<p>A hotel card answers two questions. The front desk checked who you are when you arrived. The lock on a door asks something else, whether this card opens this door. All guests are known by name, and still guest 12 cannot walk into room 14. The cleaners can open every room, but not the safe in the office.</p>
<p>The first question is <b>authentication</b>, who are you. The last lesson answered it. The second is <b>authorization</b>, what may you do. A service needs both, and they fail in different ways. Without the first, strangers get in. Without the second, your own customers read each other\u2019s letters. The hotel comparison holds well, except that a door exists only once, while your data can usually be reached through several routes, and each of them needs its lock.</p>
<h3>Two kinds of locks</h3>
<p>The simple lock is the <b>role</b>. Asha is an admin, Ravi is a user, and only admins may delete orders. A role is written in the token, so a middleware can check it without knowing anything about the order. We hang it on a group, and all admin routes are covered.</p>
<p>Now take the route <code>/users/ravi/orders</code>. Ravi may read it, and Asha\u2019s orders at <code>/users/asha/orders</code> he may not. Both are users, or could be. No role helps here. The answer depends on the relation between the person and the thing, on who owns it. This is the <b>owner check</b>. It needs the user from the token and the owner of the data at the same time, so it sits in the handler, or in the query to the database.</p>
<p>Imagine the check is forgotten. Ravi logs in honestly. He sees his own name in the address, replaces it by another one and presses enter. That is all. No tool is needed and nothing looks unusual in the log. This mistake is so common that OWASP, a well known project for security on the web, puts it in first place of its list for APIs of 2023, with the name broken object level authorization.</p>
<h3>Both locks in one program</h3>
<p>We use the same code as before. This time we look at who gets through which door.</p>
[[roles]]
<p>Ravi reads his own orders and gets 200. With the same token he asks for Asha\u2019s orders, and the owner check answers 403, not your orders. The token was perfect, only the door was wrong. The admin reads Ravi\u2019s orders without trouble, because the condition in the handler has a second half for this role. At the admin route Ravi fails at the group already, needs role admin, and Asha gets 204, done and nothing to say.</p>
<p>Notice which part decided. In the second case the code had to look at the path. In the fourth it did not even look at the order number. This difference tells you where a check belongs: a rule that needs no data goes to the group, and a rule that needs data goes to the handler.</p>
<h3>401, 403 or 404</h3>
<p>The two numbers are easy to mix up, because 401 carries the name Unauthorized although it is about who you are. Think of what the client can do next. After 401 it makes sense to log in and to try again. After 403 it does not, since the same person will get the same answer.</p>
[[table]]
<p>The third row needs a word. A 403 for <code>/documents/991</code> tells a stranger that document 991 exists. If that alone is a secret, answer 404 for both cases, not there and not yours. GitHub does this for private repositories. Decide once for each kind of data and stay with it, since a mix gives the secret away again.</p>
<h3>Put the owner into the query</h3>
<p>There is a way to make the forgotten check much harder. Do not read the order by its number and compare afterwards. Ask the database for the order with this number and this owner, as in <code>WHERE id = $1 AND owner_id = $2</code>. If the order belongs to someone else, no row comes back, and the reply is 404 without any special code. Then give the function in the data layer a parameter for the user, so that nobody can call it without one. The compiler now reminds you of the check. The next chapter builds this layer.</p>
<h3>How fine should the rules be</h3>
<p>Start with few roles. Each new role multiplies the cases that you have to think about. When people ask for exceptions, roles named after jobs turn into a jungle such as admin without billing. Then it is better to give roles a list of permissions, <code>orders:delete</code> or <code>orders:read</code>, and to check the permission in the code. The mapping can change without a new release.</p>
<p>Remember also that a role in a token is a copy from the time of the login. If Asha loses her admin rights at noon, her token still says admin for some minutes. For most actions that is acceptable. For dangerous ones, such as paying out money, read the role from the database at that moment.</p>
<p>Test the locks as carefully as the features. For each route write down which kinds of people exist, no login, wrong role, right role but other owner, owner, admin, and what each should get. This table becomes a table test. Most teams test only the last two rows, and the holes are in the first three.</p>
<p>A common belief is that a hidden button protects a function. The web page does not show delete to Ravi, so he cannot delete. But the page is only one client. Anyone can send the request with curl. The page may hide the button to be friendly. The server has to refuse.</p>
<p>To keep in mind: 401 asks who you are, 403 says not for you. Roles hang on groups, owner checks sit where the data is, and the best place for them is the query itself.</p>
[[see]]
''', roles=goserve('roles', {'go.mod': gomod('roles', GIN, JWT), 'serve.go': SERVE_GO, 'auth.go': AUTH, 'main.go': AUTH_MAIN}, [
    {'m': 'POST', 'path': '/login', 'body': '{"user": "asha", "pass": "asha-pass"}', 'save': {'ADMIN': 'token'}},
    {'m': 'POST', 'path': '/login', 'body': '{"user": "ravi", "pass": "ravi-pass"}', 'save': {'USER': 'token'}},
    {'path': '/api/users/ravi/orders', 'h': {'Authorization': 'Bearer {USER}'}, 'note': 'Ravi reads his own orders.'},
    {'path': '/api/users/asha/orders', 'h': {'Authorization': 'Bearer {USER}'}, 'note': 'The owner check stops Ravi from reading the orders of Asha.'},
    {'path': '/api/users/ravi/orders', 'h': {'Authorization': 'Bearer {ADMIN}'}, 'note': 'An admin may read the orders of anyone.'},
    {'m': 'DELETE', 'path': '/api/admin/orders/7', 'h': {'Authorization': 'Bearer {USER}'}, 'note': 'RequireRole("admin") on the group: 403.'},
    {'m': 'DELETE', 'path': '/api/admin/orders/7', 'h': {'Authorization': 'Bearer {ADMIN}'}, 'note': 'Allowed: 204 No Content.'}],
    only=['main.go'], notes={'main.go': {'r.Group("/api", Auth())': 'Every route under /api needs a valid token. /login stays outside.',
                       'owner != c.GetString("user")': 'The owner check: the name in the path must be the caller, unless the caller is an admin.',
                       'RequireRole("admin")': 'A group inside the group adds one more guard. Its code is in auth.go of the last lesson.'}},
    env=ENV, title='roles: 401, 403, RequireRole and the owner check'),
 table=table(['Status', 'Meaning', 'Example'], [
    ['401 Unauthorized', 'We do not know who you are', 'No token, expired token, bad signature'],
    ['403 Forbidden', 'We know you, and you may not do this', 'Role user on an admin route, orders of someone else'],
    ['404 Not Found in place of 403', 'We do not even say that it exists', 'Private documents, when the number alone is a secret']]),
 see=see('python', 'py-api-security', 'API security in Python', 'The same ideas in FastAPI: scopes, owner checks and the OWASP API list. Optional.')),
 kw=['authorization', 'roles', 'RequireRole', 'owner check', 'BOLA', '401 vs 403', 'OWASP API', 'permissions'])

K.lesson('cors', 'CORS: a rule for browsers', fill('''
<p>Your child may visit the neighbours, but only those who have told you that children are welcome. You keep that list, and you check it before the child goes out. The neighbours only say what they allow. They do not stand at your door and hold the child back. And a grown up who walks past pays no attention to the list at all.</p>
<p>In this picture you are the <b>browser</b>, the child is a script on a web page, and the neighbours are servers. The rule at home is called the <b>same origin policy</b>. An <b>origin</b> is the combination of scheme, host and port, such as <code>https://shop.example.com</code>. A script may freely read replies from its own origin. For any other origin the server has to agree. The way in which a server says so is called <b>CORS</b>, cross origin resource sharing. The grown up who walks past is <code>curl</code>, or any program that is not a browser.</p>
<h3>Why browsers are so strict</h3>
<p>You are logged in at your bank in one tab. In another tab you open a page with cat pictures. Your browser holds the cookie of the bank and attaches it to every request to the bank, no matter which page causes it. Without the rule, a script among the cats could ask the bank for your balance and read the reply, with your login. The script does not know your password and does not need it. So the browser lets a script send some simple requests elsewhere, but it does not let the script read the reply, unless the other server allows this origin.</p>
<p>Now you build a shop. The page comes from <code>shop.example.com</code> and the API lives at <code>api.example.com</code>. Both belong to you, but for the browser they are two origins. The page asks for the cart and the console shows a red message about a CORS policy. Nothing is broken. Your API has simply not yet said that the shop is welcome.</p>
<h3>Asking first</h3>
<p>A plain GET can be caused by any image or link, so the browser sends it at once and only guards the reply. A DELETE is different. Once it is sent, the harm is done, whether anybody reads the reply or not. So for each request that a simple link could not make, the browser asks first. It sends an <code>OPTIONS</code> request with two questions in its headers: may I use this method, and may I send these headers. This is the <b>preflight</b>. JSON bodies and the Authorization header also need one, so nearly every call of a modern page is preceded by a question.</p>
[[viz]]
<p>Look at who made the decision. For PATCH the server answered 204, a success, with its list. The browser compared the list with its plan, found no PATCH and stopped. For <code>curl</code> there was no list, no question and no stop. The next program shows the same with real headers.</p>
[[cors]]
<p>The first reply carries <code>Access-Control-Allow-Origin</code> with the exact name of the shop. That line opens the door for the script. Beside it stands <code>Vary: Origin</code>, which tells caches that the reply depends on who asks. Without it a cache could hand the permission of one site to another.</p>
<p>The second request is the preflight. The answer 204 has no body, only the lists of methods and headers, and <code>Access-Control-Max-Age: 600</code>. For 600 seconds the browser remembers the answer and does not ask again. Without this line it would keep the answer only for a few seconds, and nearly every click would cost two trips to the server.</p>
<p>The third request came from an unknown origin and got 403. That is a choice of this package. The standard only demands that the permission is missing. The last request had no Origin header, and it was served in full. Let this one sink in. Everything that you call protection in CORS vanishes as soon as the caller is not a browser.</p>
<h3>Settings that are easy to get wrong</h3>
<p>The quickest way to silence the red message is to allow all origins. For a public API without any login, for example a list of bus stops, that is right. For an API with cookies it is a hole, because then the page with the cats is allowed again. Browsers refuse the combination of the star and credentials. So some people write code that repeats whatever origin the request names, and that is exactly the hole with a nicer face. List the origins, one by one, from your configuration.</p>
<p>Compare names completely. A check such as ends with <code>example.com</code> also accepts <code>evilexample.com</code>, which anybody can register. And do not forget the small differences. <code>http</code> and <code>https</code> are two origins, and so are the ports 3000 and 8080 on your laptop.</p>
[[note]]
<h3>Where it stands in the chain</h3>
<p>A preflight carries no token. The browser asks on behalf of the page and leaves out all credentials. If your Auth middleware stands before CORS, it answers the question with 401, the browser takes that for a no, and the real request is never sent. In the log you see only failed OPTIONS requests, which looks like an attack and is only a wrong order. So CORS comes before Auth.</p>
<p>The preflight also has a price: one more trip to the server for the first call of each address. On a phone with a delay of 200 milliseconds a user can feel it. The clean way to avoid it is to serve the page and the API from one origin. A proxy in front sends <code>/api</code> to your Go service and everything else to the files of the page. Then there is no cross origin request, no preflight and no CORS configuration at all. If you can choose, choose this.</p>
<p>The most common wrong belief is that a strict CORS list keeps strangers away from the API. It keeps foreign web pages from using the browsers of your users. Strangers with a script are kept away by the login, by owner checks and by limits.</p>
<p>To keep in mind: the server names origins, methods and headers, and the browser enforces the list. Name origins exactly, put CORS before Auth, and never count it as access control.</p>
''', viz=viz('gsvcors'), cors=goserve('cors', {'go.mod': gomod('corsdemo', GIN, CORS), 'serve.go': SERVE_GO, 'main.go': CORS_MAIN}, [
    {'path': '/api/cart', 'h': {'Origin': 'https://shop.example.com'}, 'note': 'An allowed origin: the browser lets the script read this reply.'},
    {'m': 'OPTIONS', 'path': '/api/cart', 'h': {'Origin': 'https://shop.example.com', 'Access-Control-Request-Method': 'DELETE', 'Access-Control-Request-Headers': 'authorization'}, 'note': 'A preflight. 204 with the allowed methods and headers.'},
    {'path': '/api/cart', 'h': {'Origin': 'https://evil.example.net'}, 'note': 'An origin that is not on the list: this middleware answers 403.'},
    {'path': '/api/cart', 'note': 'No Origin header, like curl or another server. No CORS check at all.'}],
    only=['main.go'], notes={'main.go': {'AllowOrigins:': 'Exact origins, scheme and host.',
                       'AllowCredentials: true': 'Cookies may be sent from the browser. Only with exact origins.',
                       'ExposeHeaders:': 'Response headers that scripts may read.',
                       'MaxAge:': 'How long the browser may remember the answer to a preflight.'}},
    env=REL, title='cors: an allowed origin, a preflight and a refused origin'),
 note=note('<code>AllowAllOrigins: true</code> is fine only for public data without a login. As soon as cookies are involved, use an explicit list of origins and load it from the configuration.', 'warn')),
 kw=['CORS', 'preflight', 'OPTIONS', 'gin-contrib/cors', 'AllowOrigins', 'AllowCredentials', 'same origin policy', 'Vary'])

K.lesson('limit', 'Rate limits: a bucket of tokens', fill('''
<p>A small museum gives each school class a box with ten tickets for the lift. Every minute the guard puts one more ticket into the box, but never more than ten. A class that arrives fresh may ride ten times in a row. After that it gets one ride a minute. If the class spends half an hour at the paintings, the box is full again. Nobody has to count or to argue, and the lift is there for the other classes too.</p>
<p>A server needs this for the same reason. One client with a bug in a loop, or somebody who tries passwords, can take up all your capacity. A <b>rate limit</b> sets how many requests one client may send in a time. The box with the tickets is an algorithm with the name <b>token bucket</b>. The one difference is that no guard walks around. The program works out how many tokens have come in since the last visit, at the moment when somebody asks.</p>
<h3>Why not simply count per minute</h3>
<p>The first idea is a counter: at most 60 requests a minute, back to zero at each full minute. A clever client sends 60 at 11:59:59 and 60 more at 12:00:00. That makes 120 requests within one second, and the rule was never broken. The bucket has no such edge, because tokens come back evenly.</p>
<p>It has two settings. The rate <code>r</code> is how many tokens come in each second, and this is what a client may use in the long run. The size <code>b</code>, called <b>burst</b>, is how many may be used at once after a pause. Real people come in bursts. A page that opens sends eight requests in a moment and then nothing while somebody reads. With a burst of 1 seven of these would fail for no good reason.</p>
[[viz]]
<p>With the settings from the start, three requests at second 0 were allowed and the fourth was refused, because the bucket was empty. After 0.2 seconds only 0.4 of a token had come back, and a part of a token buys nothing. Change the list of times to a steady rhythm below the rate, and no request is ever refused.</p>
<h3>One bucket for each client</h3>
<p>The package <code>golang.org/x/time/rate</code>, written by the Go team, contains the bucket. What we add is a map with one bucket for each client. As name of the client we take the network address. A refused request gets the status 429, too many requests, with the header <code>Retry-After</code>, which says in how many seconds it is worth trying again.</p>
[[limit]]
<p>The first three requests used the burst. The fourth was refused with <code>Retry-After: 1</code>. Then our client waited 1.1 seconds, one token came back, and the fifth request passed. The sixth is worth a closer look. It pretends to come from another address, with the header <code>X-Forwarded-For</code>. It was refused all the same, and the reason is one line in <code>main</code>.</p>
<h3>Whom do you believe</h3>
<p>In production your service usually stands behind a load balancer. Then every connection comes from the balancer, and all users would share one address. So the balancer writes the address of the real client into the header <code>X-Forwarded-For</code>. That is useful, and it is only text. Anyone can write such a header. Gin therefore asks which senders you trust. The call <code>SetTrustedProxies(nil)</code> says nobody, and Gin uses the address of the connection itself.</p>
<p>Here is the same program without this line. Until you say otherwise, Gin trusts every sender, and prints a warning about it in debug mode.</p>
[[fake]]
<p>The fourth request was refused as before. Then the client simply invented the address 203.0.113.1 and got a fresh, full bucket, and another one with 203.0.113.2. With a new number each time the limit does not exist any more. So the line is part of the limit. Without a proxy pass <code>nil</code>. Behind a balancer pass the network of the balancer, for example <code>[]string{"10.0.0.0/8"}</code>, and nothing else. The same address appears in your log and in rules for blocked addresses, so the mistake spoils more than the limit.</p>
<h3>Under the surface</h3>
<p>The library stores two numbers for each bucket: how many tokens there were, and when that was. When a request arrives, it multiplies the time that has passed by the rate, adds the result, cuts it at the size of the bucket and takes one off. No background job runs. A million sleeping buckets cost memory and no processor time.</p>
<p>The memory is the part that you must watch. An attacker can come from very many addresses, and each creates an entry. Our map forgets clients that were quiet for three minutes once it holds more than 10,000. That is simple and good enough to learn from. Note that it walks through the whole map while it holds the lock, so for a very large service you would use an expiring cache.</p>
<p>Addresses are also a rough name for a person. A whole school can share one address, and a phone changes its own. After the login use the user as the name, and keep the address for the routes before it. For the login itself add a second, strict limit by account name, otherwise somebody can try passwords for one account from a thousand addresses.</p>
<h3>Several copies, and real floods</h3>
<p>The map lives in one process. With four copies of the service behind a balancer, a client can use up to four times the limit. Often that does not matter, since the aim is to keep one client from doing harm. When it must be exact, for example because customers pay by the number of calls, all copies need a common count, usually in Redis, or the gateway in front counts. System Design has a full chapter about rate limiters across many machines, which you can read if you want to build one.</p>
[[story]]
<p>A wrong idea is that the limit should be as low as possible to be safe. Too low a limit hits your best customers first, because they use the service most. Begin by logging who would have been refused, look at the numbers for a week, and then set the limit well above normal use.</p>
<p>To keep in mind: a bucket allows short bursts of b and r a second in the long run. Answer 429 with <code>Retry-After</code>, say exactly which proxies you trust, and clean up old buckets.</p>
''', viz=viz('ginbucket'), limit=goserve('limit', {'go.mod': gomod('limit', GIN, RATE), 'serve.go': SERVE_GO, 'limit.go': LIMIT, 'main.go': LIMIT_MAIN}, [
    {'path': '/api/items', 'note': 'Token 1 of the burst of 3.'},
    {'path': '/api/items'},
    {'path': '/api/items'},
    {'path': '/api/items', 'note': 'The bucket is empty: 429 and Retry-After: 1.'},
    {'sleep': 1.1},
    {'path': '/api/items', 'note': 'After a little over a second, one token came back.'},
    {'path': '/api/items', 'h': {'X-Forwarded-For': '203.0.113.9'}, 'note': 'A made up address does not help, because no proxy is trusted.'}],
    only=['limit.go', 'main.go'], notes={'limit.go': {'rate.NewLimiter(l.r, l.b)': 'A bucket of size b, filled with r tokens a second.',
                        'lim.Allow()': 'Take one token now, or say that there is none.',
                        'res.Delay()': 'How long until a token is back. Cancel gives the reservation back.',
                        'len(l.m) > 10000': 'Forget quiet clients, or the map grows for ever.',
                        'c.ClientIP()': 'The address of the client, from headers only when the sender is trusted.'},
           'main.go': {'r.SetTrustedProxies(nil)': 'Trust no proxy headers.',
                       'RateLimit(1, 3)': '1 request a second for each client, bursts of 3.'}},
    env=REL, title='limit: a token bucket for each client address'),
 fake=goserve('fake', {'go.mod': gomod('fake', GIN, RATE), 'serve.go': SERVE_GO, 'limit.go': LIMIT, 'main.go': FAKE_MAIN}, [
    {'path': '/api/items'}, {'path': '/api/items'}, {'path': '/api/items'},
    {'path': '/api/items', 'note': 'The honest fourth request is refused.'},
    {'path': '/api/items', 'h': {'X-Forwarded-For': '203.0.113.1'}, 'note': 'An invented address, and the limit is gone.'},
    {'path': '/api/items', 'h': {'X-Forwarded-For': '203.0.113.2'}, 'note': 'And again.'}],
    only=['main.go'], env=REL, title='fake: the same limit, with every sender trusted'),
 story=story('A flood that no middleware could stop', '28 February 2018, GitHub', '<p>GitHub was hit by a flood of network traffic with a peak of 1.35 terabits and 126.9 million packets a second. The site was unreachable from 17:21 to 17:26 UTC and partly until 17:30. The engineers sent their traffic through the network of Akamai, which filtered the flood at its border.</p><p>This shows the limit of our limiter. It protects against one client that asks too often. A flood of this size fills the cable before a single line of Go runs, so it has to be stopped in front, by the network or a content delivery network. Real systems use both.</p>', 'https://github.blog/news-insights/company-news/ddos-incident-report/')),
 kw=['rate limit', 'token bucket', 'x/time/rate', 'burst', '429', 'Retry-After', 'ClientIP', 'SetTrustedProxies', 'X-Forwarded-For'])

K.lesson('order', 'The order of the chain is a decision', fill('''
<p>At an airport the baggage scale comes before the security check, and the security check comes before the gate. Imagine the opposite. You would show your boarding pass at the gate, walk to the plane, and there somebody would find that your bag is too heavy. Each station does its work well. Only the order is foolish.</p>
<p>In this chapter you built six stations. Every one of them is correct when it stands alone. This lesson is about the order, because in real services more trouble comes from a wrong order than from wrong code. An airport is planned once and then fixed in concrete. Your chain is one line of text, and any colleague can change it on a Friday without seeing what it breaks.</p>
<h3>A server that goes blind</h3>
<p>The smallest example has two functions, a logger and a login check. The program below registers them twice, once in the right order and once swapped. We send each group a request without a login. Both should answer 401.</p>
[[blind]]
<p>For the client nothing differs, 401 both times. Now read the log. There is one line, and it belongs to the good group. The request to the blind group left no trace. The login check refused it, the chain was aborted, and the logger further in was never called.</p>
<p>In quiet times nobody notices. Then somebody tries ten thousand passwords in a night, and your log says that it was a peaceful night. Or a change breaks the login for all customers, the telephone rings, and the dashboard shows no errors, only a strange silence. This is why the first rule is so firm: what observes stands outside.</p>
<h3>Three questions that give the order</h3>
<p>You do not need to learn a list by heart. Ask three questions about each function, and its place follows.</p>
<p>The first question is, must it see every request, also the refused ones. If yes, it stands far outside. This is true for the request id, for logs, for counters and for Recovery. Among these the id comes first, since the others want to write it down, and Recovery comes last, so that a panic is already a 500 when the logger looks.</p>
<p>The second question is, does it work without knowing the user. CORS and the limit by address do. Such functions stand before the login. For CORS it is even a must, as you saw, because a preflight carries no token.</p>
<p>The third question is, how much work does it save the others. A look into a small map takes well under a microsecond. A check of a signature takes some microseconds, a password hash is made to take many milliseconds, and a question to the database lies between them. When several checks are possible, let the cheap one go first. A flood is then turned away before it can cause expensive work.</p>
[[table]]
<p>Go through the table with a request in mind that has a wrong token. It gets an id, the logger starts its clock, CORS finds nothing to complain about, one token leaves the bucket, and then Auth says 401. On the way back the logger writes its line. Rows six and seven hang on groups and not on the whole engine, so that <code>/login</code> and <code>/healthz</code> stay open. Row eight is not a middleware at all.</p>
<h3>Cases where the usual order is wrong</h3>
<p>The table is a good start and no law. If you want to limit by user, that limiter has to stand behind Auth, because the user is unknown before. Then many services have two limiters, a generous one by address in front and an exact one by user behind the login.</p>
<p>Should the limiter come before or after CORS. If it comes before and refuses a request, the reply 429 has no CORS headers. The page then cannot read the status and shows a vague network error. So CORS first is friendlier. The health check should not be limited at all, otherwise your balancer may be told 429 in a busy moment and take the server away just then.</p>
<h3>How to keep it in order</h3>
<p>Build the chain in one function and in one place, with a comment for each line that says why it stands there. Next year somebody will want to move a line, and the comment is the only thing that can stop it. Then write tests for the promises and not for the order itself: a refused request leaves a log line, a preflight without a token gets 204, a panic gives 500 with an id, a request without a token never reaches the handler. The testing chapter shows the tools.</p>
<p>A long chain has a cost as well. When something odd happens, each function is a suspect. If a middleware has no clear reason, take it out. Things such as compression or the limit of the body size may be better placed in the proxy in front, where they work for all your services at once.</p>
[[scene]]
<p>A tempting belief is that order matters only for security. It decides what you can see, what a flood costs and which error a customer reads. It is part of the design, and it deserves five minutes in every review.</p>
<p>To keep in mind: observers outside, cheap checks next, then the login, then roles on groups, and owner checks in the handler. If you change the order, name the promise that you are changing.</p>
''', blind=goserve('blind', {'go.mod': gomod('blind', GIN), 'serve.go': SERVE_GO, 'main.go': BLIND}, [
    {'path': '/good/orders', 'note': 'Logger outside, login check inside.'}, {'path': '/blind/orders', 'note': 'The same reply. Look for it in the log.'}],
    only=['main.go'], env=REL, notes={'main.go': {'"/good", logger, auth': 'The logger waits in c.Next() while auth refuses.',
                                      '"/blind", auth, logger': 'auth aborts, and logger is never called.'}}, title='blind: one swap, and refused requests vanish from the log'),
 table=table(['Position', 'Middleware', 'Why there'], [
    ['1', 'RequestID', 'Every later log line and reply carries the id'],
    ['2', 'Logger and metrics', 'They see the final status of every request, also of refused ones'],
    ['3', 'Recovery', 'Inside Logger, so a panic still gets its line with status 500'],
    ['4', 'CORS', 'A preflight carries no token, so it must be answered before Auth'],
    ['5', 'Rate limit by address', 'Cheap, and it protects the expensive checks behind it'],
    ['6', 'Auth (on the /api group)', 'Public routes such as /login and /healthz stay outside'],
    ['7', 'RequireRole (on the /admin group)', 'Only where a role is needed'],
    ['8', 'Owner check (in the handler)', 'Needs the data and the caller together']]),
 scene=scene('401 everywhere after a release (a made up case)', '<p>After a release the customers of a shop are logged out again and again, but the dashboard shows no failed requests. The team finds that a tidy up moved Logger behind Auth. They move it back, and now the log shows thousands of lines with 401 and token expired, all from two new servers. The clocks of these two run several minutes ahead, so fresh tokens look old to them. The repair is a time service on the servers. The search took an hour, and fifty minutes of it were spent without a log.</p>')),
 kw=['middleware order', 'logger outside', 'CORS before auth', 'rate limit', 'group middleware', 'clock skew'])

K.lesson('levels', 'Practice: from one function to a safe chain', f'''
<p>The ladder shows how the same subject looks at four depths. The first task afterwards asks you to write the heart of Gin yourself, the function that runs a chain. The second lets you build the token bucket by hand. Then comes a lab that puts all six functions around your books API.</p>
{ladder('<p>Write a middleware with c.Next(), attach it with r.Use, and stop a request with AbortWithStatusJSON and return.</p>',
        '<p>Add request ids, JSON logs and recovery. Check tokens with strict parser options. Use 401 and 403 correctly with roles and owner checks.</p>',
        '<p>Configure CORS with exact origins, limit each client with trusted proxies set, and order the chain on purpose. Know when to sign with a public and private key.</p>',
        '<p>Move the login to an identity provider with OAuth 2.0 and OIDC, change keys without an outage, limit rates across many machines, and prove each protection with tests and alarms.</p>')}
{grow('One middleware.', 'A secure chain for one service.', 'Login and limits across many services.')}
{task('chain', 'e', 'Run a chain by index', '<p>Gin runs a chain with an index. Complete <code>next</code> so the program prints <code>in A, in B, handler, out B, out A</code> on one line with commas, exactly as the want box shows.</p>', fmt_go("""
package main

import (
    "fmt"
    "strings"
)

type ctx struct {
    chain []func(*ctx)
    index int
    log   []string
}

func (c *ctx) next() {
}

func mw(name string) func(*ctx) {
    return func(c *ctx) {
        c.log = append(c.log, "in "+name)
        c.next()
        c.log = append(c.log, "out "+name)
    }
}

func main() {
    c := &ctx{index: -1}
    c.chain = []func(*ctx){mw("A"), mw("B"), func(c *ctx) { c.log = append(c.log, "handler") }}
    c.next()
    fmt.Println(strings.Join(c.log, ", "))
}
"""), fmt_go("""
package main

import (
    "fmt"
    "strings"
)

type ctx struct {
    chain []func(*ctx)
    index int
    log   []string
}

func (c *ctx) next() {
    c.index++
    for c.index < len(c.chain) {
        c.chain[c.index](c)
        c.index++
    }
}

func mw(name string) func(*ctx) {
    return func(c *ctx) {
        c.log = append(c.log, "in "+name)
        c.next()
        c.log = append(c.log, "out "+name)
    }
}

func main() {
    c := &ctx{index: -1}
    c.chain = []func(*ctx){mw("A"), mw("B"), func(c *ctx) { c.log = append(c.log, "handler") }}
    c.next()
    fmt.Println(strings.Join(c.log, ", "))
}
"""), 'in A, in B, handler, out B, out A\n', 'Move the index forward and call handlers in a loop while it is inside the chain. This is how Gin\u2019s own Next works.')}
{task('bucket', 'm', 'A token bucket by hand', '<p>A bucket holds at most 3 tokens and gains 1 token per second. It starts full. Requests come at seconds 0, 0, 0, 0, 1 and 1. Complete the loop so it prints <code>ok ok ok 429 ok 429</code>.</p>', fmt_go("""
package main

import (
    "fmt"
    "strings"
)

func main() {
    times := []float64{0, 0, 0, 0, 1, 1}
    tokens, last := 3.0, 0.0
    var out []string
    for _, t := range times {
        _ = t
        out = append(out, "ok")
    }
    _ = tokens
    _ = last
    fmt.Println(strings.Join(out, " "))
}
"""), fmt_go("""
package main

import (
    "fmt"
    "math"
    "strings"
)

func main() {
    times := []float64{0, 0, 0, 0, 1, 1}
    tokens, last := 3.0, 0.0
    var out []string
    for _, t := range times {
        tokens = math.Min(3, tokens+(t-last)*1)
        last = t
        if tokens >= 1 {
            tokens--
            out = append(out, "ok")
        } else {
            out = append(out, "429")
        }
    }
    fmt.Println(strings.Join(out, " "))
}
"""), 'ok ok ok 429 ok 429\n', 'Refill by the time that passed, cap at 3, then take a token if there is one.')}
{lab('secure the books API', '<ol><li>Take the books API from the Gin chapter lab. Add RequestID, a JSON Logger and Recovery in that order.</li><li>Add <code>POST /login</code> and an Auth middleware with the parser options from this chapter. Read the secret from <code>JWT_SECRET</code> and refuse to start when it is shorter than 32 bytes.</li><li>Only admins may create books. Every user may read.</li><li>Add a rate limit of 5 a second with a burst of 10, and CORS for one front end origin.</li><li>Prove every rule with curl: 401, 403, 429, a refused origin, and a panic that returns 500 with a request id.</li></ol>')}
<h3>Assignments</h3>
<ol class="go-assign">
<li><b>Easy.</b> Write a test for the <code>noreturn</code> program that fails because of the leaked salaries. Then add the missing line and watch it pass. A model solution is below.</li>
<li><b>Medium.</b> Change Auth to RS256. Make a key pair with <code>crypto/rsa</code>, sign with the private key in Login and check with the public key in Auth. Keep <code>WithValidMethods</code> strict.</li>
<li><b>Hard.</b> Write a limiter that counts for each user of the token and not for each address. Decide where it stands in the chain and what happens to requests without a login.</li>
</ol>
{sol('Show the model solution for the easy task', '<p>The test asks the router directly and compares the status and the whole body. A test of the status alone would pass and miss the leak.</p>' + svcmod('leaktest', {'go.mod': gomod('leaktest', GIN), 'main.go': NORETURN.replace("""func main() {
    r := gin.New()
    r.GET("/salaries", salaries)
    serve(r)
}""", """func router() *gin.Engine {
    r := gin.New()
    r.GET("/salaries", salaries)
    return r
}

func main() { router().Run() }"""), 'main_test.go': BODYTEST}, cmds=[['go', 'test', '.'], ], env=REL, want_error=True, only=['main_test.go'], sub=[(r'\\d+\\.\\d+s', '0.01s')], title='leaktest: compare the whole body') + '<p>The status was right, so there is no line about it. The line about the body shows the refusal and the salaries behind it. With <code>return</code> after the abort the body ends after the first closing brace, and the test passes.</p>')}
''', kw=['beginner', 'expert', 'lab', 'assignments', 'chain task', 'token bucket task'])

K.lesson('recap', 'Chapter summary', f'''
<p>A request passes the same people on the way in and on the way out. The outer ones watch, the next ones turn away what is cheap to turn away, then comes the question who you are, and at the end the question whether this thing is yours. Each function is short. The care lies in the order and in the settings.</p>
{recap([
    '<b>Middleware</b>: a gin.HandlerFunc. <code>c.Next()</code> runs the inner chain and returns. After <code>c.Abort...</code> always write <code>return</code>.',
    '<b>Basics</b>: RequestID, Logger, Recovery, from the outside to the inside, so that even a panic gets one line with its id.',
    '<b>Tokens</b>: readable and signed. Fixed method, required end, issuer and audience, a short life, the user in the Context.',
    '<b>Permission</b>: 401 for who are you, 403 for not for you. Roles on groups, owner checks with the data.',
    '<b>CORS</b>: exact origins, before Auth. It protects users of browsers, not your API.',
    '<b>Limits</b>: a token bucket for each client, 429 with Retry-After, trusted proxies named. Floods are stopped in front.',
    '<b>Order</b>: observers outside, cheap checks before expensive ones.'],
    'The data layer: pgx, sqlc, goose and transactions on real Postgres.')}
''', kw=['summary'])

K.quiz('e', 'What does c.Next() do inside a middleware?', ['It runs the rest of the chain now and then comes back', 'It ends the request', 'It skips the handler', 'It starts a goroutine'], 0, 'In, and back out.', 'The code after c.Next() runs on the way out, when the status is known. The chain runs in one goroutine, so nothing happens at the same time.')
K.quiz('e', 'Which status fits when the token is missing or expired?', ['401', '403', '404', '429'], 0, 'What can the client do next.', '401 asks who you are, and logging in helps. 403 is for a known person who may not do this. 429 is for too many requests.')
K.quiz('e', 'What can somebody do who finds a JWT but does not have the key?', ['Read all claims in it', 'Change the role in it', 'Nothing, it is encrypted', 'Create new tokens'], 0, 'Signed is not secret.', 'The claims are only written in base64. Changing them breaks the signature, and new tokens need the key. Used as it is, a stolen token works until it expires, which is why it should live only for minutes.')
K.quiz('e', 'What belongs into a reply with status 429?', ['A Retry-After header', 'The password policy', 'A new token', 'The address of another server'], 0, 'When to come back.', 'Retry-After tells a polite client how long to wait. Without it, clients guess and often try again at once.')
K.quiz('m', 'A handler calls c.AbortWithStatusJSON(403, ...) without return. What happens?', ['The rest of the function runs and may add to the body', 'Nothing, Abort leaves the function', 'Gin panics', 'The status becomes 200'], 0, 'Abort only moves a number.', 'Go cannot end the calling function from inside a call. The status stays 403, because it was chosen first, and the later JSON is added behind the first. That is how the salaries leaked.')
K.quiz('m', 'Why does the logger stand outside of Auth?', ['Refused requests are logged too', 'Logging is slower', 'Gin demands it', 'Auth needs the log'], 0, 'Who still works on the way back.', 'If Auth stands outside and aborts, the logger is never called, and an attack or a broken login leaves no trace.')
K.quiz('m', 'Ravi changes /users/ravi/orders to /users/asha/orders and reads her orders. Which check was missing?', ['The owner check', 'The signature check', 'CORS', 'The rate limit'], 0, 'His token was real.', 'Ravi was properly logged in, so authentication worked. What failed is the relation between the user and the data. CORS and limits do not know who owns an order.')
K.quiz('m', 'A page on shop.example.com calls your API and the browser reports a CORS error. curl works. Why?', ['Only browsers enforce CORS, and the API did not name this origin', 'curl has a special permission', 'The API is down', 'The token is wrong'], 0, 'Who checks the list.', 'curl never asks. The browser looks for the origin in the reply and hides the content when it is missing. A wrong token would give 401 in both.')
K.quiz('h', 'Why must CORS stand before Auth?', ['A preflight carries no token, so Auth would refuse it', 'CORS is more secure', 'Auth needs the origin', 'It saves memory'], 0, 'Look at the OPTIONS request.', 'The browser leaves out credentials in the preflight. If the answer is 401, the browser takes it for a no and never sends the real request.')
K.quiz('h', 'Behind no proxy, you limit by c.ClientIP() and never call SetTrustedProxies. What can a client do?', ['Send a new X-Forwarded-For each time and get a new bucket', 'Nothing, addresses cannot be faked', 'Read other tokens', 'Stop the server'], 0, 'Who wrote that header.', 'By default Gin trusts every sender, so the text in the header becomes the address. The address of the connection itself is hard to fake, and SetTrustedProxies(nil) tells Gin to use that one.')
K.quiz('h', 'A goroutine started by a handler panics. What does Recovery do?', ['Nothing, the whole program ends', 'It answers 500', 'It restarts the goroutine', 'It logs the panic and goes on'], 0, 'Which stack does it stand on.', 'recover works only in the goroutine that panics. The new goroutine has its own stack without our middleware, so it needs its own recover.')
K.quiz('x', 'Interview: five copies of a service each limit a client to 10 requests a second in memory. What is the worst case for one client, and what would you do?', ['About 50 a second. Accept it, or count in Redis or in the gateway when it must be exact', '10 a second, the copies share memory', '2 a second for each copy', 'It has no limit at all'], 0, 'One bucket in each copy.', 'Each process has its own map. For protection against overload that is often good enough. When money depends on the count, you need one common counter, and then every request pays a trip to it.')
spread(K)

K.calc('e', 'An access token lives 15 minutes. How many seconds is expires_in?', '900', 'Minutes times 60.', ['15 minutes.', '60 seconds each.', eq('15 &times; 60 = 900')], check=900)
K.calc('e', 'A bucket of 3 tokens starts full. 5 requests come at the same moment. How many get 429?', '2', 'Only 3 tokens.', ['3 requests take the 3 tokens.', 'No time passed, no refill.', eq('5 - 3 = 2')], check=2)
K.calc('m', 'r = 2 tokens a second, bucket b = 4. A client sends steadily for 60 seconds, as fast as it can. About how many requests are allowed?', '124', 'Burst plus refill.', ['The full bucket gives 4 at the start.', 'Refill gives 2 &times; 60 = 120.', eq('4 + 120 = 124')], check=124)
K.calc('m', 'A request id is 8 random bytes written in hex. How many characters long is it?', '16', 'Two hex digits per byte.', ['1 byte is 2 hex characters.', '8 bytes.', eq('8 &times; 2 = 16')], check=16)
K.calc('h', 'A token expired at 10:00:00. The parser has 30 s of leeway. Is a request at 10:00:20 accepted? Answer 1 for yes, 0 for no.', '1', 'Inside the leeway.', ['The token is 20 s past exp.', 'Leeway allows up to 30 s.', eq('20 &lt; 30, so 1 (accepted)')], check=1)
K.calc('h', 'An in memory limit of 5 a second per client runs on 4 copies behind a round robin load balancer. Upper bound for one client per second?', '20', 'One bucket per copy.', ['Each copy allows 5.', 'Round robin spreads the client over 4.', eq('5 &times; 4 = 20')], check=20)

K.must('Chain', 'gin.HandlerFunc. c.Next() in and back out. c.AbortWithStatusJSON then return. r.Use for global, r.Group(path, mw...) for groups.')
K.must('Basics', 'RequestID (safe pattern, crypto/rand, header back), Logger after c.Next() with FullPath and Writer.Status(), Recovery inside Logger.')
K.must('JWT', 'jwt.NewParser(WithValidMethods, WithIssuer, WithAudience, WithExpirationRequired, WithLeeway). errors.Is(err, jwt.ErrTokenExpired). Short expiry. Length check first.')
K.must('Authorization', '401 unknown caller, 403 known but not allowed. RequireRole on groups. Owner checks in handlers (OWASP API1).')
K.must('CORS and limits', 'cors.New with an origin list, credentials only with exact origins. rate.NewLimiter(r, b) per client, 429 + Retry-After, SetTrustedProxies.')

T = K.topic(
    slug='go-gin-middleware', topic='go-gin-middleware', step=(1, 'Gin and middleware', 'go-s1', 'Gin routing, binding and errors, then middleware and auth.', 'Advanced'),
    title='Gin middleware and auth: recovery, request IDs, JWT, roles, CORS and rate limits', short='Middleware and auth', badge='1.2', minutes=75,
    lead='Write Gin middleware the right way: the chain with c.Next() and c.Abort(), request ids, JSON logs and recovery, JWT authentication with golang-jwt v5, roles and owner checks, CORS for browser clients, and a token bucket rate limiter, all in a deliberate order.',
    desc='Go Gin middleware tutorial: c.Next c.Abort AbortWithStatusJSON, request ID X-Request-Id, slog JSON logger, CustomRecovery panic 500, JWT golang-jwt v5 WithValidMethods WithIssuer WithAudience WithExpirationRequired ErrTokenExpired, 401 vs 403, RequireRole, owner check BOLA, gin-contrib/cors preflight, rate limit golang.org/x/time/rate token bucket 429 Retry-After, ClientIP SetTrustedProxies',
    summary='Gin middleware: the chain, request ids, logs, recovery, JWT, roles, CORS and rate limits.',
    keywords=['Gin middleware', 'JWT', 'golang-jwt', 'CORS', 'rate limit', 'request id', 'recovery'],
    recap='<p>Middleware wraps the handler. Put ids, logs and recovery outside, cheap checks next, auth and roles on groups, and owner checks in handlers.</p>',
    added='2026-12-25')
