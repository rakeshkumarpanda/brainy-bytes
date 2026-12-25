# Go services 1.1: Gin. Checked against the Gin v1.12.0 source in the module cache (CHANGELOG.md, gin.go: Default
# attaches Logger and Recovery, RedirectTrailingSlash is true and HandleMethodNotAllowed is false by default, tree.go is
# the radix tree, context.go: ShouldBindJSON, ShouldBindUri, ShouldBindQuery, Error, Errors, AbortWithStatusJSON),
# proxy.golang.org (gin v1.12.0 published 2026-02-28, validator/v10 v10.30.6), the validator/v10 docs (binding tags
# required, min, max, email, oneof, gte, lte, RegisterTagNameFunc), RFC 9110 (422 Unprocessable Content) and RFC 9457
# (problem details). The Cloudflare story is from Cloudflare's own post of 2019-07-12. Every server here was started with
# go run on the build machine and answered real requests (tools/go-build/svckit.py).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import versus, recap
from pykit import grow
from cykit import talk
from gakit import setup, lab
from gokit import chapter, task, sh, see
from svckit import goserve, svcmod, SERVE_GO, gomod, fmt_go, story

chapter('go-gin')
K = Kit()

GIN = 'github.com/gin-gonic/gin v1.12.0'
VAL = 'github.com/go-playground/validator/v10 v10.30.6'

HELLO = """
package main

import (
    "net/http"

    "github.com/gin-gonic/gin"
)

func main() {
    r := gin.Default()

    r.GET("/ping", func(c *gin.Context) {
        c.JSON(http.StatusOK, gin.H{"message": "pong"})
    })

    r.GET("/hello/:name", func(c *gin.Context) {
        name := c.Param("name")
        lang := c.DefaultQuery("lang", "en")
        c.JSON(http.StatusOK, gin.H{"greeting": "hello " + name, "lang": lang})
    })

    serve(r)
}
"""

ROUTES = """
package main

import (
    "net/http"

    "github.com/gin-gonic/gin"
)

func main() {
    r := gin.New()
    r.Use(gin.Recovery())
    r.HandleMethodNotAllowed = true

    r.GET("/users/new", func(c *gin.Context) {
        c.String(http.StatusOK, "the sign up form")
    })
    r.GET("/users/:id", func(c *gin.Context) {
        c.String(http.StatusOK, "user "+c.Param("id"))
    })
    r.GET("/users/:id/orders", func(c *gin.Context) {
        c.String(http.StatusOK, "orders of user "+c.Param("id"))
    })
    r.GET("/static/*filepath", func(c *gin.Context) {
        c.String(http.StatusOK, "file "+c.Param("filepath"))
    })
    r.NoRoute(func(c *gin.Context) {
        c.JSON(http.StatusNotFound, gin.H{"error": "no such page", "path": c.Request.URL.Path})
    })

    for _, rt := range r.Routes() {
        println(rt.Method, rt.Path)
    }
    serve(r)
}
"""

GROUPS = """
package main

import (
    "net/http"

    "github.com/gin-gonic/gin"
)

type book struct {
    ID    int    `json:"id"`
    Title string `json:"title"`
}

var books = []book{{1, "The Go Programming Language"}, {2, "Learning Go"}}

func listV1(c *gin.Context) {
    c.JSON(http.StatusOK, books)
}

func listV2(c *gin.Context) {
    c.JSON(http.StatusOK, gin.H{"items": books, "count": len(books)})
}

func main() {
    r := gin.New()
    r.Use(gin.Recovery())

    api := r.Group("/api")
    {
        v1 := api.Group("/v1")
        v1.GET("/books", listV1)

        v2 := api.Group("/v2")
        v2.GET("/books", listV2)
    }
    r.GET("/healthz", func(c *gin.Context) { c.Status(http.StatusNoContent) })

    serve(r)
}
"""

BIND = """
package main

import (
    "errors"
    "net/http"
    "reflect"
    "strings"

    "github.com/gin-gonic/gin"
    "github.com/gin-gonic/gin/binding"
    "github.com/go-playground/validator/v10"
)

type SignUp struct {
    Name  string `json:"name" binding:"required,min=2,max=40"`
    Email string `json:"email" binding:"required,email"`
    Age   int    `json:"age" binding:"omitempty,gte=13,lte=130"`
    Plan  string `json:"plan" binding:"required,oneof=free pro team"`
}

type PageQuery struct {
    Page int `form:"page,default=1" binding:"gte=1"`
    Size int `form:"size,default=20" binding:"gte=1,lte=100"`
}

type UserURI struct {
    ID int `uri:"id" binding:"required,gt=0"`
}

type fieldErr struct {
    Field string `json:"field"`
    Rule  string `json:"rule"`
}

// bad answers 400 for a body that cannot be read and 422 for rules that are broken.
func bad(c *gin.Context, err error) {
    var ve validator.ValidationErrors
    if errors.As(err, &ve) {
        out := make([]fieldErr, 0, len(ve))
        for _, fe := range ve {
            out = append(out, fieldErr{Field: fe.Field(), Rule: fe.Tag()})
        }
        c.JSON(http.StatusUnprocessableEntity, gin.H{"errors": out})
        return
    }
    c.JSON(http.StatusBadRequest, gin.H{"error": "the request could not be read"})
}

func main() {
    // report the json name of a field, not the Go name
    if v, ok := binding.Validator.Engine().(*validator.Validate); ok {
        v.RegisterTagNameFunc(func(f reflect.StructField) string {
            for _, tag := range []string{"json", "form", "uri"} {
                if name := strings.Split(f.Tag.Get(tag), ",")[0]; name != "" && name != "-" {
                    return name
                }
            }
            return f.Name
        })
    }

    r := gin.New()
    r.POST("/signups", func(c *gin.Context) {
        var in SignUp
        if err := c.ShouldBindJSON(&in); err != nil {
            bad(c, err)
            return
        }
        c.JSON(http.StatusCreated, gin.H{"name": in.Name, "plan": in.Plan})
    })
    r.GET("/users/:id/posts", func(c *gin.Context) {
        var u UserURI
        var q PageQuery
        if err := c.ShouldBindUri(&u); err != nil {
            bad(c, err)
            return
        }
        if err := c.ShouldBindQuery(&q); err != nil {
            bad(c, err)
            return
        }
        c.JSON(http.StatusOK, gin.H{"user": u.ID, "page": q.Page, "size": q.Size})
    })
    serve(r)
}
"""

ERRS = """
package main

import (
    "errors"
    "net/http"
    "strconv"

    "github.com/gin-gonic/gin"
)

var (
    ErrNotFound = errors.New("not found")
    ErrConflict = errors.New("conflict")
)

type Problem struct {
    Type   string `json:"type"`
    Title  string `json:"title"`
    Status int    `json:"status"`
    Detail string `json:"detail,omitempty"`
}

// Errors is the one place that turns errors into replies. Handlers only call c.Error(err) and return.
func Errors() gin.HandlerFunc {
    return func(c *gin.Context) {
        c.Next()
        if len(c.Errors) == 0 || c.Writer.Written() {
            return
        }
        err := c.Errors.Last().Err
        p := Problem{Type: "about:blank", Status: http.StatusInternalServerError, Title: "Internal Server Error"}
        switch {
        case errors.Is(err, ErrNotFound):
            p.Status, p.Title, p.Detail = http.StatusNotFound, "Not Found", err.Error()
        case errors.Is(err, ErrConflict):
            p.Status, p.Title, p.Detail = http.StatusConflict, "Conflict", err.Error()
        }
        c.Header("Content-Type", "application/problem+json")
        c.JSON(p.Status, p)
    }
}

var stock = map[int]int{1: 3, 2: 0}

func reserve(c *gin.Context) {
    id, err := strconv.Atoi(c.Param("id"))
    if err != nil {
        c.AbortWithStatusJSON(http.StatusBadRequest, gin.H{"error": "id must be a number"})
        return
    }
    left, ok := stock[id]
    switch {
    case !ok:
        c.Error(fmt.Errorf("item %d: %w", id, ErrNotFound))
        return
    case left == 0:
        c.Error(fmt.Errorf("item %d is sold out: %w", id, ErrConflict))
        return
    case id == 1 && c.Query("db") == "down":
        c.Error(errors.New("dial tcp 10.0.0.5:5432: connection refused"))
        return
    }
    stock[id]--
    c.JSON(http.StatusOK, gin.H{"item": id, "left": stock[id]})
}

func main() {
    r := gin.New()
    r.Use(gin.Recovery(), Errors())
    r.POST("/items/:id/reserve", reserve)
    serve(r)
}
"""
ERRS = ERRS.replace('    "errors"\n', '    "errors"\n    "fmt"\n')

STDLIB = """
package main

import (
    "encoding/json"
    "net/http"
)

func main() {
    mux := http.NewServeMux()
    mux.HandleFunc("GET /hello/{name}", func(w http.ResponseWriter, r *http.Request) {
        lang := r.URL.Query().Get("lang")
        if lang == "" {
            lang = "en"
        }
        w.Header().Set("Content-Type", "application/json")
        json.NewEncoder(w).Encode(map[string]string{"greeting": "hello " + r.PathValue("name"), "lang": lang})
    })
    serve(mux)
}
"""

K.lesson('why', 'From ServeMux to Gin', f'''
{talk('Picture the host stand at the door of a busy restaurant. The host reads your booking, sends you to the right table, and calls a waiter. The standard library ServeMux is a good host. Gin is a host with a team: it finds the table very fast, checks your booking card against the rules, keeps a tidy log of every guest, and has one way to say sorry when something goes wrong. Gin is the most used web framework in Go. You already know the standard library way from the HTTP and REST chapters, so this chapter shows what Gin adds and when that is worth one more dependency.')}
{see('golang', 'go-http', 'HTTP servers with net/http', 'Handlers, ServeMux patterns with methods and wildcards since Go 1.22, timeouts and graceful shutdown. This chapter builds on it.')}
{see('golang', 'go-rest', 'REST APIs with JSON', 'Status codes, decode, validate, store and reply, written by hand. Here Gin does the binding and validation for you.')}
{table(['You need', 'Standard library (net/http)', 'Gin v1.12.0'], [
    ['Routes with methods and path values', '<code>mux.HandleFunc("GET /users/{id}", h)</code>, <code>r.PathValue("id")</code>', '<code>r.GET("/users/:id", h)</code>, <code>c.Param("id")</code>'],
    ['Groups of routes with shared middleware', 'Write a helper that wraps handlers', '<code>v1 := r.Group("/v1", auth)</code>'],
    ['JSON body into a struct, then rules', '<code>json.NewDecoder</code> and your own checks', '<code>c.ShouldBindJSON(&amp;in)</code> with <code>binding:"required,email"</code> tags'],
    ['Query and path values into a struct', 'Read and convert each value by hand', '<code>c.ShouldBindQuery(&amp;q)</code>, <code>c.ShouldBindUri(&amp;u)</code>'],
    ['Request log and panic recovery', 'Write two middleware', '<code>gin.Default()</code> adds Logger and Recovery'],
    ['One error reply for the whole API', 'Your own helper', '<code>c.Error(err)</code> plus one error middleware']])}
{note('Gin is not faster in a way you will feel in most services. The database and the network take far more time than routing. Choose Gin for the binding, groups, middleware and the large community, not for speed.', 'tip')}
{setup('Go and Gin on your computer', [
    ('Windows', 'Install Go 1.27 from go.dev/dl (the .msi file), open a new PowerShell, run <code>go version</code>. Make a folder, then <code>go mod init example.com/hello</code> and <code>go get github.com/gin-gonic/gin@v1.12.0</code>.'),
    ('macOS', '<code>brew install go</code> or the .pkg from go.dev/dl. Then the same <code>go mod init</code> and <code>go get github.com/gin-gonic/gin@v1.12.0</code> in Terminal.'),
    ('Linux', 'Unpack the tarball from go.dev/dl into /usr/local and add /usr/local/go/bin to PATH, or use your package manager if it has Go 1.27. Then <code>go mod init</code> and <code>go get</code> as above.'),
    ('Every system', 'Gin v1.12.0 needs Go 1.25 or newer. Copy <code>serve.go</code> and <code>main.go</code> from the first example, run <code>go run .</code>, and in a second terminal run the <code>curl</code> lines. Windows 10 and 11 ship <code>curl.exe</code>.')])}
''', kw=['Gin', 'ServeMux', 'net/http', 'framework', 'why Gin', 'install Gin'])

K.lesson('first', 'Your first Gin server, really running', f'''
{talk('Here is a whole Gin server. gin dot Default makes an engine with two middleware already attached: Logger, which prints one line per request, and Recovery, which turns a panic into a 500 reply instead of a crash. r dot GET adds a route. The handler gets a gin dot Context, which holds the request, the response writer and many helpers. c dot JSON writes the status, the content type and the body in one call. The small serve function in serve dot go starts the server on PORT and stops it cleanly on Control C. Every chapter in this part uses the same file.')}
{goserve('hello', {'go.mod': gomod('hello', GIN), 'serve.go': SERVE_GO, 'main.go': HELLO}, [
    {'path': '/ping', 'note': 'c.JSON wrote the status, the JSON content type and the body.'},
    {'path': '/hello/asha?lang=hi', 'note': ':name became asha. DefaultQuery found lang=hi.'},
    {'path': '/hello/ravi', 'note': 'No lang in the query, so DefaultQuery gave the default en.'},
    {'m': 'POST', 'path': '/ping', 'note': 'Only GET is registered for /ping. Gin answers 404 here, because HandleMethodNotAllowed is off by default.'}],
    notes={'serve.go': {'signal.NotifyContext': 'ctx is cancelled on Ctrl+C or SIGTERM, the signal Kubernetes and Docker send.',
                        'ReadHeaderTimeout': 'A client that sends headers too slowly is cut off. go vet style linters ask for it.',
                        'srv.Shutdown(shut)': 'Stop taking new connections and wait for open requests, at most 5 seconds.'},
           'main.go': {'gin.Default()': 'An engine with Logger and Recovery attached.',
                       'r.GET("/ping"': 'Method, path and handler. A handler is func(c *gin.Context).',
                       'c.Param("name")': 'The value of :name in the path.',
                       'c.DefaultQuery': 'A query value, or the default when it is missing.',
                       'serve(r)': 'The engine is an http.Handler, so the standard http.Server runs it.'}},
    title='hello: a Gin server, go run on the build machine')}
<p>Read the server log at the bottom. In debug mode Gin prints every route and the number of handlers in its chain: <code>(3 handlers)</code> means Logger, Recovery and your function. Set <code>GIN_MODE=release</code> in production to turn the debug lines off.</p>
{note('The engine returned by gin.Default() is a plain http.Handler. So everything you learned in the HTTP chapter still applies: timeouts on http.Server, graceful Shutdown, httptest in tests.', 'tip')}
''', kw=['gin.Default', 'gin.Context', 'c.JSON', 'c.Param', 'DefaultQuery', 'GIN_MODE', 'graceful shutdown'])

K.lesson('router', 'How the router finds a handler', f'''
{talk('A post office sorts a letter by country, then city, then street, and never reads every address in the building. Gin does the same with paths. It keeps one radix tree per HTTP method, where shared beginnings of paths are stored only once. To find a handler it walks down the tree and eats the path piece by piece. Static pieces are tried first, then a colon parameter, which takes one segment, then a star catch all, which takes the rest. Try your own paths in the animation.')}
{viz('gintree')}
{goserve('routes', {'go.mod': gomod('routes', GIN), 'serve.go': SERVE_GO, 'main.go': ROUTES}, [
    {'path': '/users/new', 'note': 'The static route wins over :id, so new is not taken as an id.'},
    {'path': '/users/42', 'note': ':id took one segment.'},
    {'path': '/users/42/orders'},
    {'path': '/static/css/site.css', 'note': '*filepath took the rest, with its leading slash.'},
    {'path': '/users/42/', 'note': 'RedirectTrailingSlash: GET gets 301 to the path without the slash. Other methods get 307.'},
    {'m': 'DELETE', 'path': '/users/42', 'note': 'With HandleMethodNotAllowed on, a known path with the wrong method is 405 with an Allow header.'},
    {'path': '/nothing/here', 'note': 'NoRoute handles every path that matches nothing.'}],
    notes={'main.go': {'gin.New()': 'An engine with no middleware. You choose them.',
                       'HandleMethodNotAllowed = true': 'Answer 405 instead of 404 when only the method is wrong.',
                       '"/users/new"': 'A static route next to a parameter route at the same place. Gin v1.12 allows it and tries the static one first.',
                       '"/static/*filepath"': 'A catch all must be the last part of the path.',
                       'r.NoRoute': 'Your own 404 reply, in the same JSON shape as the rest of the API.',
                       'r.Routes()': 'Every route Gin knows. Handy for tests and docs.'}},
    env={'GIN_MODE': 'release'}, title='routes: static, :param, *catch all, 301, 405 and NoRoute')}
{table(['Pattern', 'Matches', 'Does not match'], [
    ['<code>/users/:id</code>', '<code>/users/42</code>, <code>/users/asha</code>', '<code>/users</code>, <code>/users/42/x</code>'],
    ['<code>/static/*filepath</code>', '<code>/static/</code>, <code>/static/a/b.css</code>', '<code>/static</code> (301 to <code>/static/</code>)'],
    ['<code>/users/new</code> and <code>/users/:id</code>', 'Both, static first', ''],
    ['<code>/a/:x</code> and <code>/a/:y</code>', 'Gin panics when the second is added: <code>\':y\' in new path \'/a/:y\' conflicts with existing wildcard \':x\'</code>', '']])}
{deep('why a radix tree and not a list or a map', '<p>A list of routes would be checked one by one, so the cost grows with the number of routes. A map needs exact keys and cannot hold <code>:id</code>. A radix tree, also called a compressed trie, stores common prefixes once and branches only where paths differ. Finding a handler touches at most one node per piece of the path, so it costs about the length of the path. Gin took this design from httprouter. The Go 1.22 ServeMux uses a different design with precedence rules (the most specific pattern wins), and is fast enough for almost every service as well.</p>')}
''', kw=['radix tree', 'router', ':param', '*catch all', 'RedirectTrailingSlash', 'HandleMethodNotAllowed', 'NoRoute', '405'])

K.lesson('groups', 'Route groups and API versions', f'''
{talk('A school has floors, and every room on one floor shares the same stairs and the same rules. A route group is a floor. Every route in the group shares a path prefix and the middleware attached to the group. That is how teams keep slash api slash v1 and slash api slash v2 side by side while old phone apps still call version 1. The braces after a group are only a visual block, Go does not need them, but most Gin code uses them to show which routes belong together.')}
{goserve('groups', {'go.mod': gomod('groups', GIN), 'serve.go': SERVE_GO, 'main.go': GROUPS}, [
    {'path': '/api/v1/books', 'note': 'Version 1 returns a plain array.'},
    {'path': '/api/v2/books', 'note': 'Version 2 wraps it with a count. Old clients keep working on v1.'},
    {'path': '/healthz', 'note': '204 No Content: a health check for the load balancer, outside the API groups.'}],
    notes={'main.go': {'api := r.Group("/api")': 'Every route added to api starts with /api.',
                       'v1 := api.Group("/v1")': 'Groups nest: this one is /api/v1.',
                       'r.GET("/healthz"': 'Health checks stay outside auth, so the load balancer can always reach them.'}},
    env={'GIN_MODE': 'release'}, title='groups: /api/v1 and /api/v2 side by side')}
{note('Middleware given to a group runs only for that group. Put public routes, such as health checks and login, outside the group that needs a token. The next chapter does exactly that.', 'tip')}
''', kw=['route groups', 'r.Group', 'API versioning', 'v1', 'v2', 'health check'])

K.lesson('bind', 'Binding and validation', f'''
{talk('A clerk at a counter does two checks. First, can I read this form at all. Second, does every box follow its rule. Gin does the same. ShouldBindJSON decodes the body into your struct, and then the validator checks the binding tags on each field: required, min and max length, email, one of a list, greater or equal. If decoding fails, the client sent broken JSON, and the honest answer is 400. If a rule fails, the JSON was fine but the values were not, and the clear answer is 422 with a list of fields. Change the body in the animation to see which rule stops it.')}
{viz('ginbind')}
{goserve('bind', {'go.mod': gomod('bind', GIN, VAL), 'serve.go': SERVE_GO, 'main.go': BIND}, [
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "Asha", "email": "asha@example.com", "age": 29, "plan": "pro"}', 'note': 'Every rule passes.'},
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "A", "email": "not-an-email", "plan": "gold"}', 'note': 'Three rules break. The reply lists each field by its JSON name and the rule.'},
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "Asha", "email": ', 'note': 'Broken JSON. No rule is checked, the answer is 400.'},
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "Asha", "email": "asha@example.com", "age": "old", "plan": "pro"}', 'note': 'A string where a number belongs is a decoding error, so 400 as well.'},
    {'path': '/users/7/posts?page=2', 'note': 'ShouldBindUri and ShouldBindQuery: size took its default of 20.'},
    {'path': '/users/0/posts?size=500', 'note': 'id 0 fails required, not gt=0, because 0 is the zero value of int and required checks for it first. ShouldBindUri returned the error, so the bad size was never checked. Bind and check one struct at a time, or merge them into one struct if you want every error at once.'}],
    notes={'main.go': {'binding:"required,min=2,max=40"': 'Rules for the validator, separated by commas.',
                       'binding:"omitempty,gte=13,lte=130"': 'omitempty: check the range only when age is given.',
                       'form:"page,default=1"': 'Query value page, 1 when it is missing.',
                       'uri:"id"': 'Path value :id, converted to int.',
                       'errors.As(err, &ve)': 'Rule errors come as validator.ValidationErrors. Anything else is a reading error.',
                       'RegisterTagNameFunc': 'Report the json name, so clients see email and not Email.',
                       'c.ShouldBindJSON(&in)': 'Should... returns the error and lets you choose the reply.'}},
    env={'GIN_MODE': 'release'}, title='bind: JSON, query and path values with rules')}
{table(['Method', 'On error', 'Use it when'], [
    ['<code>c.ShouldBindJSON(&amp;v)</code>', 'Returns the error. You write the reply', 'Almost always, so every error has your API\u2019s shape'],
    ['<code>c.BindJSON(&amp;v)</code>', 'Writes 400 with a plain text body and aborts', 'Quick tools where the reply shape does not matter'],
    ['<code>c.ShouldBindQuery(&amp;q)</code>', 'Returns the error', 'Fields with <code>form:"name"</code> tags'],
    ['<code>c.ShouldBindUri(&amp;u)</code>', 'Returns the error', 'Fields with <code>uri:"id"</code> tags'],
    ['<code>c.ShouldBindBodyWithJSON(&amp;v)</code>', 'Returns the error, keeps the body', 'When the body must be read twice']])}
{story('A regular expression that took down a network', '2 July 2019, Cloudflare', '<p>A new rule for Cloudflare\u2019s web application firewall held a regular expression that backtracked badly. When it went live at 13:42 UTC, CPU on every core that served HTTP traffic rose to nearly 100 percent and visitors saw 502 errors for 27 minutes. One of the fixes Cloudflare listed was to switch to a regex engine with run time guarantees, such as re2 or the Rust engine.</p><p>Go\u2019s <code>regexp</code> package is built on the same RE2 ideas, so its matching time grows only with the size of the input. That matters for validation, because every rule runs on input from strangers. Still limit body sizes, and keep rules simple.</p>', 'https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019')}
''', kw=['ShouldBindJSON', 'binding tags', 'validator', 'ValidationErrors', '422', 'ShouldBindQuery', 'ShouldBindUri', 'RegisterTagNameFunc'])

K.lesson('errors', 'One way to answer errors', f'''
{talk('If every handler writes its own error reply, a big API ends up with ten different error shapes, and every client has to learn them all. A calmer design: handlers only report what went wrong, with c dot Error, and return. One middleware, placed outside the handlers, looks at c dot Errors after c dot Next returns and writes one reply in one shape. Here the shape is RFC 9457 problem details, a standard JSON format with type, title, status and detail. The database error at the end is a good example. The client gets a plain 500, and the address of the database never leaks out.')}
{goserve('errs', {'go.mod': gomod('errs', GIN), 'serve.go': SERVE_GO, 'main.go': ERRS}, [
    {'m': 'POST', 'path': '/items/1/reserve', 'note': 'Happy path: 200 and the stock goes down.'},
    {'m': 'POST', 'path': '/items/9/reserve', 'note': 'ErrNotFound became 404 problem details.'},
    {'m': 'POST', 'path': '/items/2/reserve', 'note': 'ErrConflict became 409.'},
    {'m': 'POST', 'path': '/items/1/reserve?db=down', 'note': 'An unknown error is 500 with no detail. The real cause stays in the server.'},
    {'m': 'POST', 'path': '/items/abc/reserve', 'note': 'AbortWithStatusJSON wrote the reply itself, so the error middleware leaves it alone.'}],
    notes={'main.go': {'c.Next()': 'Run the handlers first. Look at the errors when they return.',
                       'c.Writer.Written()': 'If a handler already replied, do not write a second reply.',
                       'c.Errors.Last().Err': 'The error the handler reported with c.Error.',
                       'errors.Is(err, ErrNotFound)': 'Wrapped errors still match their sentinel.',
                       'application/problem+json': 'The media type of RFC 9457 problem details.',
                       'c.Error(fmt.Errorf': 'Report and return. No reply is written here.'}},
    env={'GIN_MODE': 'release'}, title='errs: c.Error and one problem details middleware')}
{note('A map like stock shared by all requests needs a mutex in a real server, because Gin runs every request in its own goroutine. It is left out here only to keep the example short. The data chapter moves it into Postgres.', 'warn')}
''', kw=['c.Error', 'c.Errors', 'error middleware', 'problem details', 'RFC 9457', 'AbortWithStatusJSON', 'errors.Is'])

K.lesson('versus', 'Gin or the standard library', f'''
{talk('Here is the hello route again, written with only the standard library. It is a few lines longer, it has no dependency, and since Go 1.22 the ServeMux understands methods and path values. Both are good choices. Teams pick Gin when they want binding and validation tags, route groups and the many ready made middleware. Teams stay with the standard library when the service is small, when they want the fewest dependencies, or when security reviews of every module are expensive.')}
{goserve('stdlib', {'go.mod': gomod('stdlib'), 'serve.go': SERVE_GO, 'main.go': STDLIB}, [
    {'path': '/hello/asha?lang=hi'},
    {'m': 'POST', 'path': '/hello/asha', 'note': 'The Go 1.22 ServeMux answers 405 on its own, with Allow: GET, HEAD, because a GET pattern also serves HEAD.'}],
    notes={'main.go': {'"GET /hello/{name}"': 'Method and wildcard in the pattern, Go 1.22 and newer.',
                       'r.PathValue("name")': 'The standard library version of c.Param.'}},
    title='stdlib: the same route with net/http only')}
{versus('Standard library ServeMux', ['No dependency, no upgrades to track', 'Methods and {id} wildcards, 405 for free', 'You write JSON helpers and validation', 'Middleware is func(http.Handler) http.Handler'],
        'Gin v1.12.0', ['About forty module paths in go.sum, counted on the build machine', 'Groups, binding tags, c.JSON, Recovery, Logger', 'gin-contrib has CORS, sessions, gzip and more', 'Its own gin.HandlerFunc, wraps net/http middleware with gin.WrapH'])}
{table(['Gin v1.12.0 changes worth knowing (from its CHANGELOG)', 'What it means for you'], [
    ['<code>c.GetError</code> and <code>c.GetErrorSlice</code>', 'Read typed values out of the context without your own type assertion'],
    ['Binding with <code>encoding.TextUnmarshaler</code> in uri and query', 'Your own types, such as a date, can bind from the query'],
    ['Option to use the escaped path', 'Routes can match on <code>%2F</code> encoded paths when you turn it on'],
    ['Recovery ignores <code>http.ErrAbortHandler</code>', 'A deliberate abort no longer fills the log with a stack'],
    ['Needs Go 1.25 or newer', 'Older toolchains must stay on an older Gin']])}
{scene('picking a framework for a new team service', '<p>A payments team starts a small internal service with five routes. They pick the standard library, because their security review counts every module. A product team starts a public API with fifty routes, versioned groups and many input rules. They pick Gin, and write one error middleware on the first day. Both write handlers that take an interface for storage, so tests stay simple either way. The testing chapter of this part shows how.</p>')}
''', kw=['ServeMux vs Gin', 'standard library', 'dependencies', 'Gin 1.12 changes', 'gin.WrapH'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Start a Gin server, add GET and POST routes, read <code>c.Param</code> and <code>c.Query</code>, reply with <code>c.JSON</code>.</p>',
        '<p>Group routes by version, bind JSON, query and path values with rules, answer 400 and 422 correctly, use one error middleware.</p>',
        '<p>Know the radix tree and its rules (static first, one name per wildcard), 301 and 405 settings, custom validators and field names, problem details, and when the standard library is enough.</p>',
        '<p>Design the API surface for many teams: versioning policy, OpenAPI from the same structs, contract tests, dependency review of every module, and a plan for framework upgrades.</p>')}
{grow('Routes and JSON replies.', 'Binding, validation and errors for a real API.', 'API design and framework choice for a team.')}
{task('match', 'e', 'Match a path pattern', '<p>Complete <code>match</code> so that a pattern like <code>/users/:id</code> matches a path with the same number of segments, where a segment starting with a colon matches any non empty segment. The program must print <code>true true false false</code>.</p>', fmt_go("""
package main

import (
    "fmt"
    "strings"
)

func match(pattern, path string) bool {
    return pattern == path
}

func main() {
    fmt.Println(match("/users/:id", "/users/42"), match("/users/:id/orders", "/users/7/orders"),
        match("/users/:id", "/users/42/orders"), match("/users/:id", "/users/"))
    _ = strings.Split
}
"""), fmt_go("""
package main

import (
    "fmt"
    "strings"
)

func match(pattern, path string) bool {
    ps, xs := strings.Split(pattern, "/"), strings.Split(path, "/")
    if len(ps) != len(xs) {
        return false
    }
    for i := range ps {
        if strings.HasPrefix(ps[i], ":") {
            if xs[i] == "" {
                return false
            }
            continue
        }
        if ps[i] != xs[i] {
            return false
        }
    }
    return true
}

func main() {
    fmt.Println(match("/users/:id", "/users/42"), match("/users/:id/orders", "/users/7/orders"),
        match("/users/:id", "/users/42/orders"), match("/users/:id", "/users/"))
    _ = strings.Split
}
"""), 'true true false false\n', 'Split both on slash, compare the counts, then compare segment by segment.')}
{task('status', 'm', 'Pick 400 or 422', '<p>Complete <code>statusFor</code>: return 400 when the body is not valid JSON, 422 when the JSON is valid but <code>name</code> is missing or shorter than 2 characters, and 201 otherwise. It must print <code>201 400 422 422</code>.</p>', fmt_go("""
package main

import (
    "encoding/json"
    "fmt"
)

func statusFor(body string) int {
    return 201
}

func main() {
    fmt.Println(statusFor(`{"name":"Asha"}`), statusFor(`{"name":`), statusFor(`{"name":"A"}`), statusFor(`{}`))
    _ = json.Unmarshal
}
"""), fmt_go("""
package main

import (
    "encoding/json"
    "fmt"
)

func statusFor(body string) int {
    var in struct {
        Name string `json:"name"`
    }
    if err := json.Unmarshal([]byte(body), &in); err != nil {
        return 400
    }
    if len(in.Name) < 2 {
        return 422
    }
    return 201
}

func main() {
    fmt.Println(statusFor(`{"name":"Asha"}`), statusFor(`{"name":`), statusFor(`{"name":"A"}`), statusFor(`{}`))
    _ = json.Unmarshal
}
"""), '201 400 422 422\n', 'Decode first. Only then check the rule.')}
{lab('a small books API in Gin', '<ol><li>Start from the <code>groups</code> example. Add <code>POST /api/v1/books</code> that binds the fields <code>title</code> and <code>year</code> with <code>binding:"required,min=1"</code> and <code>binding:"gte=1450,lte=2026"</code>.</li><li>Answer 201 with a Location header, 400 for broken JSON and 422 with a field list.</li><li>Add <code>GET /api/v1/books/:id</code> with <code>ShouldBindUri</code> and a 404 through <code>c.Error</code> and one error middleware.</li><li>Run it with <code>go run .</code> and test every status with curl. Write the curl lines and the replies into a README.</li></ol>')}
<h3>Assignments</h3>
<ol class="go-assign">
<li><b>Easy.</b> Add <code>r.NoMethod</code> next to <code>HandleMethodNotAllowed</code> and make the 405 reply use the same JSON shape as your 404.</li>
<li><b>Medium.</b> Register a custom validator tag <code>isbn13</code> with <code>RegisterValidation</code> and use it on a book field. Prove it with one good and one bad request.</li>
<li><b>Hard.</b> Write the same three routes with the standard library and with Gin. Count the lines, the modules in go.sum, and list what each version does on a wrong method, a trailing slash and broken JSON.</li>
</ol>
''', kw=['beginner', 'expert', 'lab', 'assignments', 'path matching task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Gin</b>: an http.Handler with fast routing, groups, binding, middleware and helpers. <code>gin.Default()</code> adds Logger and Recovery.',
    '<b>Router</b>: one radix tree per method. Static first, then <code>:param</code>, then <code>*catch all</code>. 301 for trailing slashes, 405 only when you turn it on.',
    '<b>Groups</b>: shared prefix and middleware, used for <code>/api/v1</code> and <code>/api/v2</code>.',
    '<b>Binding</b>: <code>ShouldBindJSON</code>, <code>ShouldBindQuery</code>, <code>ShouldBindUri</code> plus <code>binding</code> tags. Broken JSON 400, broken rules 422.',
    '<b>Errors</b>: handlers call <code>c.Error</code>, one middleware writes problem details. Never leak internal errors.',
    '<b>Choice</b>: the Go 1.22 ServeMux is enough for small services. Gin pays off in larger APIs.'],
    'Go services 1.2: middleware and auth.')}
''', kw=['summary'])

K.quiz('e', 'What does gin.Default() add that gin.New() does not?', ['A database', 'The Logger and Recovery middleware', 'TLS', 'A cache'], 1, 'Two middleware.', 'gin.New() starts with no middleware at all.')
K.quiz('e', 'How do you read :id from /users/:id in a Gin handler?', ['c.Query("id")', 'c.Param("id")', 'r.PathValue("id")', 'c.Get("id")'], 1, 'Path values are params.', 'r.PathValue is the standard library version.')
K.quiz('e', 'Which call writes status 200 and a JSON body?', ['c.String(200, x)', 'c.JSON(http.StatusOK, x)', 'c.Status(200)', 'c.Next()'], 1, 'The JSON helper.', 'It also sets Content-Type to application/json.')
K.quiz('e', 'What is a route group for?', ['Faster JSON', 'A shared path prefix and shared middleware for many routes', 'Load balancing', 'Logging only'], 1, 'Prefix plus middleware.', 'For example /api/v1 with auth.')
K.quiz('m', 'A body is valid JSON but email fails the email rule. Best status?', ['400', '422 Unprocessable Content', '404', '500'], 1, 'Readable but wrong.', '400 is for a body that cannot be read at all.')
K.quiz('m', 'Routes /users/new and /users/:id both exist. What does GET /users/new run?', ['The :id handler with id new', 'The /users/new handler, static routes are tried first', 'Gin panics at start', '404'], 1, 'Static first.', 'The request below proves it on Gin v1.12.0.')
K.quiz('m', 'Only GET /ping exists. What does POST /ping get by default in Gin?', ['405', '404, because HandleMethodNotAllowed is false by default', '200', '301'], 1, 'Check the default.', 'Set r.HandleMethodNotAllowed = true to get 405 with an Allow header.')
K.quiz('m', 'Why use ShouldBindJSON instead of BindJSON?', ['It is faster', 'It returns the error so you write the reply in your API\u2019s own shape', 'It skips validation', 'It reads the body twice'], 1, 'Control the reply.', 'BindJSON writes a plain 400 and aborts.')
K.quiz('h', 'An error middleware calls c.Next() and then reads c.Errors. Why check c.Writer.Written() too?', ['For speed', 'A handler may already have written a reply, and a second reply would be wrong', 'To log', 'Gin requires it'], 1, 'One reply per request.', 'AbortWithStatusJSON writes the reply itself.')
K.quiz('h', 'Why is a request with GET /users/42/ answered with 301?', ['A bug', 'RedirectTrailingSlash is on by default and /users/42 exists', 'Gin needs HTTPS', 'The path is too long'], 1, 'Default setting.', 'Other methods get 307 so the body is kept.')
K.quiz('h', 'Why does the error middleware send no detail for an unknown error?', ['To save bytes', 'Internal messages can leak addresses, SQL and secrets to strangers', 'JSON cannot hold it', 'RFC 9457 forbids detail'], 1, 'Defensive.', 'Log the detail on the server with the request id instead.')
K.quiz('x', 'Interview: why is routing speed rarely a reason to pick Gin over the standard library?', ['Gin is slower', 'Database and network time are far larger than the time to match a route', 'The standard library has no router', 'Go is compiled'], 1, 'Where time goes.', 'Pick a framework for features, team habits and maintenance.')

K.calc('e', 'A radix tree holds /api/v1/users and /api/v1/posts. How many characters does the shared node api/v1/ hold?', '7', 'Count a, p, i, slash, v, 1, slash.', ['api is 3 characters.', 'Two slashes and v1 add 4.', eq('3 + 4 = 7')], check=7)
K.calc('e', 'gin.Default() plus one handler on a route. How many handlers are in the chain?', '3', 'Logger, Recovery, yours.', ['Logger is 1.', 'Recovery is 2.', eq('your handler makes 3')], check=3)
K.calc('m', 'A group /api has a group /v2 with route /books/:id. What is the full pattern length in characters?', '17', '/api/v2/books/:id.', ['/api is 4, /v2 is 3.', '/books is 6, /:id is 4.', eq('4 + 3 + 6 + 4 = 17')], check=17)
K.calc('m', 'A sign up body breaks 3 binding rules. How many entries are in the 422 errors list?', '3', 'One per failed field rule.', ['The validator checks every field.', 'Each failed field gives one FieldError.', eq('3 entries')], check=3)
K.calc('h', 'Page size defaults to 20 and is capped at 100. A client asks for 2,450 items in pages of 100. How many requests does it need?', '25', 'Round up.', ['2,450 / 100 = 24.5.', 'A last partial page is still a request.', eq('25 requests')], check=25)
K.calc('h', 'A list scan checks 300 routes one by one. A tree walk for /api/v1/users/42 visits one node per piece: /, api/v1/, users, /, :id. How many fewer checks does the tree make?', '295', '300 minus 5.', ['The list may check all 300.', 'The tree visits 5 nodes.', eq('300 - 5 = 295')], check=295)

K.must('Engine', 'gin.Default() = gin.New() + Logger + Recovery. The engine is an http.Handler: run it with http.Server and Shutdown.')
K.must('Routes', 'r.GET("/users/:id", h), c.Param, c.Query, c.DefaultQuery. Static before :param before *catch all. HandleMethodNotAllowed is off by default.')
K.must('Groups', 'v1 := r.Group("/api/v1", mw...). Health checks and login outside protected groups.')
K.must('Binding', 'ShouldBindJSON, ShouldBindQuery (form tags), ShouldBindUri (uri tags). binding:"required,email,min=2,oneof=a b". 400 for unreadable, 422 for rules.')
K.must('Errors', 'c.Error(err) and return. One middleware: c.Next(), check c.Errors and c.Writer.Written(), write problem details. No internal details to clients.')

T = K.topic(
    slug='go-gin', topic='go-gin', step=(1, 'Gin and middleware', 'go-s1', 'Gin routing, binding and errors, then middleware and auth.', 'Advanced'),
    title='Gin: routing, binding, validation and errors', short='Gin', badge='1.1', minutes=70,
    lead='Build a real Gin v1.12.0 service: how its radix tree router matches paths, route groups and versions, binding JSON, query and path values with validation tags, one error middleware with problem details, and when the standard library ServeMux is the better choice.',
    desc='Go Gin v1.12.0 web framework tutorial: gin.Default gin.New, radix tree router, :param *catchall, RedirectTrailingSlash, HandleMethodNotAllowed 405, NoRoute, route groups API versioning, ShouldBindJSON ShouldBindQuery ShouldBindUri, binding tags validator v10, ValidationErrors 422, c.Error error middleware, RFC 9457 problem details, Gin vs net/http ServeMux',
    summary='Gin v1.12.0: router, groups, binding and validation, one error middleware, compared with the stdlib ServeMux.',
    keywords=['Gin', 'gin-gonic', 'router', 'binding', 'validation', 'route groups', 'problem details'],
    recap='<p>Gin adds a fast tree router, groups, binding with rules and middleware on top of net/http. Answer 400 for unreadable input, 422 for broken rules, and write every error in one shape.</p>',
    added='2026-12-25')
