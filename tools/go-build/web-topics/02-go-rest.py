# Building real systems 1.2: REST APIs with JSON. Checked against net/http (status constants StatusCreated 201,
# StatusNoContent 204, StatusBadRequest 400, StatusNotFound 404, StatusUnprocessableEntity 422, MaxBytesReader),
# RFC 9110 (method semantics: GET and DELETE and PUT are idempotent, POST is not, 422 Unprocessable Content), RFC 9457
# problem details, encoding/json Decoder, sync.RWMutex, and the project pages of Gin, Echo and chi. Runs are real Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-rest')
K = Kit()

K.lesson('rest', 'What a REST API is', f'''
{talk('A food delivery app on your phone does not show HTML pages from the server. It asks an API for data, like the list of restaurants, and draws the screen itself. A REST API organises that data as resources with addresses, such as slash books and slash books slash 1, and uses the HTTP methods as verbs: GET reads, POST creates, PUT replaces, PATCH changes a part, DELETE removes. The status code in the reply tells the app what happened, so it does not have to guess from the text.')}
{table(['Method and path', 'Meaning', 'Good reply'], [
    ['<code>GET /books</code>', 'List books', '200 with a JSON array'],
    ['<code>GET /books/1</code>', 'Read one book', '200, or 404 if missing'],
    ['<code>POST /books</code>', 'Create a book', '201 Created plus a Location header'],
    ['<code>PUT /books/1</code>', 'Replace book 1', '200 or 204'],
    ['<code>PATCH /books/1</code>', 'Change some fields', '200'],
    ['<code>DELETE /books/1</code>', 'Remove book 1', '204 No Content']])}
{table(['Code', 'Name', 'When'], [
    ['400', 'Bad Request', 'The body is not valid JSON'],
    ['401 and 403', 'Unauthorized, Forbidden', 'Not logged in, or not allowed'],
    ['404', 'Not Found', 'No such resource'],
    ['409', 'Conflict', 'Duplicate or version clash'],
    ['422', 'Unprocessable Content', 'JSON is fine but the values break a rule'],
    ['500', 'Internal Server Error', 'A bug on the server']])}
{note('GET, PUT and DELETE are idempotent: sending the same request twice leaves the same result as once. POST is not, so a retried POST can create two orders. Payment APIs add an idempotency key header for that reason.', 'tip')}
''', kw=['REST', 'resources', 'HTTP methods', 'status codes', 'idempotent', '422'])

K.lesson('flow', 'Decode, validate, store, reply', f'''
{talk('Every write request goes through the same four steps. Decode the JSON body into a struct. Validate the values, because the client may be buggy or hostile. Store the result, protected by a mutex since many requests run at the same time. Reply with the right status code and JSON. The core logic below has no HTTP in it at all, so you can step through it line by line and test it on its own. That separation keeps handlers small.')}
{viz('gorest')}
{gorun('store', """
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"sync"
)

type Book struct {
	ID    int    `json:"id"`
	Title string `json:"title"`
	Year  int    `json:"year"`
}

var ErrInvalid = errors.New("invalid book")

func (b Book) Validate() error {
	if b.Title == "" {
		return fmt.Errorf("%w: title is required", ErrInvalid)
	}
	if b.Year < 1450 || b.Year > 2026 {
		return fmt.Errorf("%w: year %d is out of range", ErrInvalid, b.Year)
	}
	return nil
}

type Store struct {
	mu     sync.RWMutex
	books  map[int]Book
	nextID int
}

func (s *Store) Create(b Book) Book {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.nextID++
	b.ID = s.nextID
	s.books[b.ID] = b
	return b
}

func main() {
	st := &Store{books: map[int]Book{}}
	for _, body := range []string{
		`{"title": "Go in Action", "year": 2015}`,
		`{"title": "", "year": 2020}`,
		`{"title": "Future", "year": 3000}`,
		`{"title": "Go", "year": }`,
	} {
		var b Book
		if err := json.Unmarshal([]byte(body), &b); err != nil {
			fmt.Println("400 bad JSON")
			continue
		}
		if err := b.Validate(); err != nil {
			fmt.Println("422", err, errors.Is(err, ErrInvalid))
			continue
		}
		saved := st.Create(b)
		out, _ := json.Marshal(saved)
		fmt.Println("201", string(out))
	}
}
""", {16: 'A sentinel error so callers can test with errors.Is.',
      18: 'Validation lives on the type, not in the handler.',
      20: 'Wrap with %w so the cause stays visible.',
      29: 'RWMutex: many readers or one writer.',
      35: 'Writers take the full lock.',
      52: 'Step 1: decode. Broken JSON means 400.',
      56: 'Step 2: validate. Rule breaks mean 422.',
      60: 'Step 3: store. Step 4: reply 201 with the saved JSON.'}, title='The core of an API, no HTTP needed')}
''', kw=['decode', 'validate', 'RWMutex', 'store', 'errors.Is', 'sentinel error'])

K.lesson('api', 'The full API with net/http', f'''
{talk('Now the same logic sits behind real routes. Small helpers write JSON replies and errors in one consistent shape, so every endpoint answers the same way. http dot MaxBytesReader stops a client from sending a gigantic body. The test at the bottom drives the whole API with httptest, the way you would in a real project test file.')}
{gorun('api', """
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"sync"
)

type Book struct {
	ID    int    `json:"id"`
	Title string `json:"title"`
	Year  int    `json:"year"`
}

type API struct {
	mu    sync.RWMutex
	books map[int]Book
	next  int
}

func writeJSON(w http.ResponseWriter, code int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	json.NewEncoder(w).Encode(v)
}

func writeErr(w http.ResponseWriter, code int, msg string) {
	writeJSON(w, code, map[string]string{"error": msg})
}

func (a *API) create(w http.ResponseWriter, r *http.Request) {
	r.Body = http.MaxBytesReader(w, r.Body, 1<<20)
	var b Book
	if err := json.NewDecoder(r.Body).Decode(&b); err != nil {
		writeErr(w, http.StatusBadRequest, "bad JSON")
		return
	}
	if strings.TrimSpace(b.Title) == "" {
		writeErr(w, http.StatusUnprocessableEntity, "title is required")
		return
	}
	a.mu.Lock()
	a.next++
	b.ID = a.next
	a.books[b.ID] = b
	a.mu.Unlock()
	w.Header().Set("Location", "/books/"+strconv.Itoa(b.ID))
	writeJSON(w, http.StatusCreated, b)
}

func (a *API) get(w http.ResponseWriter, r *http.Request) {
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil {
		writeErr(w, http.StatusBadRequest, "id must be a number")
		return
	}
	a.mu.RLock()
	b, ok := a.books[id]
	a.mu.RUnlock()
	if !ok {
		writeErr(w, http.StatusNotFound, "not found")
		return
	}
	writeJSON(w, http.StatusOK, b)
}

func (a *API) remove(w http.ResponseWriter, r *http.Request) {
	id, _ := strconv.Atoi(r.PathValue("id"))
	a.mu.Lock()
	delete(a.books, id)
	a.mu.Unlock()
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	a := &API{books: map[int]Book{}}
	mux := http.NewServeMux()
	mux.HandleFunc("POST /books", a.create)
	mux.HandleFunc("GET /books/{id}", a.get)
	mux.HandleFunc("DELETE /books/{id}", a.remove)

	do := func(method, path, body string) {
		rec := httptest.NewRecorder()
		mux.ServeHTTP(rec, httptest.NewRequest(method, path, strings.NewReader(body)))
		out, _ := io.ReadAll(rec.Body)
		fmt.Printf("%-6s %-9s %d %s %s\\n", method, path, rec.Code, rec.Header().Get("Location"), strings.TrimSpace(string(out)))
	}
	do("POST", "/books", `{"title": "Go in Action", "year": 2015}`)
	do("POST", "/books", `{"title": " "}`)
	do("POST", "/books", `not json`)
	do("GET", "/books/1", "")
	do("GET", "/books/x", "")
	do("DELETE", "/books/1", "")
	do("GET", "/books/1", "")
}
""", {26: 'One helper for every JSON reply.',
      27: 'Headers first, then the status, then the body.',
      32: 'Errors always have the same JSON shape.',
      37: 'Refuse bodies bigger than 1 MiB.',
      44: '422: valid JSON, broken rule.',
      47: 'Short critical section under the lock.',
      52: 'Tell the client where the new resource lives.',
      57: 'Path values are strings. Convert and check.',
      62: 'Reads share a read lock.',
      83: 'Method values like a.create are handlers too.'}, title='A small books API, driven by httptest (real run)')}
''', kw=['JSON API', 'writeJSON', 'MaxBytesReader', 'Location header', 'StatusCreated', 'httptest'])

K.lesson('design', 'Designing APIs people enjoy', f'''
{talk('A good API is predictable. Use plural nouns for collections, keep the same error shape everywhere, return lists in pages so a million rows never go out at once, and put a version in the path or a header so you can change things without breaking old apps. Many Go teams stay with the standard library since Go 1.22. Others pick a small router like chi, or a framework like Gin or Echo for extras such as binding and validation tags. Whatever you choose, describe the API with OpenAPI so other teams can generate clients.')}
{table(['Practice', 'Example'], [
    ['Plural nouns, no verbs in paths', '<code>POST /orders</code>, not <code>/createOrder</code>'],
    ['Pagination', '<code>GET /books?limit=20&amp;cursor=abc</code>'],
    ['Filtering and sorting', '<code>GET /books?year=2015&amp;sort=title</code>'],
    ['Versioning', '<code>/v1/books</code> or a header'],
    ['One error shape', '<code>{{"error": "title is required"}}</code>, or RFC 9457 problem details'],
    ['Idempotency keys for payments', '<code>Idempotency-Key: 7f3a...</code> header on POST']])}
{versus('Standard library (Go 1.22+)', ['No dependencies', 'Methods and {id} in patterns', 'You write JSON helpers yourself', 'Most stable choice'],
        'Gin, Echo, chi', ['Extra packages to manage', 'Binding, validation, groups of routes', 'Large middleware collections', 'chi stays close to net/http'])}
''', kw=['API design', 'pagination', 'versioning', 'OpenAPI', 'Gin', 'Echo', 'chi'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Know GET, POST, PUT, DELETE and the main status codes.</p>',
        '<p>Build CRUD handlers with JSON helpers, validation and a mutex protected store.</p>',
        '<p>Pagination, versioning, consistent errors, body limits, idempotency, OpenAPI.</p>',
        '<p>Rate limits, caching with ETags, auth with OAuth 2 and JWT, API gateways, contract tests between teams.</p>')}
{grow('Call an API.', 'Build CRUD.', 'Design APIs for many teams.')}
{task('status', 'e', 'Pick the status code', '<p>Complete <code>statusFor</code> so the program prints <code>201 400 422 404</code>.</p>', """
package main

import "fmt"

func statusFor(event string) int {
	return 200
}

func main() {
	fmt.Println(statusFor("created"), statusFor("bad json"), statusFor("rule broken"), statusFor("missing"))
}
""", """
package main

import "fmt"

func statusFor(event string) int {
	switch event {
	case "created":
		return 201
	case "bad json":
		return 400
	case "rule broken":
		return 422
	case "missing":
		return 404
	}
	return 200
}

func main() {
	fmt.Println(statusFor("created"), statusFor("bad json"), statusFor("rule broken"), statusFor("missing"))
}
""", '201 400 422 404\n', 'A switch with one case per event.')}
''', kw=['beginner', 'expert', 'status codes task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>REST</b>: resources with addresses, methods as verbs, status codes as answers.',
    '<b>Write path</b>: decode (400), validate (422), store under a mutex, reply 201 with Location.',
    '<b>Helpers</b>: writeJSON and writeErr keep every reply consistent. MaxBytesReader limits bodies.',
    '<b>Design</b>: plural nouns, pagination, versioning, one error shape, idempotency keys.',
    '<b>Choice</b>: the standard library is enough since Go 1.22. chi, Gin and Echo add extras.'],
    'Building real systems 1.3: databases.')}
''', kw=['summary'])

K.quiz('e', 'Which method creates a resource?', ['GET', 'POST', 'DELETE', 'HEAD'], 1, 'Create.', 'Reply 201.')
K.quiz('e', 'Status code for "not found"?', ['400', '404', '500', '201'], 1, '404.', 'No such resource.')
K.quiz('e', 'Status code after a successful create?', ['200', '201 Created', '204', '302'], 1, '201.', 'With a Location header.')
K.quiz('e', 'Which status means the body was not valid JSON?', ['400', '404', '201', '204'], 0, 'Bad request.', 'The client sent broken data.')
K.quiz('m', 'Valid JSON, but the title is empty. Best status?', ['200', '422 Unprocessable Content', '500', '404'], 1, 'Rule broken.', 'Some APIs use 400 for both.')
K.quiz('m', 'Which is NOT idempotent?', ['GET', 'PUT', 'DELETE', 'POST'], 3, 'POST.', 'Twice can create two.')
K.quiz('m', 'Why a mutex around the map in the API?', ['Speed', 'Handlers run in many goroutines at once', 'JSON needs it', 'Style'], 1, 'Concurrency.', 'Maps are not safe for concurrent writes.')
K.quiz('m', 'What does http.MaxBytesReader do?', ['Compress', 'Stops reading after a size limit', 'Caches', 'Logs'], 1, 'Limit.', 'Protects memory.')
K.quiz('h', 'Why return lists in pages?', ['Fashion', 'So one request never sends or loads huge data', 'Required by HTTP', 'JSON limit'], 1, 'Scale.', 'limit and cursor.')
K.quiz('h', 'What is an idempotency key?', ['A password', 'A client chosen ID so a retried POST is applied once', 'An API version', 'A cache key'], 1, 'Safe retries.', 'Payments use it.')
K.quiz('x', 'Interview: how would you structure a Go REST service?', ['One big handler', 'Thin handlers, a service layer with validation, a store interface, JSON helpers, middleware', 'Globals', 'Only a framework'], 1, 'Layers.', 'Easy to test.')

K.calc('e', 'The store program sends 4 bodies. How many get 201?', '1', 'Only the valid one.', ['One empty title, 422.', 'One year 3000, 422.', 'One broken JSON, 400.', eq('1')], check=1)
K.calc('e', 'After 3 successful POSTs, what id does the next book get?', '4', 'nextID increases.', ['Ids 1, 2, 3 used.', 'nextID++ gives 4.', eq('4')], check=4)
K.calc('m', '1,000 books, page size 20. How many pages?', '50', '1000 / 20.', ['Each page has 20.', 'No remainder.', eq('50 pages')], check=50)
K.calc('m', '1,005 books, page size 20. Pages?', '51', 'Round up.', ['1005 / 20 = 50.25.', 'A last partial page.', eq('51')], check=51)
K.calc('h', 'A body limit is 1 &lt;&lt; 20 bytes. How many bytes?', '1048576', 'Two to the 20.', ['1 &lt;&lt; 10 = 1024.', '1024 &times; 1024.', eq('1,048,576 bytes = 1 MiB')], check=1048576)
K.calc('h', 'A client retries a POST 3 times after timeouts, no idempotency key, and every try reached the server. Orders created?', '4', 'First plus retries.', ['1 first try.', '3 retries.', eq('4 orders')], check=4)

K.must('Methods and codes', 'GET 200, POST 201 plus Location, PUT 200 or 204, DELETE 204. 400 bad JSON, 404 missing, 422 rule broken, 500 bug.')
K.must('Handler steps', 'MaxBytesReader, json.NewDecoder(r.Body).Decode(&v), validate, lock and store, writeJSON.')
K.must('Helpers', 'writeJSON sets Content-Type, WriteHeader(code), Encode. writeErr uses one error shape.')
K.must('Safety', 'sync.RWMutex around shared maps. strconv.Atoi(r.PathValue("id")) with error check.')
K.must('Design', 'Plural nouns, pagination, versions, idempotency keys, OpenAPI. stdlib, chi, Gin or Echo.')

T = K.topic(
    slug='go-rest', topic='go-rest', step=(1, 'Web services', 'go-w1', 'HTTP servers, REST APIs and databases.', 'Intermediate'),
    title='REST APIs with JSON', short='REST APIs', badge='1.2', minutes=50,
    lead='Build a JSON REST API: resources and methods, the right status codes, the decode, validate, store and reply steps, consistent helpers, and design habits that keep APIs easy to use.',
    desc='Go REST API JSON, HTTP methods status codes 201 204 400 404 422, decode validate store reply, writeJSON helper, MaxBytesReader, Location header, sync.RWMutex store, pagination versioning idempotency key, OpenAPI, Gin Echo chi',
    summary='JSON REST APIs in Go: methods, status codes, handlers and design.',
    keywords=['REST', 'JSON API', 'status codes', 'CRUD', 'net/http'],
    recap='<p>Decode, validate, store and reply with the right code. Keep handlers thin and every response consistent.</p>',
    added='2026-12-04')
