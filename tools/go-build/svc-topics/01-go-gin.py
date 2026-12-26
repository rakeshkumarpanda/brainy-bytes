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
from gakit import setup, lab
from gokit import chapter, task, sh, see
from svckit import goserve, svcmod, SERVE_GO, gomod, fmt_go, story, fill, sol, spread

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

    r.GET("/users/:id", func(c *gin.Context) {
        c.String(http.StatusOK, "user "+c.Param("id"))
    })
    r.GET("/users/new", func(c *gin.Context) {
        c.String(http.StatusOK, "the sign up form")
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
        default:
            log.Printf("%s %s: %v", c.Request.Method, c.FullPath(), err)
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
ERRS = ERRS.replace('    "errors"\n', '    "errors"\n    "fmt"\n    "log"\n')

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

BYHAND = """
package main

import (
    "encoding/json"
    "net/http"
    "strings"
)

type SignUp struct {
    Name  string `json:"name"`
    Email string `json:"email"`
    Plan  string `json:"plan"`
}

func main() {
    mux := http.NewServeMux()
    mux.HandleFunc("POST /signups", func(w http.ResponseWriter, r *http.Request) {
        var in SignUp
        if err := json.NewDecoder(r.Body).Decode(&in); err != nil {
            http.Error(w, "the body is not valid JSON", http.StatusBadRequest)
            return
        }
        if in.Name == "" {
            http.Error(w, "name is required", http.StatusUnprocessableEntity)
            return
        }
        if !strings.Contains(in.Email, "@") {
            http.Error(w, "email is not valid", http.StatusUnprocessableEntity)
            return
        }
        if in.Plan != "free" && in.Plan != "pro" {
            http.Error(w, "plan must be free or pro", http.StatusUnprocessableEntity)
            return
        }
        w.Header().Set("Content-Type", "application/json")
        w.WriteHeader(http.StatusCreated)
        json.NewEncoder(w).Encode(map[string]string{"name": in.Name, "plan": in.Plan})
    })
    serve(mux)
}
"""

STALE = """
package main

import (
    "fmt"
    "net/http"
    "net/http/httptest"

    "github.com/gin-gonic/gin"
)

func main() {
    later := make(chan bool)
    done := make(chan bool)

    r := gin.New()
    r.GET("/orders/:id", func(c *gin.Context) {
        if c.Param("id") == "1" {
            safe := c.Copy()
            go func() { // work that goes on after the reply
                <-later
                fmt.Println("c.Param in the goroutine:   ", c.Param("id"))
                fmt.Println("copy.Param in the goroutine:", safe.Param("id"))
                done <- true
            }()
        }
        c.Status(http.StatusAccepted)
    })

    for _, path := range []string{"/orders/1", "/orders/2"} {
        rec := httptest.NewRecorder()
        r.ServeHTTP(rec, httptest.NewRequest("GET", path, nil))
        fmt.Println("answered", path, rec.Code)
    }
    later <- true
    <-done
}
"""

CONFLICT = """
package main

import (
    "fmt"

    "github.com/gin-gonic/gin"
)

func try(name string, paths ...string) {
    defer func() {
        if err := recover(); err != nil {
            fmt.Printf("%s\\n  panic: %v\\n", name, err)
        }
    }()
    r := gin.New()
    for _, p := range paths {
        r.GET(p, func(c *gin.Context) {})
    }
    fmt.Printf("%s\\n  accepted\\n", name)
}

func main() {
    try("a static name beside a parameter", "/users/:id", "/users/new")
    try("two names for one parameter", "/users/:id", "/users/:name/orders")
    try("the same route twice", "/users", "/users")
    try("a catch all in the middle", "/static/*path/info")
}
"""

LATE = """
package main

import (
    "net/http"

    "github.com/gin-gonic/gin"
)

func needKey(c *gin.Context) {
    if c.GetHeader("X-Staff-Key") != "open-sesame" {
        c.AbortWithStatusJSON(http.StatusUnauthorized, gin.H{"error": "staff only"})
    }
}

func page(name string) gin.HandlerFunc {
    return func(c *gin.Context) { c.JSON(http.StatusOK, gin.H{"page": name}) }
}

func main() {
    r := gin.New()
    admin := r.Group("/admin")

    admin.GET("/report", page("the sales report")) // written before Use
    admin.Use(needKey)
    admin.GET("/staff", page("the staff list")) // written after Use

    serve(r)
}
"""

LIMITS = """
package main

import (
    "errors"
    "net/http"

    "github.com/gin-gonic/gin"
)

type PlainPrice struct {
    Price int `json:"price" binding:"required,gte=0"`
}

type PointerPrice struct {
    Price *int `json:"price" binding:"required,gte=0"`
}

func reply(c *gin.Context, price int, err error) {
    var big *http.MaxBytesError
    switch {
    case errors.As(err, &big):
        c.JSON(http.StatusRequestEntityTooLarge, gin.H{"error": "the body is too large", "limit": big.Limit})
    case err != nil:
        c.JSON(http.StatusUnprocessableEntity, gin.H{"error": err.Error()})
    default:
        c.JSON(http.StatusOK, gin.H{"price": price})
    }
}

func main() {
    r := gin.New()
    r.Use(func(c *gin.Context) {
        c.Request.Body = http.MaxBytesReader(c.Writer, c.Request.Body, 64) // 64 bytes, to see it happen
    })
    r.PUT("/plain", func(c *gin.Context) {
        var in PlainPrice
        err := c.ShouldBindJSON(&in)
        reply(c, in.Price, err)
    })
    r.PUT("/pointer", func(c *gin.Context) {
        var in PointerPrice
        if err := c.ShouldBindJSON(&in); err != nil {
            reply(c, 0, err)
            return
        }
        reply(c, *in.Price, nil)
    })
    serve(r)
}
"""

COST_STD = """
package main

import (
    "fmt"
    "net/http"
)

func main() {
    http.HandleFunc("GET /ping", func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "pong") })
    http.ListenAndServe(":8080", nil)
}
"""
COST_GIN = """
package main

import "github.com/gin-gonic/gin"

func main() {
    r := gin.New()
    r.GET("/ping", func(c *gin.Context) { c.String(200, "pong") })
    r.Run(":8080")
}
"""

CSS_FILES = {'go.mod': gomod('hello', GIN), 'serve.go': SERVE_GO, 'main.go': HELLO}
REL = {'GIN_MODE': 'release'}

K.lesson('why', 'What a web framework takes over', fill('''
<p>Picture a small restaurant on its first evening. The owner stands at the door, writes down every booking by hand, checks each one, carries the plates and also says sorry when something is burnt. With six guests this works well. A month later there are sixty guests, and the owner notices that most of the evening goes into the same few movements. Read the booking. Check that a name and a time are there. Find the table. Apologise in the same words. None of these movements has anything to do with cooking.</p>
<p>So the owner hires a head waiter who has done all of this a thousand times. The kitchen stays exactly as it was. The head waiter stands between the door and the kitchen, checks the bookings against a list of rules, finds the table quickly and has one calm sentence for every kind of trouble.</p>
<p>Your Go service is the restaurant. The guests are <b>HTTP requests</b>, the messages that a browser or an app sends to a server. The kitchen is your own code, the part that knows what an order or a book is. In Go each piece of code that answers one kind of request is called a <b>handler</b>. The head waiter is a <b>web framework</b>, which is code written by others that receives the request first, does the repeated work and then calls your handler. This chapter is about <b>Gin</b>, the framework that most Go teams meet first.</p>
<p>The picture is wrong in one point, and it matters later. A head waiter thinks for himself. Gin does not. It follows the few lines that you give it, and if the rule for a field is missing, Gin lets everything through without a word.</p>
<h3>The same work, done by hand</h3>
<p>Go can serve HTTP without any framework. The package <code>net/http</code> in the standard library contains a complete server, and a <b>router</b> called <code>ServeMux</code>. A router is the part that looks at the path of a request, such as <code>/signups</code>, and decides which handler runs. You met both in the chapter on HTTP servers. Before we add a framework, let us feel what is missing. The program below accepts a sign up form as JSON, the text format with names and values in curly braces. It checks three fields and answers. We send one good form and two bad ones.</p>
[[byhand]]
<p>The first answer is right. Status 201 means that something new was created. Look at the second answer now. The form had three mistakes: the name was empty, the email was the word nobody, and there is no plan called gold. The reply names only the first one. A person who fills in this form repairs the name, presses the button, gets the next complaint, repairs that and gets the third. The program stops at the first problem, because a chain of <code>if</code> statements with <code>return</code> can do nothing else.</p>
<p>The third answer is worse. The email is a single @ sign and the server said 201 Created. The check only asks whether an @ exists somewhere. Nobody writes a weak check on purpose. It happens on the fourth form of the day, when the rules have been typed so often that nobody looks closely any more.</p>
<p>There is a quieter flaw as well. The good answer is JSON, and the bad answers are plain text, as the header <code>Content-Type: text/plain</code> shows. A phone app that reads this API has to understand two languages, one for success and one for trouble.</p>
<h3>What we would build next</h3>
<p>Each flaw has a repair, and the repairs lead in one direction. We need a list of rules for each field, so we write the rules next to the fields in the struct. Now something has to read those rules and check them all, so we write a small checker. It returns a list of problems, so we need one function that turns such a list into a reply. Other handlers want the same things, so we move them into a package. Then we want a log line for each request, and a safety net for a handler that crashes. After a few weeks we own a small framework, written by us, tested by nobody else.</p>
<p>Gin is that package, written and used by many people. It adds five things to the standard library: a router that also knows groups of routes, a step called <b>binding</b> that fills a struct from the request and checks rules, helpers that write JSON, a list of small functions called <b>middleware</b> that run around every handler, and a place where handlers can report errors. That is all. It has no database layer, no user accounts, no page templates of its own invention and no opinion about your folders.</p>
<p>It also replaces nothing below it. A Gin server is still the server from <code>net/http</code>. The connections, the reading of headers, the timeouts and HTTP/2 all stay in the standard library, and Gin only sits in the place where <code>ServeMux</code> would sit. So all that you learned in the earlier chapters remains true, and you can leave Gin again without rewriting your business code, provided that you keep that code out of the handlers.</p>
<h3>What it costs</h3>
<p>Every framework has a price, and it should be on the table before the first line. Other people\u2019s code enters your program, and you have to update it when a security problem is found. New colleagues have to learn its ways. Some habits of Gin are surprising, and this chapter points at each of them as we meet it. The last lesson measures the price in packages and in megabytes, so that you can decide with numbers.</p>
<p>A common belief is that people choose Gin because it is fast. Its router is fast indeed. Yet a request that asks a database usually spends more time there than in any router, so the speed of the router is hardly ever what a user feels. People stay with Gin because of the binding, the groups and the many finished pieces of middleware.</p>
[[table]]
<p>Read the table from left to right as a list of trades. In each row the standard library can do the job, and you write the glue. If only the first row matters for your service, you need no framework. If rows three and five come up in every handler, Gin pays for itself quickly.</p>
[[setup]]
<p>To keep in mind: a framework takes over the repeated work around your handlers and calls them at the right moment. Gin does this on top of the standard server, so nothing below it changes. You pay with a dependency and with habits that you have to know.</p>
[[see1]][[see2]]
''', byhand=goserve('byhand', {'go.mod': gomod('byhand'), 'serve.go': SERVE_GO, 'main.go': BYHAND}, [
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "Asha", "email": "asha@example.com", "plan": "pro"}', 'note': 'A good form: 201 Created.'},
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "", "email": "nobody", "plan": "gold"}', 'note': 'Three mistakes, and only the first one is named.'},
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "Ravi", "email": "@", "plan": "free"}', 'note': 'A single @ passes for an email address.'}],
    only=['main.go'], notes={'main.go': {'"POST /signups"': 'Method and path in one pattern, possible since Go 1.22.',
                       'NewDecoder(r.Body).Decode(&in)': 'Read the body and fill the struct. The & lets Decode change our variable.',
                       'if in.Name == ""': 'The first rule. When it fails, the function returns, so the rules below never run.',
                       'strings.Contains(in.Email, "@")': 'A weak rule. It is true for a lonely @ as well.'}},
    title='byhand: a sign up form with only the standard library'),
 table=table(['You need', 'Standard library (net/http)', 'Gin v1.12.0'], [
    ['Routes with methods and path values', '<code>mux.HandleFunc("GET /users/{id}", h)</code>, <code>r.PathValue("id")</code>', '<code>r.GET("/users/:id", h)</code>, <code>c.Param("id")</code>'],
    ['Groups of routes with shared middleware', 'Write a helper that wraps handlers', '<code>v1 := r.Group("/v1", auth)</code>'],
    ['JSON body into a struct, then rules', '<code>json.NewDecoder</code> and your own checks', '<code>c.ShouldBindJSON(&amp;in)</code> with <code>binding:"required,email"</code> tags'],
    ['Query and path values into a struct', 'Read and convert each value by hand', '<code>c.ShouldBindQuery(&amp;q)</code>, <code>c.ShouldBindUri(&amp;u)</code>'],
    ['Request log and panic recovery', 'Write two middleware', '<code>gin.Default()</code> adds Logger and Recovery'],
    ['One error reply for the whole API', 'Your own helper', '<code>c.Error(err)</code> plus one error middleware']]),
 setup=setup('Go and Gin on your computer', [
    ('Windows', 'Install Go 1.27 from go.dev/dl (the .msi file), open a new PowerShell and run <code>go version</code>. Make a folder, then run <code>go mod init example.com/hello</code> and <code>go get github.com/gin-gonic/gin@v1.12.0</code> in it.'),
    ('macOS', '<code>brew install go</code> or the .pkg from go.dev/dl. Then the same <code>go mod init</code> and <code>go get github.com/gin-gonic/gin@v1.12.0</code> in Terminal.'),
    ('Linux', 'Unpack the tarball from go.dev/dl into /usr/local and add /usr/local/go/bin to PATH, or use your package manager if it has Go 1.27. Then <code>go mod init</code> and <code>go get</code> as above.'),
    ('Every system', 'Gin v1.12.0 needs Go 1.25 or newer. Copy <code>serve.go</code> and <code>main.go</code> from the next lesson, run <code>go run .</code>, and in a second terminal run the <code>curl</code> lines. Windows 10 and 11 ship <code>curl.exe</code>. In PowerShell write <code>curl.exe</code>, because plain <code>curl</code> can mean another command there.')]),
 see1=see('golang', 'go-http', 'HTTP servers with net/http', 'Handlers, ServeMux patterns with methods and wildcards since Go 1.22, timeouts and graceful shutdown. This chapter builds on it.'),
 see2=see('golang', 'go-rest', 'REST APIs with JSON', 'Status codes, decode, validate, store and reply, written by hand.')),
 kw=['Gin', 'ServeMux', 'net/http', 'framework', 'why Gin', 'install Gin'])

K.lesson('first', 'Your first Gin server, and the tray it hands you', fill('''
<p>In a canteen you take a tray at the entrance. You put your soup on it, carry it to the till, pay, eat and give the tray back. Somebody wipes it, and a minute later another guest carries it with another soup. Nobody buys a new tray for each guest, because there are hundreds of guests and wiping is cheaper than buying.</p>
<p>Gin works with such trays. For each request it takes an object called <code>gin.Context</code>, lays everything about this request on it and hands it to your handler. The request itself is on it, the pieces of the path, the tool that writes the reply and a place for notes. By custom the variable is called <code>c</code>, and nearly each line in a Gin handler begins with it. After the reply the object is wiped and used again. Remember the wiping. At the end of this lesson it will explain a bug that has cost many teams a long night.</p>
<h3>The whole program</h3>
<p>Here is a complete service with two routes. A <b>route</b> is a pair of method and path that belongs to a handler. The file <code>serve.go</code> starts the server and stops it politely, and every chapter of this part uses the same file, so read it once with care. The file <code>main.go</code> holds the part that is about Gin. We send four requests: the plain one, one with a name and a language, one without the language, and one with the wrong method.</p>
[[hello]]
<h3>Reading the replies</h3>
<p>The first reply shows what <code>c.JSON</code> does in one call. It wrote the status 200, it wrote the header <code>Content-Type: application/json</code> with the character set, and it turned the value into JSON. The type <code>gin.H</code> is only a short name for <code>map[string]any</code>, a map from text to anything, which is handy for small replies.</p>
<p>In the second request the path was <code>/hello/asha</code>. The route says <code>/hello/:name</code>, and the colon marks a <b>path parameter</b>, a place where any text may stand. Gin cut out asha and stored it under name. The part after the question mark is the <b>query</b>, a list of extra settings. It carried <code>lang=hi</code>, so the reply says hi. The third request had no query at all, and <code>c.DefaultQuery</code> filled in en. If you use <code>c.Query</code> instead, a missing value comes back as empty text, and you cannot tell it from a value that was sent empty.</p>
<p>The fourth request may surprise you. The path <code>/ping</code> exists, only the method is wrong, yet the reply is 404 not found. HTTP has a better status for this case, 405 method not allowed. Gin can send it, but the setting is off until you turn it on. We do that in the next lesson.</p>
<h3>Reading the log</h3>
<p>Now look at the server\u2019s own log. In debug mode, which is the default, Gin prints each route when it is registered. At the end of such a line stands <code>(3 handlers)</code>, although we wrote only one function for each route. The other two came from <code>gin.Default()</code>. It attaches a <b>Logger</b>, which writes one line for each request with status and time, and a <b>Recovery</b>, which catches a crash in a handler and answers 500, so that the server keeps running. If you start with <code>gin.New()</code> instead, you get neither and choose for yourself.</p>
<p>The times in the log are tiny, a few dozen microseconds, and one microsecond is a millionth of a second. The request that found no route needed even less. This is the whole cost of Gin for a request without a database, and it shows again why the speed of a framework is seldom the thing to worry about.</p>
<p>Before you go live, set the environment variable <code>GIN_MODE=release</code>. It silences the lines about routes and the warnings. It changes nothing in how requests are answered.</p>
<h3>Why there is a serve.go</h3>
<p>Many examples end with <code>r.Run()</code>. It works, and it hides two things that a real service needs. The first is a limit on how long a client may take to send its headers. Without one, a client that sends a single letter every few seconds can hold a connection for as long as it likes, and a few thousand of these fill the server. The second is a clean stop. When a new version is rolled out, the platform sends the old program a signal called SIGTERM. <code>srv.Shutdown</code> then takes no new connections and waits for the open requests, here for at most five seconds. Without it the running requests are cut in the middle.</p>
<p>Both features belong to the standard <code>http.Server</code>. We can use them because the Gin engine is an <code>http.Handler</code>, which means that it has the one method <code>ServeHTTP</code> that the standard server wants to call. Tests use the same door, as you will see two chapters further on.</p>
<h3>The tray that comes back</h3>
<p>Now to the bug. Suppose that a handler answers at once and leaves some slow work, perhaps a receipt by email, to a goroutine. The goroutine needs the order number, and <code>c</code> is right there, so it uses <code>c</code>. Watch in the animation where the Context is at the moment when the goroutine finally looks at it. Then switch to a copy.</p>
[[viz]]
<p>The Context moved on to the second request while the goroutine was still waiting. The goroutine had no data of its own, it only knew where the tray stands. When it looked, there was a stranger\u2019s soup on it. Let us prove this with real code. The handler for order 1 starts a goroutine that waits until order 2 has been answered. It then prints the number twice, once from <code>c</code> and once from a copy.</p>
[[stale]]
<p>The first line from the goroutine says 2, although this goroutine was started for order 1. There was no error and no warning. In a real shop the receipt for order 1 would show the goods of another customer, and only when two requests come close together, so it would never happen on your laptop. The second line says 1, because <code>c.Copy()</code> made a new object before the handler returned.</p>
<h3>Under the surface</h3>
<p>The place where the trays wait is a <code>sync.Pool</code>, a box of used objects from the standard library. The method <code>ServeHTTP</code> of Gin 1.12 has only a few lines. It gets a Context from the pool, stores the request in it, calls <code>reset</code>, finds the route, runs the handlers and puts the Context back. This saves memory that the garbage collector would have to clean up later, and with thousands of requests a second that is worth a lot. The price is the rule that you have just seen, and the documentation of <code>Copy</code> says it in plain words: use it when the context goes to a goroutine.</p>
<p>In practice there is an even better habit. Read what you need into plain variables, such as <code>id := c.Param("id")</code>, and give only these to the goroutine. Then the function that sends the receipt does not know Gin at all, and it can be tested without a request.</p>
<p>People often believe that Go protects them here, because each request runs in its own goroutine. Separate goroutines protect local variables. They do not protect an object that two of them point to. The race detector, which you start with <code>go run -race</code>, can find such a case, but only if the two accesses happen while it is watching.</p>
<p>To keep in mind: one Context belongs to one request and only until the handler returns. Take values out of it, or copy it, before anything outlives the handler. And run the engine inside your own <code>http.Server</code>, so that you keep the timeouts and the clean stop.</p>
''', viz=viz('gsvctx'), hello=goserve('hello', CSS_FILES, [
    {'path': '/ping', 'note': 'c.JSON wrote the status, the JSON content type and the body.'},
    {'path': '/hello/asha?lang=hi', 'note': ':name became asha. DefaultQuery found lang=hi.'},
    {'path': '/hello/ravi', 'note': 'No lang in the query, so DefaultQuery gave the default en.'},
    {'m': 'POST', 'path': '/ping', 'note': 'Only GET is registered for /ping. Gin answers 404 here, because HandleMethodNotAllowed is off by default.'}],
    notes={'serve.go': {'signal.NotifyContext': 'ctx is cancelled on Ctrl+C or SIGTERM, the signal that Kubernetes and Docker send.',
                        'ReadHeaderTimeout': 'A client that sends its headers too slowly is cut off.',
                        'srv.Shutdown(shut)': 'Take no new connections and wait for open requests, at most 5 seconds.'},
           'main.go': {'gin.Default()': 'An engine with Logger and Recovery attached.',
                       'r.GET("/ping"': 'Method, path and handler. A handler is a function that takes a *gin.Context.',
                       'c.Param("name")': 'The value of :name in the path.',
                       'c.DefaultQuery': 'A query value, or the default when it is missing.',
                       'serve(r)': 'The engine is an http.Handler, so the standard http.Server runs it.'}},
    title='hello: a Gin server, go run on the build machine'),
 stale=svcmod('stale', {'go.mod': gomod('stale', GIN), 'main.go': STALE}, env=REL, only=['main.go'],
    notes={'main.go': {'safe := c.Copy()': 'A new object with the values of this request, made while they are still there.',
                       '<-later': 'Wait until the main function has answered the second request.',
                       'httptest.NewRecorder()': 'Calls the router directly, without a network. The testing chapter explains it.'}},
    title='stale: a goroutine that kept c')),
 kw=['gin.Default', 'gin.Context', 'c.JSON', 'c.Param', 'DefaultQuery', 'GIN_MODE', 'graceful shutdown', 'c.Copy', 'sync.Pool', 'goroutine'])

K.lesson('router', 'How the router finds a handler', fill('''
<p>A letter arrives at the sorting office with the address India, Pune, Station Road, 42. Nobody compares it with every house in the world. One person looks at the country and puts it into a bag. In the next office somebody looks only at the city, then somebody at the street. After four short looks the letter is in the right hand, and it would still be four looks if the country had twice as many houses.</p>
<p>A path such as <code>/api/v1/users/42</code> is an address of the same kind, read from left to right, from the general to the special. The router of Gin sorts like the post office. The bags are its memory of shared beginnings, and the hand at the end is your handler. One thing differs. Post offices are split at fixed borders such as the country. Gin splits at any letter where two routes stop being equal.</p>
<h3>Why not a list, and why not a map</h3>
<p>The simplest router is a list. Compare the path with the first route, then with the second, and so on. With 300 routes a request for the last one needs 300 comparisons, and so does each request for a path that does not exist, because only the end of the list can prove that. A robot that tries random addresses would then cause the most work of all.</p>
<p>The next idea is a map from the path to the handler. It finds an entry in one step. But the key would have to be exact, and nobody can write down one key for each user from <code>/users/1</code> to <code>/users/9000000</code>. We need entries with holes in them, and a map has no holes.</p>
<p>So we keep the idea of the post office. Write the routes below each other and look at their beginnings. Many start with <code>/api/v1/</code>. Store this piece once and hang the different endings under it. Do the same with the endings, and a tree grows. Such a tree is called a <b>radix tree</b>. Each box in it, called a <b>node</b>, holds a piece of text that all routes below it share. A place with a colon becomes a node of its own that accepts any text up to the next slash.</p>
<h3>Walk through the tree</h3>
<p>The animation holds seven routes. Watch the line that says what is left to match. It gets shorter with each step, and the path is never compared with a route that it cannot be. Then type a path that does not exist and see how early the search ends.</p>
[[viz]]
<p>For the path with user 42 the router ate the slash, then the shared piece, then users, and then it stood in front of two kinds of children. It always tries the fixed text first and the hole second. Only when no fixed text fits does it take <code>:id</code>. This one rule makes routes such as <code>/users/new</code> possible.</p>
<h3>The rules in a real server</h3>
<p>The next program has a parameter route, a fixed route at the same place, a longer route and a route with a star. The star is a <b>catch all</b>: it takes the whole rest of the path, slashes included, and is meant for files. Note that <code>/users/:id</code> is written above <code>/users/new</code>. If the order counted, new would be taken for an id. We also switch on the 405 answer and give our own reply for unknown paths.</p>
[[routes]]
<p>The first reply is the sign up form, so the order in the file did not matter. The tree has no order of lines, only the rule that fixed text comes first. The third reply shows that a route may go on after a parameter. The fourth shows what the star took: <code>/css/site.css</code>, with its leading slash. Remember this slash when you join the value to a folder name, and never join it without a check, because the text comes from a stranger.</p>
<p>The fifth request had one slash too many, <code>/users/42/</code>. There is no such route, but Gin noticed that the path without the last slash exists. It answered 301, moved permanently, with the better address in the <code>Location</code> header. A browser follows by itself, while a small script may not. For methods other than GET the status is 307, which tells the client to send the same method and body again.</p>
<p>The sixth request used DELETE on a path that only knows GET. Now that <code>HandleMethodNotAllowed</code> is on, the reply is 405 and the <code>Allow</code> header names the method that would work. To find this out Gin walks the trees of the other methods too, and that only happens after the first search has failed. The last request matches nothing, and the function from <code>NoRoute</code> answers in JSON like the rest of our API.</p>
<h3>When two routes cannot live together</h3>
<p>A tree can hold only what it can decide. If two routes would leave a doubt, Gin does not guess. It stops the program at the start. We try four pairs and catch the panic, so that all four messages are visible.</p>
[[conflict]]
<p>The first pair is fine, as we know. The second pair fails because one place in the tree would have two names, id and name, and Gin allows only one name for a hole at one position. Choose one word for one thing in all routes and you will never see it. The third pair is a plain double entry, often the result of copied lines. The fourth fails because a star eats everything, so nothing behind it could ever match.</p>
<p>A panic at the start looks harsh and is kind. The mistake shows up on your screen or in the first test that builds the router, long before a customer meets it. This is also why one tiny test that only builds your router is worth having.</p>
<h3>Under the surface</h3>
<p>Gin keeps one tree for each HTTP method, so a GET request never looks at the DELETE routes. While routes are added, a node is split when a new route shares only a part of its text. Each node counts the routes below it, and the children with more routes are tried earlier. The design comes from an older package named httprouter. The work of a search depends on the length of the path and on the number of splits in it, and hardly on the number of routes.</p>
<p>The standard <code>ServeMux</code> solves the same task differently since Go 1.22. There the most specific pattern wins, whatever the order, and patterns that overlap without a winner also cause a panic. For the common cases both behave in the same way.</p>
[[table]]
<p>The table collects the patterns that you have just seen at work. When you design paths, prefer fixed words for actions and a parameter only for ids. A place that holds both an id and a fixed word works, as the first two routes show, but then no user may ever have the id new.</p>
<p>Many people think that the first matching route wins, because it is so in some other frameworks. In Gin the order of the routes does not decide. The order of middleware does, and the next lesson shows how sharp that difference is.</p>
<p>To keep in mind: Gin eats a path from left to right in a tree of shared beginnings, fixed text first, then a parameter, then a star. Doubtful routes stop the program at the start. The 405 answer and your own 404 are two lines that you have to write yourself.</p>
''', viz=viz('gintree'), routes=goserve('routes', {'go.mod': gomod('routes', GIN), 'serve.go': SERVE_GO, 'main.go': ROUTES}, [
    {'path': '/users/new', 'note': 'The static route wins over :id, although it is written below it.'},
    {'path': '/users/42', 'note': ':id took one segment.'},
    {'path': '/users/42/orders'},
    {'path': '/static/css/site.css', 'note': '*filepath took the rest, with its leading slash.'},
    {'path': '/users/42/', 'note': 'RedirectTrailingSlash: GET gets 301 to the path without the slash. Other methods get 307.'},
    {'m': 'DELETE', 'path': '/users/42', 'note': 'With HandleMethodNotAllowed on, a known path with the wrong method is 405 with an Allow header.'},
    {'path': '/nothing/here', 'note': 'NoRoute handles every path that matches nothing.'}],
    only=['main.go'], notes={'main.go': {'gin.New()': 'An engine with no middleware. You choose them.',
                       'HandleMethodNotAllowed = true': 'Answer 405 instead of 404 when only the method is wrong.',
                       '"/users/new"': 'A fixed route next to a parameter route at the same place.',
                       '"/static/*filepath"': 'A catch all must be the last part of the path.',
                       'r.NoRoute': 'Your own 404 reply, in the same JSON shape as the rest of the API.',
                       'r.Routes()': 'Every route Gin knows. Handy for tests and docs.'}},
    env=REL, title='routes: static, :param, *catch all, 301, 405 and NoRoute'),
 conflict=svcmod('conflict', {'go.mod': gomod('conflict', GIN), 'main.go': CONFLICT}, env=REL, only=['main.go'],
    notes={'main.go': {'recover()': 'Catch the panic, only so that all four cases can be shown in one run.',
                       'r.GET(p, ': 'Registering a route that leaves a doubt makes Gin panic.'}}, title='conflict: which routes can share a tree'),
 table=table(['Pattern', 'Matches', 'Does not match'], [
    ['<code>/users/:id</code>', '<code>/users/42</code>, <code>/users/asha</code>', '<code>/users</code>, <code>/users/42/x</code>'],
    ['<code>/static/*filepath</code>', '<code>/static/</code>, <code>/static/a/b.css</code>', '<code>/static</code> (301 to <code>/static/</code>)'],
    ['<code>/users/new</code> beside <code>/users/:id</code>', 'Both, fixed text first', ''],
    ['<code>/users/:id</code> beside <code>/users/:name/orders</code>', '', 'Panic at the start, two names for one place']])),
 kw=['radix tree', 'router', ':param', '*catch all', 'RedirectTrailingSlash', 'HandleMethodNotAllowed', 'NoRoute', '405', 'route conflict'])

K.lesson('groups', 'Route groups, versions and the order of Use', fill('''
<p>Think of a school with several corridors. In the corridor of the laboratories everybody wears a coat, and a teacher stands at the entrance to check it. The rule is written once at the entrance and not on each of the ten doors. If an eleventh laboratory is built in that corridor, the rule is already there.</p>
<p>A <b>route group</b> is a corridor for routes. It has a common beginning of the path, for example <code>/api/v1</code>, and a common list of functions that run before the handler, called <b>middleware</b>. The rule at the entrance is such a function. We only need a tiny one in this lesson, and the next chapter is all about them. In one respect the comparison deceives, and that is the most important point of this lesson. A new rule at a real entrance holds for old doors as well. In Gin it does not.</p>
<h3>Why a service needs corridors</h3>
<p>Say your phone app calls <code>/books</code> and gets a plain list. Now the web team wants the number of books too, so the reply has to become an object with a list and a count. If you change the reply, each app that is already installed breaks at that moment, because it expects a list. You cannot update the phones of other people. The way out is to serve both shapes for a while, the old one under <code>/api/v1/books</code> and the new one under <code>/api/v2/books</code>. This is called <b>API versioning</b>.</p>
<p>Without groups each route would repeat its long prefix and its list of checks. With forty routes there are forty chances to forget one of them. A group writes both once.</p>
[[groups]]
<p>Both versions answered from the same data. Version 1 sent the bare list that old apps expect. Version 2 wrapped it into an object, and such an object can get further fields later without breaking anyone, which is why many teams never return a bare list at all. The third request went to <code>/healthz</code>. This address is for the <b>load balancer</b>, the machine that spreads requests over several copies of your service. It asks every few seconds whether this copy is alive. Status 204 means that all is well and there is nothing to read. The route stands outside the groups on purpose. If it sat behind a login, the load balancer would be refused and would take a healthy server out of service.</p>
<p>The braces after <code>api := r.Group("/api")</code> are not part of Gin. They are an ordinary block in Go, used here only to show the eye which lines belong together.</p>
<h3>A guard who came too late</h3>
<p>Now the surprise. The group below holds two pages that only staff may read. The function <code>needKey</code> looks for a key in a header and refuses the request without it. The method <code>Use</code> attaches it to the group. Read the three lines in <code>main</code> slowly, and guess which pages are safe before you look at the answers.</p>
[[late]]
<p>The staff list behaves well. Without the key the answer is 401, and with the key it is 200. The sales report is open to the whole world. The code has a guard, the group has a guard, and a quick look during a review would not find the hole. Only the log gives a hint. Gin printed <code>(1 handlers)</code> for the report and <code>(2 handlers)</code> for the staff list.</p>
<p>Look at the same thing step by step. The animation shows the list of the group above and the lists of the routes below. Move the <code>Use</code> line to three different places and watch which lists it reaches.</p>
[[viz]]
<p>The answer lies in the moment of copying. When the report was registered, the list of the group was still empty, and the route took a copy of that empty list. Later the group got its guard. The copy did not change, because it is a copy.</p>
<h3>Under the surface</h3>
<p>The source of Gin makes this very plain. A group is a small struct with a base path, a list of handlers and a pointer to the engine. <code>Use</code> appends to the list. <code>GET</code> calls a function named <code>combineHandlers</code>, which makes a new slice, copies the list of the group into it and adds the handler of the route. This finished slice is what the tree stores. While requests are served, no group is asked any more. A request finds its slice in the tree and runs through it from front to back.</p>
<p>The design is good for speed, since all the work is done once at the start. It has two consequences. The first is the order of lines. The second is the same story one level up: a group made with <code>r.Group</code> copies the list of its parent at that moment, so middleware added to the parent later does not reach the child.</p>
<p>There is a small limit too. A chain may have at most 62 functions, because Gin counts the position in one byte and keeps the number 63 as the mark for a stopped request. Nobody reaches this with sensible code. If you do, the program panics at the start with the words too many handlers.</p>
<h3>Habits that keep the corridor safe</h3>
<p>Give the guard in the same line that makes the group, as in <code>r.Group("/admin", needKey)</code>. Then no route can come before it. Keep public routes and protected routes in separate groups, so that a new route has to be placed in one of them on purpose. And write one test that walks through <code>r.Routes()</code> and sends a request without a login to each protected path. If one of them answers 200, the test fails. This test costs twenty lines and finds each later mistake of this kind.</p>
<p>Versions have a price as well. Two versions mean two sets of handlers to maintain, two documents and twice the tests. Add fields to an existing reply where you can, since clients ignore fields that they do not know. Start a new version only when something has to be removed or change its meaning. Announce an end date for the old one, and watch in your logs who still calls it before you switch it off.</p>
<p>A common belief is that <code>Use</code> switches something on for the whole group, before or after. It only adds to a list, and the list is read when a route is registered.</p>
<p>To keep in mind: a group shares a prefix and a list of middleware. Each route copies that list when it is registered, so guards come first. Keep health checks and login outside of the protected groups.</p>
''', viz=viz('gsvgroup'), groups=goserve('groups', {'go.mod': gomod('groups', GIN), 'serve.go': SERVE_GO, 'main.go': GROUPS}, [
    {'path': '/api/v1/books', 'note': 'Version 1 returns a plain list.'},
    {'path': '/api/v2/books', 'note': 'Version 2 wraps it with a count. Old clients keep working on v1.'},
    {'path': '/healthz', 'note': '204 No Content: a health check for the load balancer, outside the API groups.'}],
    only=['main.go'], notes={'main.go': {'api := r.Group("/api")': 'Every route added to api starts with /api.',
                       'v1 := api.Group("/v1")': 'Groups nest: this one is /api/v1.',
                       'r.GET("/healthz"': 'Health checks stay outside auth, so the load balancer can always reach them.'}},
    env=REL, title='groups: /api/v1 and /api/v2 side by side'),
 late=goserve('late', {'go.mod': gomod('late', GIN), 'serve.go': SERVE_GO, 'main.go': LATE}, [
    {'path': '/admin/staff', 'note': 'No key: refused, as it should be.'},
    {'path': '/admin/staff', 'h': {'X-Staff-Key': 'open-sesame'}, 'note': 'With the key the page opens.'},
    {'path': '/admin/report', 'note': 'No key, and the report is readable. The guard is not in the copy of this route.'}],
    only=['main.go'], notes={'main.go': {'func needKey': 'A toy guard that compares one header. The next chapter builds a real one.',
                       'c.AbortWithStatusJSON': 'Write the reply and stop the chain, so the page handler does not run.',
                       'admin.GET("/report"': 'Registered while the list of the group is still empty.',
                       'admin.Use(needKey)': 'From here on, new routes get the guard.'}}, title='late: one line in the wrong place')),
 kw=['route groups', 'r.Group', 'Use', 'middleware order', 'API versioning', 'v1', 'v2', 'health check', 'load balancer'])

K.lesson('bind', 'Binding: from strange text to a struct you can trust', fill('''
<p>At the counter of a passport office two different things can go wrong with your form. The clerk may not be able to read it at all, because coffee ran over the page. Or she can read every word, and the date of birth lies in the future. In the first case she gives the paper back and says, I cannot read this. In the second she puts a finger on one box and says, this value cannot be right. Both times you have to do something, but it is not the same thing.</p>
<p>Your handler is that clerk. Text arrives from a stranger, and before your code may use it, two questions need an answer. Can this text be read as the thing we expect. And are the values allowed. Gin calls the whole step <b>binding</b>, because it ties the values of the request to the fields of a Go struct. The second half of it is called <b>validation</b>, the check of each value against its rules.</p>
<h3>Rules that live beside the fields</h3>
<p>In the first lesson the rules stood in a chain of <code>if</code> statements, far away from the struct they belonged to. In Go a field can carry a <b>tag</b>, a short text in back quotes behind its type. You already know the tag <code>json:"name"</code>, which tells the JSON package what the field is called outside. Gin reads a second tag named <code>binding</code>. The rules in it are separated by commas. So <code>binding:"required,min=2,max=40"</code> says that the name must be there and must have from 2 to 40 characters. Now a reader sees the shape and the rules in one place, and no handler can use the struct with other rules by accident.</p>
<p>The check itself is not done by Gin. It hands the filled struct to a package called <code>validator</code>, which knows a long list of rules: <code>email</code>, <code>oneof</code> for a choice from a list, <code>gte</code> and <code>lte</code> for greater or equal and less or equal, <code>uuid</code>, <code>url</code> and many more. Let us watch it work. In the animation you can edit the JSON text. First break the text itself by deleting a quotation mark. Then repair it and break one rule instead.</p>
[[viz]]
<p>With broken text no rule was ever looked at. That makes sense, since there were no values yet. With readable text every field was checked, even after the first one had failed. This is the point where the chain of <code>if</code> statements lost. The person at the form learns about all mistakes at once.</p>
<h3>Two answers for two kinds of trouble</h3>
<p>HTTP has a number for each of the two cases. Status 400, bad request, says that the server could not read what you sent. Status 422, unprocessable content, says that it was readable and that the values do not make sense. Not every API makes this difference, and some use 400 for both. The difference is useful, because the first is nearly always a bug in the client program and the second is a mistake of a person. The program below keeps them apart in one small function called <code>bad</code>. It also binds two other sources, the path and the query.</p>
[[bind]]
<p>The first form was fine, 201. The second broke three rules, and the reply is a list with three entries. Each names the field and the rule. A web page can use this list to put a red line under exactly those three boxes. Notice that it says <code>email</code> in small letters, as in the JSON. By default the validator reports the name of the Go field, <code>Email</code>, which means nothing to a client. The function that we register at the start of <code>main</code> tells it to use the outside name.</p>
<p>The third body stops in the middle, so it is unreadable, 400. The fourth is good JSON, yet the age is the word old where a number belongs. The JSON package cannot put a word into an <code>int</code>, so this is a reading problem too and gives 400. The validator never saw it.</p>
<p>The last two requests carry no body. For <code>/users/7/posts?page=2</code> the number 7 came from the path, 2 from the query, and the size was missing, so the default of 20 stepped in. All three are real numbers in Go, already converted. In the very last request both the id and the size are wrong, and the reply complains only about the id. The two values live in two structs that are bound one after the other, and the handler returned after the first. If you want both complaints together, bind both structs first and join the errors.</p>
<h3>The trap of the empty value</h3>
<p>Look closely at that last reply. The id was 0, and the rule that failed is <code>required</code>, not <code>gt=0</code>. But the id was there. It was zero. Here you meet the most common surprise of this library. In Go a variable that nobody has set holds the <b>zero value</b> of its type: 0 for numbers, empty text for strings, false for booleans. After the JSON has been read, nobody can tell a field that was missing from a field that was sent as 0. So <code>required</code> means that the value must not be the zero value.</p>
<p>For a name this is what you want. For the price of a free sample it is wrong. The next program shows the trap and the way out. It has the same rule twice, once on an <code>int</code> and once on a <code>*int</code>, a pointer to an int. A pointer has one more state than a number. It can be <code>nil</code>, which means that nothing was sent. The program also limits the size of a body, to only 64 bytes so that we can see it happen.</p>
[[limits]]
<p>With the plain number, a price of 0 was refused, although the client did everything right. With the pointer, 0 was accepted, and the empty object <code>{}</code> was refused, which is exactly what we meant. The rule is short: if zero or false is a sensible value, use a pointer together with <code>required</code>. If a missing value may count as zero, leave <code>required</code> away.</p>
<p>The fifth request sent a field called colour that the struct does not have. It was ignored without a word. This is the normal behaviour of the JSON package in Go. It helps when old servers meet new clients, and it hides spelling mistakes. When you want the strict way, set <code>binding.EnableDecoderDisallowUnknownFields = true</code> once at the start.</p>
<p>The last body was longer than 64 bytes. <code>http.MaxBytesReader</code> stopped the reading, the binding failed with an error of type <code>*http.MaxBytesError</code>, and our function turned it into 413. Without such a limit, one client can send a body of several gigabytes and your server will patiently try to keep it in memory. Gin sets no limit for JSON bodies by itself. One megabyte is a generous choice for most APIs.</p>
<h3>Which method to call</h3>
<p>Gin offers the binding methods in two families. Those that begin with <code>ShouldBind</code> return the error and leave the reply to you. Those that begin with <code>Bind</code> write a 400 themselves and stop the chain. The second family looks convenient and gives you replies in a shape that you did not choose, so use the first.</p>
[[table]]
<p>For a new handler you need only the first, the third and the fourth row. The last row exists because a body is a stream. It can be read once, like a letter that burns after reading, and that method keeps a copy for a second reader.</p>
<h3>What validation cannot do</h3>
<p>The rule <code>email</code> checks the form of an address. It does not know whether the mailbox exists. Only a letter with a link can prove that. In the same way no tag can tell whether a user name is still free, because between your check and your save another request may take it. Such rules belong to the database, and the chapter on the data layer shows how to turn its refusal into a clear reply.</p>
<p>Rules run on text from strangers, so they must also be cheap. The story below shows what one expensive rule can do.</p>
[[story]]
<p>To keep in mind: reading comes first and fails with 400, rules come second and fail with 422 and a full list. <code>required</code> means not zero, so use a pointer where zero is a real value. And put a limit on the size of each body.</p>
''', viz=viz('ginbind'), bind=goserve('bind', {'go.mod': gomod('bind', GIN, VAL), 'serve.go': SERVE_GO, 'main.go': BIND}, [
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "Asha", "email": "asha@example.com", "age": 29, "plan": "pro"}', 'note': 'Every rule passes.'},
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "A", "email": "not-an-email", "plan": "gold"}', 'note': 'Three rules break. The reply lists each field by its JSON name and the rule.'},
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "Asha", "email": ', 'note': 'Broken JSON. No rule is checked, the answer is 400.'},
    {'m': 'POST', 'path': '/signups', 'body': '{"name": "Asha", "email": "asha@example.com", "age": "old", "plan": "pro"}', 'note': 'A word where a number belongs cannot be read into an int, so 400 as well.'},
    {'path': '/users/7/posts?page=2', 'note': 'ShouldBindUri and ShouldBindQuery: size took its default of 20.'},
    {'path': '/users/0/posts?size=500', 'note': 'The id fails, and the handler returned before it looked at the size.'}],
    only=['main.go'], notes={'main.go': {'binding:"required,min=2,max=40"': 'Rules for the validator, separated by commas.',
                       'binding:"omitempty,gte=13,lte=130"': 'omitempty: check the range only when an age was given.',
                       'form:"page,default=1"': 'Query value page, 1 when it is missing.',
                       'uri:"id"': 'Path value :id, converted to int.',
                       'errors.As(err, &ve)': 'Broken rules come as validator.ValidationErrors. Anything else is a reading error.',
                       'RegisterTagNameFunc': 'Report the outside name, so clients see email and not Email.',
                       'c.ShouldBindJSON(&in)': 'Should... returns the error and lets you choose the reply.'}},
    env=REL, title='bind: JSON, query and path values with rules'),
 limits=goserve('limits', {'go.mod': gomod('limits', GIN), 'serve.go': SERVE_GO, 'main.go': LIMITS}, [
    {'m': 'PUT', 'path': '/plain', 'body': '{"price": 120}'},
    {'m': 'PUT', 'path': '/plain', 'body': '{"price": 0}', 'note': 'A price of 0 was sent, and required says no.'},
    {'m': 'PUT', 'path': '/pointer', 'body': '{"price": 0}', 'note': 'With a pointer, 0 is a value like any other.'},
    {'m': 'PUT', 'path': '/pointer', 'body': '{}', 'note': 'Nothing was sent, the pointer is nil, and required says no.'},
    {'m': 'PUT', 'path': '/pointer', 'body': '{"price": 120, "colour": "red"}', 'note': 'An unknown field is ignored.'},
    {'m': 'PUT', 'path': '/pointer', 'body': '{"price": 120, "note": "' + 'very ' * 12 + 'long"}', 'note': 'More than 64 bytes: 413 Content Too Large.'}],
    only=['main.go'], notes={'main.go': {'Price int ': 'A plain number. Missing and 0 look the same.',
                       'Price *int': 'A pointer. nil means that nothing was sent.',
                       'http.MaxBytesReader': 'After 64 bytes reading fails. In a real service write 1 << 20, one megabyte.',
                       'errors.As(err, &big)': 'The size error is still inside the binding error, so we can find it.'}},
    env=REL, title='limits: required with zero, unknown fields and a body limit'),
 table=table(['Method', 'On error', 'Use it when'], [
    ['<code>c.ShouldBindJSON(&amp;v)</code>', 'Returns the error. You write the reply', 'Almost always, so that every error has the shape of your API'],
    ['<code>c.BindJSON(&amp;v)</code>', 'Writes 400 and aborts', 'Quick tools where the reply does not matter'],
    ['<code>c.ShouldBindQuery(&amp;q)</code>', 'Returns the error', 'Fields with <code>form:"name"</code> tags'],
    ['<code>c.ShouldBindUri(&amp;u)</code>', 'Returns the error', 'Fields with <code>uri:"id"</code> tags'],
    ['<code>c.ShouldBindBodyWithJSON(&amp;v)</code>', 'Returns the error, keeps the body', 'When the body must be read twice']]),
 story=story('A regular expression that took down a network', '2 July 2019, Cloudflare', '<p>A new rule for the web application firewall of Cloudflare held a regular expression, a pattern for searching in text, that could need an enormous number of attempts for some inputs. When it went live at 13:42 UTC, the processors that served web traffic rose to nearly 100 percent, and visitors saw 502 errors for 27 minutes. One of the repairs that Cloudflare listed was a move to an engine for such patterns with a guaranteed run time.</p><p>The package <code>regexp</code> in Go is built on the same idea, so its matching time grows only with the length of the input. The lesson for validation stays: each rule runs on input that a stranger chose, so limit the size of the body and keep the rules simple.</p>', 'https://blog.cloudflare.com/details-of-the-cloudflare-outage-on-july-2-2019')),
 kw=['ShouldBindJSON', 'binding tags', 'validator', 'ValidationErrors', '422', 'ShouldBindQuery', 'ShouldBindUri', 'RegisterTagNameFunc', 'required zero value', 'MaxBytesReader', '413'])

K.lesson('errors', 'One place that answers errors', fill('''
<p>In a good hotel the staff follow a simple custom. If a lamp is broken, a tap drips or a room was booked twice, the person who notices it does not make a speech to the guest. She tells the front desk. The desk decides what the guest hears, always in the same polite form, and writes the full story into its book. The guest learns that the room will be changed. He does not learn that the booking system ran out of disk space.</p>
<p>A web service needs the same custom. The person who notices is a handler, the front desk is one piece of middleware, and the book is the log. The comparison is weak in one place only: at the desk people think, and our middleware can only follow a fixed table from error to status.</p>
<h3>What happens without a front desk</h3>
<p>Let each handler write its own replies and wait half a year. One handler sends <code>{"error": "not found"}</code>, the next sends <code>{"message": "no such item"}</code>, and a third sends plain text. The phone app now needs a special case for each. Then somebody writes the shortest possible line for the unexpected case, which is to send <code>err.Error()</code> to the client. One day the database is down, and the public can read an internal address, a user name or a piece of SQL. Such details help an attacker to plan the next step, and they help nobody else.</p>
<p>So we want two things. Each error should have the same shape, and an error that we did not plan should say nothing. For the shape there is a standard, <b>RFC 9457</b>, with the name problem details. It is a JSON object with a <code>type</code>, a <code>title</code>, the <code>status</code> and a <code>detail</code>, and it has its own content type, <code>application/problem+json</code>. A client that sees this type knows what it is reading.</p>
<h3>Report and return</h3>
<p>Gin has a small mailbox for errors in each Context. A handler calls <code>c.Error(err)</code>, which only puts the error into the list <code>c.Errors</code>. It writes no reply and it does not stop the function, so a <code>return</code> has to follow. Around the handler stands our middleware. It calls <code>c.Next()</code>, which runs everything further inside, and looks into the mailbox when that call comes back.</p>
<p>How does the middleware know which status fits. In the chapter on errors you learned to create fixed errors such as <code>ErrNotFound</code> and to wrap them with <code>%w</code>, which adds words around an error and keeps the original inside. The function <code>errors.Is</code> opens the wrapping and looks for that original. Follow one error on its way. Then change <code>%w</code> to <code>%v</code>, which copies only the text, and watch the same missing item turn into a different answer.</p>
[[viz]]
<p>With <code>%w</code> the middleware recognised the cause and chose 404. With <code>%v</code> the words were the same, but the original error was gone, so the middleware had to treat it as unknown and sent 500. One letter in the handler decided whether the customer hears that the item does not exist or that the shop is broken.</p>
<h3>The real thing</h3>
<p>This is the complete program. The shop has item 1 with three pieces and item 2 with none. The handler tries to reserve a piece. We cause each kind of trouble once, and <code>?db=down</code> plays a broken database.</p>
[[errs]]
<p>The first reply is the good case, and two pieces are left. Item 9 does not exist, so the reply is 404 with a detail that a person can read. Item 2 is sold out. The status 409, conflict, says that the request was fine but does not fit the present state, and that it may work later. In both cases the <code>detail</code> is the text of our own error, written by us with the client in mind.</p>
<p>Compare the fourth reply with the log. The client reads Internal Server Error, the status 500 and nothing more. In the log stands the whole truth, with the method, the route and the address <code>10.0.0.5:5432</code>. This split is the heart of the lesson. The people who can repair the database get all the details, and strangers get none.</p>
<p>The last reply has another shape. The id was not a number, and the handler used <code>AbortWithStatusJSON</code> to write a reply itself. The middleware saw <code>c.Writer.Written()</code> and left it alone, because a reply can be sent only once. It works, and it also shows how quickly a second shape creeps in. In your own service define an <code>ErrBadInput</code> and send it the same way as the others. One of the exercises asks for that.</p>
<h3>Under the surface</h3>
<p>Why does nothing explode when the handler forgets to write a reply. Gin holds the status in its own writer until the first byte of the body goes out. During this time the middleware may still choose. After the first byte the status line has left the building, and no code can call it back. You may know this from the message about superfluous headers that the standard library prints in such a case. So an error that happens in the middle of a long reply, for example while a big file is being sent, can no longer become a 500. All you can do is log it and cut the connection.</p>
<p>The order matters here too. In the program <code>Recovery</code> is outside and <code>Errors</code> is inside. If a handler panics, the code after <code>c.Next()</code> in the error middleware does not run, because the program is already running back through the calls. Recovery catches it further out. If you want panics in the same shape, let your own recovery write the same problem object.</p>
<h3>The price, and where people go wrong</h3>
<p>A central table has to be fed. If a new kind of error is not in it, clients see 500 for something that was their own mistake, and your alarm goes off at night for nothing. So watch the log for unknown errors and move the ones that are not faults into the table. Do not go to the other extreme and invent forty kinds. A client can do only a handful of different things: correct the input, log in, wait and try again, or give up. The statuses 400, 401, 403, 404, 409, 422, 429 and 500 cover nearly every case.</p>
<p>A common mistake is to call <code>c.Error</code> and forget the <code>return</code>. The handler then goes on, saves something or writes 200, and the client believes that all went well. Another is to log the same error in the store, in the service and in the handler, so that one failure looks like three. Wrap it on the way up, and log it once at the front desk.</p>
[[note]]
<p>To keep in mind: handlers report with <code>c.Error</code> and return. One middleware turns known errors into statuses and unknown ones into a silent 500 with a full log line. Wrap with <code>%w</code>, or the middleware cannot see the cause.</p>
''', viz=viz('gsverr'), errs=goserve('errs', {'go.mod': gomod('errs', GIN), 'serve.go': SERVE_GO, 'main.go': ERRS}, [
    {'m': 'POST', 'path': '/items/1/reserve', 'note': 'The good case: 200, and two are left.'},
    {'m': 'POST', 'path': '/items/9/reserve', 'note': 'ErrNotFound became 404 problem details.'},
    {'m': 'POST', 'path': '/items/2/reserve', 'note': 'ErrConflict became 409.'},
    {'m': 'POST', 'path': '/items/1/reserve?db=down', 'note': 'An unknown error is 500 without detail. The real cause is in the log below.'},
    {'m': 'POST', 'path': '/items/abc/reserve', 'note': 'AbortWithStatusJSON wrote the reply itself, so the error middleware leaves it alone.'}],
    only=['main.go'], notes={'main.go': {'c.Next()': 'Run the handlers first. Look at the errors when they return.',
                       'c.Writer.Written()': 'If a handler already replied, do not write a second reply.',
                       'c.Errors.Last().Err': 'The error that the handler reported with c.Error.',
                       'errors.Is(err, ErrNotFound)': 'Wrapped errors still match the original.',
                       'log.Printf("%s %s: %v"': 'The full text of an unknown error goes into the log, and only there.',
                       'application/problem+json': 'The content type of RFC 9457 problem details.',
                       'c.Error(fmt.Errorf': 'Report, then return. No reply is written here.'}},
    env=REL, title='errs: c.Error and one middleware for all errors'),
 note=note('The map <code>stock</code> is shared by all requests, and Gin runs each request in its own goroutine. A real server needs a mutex around it, or a database. It is left out here to keep the example short. The chapter on the data layer moves such a number into Postgres.', 'warn')),
 kw=['c.Error', 'c.Errors', 'error middleware', 'problem details', 'RFC 9457', 'AbortWithStatusJSON', 'errors.Is', '%w', '409'])

K.lesson('versus', 'Gin or the standard library, measured', fill('''
<p>If you hang one picture on a wall, a hammer is enough. If you furnish a whole house, you rent a van with a full tool box. The van needs fuel, a place to park and somebody who knows how to drive it. Nobody would call the hammer a worse tool. The question is only how many walls you have.</p>
<p>So let us count the walls. In this lesson we write the hello route once more without Gin, then we measure what the van costs, and at the end you get a way to decide that does not depend on taste.</p>
<h3>The same route without Gin</h3>
<p>Since Go 1.22 the standard <code>ServeMux</code> understands methods and named places in a path. Before that version many teams took a framework only because of the router. That reason is gone. The next program has no dependency at all, so its <code>go.mod</code> has only the name and the Go version.</p>
[[stdlib]]
<p>The first reply carries the same JSON as the one from Gin. The handler needed a few more lines: it reads the query, fills in the default and sets the content type by hand. The second reply is even better than the default of Gin. The standard router answered 405 and named the allowed methods by itself. HEAD is in the list, because a GET pattern also serves HEAD, which asks for the headers without a body.</p>
<p>For three routes this is a fine service. Now imagine the sign up form from the last lesson with four fields and nine rules, in twenty handlers. This is where the hand made version grows, and where we saw mistakes creep in.</p>
<h3>What Gin adds to your program</h3>
<p>Next we build two programs that do the same thing. Both answer pong on one address. One uses only the standard library and the other uses Gin. We count the packages that are compiled into each, the modules by other authors, and the size of the finished files in kilobytes.</p>
[[cost]]
<p>The small server consists of 191 packages, all from the Go project itself. The one with Gin has 323, so 132 more. They come from 19 modules, each with its own authors, releases and possible security notices. The finished file grew from about 5.7 to about 14.6 megabytes. For a server these nine megabytes hardly matter, since a container image has room for them. They matter for a small tool that people download, or for a function in the cloud that has to start quickly.</p>
<p>The number to think about is 19. Each of these modules can have a security problem that has nothing to do with your code. You will hear about it from <code>govulncheck</code>, the official checker that reads your program and tells you which known problems it can really reach. Run it in your build each day. Then an update is a small task on a normal morning and no emergency. The standard library has security fixes as well, and you get them by updating Go.</p>
<h3>What does not count</h3>
<p>You will find many charts on the internet that rank frameworks by requests per second. They measure an empty handler. If your handler asks a database and waits one millisecond, that single wait is more than ten times as long as the 64 microseconds or less that Gin needed for a whole request in the log of lesson two. Removing the framework would make such a request faster by a few percent at best. A missing index in the database, or a query inside a loop, costs a hundred times more.</p>
<p>The other wrong argument is that serious companies use this one or that one. Big companies have teams that maintain their own tools. Your question is what five people can understand and keep up to date.</p>
<h3>A way to decide</h3>
<p>Start with the standard library when the service has a handful of routes, when input is simple, when it is a tool or a library that others include, or when each new dependency has to pass a review. Take Gin when there are many routes with rich input, when the team knows it already, or when you need its finished middleware for sessions, CORS and compression. If you are unsure, begin without it. Handlers that call a separate service package can move later in an afternoon, because only the outer lines change.</p>
[[versus]]
<p>The two columns name the same facts from both sides. Look at the last line in each. It decides how easily a piece of middleware can be shared. The standard form works with every router in the Go world, and Gin has its own form. There are bridges, <code>gin.WrapH</code> for a whole handler and <code>gin.WrapF</code> for a function, so you can hang a standard handler into Gin. The other direction is harder, and this is the real lock.</p>
<p>So keep the lock small. Let the handler do three things: bind, call a function that knows nothing about Gin, and write the reply. If <code>*gin.Context</code> never appears in the lower layers, a change of framework touches one folder. It also makes your tests simpler, as the testing chapter will show.</p>
<h3>Living with a framework</h3>
<p>Gin follows the usual version numbers. Within version 1 your code should keep compiling, and a new middle number may raise the version of Go that is needed. Version 1.12.0 of 28 February 2026 asks for Go 1.25. Read the change log before an update. The table shows what was new in this release and what it means for the code on this page.</p>
[[changes]]
<p>None of these changes forces you to rewrite anything. They are typical for a mature project: small conveniences, and many small repairs in the router and in the logger.</p>
<p>To keep in mind: the router alone is no reason to add a framework any more. Binding, groups and finished middleware are. Count the modules, keep the framework at the edge of your code, and never decide by a chart of empty handlers.</p>
''', stdlib=goserve('stdlib', {'go.mod': gomod('stdlib'), 'serve.go': SERVE_GO, 'main.go': STDLIB}, [
    {'path': '/hello/asha?lang=hi'},
    {'m': 'POST', 'path': '/hello/asha', 'note': 'The ServeMux answers 405 on its own, with Allow: GET, HEAD.'}],
    only=['go.mod', 'main.go'], notes={'main.go': {'"GET /hello/{name}"': 'Method and named place in the pattern, Go 1.22 and newer.',
                       'r.PathValue("name")': 'The standard library version of c.Param.'}},
    title='stdlib: the same route with net/http only'),
 cost=svcmod('cost', {'go.mod': gomod('cost', GIN), 'std/main.go': COST_STD, 'withgin/main.go': COST_GIN}, cmds=[
    'go list -deps ./std | wc -l', 'go list -deps ./withgin | wc -l',
    'go list -deps -f "{{with .Module}}{{.Path}}{{end}}" ./withgin | sort -u | grep -v example.com | grep -c .',
    'CGO_ENABLED=0 go build -ldflags "-s -w" -o app-std ./std && CGO_ENABLED=0 go build -ldflags "-s -w" -o app-gin ./withgin && du -k app-std app-gin'],
    notes={'std/main.go': {'http.ListenAndServe': 'Short, for the measurement only. A real server sets timeouts.'}}, title='cost: packages, modules and kilobytes of two small servers'),
 versus=versus('Standard library ServeMux', ['No dependency beside Go itself', 'Methods and named places, 405 for free', 'You write JSON helpers and validation', 'Middleware is func(http.Handler) http.Handler, shared by all routers'],
        'Gin v1.12.0', ['19 modules by other authors', 'Groups, binding tags, c.JSON, Recovery, Logger', 'gin-contrib has CORS, sessions, gzip and more', 'Middleware is gin.HandlerFunc, only for Gin']),
 changes=table(['New in Gin v1.12.0 (from its CHANGELOG)', 'What it means for you'], [
    ['<code>c.GetError</code> and <code>c.GetErrorSlice</code>', 'Read an error out of the context without your own type assertion'],
    ['Binding with <code>encoding.TextUnmarshaler</code> in path and query', 'Your own types, such as a date, can be bound from the query'],
    ['An option to use the escaped path', 'Routes can match the path as it was sent, for example with <code>%2F</code> in it'],
    ['Recovery ignores <code>http.ErrAbortHandler</code>', 'A deliberate abort no longer fills the log like a crash']])),
 kw=['Gin vs net/http', 'ServeMux', 'dependencies', 'binary size', 'govulncheck', 'gin.WrapH', 'when to use Gin', 'CHANGELOG'])

GUARDTEST = """
package main

import (
    "net/http"
    "net/http/httptest"
    "strings"
    "testing"

    "github.com/gin-gonic/gin"
)

func router() *gin.Engine {
    r := gin.New()
    ok := func(c *gin.Context) { c.Status(http.StatusOK) }
    admin := r.Group("/admin")
    admin.GET("/report", ok)
    admin.Use(func(c *gin.Context) {
        if c.GetHeader("X-Staff-Key") == "" {
            c.AbortWithStatus(http.StatusUnauthorized)
        }
    })
    admin.GET("/staff", ok)
    admin.DELETE("/staff/:id", ok)
    return r
}

func TestAdminIsClosed(t *testing.T) {
    r := router()
    for _, rt := range r.Routes() {
        if !strings.HasPrefix(rt.Path, "/admin") {
            continue
        }
        t.Run(rt.Method+rt.Path, func(t *testing.T) {
            rec := httptest.NewRecorder()
            path := strings.ReplaceAll(rt.Path, ":id", "1")
            r.ServeHTTP(rec, httptest.NewRequest(rt.Method, path, nil))
            if rec.Code != http.StatusUnauthorized {
                t.Errorf("without a key: got %d, want 401", rec.Code)
            }
        })
    }
}
"""

K.lesson('levels', 'Practice: from the first route to a team API', f'''
<p>You have now met every part of a Gin service once. The ladder below puts them in order of depth, so that you can see where you stand. Then come two small programs to complete in the browser, a lab for your own computer and three longer tasks.</p>
{ladder('<p>Start a Gin server, add GET and POST routes, read <code>c.Param</code> and <code>c.Query</code>, reply with <code>c.JSON</code>.</p>',
        '<p>Group routes by version, bind JSON, query and path values with rules, answer 400 and 422 correctly, use one error middleware.</p>',
        '<p>Know the radix tree and its rules, the moment when a route copies its middleware, the reuse of the Context, pointers for optional values, body limits, and when the standard library is enough.</p>',
        '<p>Design the API for many teams: a policy for versions, a description made from the same structs, tests of the contract between services, a review of every module, and a plan for upgrades of the framework.</p>')}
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
{lab('a small books API in Gin', '<ol><li>Start from the <code>groups</code> example. Add <code>POST /api/v1/books</code> that binds the fields <code>title</code> and <code>year</code> with <code>binding:"required,min=1"</code> and <code>binding:"gte=1450,lte=2026"</code>.</li><li>Answer 201 with a Location header, 400 for broken JSON and 422 with a list of fields.</li><li>Add <code>GET /api/v1/books/:id</code> with <code>ShouldBindUri</code> and a 404 through <code>c.Error</code> and one error middleware.</li><li>Limit every body to one megabyte and turn on the 405 answer.</li><li>Run it with <code>go run .</code> and test every status with curl. Write the curl lines and the replies into a README.</li></ol>')}
<h3>Assignments</h3>
<ol class="go-assign">
<li><b>Easy.</b> In the <code>errs</code> program add an error <code>ErrBadInput</code>. Report the bad id with <code>c.Error</code> and map it to 400, so that all five replies have the same shape.</li>
<li><b>Medium.</b> Write a test that walks through <code>r.Routes()</code> and fails when any route below <code>/admin</code> answers without a key. Run it against the <code>late</code> program. A model solution is below.</li>
<li><b>Hard.</b> Write the same three routes with the standard library and with Gin. Count the lines and the modules, and list what each version does on a wrong method, a trailing slash and broken JSON.</li>
</ol>
{sol('Show the model solution for the medium task', '<p>The test does not name the routes. It asks the router for all of them, so a route that somebody adds next year is covered without a new line. It replaces the parameter by a real value and sends the request without the key.</p>' + svcmod('guard', {'go.mod': gomod('guard', GIN), 'main_test.go': GUARDTEST}, cmds=[['go', 'test', '.']], env=REL, want_error=True, sub=[(r'\\d+\\.\\d+s', '0.01s')], title='guard: a test that finds the open door') + '<p>The run fails, and that is what we want from it. It names <code>GET/admin/report</code> and says got 200, want 401. The other two routes passed, so they are not mentioned. Move the <code>Use</code> call above the first route and the test turns green.</p>')}
''', kw=['beginner', 'expert', 'lab', 'assignments', 'path matching task', 'r.Routes'])

K.lesson('recap', 'Chapter summary', f'''
<p>A request comes in through the standard server, finds its place in a tree, runs through a copied list of middleware and reaches your handler with a borrowed Context. The handler binds, calls your own code, and either replies or reports an error. Everything in this chapter has its place on that short way.</p>
{recap([
    '<b>Gin</b>: an http.Handler with fast routing, groups, binding, middleware and helpers. <code>gin.Default()</code> adds Logger and Recovery.',
    '<b>Context</b>: belongs to one request until the handler returns, then it is used again. Copy it, or take plain values, before a goroutine outlives the handler.',
    '<b>Router</b>: one radix tree per method. Fixed text first, then <code>:param</code>, then <code>*catch all</code>. 301 for a trailing slash, 405 only when you turn it on.',
    '<b>Groups</b>: a shared prefix and middleware. A route copies the list when it is registered, so <code>Use</code> comes first.',
    '<b>Binding</b>: broken JSON 400, broken rules 422 with a full list. <code>required</code> means not zero. Limit the body size.',
    '<b>Errors</b>: handlers call <code>c.Error</code> and return, one middleware writes problem details, unknown errors are logged and hidden.',
    '<b>Choice</b>: the ServeMux is enough for small services. Gin pays off with many routes and rich input.'],
    'Middleware and auth: request ids, tokens, roles, CORS and rate limits.')}
''', kw=['summary'])

K.quiz('e', 'What does gin.Default() add that gin.New() does not?', ['The Logger and Recovery middleware', 'A database connection', 'HTTPS', 'A limit for the body size'], 0, 'Two functions that run around every handler.', 'gin.Default() is gin.New() plus a log line for each request and a net for crashes. HTTPS and timeouts belong to the http.Server, and a body limit is something you add yourself.')
K.quiz('e', 'How do you read :id from /users/:id in a Gin handler?', ['c.Param("id")', 'c.Query("id")', 'r.PathValue("id")', 'c.Get("id")'], 0, 'It is a piece of the path.', 'Path parameters come from c.Param. c.Query reads the part after the question mark, r.PathValue is the standard library way, and c.Get reads notes that middleware stored.')
K.quiz('e', 'A route is registered for GET /ping only. What does POST /ping get with default settings?', ['404', '405 with an Allow header', '301', '200'], 0, 'One setting is off by default.', 'HandleMethodNotAllowed is false until you turn it on, so Gin answers 404. 405 would be the better status and needs one line. 301 is for a slash at the end.')
K.quiz('e', 'Why is a health check route placed outside the protected groups?', ['The load balancer has no login and must still reach it', 'It would be too slow inside a group', 'Groups cannot hold GET routes', 'Health checks need another port'], 0, 'Think of who calls it.', 'With a login in front, the load balancer would get 401 and take a healthy server out of service. Groups cost no time while requests are served, and they accept every method.')
K.quiz('m', 'Why use ShouldBindJSON instead of BindJSON?', ['It returns the error, so you write the reply in the shape of your API', 'It is much faster', 'It skips the rules', 'It reads the body twice'], 0, 'Who writes the 400.', 'BindJSON writes a 400 by itself and stops the chain. Both run the same rules at the same speed. Reading a body twice needs ShouldBindBodyWithJSON.')
K.quiz('m', 'A field is declared as Price int with binding "required,gte=0". A client sends a price of 0. What happens?', ['It is refused, because required means not the zero value', 'It is accepted, since 0 is at least 0', 'It is accepted, because the field was sent', 'The program panics'], 0, 'What does an unset int hold.', 'After reading the JSON, a missing number and a sent 0 look the same, and required refuses both. The answer that gte=0 allows it is tempting, but all rules must pass. A *int with required solves it.')
K.quiz('m', 'admin.GET("/report", h) stands above admin.Use(guard). Is the report protected?', ['No, the route copied the list before the guard was added', 'Yes, Use covers the whole group', 'Yes, but only for GET', 'Gin panics at the start'], 0, 'When is the list copied.', 'A route copies the middleware of its group at the moment it is registered. Use only adds to the list for later routes, and nothing warns you. The debug line with the number of handlers is the only hint.')
K.quiz('m', 'A body is good JSON, but the email breaks the email rule. Which status fits best?', ['422', '400', '404', '500'], 0, 'It could be read.', '422 says that the content was readable and the values are wrong. 400 is for text that cannot be read. 500 would blame the server for a mistake in the form.')
K.quiz('h', 'A handler starts a goroutine that calls c.Param("id") a second later. Why can it print the id of another customer?', ['The Context went back to a pool and another request filled it', 'Goroutines cannot read path parameters', 'The router changes the tree', 'c.Param reads a global variable'], 0, 'Who owns the tray after lunch.', 'After the handler returns, Gin puts the Context into a sync.Pool, and the next request writes its own values into the same object. Use c.Copy() or a plain variable taken before.')
K.quiz('h', 'A handler wraps ErrNotFound with fmt.Errorf("item %d: %v", id, ErrNotFound). What does the client get from our middleware?', ['500, because %v keeps only the text', '404, because the text contains not found', '409', 'No reply at all'], 0, 'One letter matters.', 'errors.Is needs the original error inside, and only %w keeps it. The words look the same in the log, which makes this mistake hard to see. The middleware treats it as unknown and answers 500.')
K.quiz('h', 'Why must an error in the middle of a long streamed reply not become a 500?', ['The status line was sent with the first byte and cannot be changed', 'Gin forbids 500 for GET', '500 is only for panics', 'The client would retry'], 0, 'What travels first.', 'HTTP sends the status before the body. Once a byte of the body is out, all that is left is to log the error and close the connection.')
K.quiz('x', 'Interview: when would you pick the standard ServeMux over Gin?', ['Few routes, simple input, and every dependency has a cost in review and updates', 'Whenever speed matters, because Gin is slow', 'When methods in patterns are needed, since Gin lacks them', 'Never, frameworks are always better'], 0, 'Count routes and modules.', 'Both routers are fast enough and both know methods. The honest reasons are the number of routes, how rich the input is, and 19 modules of other people that you have to keep up to date.')
spread(K)

K.calc('e', 'A radix tree holds /api/v1/users and /api/v1/posts. How many characters does the shared node api/v1/ hold?', '7', 'Count a, p, i, slash, v, 1, slash.', ['api is 3 characters.', 'Two slashes and v1 add 4.', eq('3 + 4 = 7')], check=7)
K.calc('e', 'gin.Default() plus one handler on a route. How many handlers are in the chain?', '3', 'Logger, Recovery, yours.', ['Logger is 1.', 'Recovery is 2.', eq('your handler makes 3')], check=3)
K.calc('m', 'A group /api has a group /v2 with route /books/:id. What is the full pattern length in characters?', '17', '/api/v2/books/:id.', ['/api is 4, /v2 is 3.', '/books is 6, /:id is 4.', eq('4 + 3 + 6 + 4 = 17')], check=17)
K.calc('m', 'A sign up body breaks 3 binding rules. How many entries are in the 422 errors list?', '3', 'One per failed field rule.', ['The validator checks every field.', 'Each failed field gives one FieldError.', eq('3 entries')], check=3)
K.calc('h', 'Page size defaults to 20 and is capped at 100. A client asks for 2,450 items in pages of 100. How many requests does it need?', '25', 'Round up.', ['2,450 / 100 = 24.5.', 'A last partial page is still a request.', eq('25 requests')], check=25)
K.calc('h', 'A list compares 300 routes one by one. A tree walk for /api/v1/users/42 visits one node per piece: /, api/v1/, users, /, :id. How many fewer checks does the tree make?', '295', '300 minus 5.', ['The list may check all 300.', 'The tree visits 5 nodes.', eq('300 - 5 = 295')], check=295)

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
