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
from cykit import talk
from gakit import setup, lab
from gokit import chapter, task, see
from svckit import goserve, SERVE_GO, gomod, fmt_go, story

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

K.lesson('onion', 'Middleware, c.Next() and c.Abort()', f'''
{talk('Think of an office building with guards at each door, one inside the other. The first guard writes your name in a book, the next checks your badge, the next checks that your badge opens this floor. Middleware in Gin is the same idea. Each one is a gin dot HandlerFunc that does some work, calls c dot Next to let the request go one door deeper, and when the inner doors are done, it gets control back and can do more work on the way out. A guard who says no calls c dot Abort, or AbortWithStatusJSON, and returns. Nothing deeper runs, but the guards outside still finish their work on the way out. That is why a logger placed outside still logs a request that was refused.')}
{see('golang', 'go-http', 'HTTP servers with net/http', 'Middleware as func(http.Handler) http.Handler in the standard library. Gin keeps a list and an index instead.')}
{viz('ginonion')}
{table(['Call', 'What happens', 'Typical use'], [
    ['<code>c.Next()</code>', 'Runs the rest of the chain now, then comes back here', 'Logger, metrics, timing, anything that needs the status'],
    ['return without c.Next()', 'Gin moves on to the next handler by itself after this one returns', 'Middleware that only sets something up'],
    ['<code>c.Abort()</code>', 'Jumps the index past the end. Handlers further in do not run', 'Stop the request after you wrote a reply'],
    ['<code>c.AbortWithStatusJSON(code, v)</code>', 'Writes the reply and aborts', 'Auth failures, rate limits, bad input'],
    ['<code>c.IsAborted()</code>', 'Tells outer middleware that someone stopped the chain', 'Logs and metrics']])}
{note('c.Abort() does not stop the current function. Always <code>return</code> right after it, or the code below still runs.', 'warn')}
''', kw=['middleware', 'gin.HandlerFunc', 'c.Next', 'c.Abort', 'AbortWithStatusJSON', 'onion', 'IsAborted'])

K.lesson('basics', 'Request IDs, logging and recovery', f'''
{talk('When a customer calls support and says my order failed, the first question is which request. A request id is a short random string attached to every request. It goes into the reply header, into every log line, and into calls to other services, so one search finds the whole story. The RequestID middleware below keeps an id that a caller sent, if it looks safe, and makes a new one otherwise. Logger writes one JSON line after the handlers ran, with the route pattern and the status. Recovery catches a panic, logs it once with the same id, and answers 500. The order matters: RequestID first, then Logger, then Recovery, so even a panicking request gets a log line with its id.')}
{goserve('basics', {'go.mod': gomod('basics', GIN), 'serve.go': SERVE_GO, 'mw.go': MW, 'main.go': MW_MAIN}, [
    {'path': '/orders/7', 'note': 'A new id was made and sent back in X-Request-Id.'},
    {'path': '/orders/7', 'h': {'X-Request-Id': 'checkout-7f3a9c21'}, 'note': 'A caller that already has an id keeps it, so the logs of both services line up.'},
    {'path': '/orders/7', 'h': {'X-Request-Id': 'x"><script>'}, 'note': 'An id that does not match the safe pattern is replaced, so nobody can inject text into your logs.'},
    {'path': '/boom', 'note': 'The handler panicked. Recovery answered 500 with the id the support team needs.'},
    {'path': '/orders/8', 'note': 'The server is still up after the panic.'}],
    notes={'mw.go': {'goodID = regexp.MustCompile': 'Only letters, digits and dashes, 8 to 64 characters.',
                     'rand.Read(b)': '8 random bytes from crypto/rand, written as 16 hex characters.',
                     'c.Set("request_id", id)': 'Values in the context live for this request only.',
                     'c.FullPath()': 'The route pattern, such as /orders/:id. Logs and metrics group well by it, unlike raw paths.',
                     'c.Writer.Status()': 'The status the inner handlers wrote. Known only after c.Next() returns.',
                     'CustomRecoveryWithWriter(io.Discard': 'Our own reply and one log line, instead of Gin\u2019s stack dump.'},
           'main.go': {'r.Use(RequestID(), Logger(log), Recovery(log))': 'Order matters: outermost first.',
                       'counts["x"]++': 'A real bug: a write to a nil map panics.'}},
    env={'GIN_MODE': 'release'}, title='basics: request id, JSON log and recovery')}
<p>Look at the log. Each line has the request id. The panic line and the request line of <code>/boom</code> share the same id, which is exactly what you search for during an incident.</p>
{story('One panic in a proxy, a large part of the web down', '18 November 2025, Cloudflare', '<p>A database permissions change made a query return duplicate rows, and the feature file for Cloudflare\u2019s bot management roughly doubled in size. The new proxy (FL2) had a limit of 200 features, against about 60 in use, and its Rust code called <code>unwrap()</code> on the error. That panic made the proxy answer with 5xx errors. Errors began at 11:28 UTC, the main impact ended at 14:30 and everything was normal at 17:06.</p><p>Two lessons fit this chapter. A recovery layer keeps one bad request from killing a process, but it cannot fix a bad input that every request hits. And a limit check should fail in a way you planned, with a clear error and an alert, instead of a crash.</p>', 'https://blog.cloudflare.com/18-november-2025-outage/')}
''', kw=['request id', 'X-Request-Id', 'slog', 'Logger', 'Recovery', 'CustomRecovery', 'c.Set', 'c.FullPath'])

K.lesson('jwt', 'JWT authentication', f'''
{talk('A cinema stamps your hand when you pay, and the staff inside only look at the stamp. A JSON Web Token is a signed stamp. The login route checks the password once and hands out a token with your name, your role and an expiry time, signed with a secret key. Every later request sends it in the Authorization header as Bearer and the token. The Auth middleware checks the signature and the claims and puts the user into the context. Read the parser options closely. They are the security of the whole thing: only the HS256 method, the right issuer, the right audience, an expiry that must be present, and 30 seconds of leeway for clocks that differ a little.')}
{see('zero-trust', 'zt-jwt', 'JSON Web Tokens', 'How a JWT is built, signed and checked, and the attacks against weak checks. This lesson only wires it into Gin.')}
{goserve('auth', {'go.mod': gomod('auth', GIN, JWT), 'serve.go': SERVE_GO, 'auth.go': AUTH, 'main.go': AUTH_MAIN}, [
    {'m': 'POST', 'path': '/login', 'body': '{"user": "asha", "pass": "asha-pass"}', 'save': {'ADMIN': 'token'}, 'note': 'Asha is an admin. The token is saved as $ADMIN for the next requests.'},
    {'m': 'POST', 'path': '/login', 'body': '{"user": "ravi", "pass": "ravi-pass"}', 'save': {'USER': 'token'}, 'note': 'Ravi is a normal user, saved as $USER.'},
    {'m': 'POST', 'path': '/login', 'body': '{"user": "ravi", "pass": "guess"}', 'note': 'The same reply for a wrong user and a wrong password, so nobody can find out which users exist.'},
    {'path': '/api/me', 'note': 'No token: 401 and a WWW-Authenticate header, as RFC 6750 asks.'},
    {'path': '/api/me', 'h': {'Authorization': 'Bearer {USER}'}, 'note': 'A valid token. Auth put the user and role into the context.'},
    {'path': '/api/me', 'h': {'Authorization': 'Bearer ' + EXPIRED}, 'note': 'A token that expired in November 2023, made with the right key. errors.Is found ErrTokenExpired.'},
    {'path': '/api/me', 'h': {'Authorization': 'Bearer ' + FORGED}, 'note': 'Signed with a guessed key. The signature check fails.'},
    {'path': '/api/me', 'h': {'Authorization': 'Bearer ' + NONE}, 'note': 'alg none and no signature. WithValidMethods refuses it before anything else.'}],
    notes={'auth.go': {'jwt.RegisteredClaims': 'sub, iss, aud, exp, iat and friends, with their checks.',
                       'subtle.ConstantTimeCompare': 'Compare secrets in constant time. Real systems compare password hashes.',
                       'now.Add(15 * time.Minute)': 'Short lived access tokens limit the damage of a stolen one.',
                       'jwt.WithValidMethods': 'Accept only HS256. This blocks alg none and algorithm confusion.',
                       'jwt.WithExpirationRequired()': 'A token without exp is refused, not trusted forever.',
                       'len(raw) > 4096': 'Refuse huge headers before parsing them at all.',
                       'len(secret) < 32': 'Refuse to start without a real secret. An empty key would sign and accept anything.',
                       'errors.Is(err, jwt.ErrTokenExpired)': 'v5 errors can be tested with errors.Is.',
                       'c.Set("role", cl.Role)': 'Later middleware and handlers read the role from the context.'}},
    env=ENV, title='auth: login, Auth middleware and the attacks it refuses')}
{story('A header full of dots', '21 March 2025, golang-jwt advisory', '<p>The golang-jwt project published advisory GHSA-mh63-6h87-95cp (CVE-2025-30204). Its token parsing split untrusted input on dots, so an Authorization header of Bearer followed by very many dots made memory use grow with the length of the header. It was rated High. Versions v5.2.2 and v4.5.2 fixed it, and the original v3 line got no fix.</p><p>The habits that help: keep the library current (this chapter uses v5.4.0), let <code>http.Server</code> limit header size (1 MB by default, set <code>MaxHeaderBytes</code> lower if you like), and check the length of a token before you parse it, as the Auth middleware does.</p>', 'https://github.com/advisories/GHSA-mh63-6h87-95cp')}
{deep('HS256 or RS256 and where tokens come from', '<p>HS256 uses one shared secret to sign and to check, so every service that checks tokens can also make them. That is fine for one service. When many services check tokens issued by one login service, use an asymmetric method such as RS256 or EdDSA: the issuer keeps the private key and services fetch the public keys from a JWKS address. In real systems the tokens usually come from an identity provider through OAuth 2.0 and OpenID Connect, and your Gin service only checks them.</p>')}
''', kw=['JWT', 'golang-jwt', 'Bearer token', 'Auth middleware', 'WithValidMethods', 'ErrTokenExpired', 'WWW-Authenticate', 'alg none'])

K.lesson('roles', 'Roles and owner checks', f'''
{talk('A hotel key card has two separate questions behind it. Who are you, that is authentication, and which doors may you open, that is authorization. A missing or broken token is 401 Unauthorized. A good token that is not allowed here is 403 Forbidden. Roles answer the broad question: only admins may delete orders. Owner checks answer the narrow one: Ravi may read his own orders, not Asha\u2019s. Forgetting the owner check is the number one risk on the OWASP API Security list, called broken object level authorization.')}
{goserve('roles', {'go.mod': gomod('roles', GIN, JWT), 'serve.go': SERVE_GO, 'auth.go': AUTH, 'main.go': AUTH_MAIN}, [
    {'m': 'POST', 'path': '/login', 'body': '{"user": "asha", "pass": "asha-pass"}', 'save': {'ADMIN': 'token'}},
    {'m': 'POST', 'path': '/login', 'body': '{"user": "ravi", "pass": "ravi-pass"}', 'save': {'USER': 'token'}},
    {'path': '/api/users/ravi/orders', 'h': {'Authorization': 'Bearer {USER}'}, 'note': 'Ravi reads his own orders.'},
    {'path': '/api/users/asha/orders', 'h': {'Authorization': 'Bearer {USER}'}, 'note': 'The owner check stops Ravi from reading Asha\u2019s orders by changing the path.'},
    {'path': '/api/users/ravi/orders', 'h': {'Authorization': 'Bearer {ADMIN}'}, 'note': 'An admin may read anyone\u2019s orders.'},
    {'m': 'DELETE', 'path': '/api/admin/orders/7', 'h': {'Authorization': 'Bearer {USER}'}, 'note': 'RequireRole("admin") on the group: 403.'},
    {'m': 'DELETE', 'path': '/api/admin/orders/7', 'h': {'Authorization': 'Bearer {ADMIN}'}, 'note': 'Allowed: 204 No Content.'}],
    notes={'main.go': {'r.Group("/api", Auth())': 'Every route under /api needs a valid token. /login stays outside.',
                       'owner != c.GetString("user")': 'The owner check: the id in the path must be the caller, unless the caller is admin.',
                       'RequireRole("admin")': 'A nested group adds one more guard for admin routes.'}},
    env=ENV, title='roles: 401, 403, RequireRole and the owner check')}
{table(['Status', 'Meaning', 'Example'], [
    ['401 Unauthorized', 'We do not know who you are', 'No token, expired token, bad signature'],
    ['403 Forbidden', 'We know you, and you may not do this', 'Role user on an admin route, someone else\u2019s orders'],
    ['404 Not Found instead of 403', 'Hide that the object exists at all', 'Private documents, when even the id is a secret']])}
{see('python', 'py-api-security', 'API security in Python', 'The same ideas in FastAPI: scopes, owner checks and the OWASP API list.')}
''', kw=['authorization', 'roles', 'RequireRole', 'owner check', 'BOLA', '401 vs 403', 'OWASP API'])

K.lesson('cors', 'CORS for browser clients', f'''
{talk('Browsers protect people with a rule called same origin. A script from shop dot example dot com may not read replies from your API at api dot example dot com, unless the API says so in special headers. That permission system is CORS. Before a request with a custom header or a method like DELETE, the browser sends a preflight: an OPTIONS request that asks may I. The gin contrib cors middleware answers it. Remember what CORS is not: it is not security for your API. Curl, scripts and other servers ignore it completely, as the last request shows. It only protects users inside a browser.')}
{goserve('cors', {'go.mod': gomod('corsdemo', GIN, CORS), 'serve.go': SERVE_GO, 'main.go': CORS_MAIN}, [
    {'path': '/api/cart', 'h': {'Origin': 'https://shop.example.com'}, 'note': 'An allowed origin: the browser may read this reply.'},
    {'m': 'OPTIONS', 'path': '/api/cart', 'h': {'Origin': 'https://shop.example.com', 'Access-Control-Request-Method': 'DELETE', 'Access-Control-Request-Headers': 'authorization'}, 'note': 'A preflight. 204 with the allowed methods and headers. Max-Age lets the browser cache the answer for 600 s.'},
    {'path': '/api/cart', 'h': {'Origin': 'https://evil.example.net'}, 'note': 'An origin that is not on the list: this middleware answers 403.'},
    {'path': '/api/cart', 'note': 'No Origin header, like curl or another server. No CORS check at all. Real protection is the Auth middleware.'}],
    notes={'main.go': {'AllowOrigins:': 'Exact origins, scheme and host. Never a wildcard when credentials are allowed.',
                       'AllowCredentials: true': 'Cookies and Authorization may be sent from the browser.',
                       'ExposeHeaders:': 'Response headers that browser scripts may read.',
                       'MaxAge:': 'How long the browser may cache a preflight answer.'}},
    env={'GIN_MODE': 'release'}, title='cors: an allowed origin, a preflight and a refused origin')}
{note('<code>AllowAllOrigins: true</code> together with <code>AllowCredentials: true</code> would let any web site act as a logged in user in the browser. The cors package refuses some unsafe mixes, but the safe habit is an explicit list of origins, loaded from config.', 'warn')}
''', kw=['CORS', 'preflight', 'OPTIONS', 'gin-contrib/cors', 'AllowOrigins', 'AllowCredentials', 'same origin'])

K.lesson('limit', 'Rate limiting', f'''
{talk('A ticket counter gives each person tokens that come back slowly. You can use a few at once, then you have to wait. That is a token bucket, and golang dot org slash x slash time slash rate implements it. rate dot NewLimiter with r and b fills a bucket of size b at r tokens per second. Allow takes one token or says no. The middleware below keeps one bucket per client IP address and answers 429 Too Many Requests with a Retry-After header. Watch out for one trap. ClientIP reads X Forwarded For headers only from proxies you trust. Here SetTrustedProxies of nil means trust nobody, so a client cannot dodge the limit with a fake header, as the last request shows.')}
{viz('ginbucket')}
{goserve('limit', {'go.mod': gomod('limit', GIN, RATE), 'serve.go': SERVE_GO, 'limit.go': LIMIT, 'main.go': LIMIT_MAIN}, [
    {'path': '/api/items', 'note': 'Token 1 of the burst of 3.'},
    {'path': '/api/items'},
    {'path': '/api/items'},
    {'path': '/api/items', 'note': 'The bucket is empty: 429 and Retry-After: 1.'},
    {'sleep': 1.1},
    {'path': '/api/items', 'note': 'After a little over a second, one token came back.'},
    {'path': '/api/items', 'h': {'X-Forwarded-For': '203.0.113.9'}, 'note': 'A fake X-Forwarded-For does not help, because no proxy is trusted. The same bucket says no.'}],
    notes={'limit.go': {'rate.NewLimiter(l.r, l.b)': 'A bucket of size b, refilled at r tokens per second.',
                        'lim.Allow()': 'Take one token now, or report that there is none.',
                        'res.Delay()': 'How long until a token is back. Cancel gives the reservation back.',
                        'len(l.m) > 10000': 'Forget quiet clients, or the map grows forever.',
                        'c.ClientIP()': 'The client address, from headers only when the proxy is trusted.'},
           'main.go': {'r.SetTrustedProxies(nil)': 'Trust no proxy headers. Behind a load balancer, list its addresses instead.',
                       'RateLimit(1, 3)': '1 request a second per client, bursts of 3.'}},
    env={'GIN_MODE': 'release'}, title='limit: a token bucket per client IP')}
{story('A flood that no app middleware could stop', '28 February 2018, GitHub', '<p>GitHub was hit by a memcached amplification attack that peaked at 1.35 Tbps and 126.9 million packets per second. GitHub.com was unreachable from 17:21 to 17:26 UTC and on and off until 17:30. GitHub moved its traffic to Akamai, whose network absorbed and filtered the attack.</p><p>Know the limits of the middleware in this lesson. It protects your service from one client sending too many requests. A flood of that size never reaches your Go code, so it is stopped at the edge, by the network, a CDN or a scrubbing service. Real systems use both.</p>', 'https://github.blog/news-insights/company-news/ddos-incident-report/')}
{deep('a limit per server or for the whole fleet', '<p>The limiter here lives in memory, so with 4 copies of the service a client gets about 4 times the limit. That is often fine. When it is not, keep the counters in Redis (a token bucket or a sliding window updated by a Lua script), or let the API gateway in front of the service do the limiting. The system design course covers distributed rate limiters in depth.</p>')}
''', kw=['rate limit', 'token bucket', 'x/time/rate', '429', 'Retry-After', 'ClientIP', 'SetTrustedProxies', 'X-Forwarded-For'])

K.lesson('order', 'Putting the chain in order', f'''
{talk('Order is a design decision, and most middleware bugs are order bugs. Things that must see every request, including refused ones, go outside: request id, logging, metrics, recovery. Cheap checks that protect the rest go next: CORS answers preflights before auth, and the rate limit stops floods before you spend time checking tokens. Auth comes after, then role checks on the groups that need them. Owner checks live in the handler, because only the handler knows which object is being read.')}
{table(['Position', 'Middleware', 'Why there'], [
    ['1', 'RequestID', 'Every later log line and reply carries the id'],
    ['2', 'Logger and metrics', 'They see the final status of every request, even aborted ones'],
    ['3', 'Recovery', 'Inside Logger, so a panic still gets a log line with status 500'],
    ['4', 'CORS', 'Preflights carry no token, so they must be answered before Auth'],
    ['5', 'Rate limit', 'Cheap, and protects the more expensive checks behind it'],
    ['6', 'Auth (on the /api group)', 'Public routes like /login and /healthz stay outside'],
    ['7', 'RequireRole (on the /admin group)', 'Only where a role is needed'],
    ['8', 'Owner check (in the handler)', 'Needs the object id and the caller together']])}
<ol class="go-assign"><li>Write each middleware as a function that returns gin.HandlerFunc, so it can take settings.</li><li>Attach global ones with r.Use, group ones with r.Group(path, mw...).</li><li>Return right after every Abort.</li><li>Test each one alone with httptest, then the whole chain. The testing chapter of this part shows how.</li></ol>
{scene('a 401 storm after a deploy', '<p>After a release, the error dashboard shows thousands of 401 replies a minute, but no log lines for them. The team finds that a refactor moved Logger below Auth, so refused requests were never logged. The real cause was found only after Logger moved back to the outside: the clocks of the new servers ran 2 minutes fast, so short lived tokens looked expired. The fix had two parts: the time sync service on every server, and a small leeway option on the parser.</p>')}
''', kw=['middleware order', 'CORS before auth', 'rate limit', 'group middleware', 'leeway'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Write a middleware with c.Next(), attach it with r.Use, and stop a request with AbortWithStatusJSON and return.</p>',
        '<p>Add request ids, JSON logs and recovery. Check JWTs with strict parser options. Use 401 and 403 correctly with roles and owner checks.</p>',
        '<p>Configure CORS safely, rate limit per client with trusted proxies set, and order the chain on purpose. Know HS256 and RS256 with JWKS.</p>',
        '<p>Move auth to an identity provider with OAuth 2.0 and OIDC, rotate keys, limit rates across a fleet, and prove each control with tests and alerts.</p>')}
{grow('One middleware.', 'A secure chain for one service.', 'Auth and limits across many services.')}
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
<li><b>Easy.</b> Add an <code>X-Response-Time</code> header with the time the request took. Explain why it must be set before the handler writes the body, and find a way to do it.</li>
<li><b>Medium.</b> Change Auth to RS256: make a key pair with <code>crypto/rsa</code>, sign with the private key in Login and check with the public key in Auth. Keep <code>WithValidMethods</code> strict.</li>
<li><b>Hard.</b> Write a middleware that limits each user id (from the token) and not each IP. Discuss what happens to logged out traffic, and where it should run in the chain.</li>
</ol>
''', kw=['beginner', 'expert', 'lab', 'assignments', 'chain task', 'token bucket task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Middleware</b>: a gin.HandlerFunc. <code>c.Next()</code> runs the inner chain and returns. <code>c.Abort...</code> stops the way in, then <code>return</code>.',
    '<b>Basics</b>: RequestID, Logger and Recovery, outermost first, so every request, even a panic, gets one log line with its id.',
    '<b>JWT</b>: short expiry, strict parser (valid methods, issuer, audience, exp required, leeway), user and role in the context.',
    '<b>Authorization</b>: 401 for who are you, 403 for not allowed. Roles on groups, owner checks in handlers.',
    '<b>CORS</b>: an explicit origin list, preflights before auth. It protects browsers, not your API.',
    '<b>Rate limit</b>: token bucket per client, 429 with Retry-After, SetTrustedProxies so ClientIP cannot be faked. Floods are stopped at the edge.'],
    'Go services 2.1: the data layer with pgx, sqlc and goose.')}
''', kw=['summary'])

K.quiz('e', 'What does c.Next() do inside a middleware?', ['Ends the request', 'Runs the rest of the chain now and then returns to this middleware', 'Skips the handler', 'Starts a goroutine'], 1, 'In, then back out.', 'Code after c.Next() runs on the way out.')
K.quiz('e', 'Which status means the token is missing or invalid?', ['403', '401', '404', '429'], 1, 'Who are you.', '403 is for a known user who is not allowed.')
K.quiz('e', 'Which status does a rate limiter send when the bucket is empty?', ['500', '429 Too Many Requests', '401', '204'], 1, 'Too many.', 'Add Retry-After so clients know when to try again.')
K.quiz('e', 'What header carries a JWT to the API?', ['Cookie only', 'Authorization: Bearer &lt;token&gt;', 'X-JWT', 'Accept'], 1, 'Bearer.', 'RFC 6750 defines the Bearer scheme.')
K.quiz('m', 'An Auth middleware calls c.AbortWithStatusJSON(401, ...) but forgets return. What happens?', ['Nothing, Abort returns', 'The code below Abort in the same function still runs', 'Gin panics', 'The handler runs twice'], 1, 'Abort only moves the index.', 'Always return right after it.')
K.quiz('m', 'Why must Logger sit outside Auth in the chain?', ['Speed', 'So refused requests are logged too', 'Gin requires it', 'For CORS'], 1, 'Outside sees everything.', 'An aborted request still returns through outer middleware.')
K.quiz('m', 'Why parse tokens with jwt.WithValidMethods([]string{"HS256"})?', ['Faster parsing', 'It refuses alg none and tokens signed with an unexpected method', 'It sets the expiry', 'It is required for HS256 to work'], 1, 'Pin the algorithm.', 'Never let the token choose how it is checked.')
K.quiz('m', 'Ravi changes /users/ravi/orders to /users/asha/orders and reads Asha\u2019s data. What check was missing?', ['CORS', 'An owner check (broken object level authorization)', 'Rate limit', 'Recovery'], 1, 'Object level.', 'It is API1 on the OWASP API Security Top 10 2023.')
K.quiz('h', 'Why must CORS answer preflights before the Auth middleware?', ['Preflights are slow', 'A browser preflight carries no Authorization header, so Auth would refuse it', 'Auth is optional', 'CORS needs the user'], 1, 'No token on OPTIONS.', 'The real request after it carries the token.')
K.quiz('h', 'Behind a load balancer you leave the trusted proxies at the default and rate limit by ClientIP. What risk is there?', ['None', 'Clients can set X-Forwarded-For to a new address each time and dodge the limit', 'The limiter crashes', 'CORS breaks'], 1, 'Trust only your proxies.', 'Use SetTrustedProxies with the load balancer addresses.')
K.quiz('h', 'Does a correct CORS setup stop a script on a server from calling your API?', ['Yes', 'No, CORS is enforced only by browsers', 'Only for POST', 'Only with credentials'], 1, 'Browser rule.', 'Auth and rate limits protect the API itself.')
K.quiz('x', 'Interview: an in memory limiter allows 10 requests a second. The service runs 5 copies. What does one client get in the worst case?', ['10 a second', 'About 50 a second', '2 a second', '5 a second'], 1, 'One bucket per copy.', 'Use Redis or the gateway for a shared limit.')

K.calc('e', 'An access token lives 15 minutes. How many seconds is expires_in?', '900', 'Minutes times 60.', ['15 minutes.', '60 seconds each.', eq('15 &times; 60 = 900')], check=900)
K.calc('e', 'A bucket of 3 tokens starts full. 5 requests come at the same moment. How many get 429?', '2', 'Only 3 tokens.', ['3 requests take the 3 tokens.', 'No time passed, no refill.', eq('5 - 3 = 2')], check=2)
K.calc('m', 'r = 2 tokens a second, bucket b = 4. A client sends steadily for 60 seconds, as fast as it can. About how many requests are allowed?', '124', 'Burst plus refill.', ['The full bucket gives 4 at the start.', 'Refill gives 2 &times; 60 = 120.', eq('4 + 120 = 124')], check=124)
K.calc('m', 'A request id is 8 random bytes written in hex. How many characters long is it?', '16', 'Two hex digits per byte.', ['1 byte is 2 hex characters.', '8 bytes.', eq('8 &times; 2 = 16')], check=16)
K.calc('h', 'A token expired at 10:00:00. The parser has 30 s of leeway. Is a request at 10:00:20 accepted? Answer 1 for yes, 0 for no.', '1', 'Inside the leeway.', ['The token is 20 s past exp.', 'Leeway allows up to 30 s.', eq('20 &le; 30, so 1 (accepted)')], check=1)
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
