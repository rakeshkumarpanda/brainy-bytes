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
<h3>The library with the reading room</h3>
<p>You go into a library. Each book has a number on its spine, 1 to 40,000. One can do a few things with it. Look at it. Bring a new one. Exchange one. Repair a page. Throw one away. That is all. Nobody has to learn how to work this library. If you know it with books, you also know it with maps and with records.</p>
<p>REST is this idea for programs. Everything has an address, <code>/books/1</code>. And there are a few verbs that mean the same thing everywhere.</p>
<p>When an app on your telephone shows a list of restaurants, it did not get a page. It got the bare data and is painting the page itself. The place where it fetched the data is called an API.</p>
{table(['Method and path', 'Meaning', 'Good reply'], [
    ['<code>GET /books</code>', 'List books', '200 with a JSON array'],
    ['<code>GET /books/1</code>', 'Read one book', '200, or 404 if missing'],
    ['<code>POST /books</code>', 'Create a book', '201 Created plus a Location header'],
    ['<code>PUT /books/1</code>', 'Replace book 1', '200 or 204'],
    ['<code>PATCH /books/1</code>', 'Change some fields', '200'],
    ['<code>DELETE /books/1</code>', 'Remove book 1', '204 No Content']])}
<h3>What the verbs promise</h3>
<p>GET looks and changes nothing. This is a promise. Browsers rely on it, fetch things in advance, and repeat them without asking. If with you <code>GET /books/1/delete</code> deletes something, then some search engine will empty your library one night. This has happened.</p>
<p>PUT and DELETE may be repeated without harm. If you delete book 1 twice, it is gone once. With POST this is not so. Whoever sends &ldquo;new order&rdquo; twice has ordered twice. If the network breaks off after sending, then the app does not know whether it arrived. With PUT it simply sends it again. With POST it must not. More on this at the end.</p>
{table(['Code', 'Name', 'When'], [
    ['400', 'Bad Request', 'The body is not valid JSON'],
    ['401 and 403', 'Unauthorized, Forbidden', 'Not logged in, or not allowed'],
    ['404', 'Not Found', 'No such resource'],
    ['409', 'Conflict', 'Duplicate or version clash'],
    ['422', 'Unprocessable Content', 'JSON is fine but the values break a rule'],
    ['500', 'Internal Server Error', 'A bug on the server']])}
<h3>The number says who is to blame</h3>
<p>The answer has a number, and the first digit tells you the most. 2: it worked. 4: you have done something wrong. 5: we have done something wrong.</p>
<p>This is not politeness, it is important for what comes next. With a 5 it makes sense to try again in a minute. With a 4 it does not. The same wrong request will be wrong tomorrow as well. An API that says 200 for everything and writes &ldquo;error&rdquo; into the text forces each app to read the text and to guess. And one that says 500 when somebody has made a typing mistake wakes up a person at night who cannot do anything about it.</p>
{note('GET, PUT and DELETE are idempotent: sending the same request twice leaves the same result as once. POST is not, so a retried POST can create two orders. Payment APIs add an idempotency key header for that reason.', 'tip')}
<h3>An evening with the reading app</h3>
<p>Asha opens an app for books. <code>GET /books</code> brings 20 titles. She taps on the third, <code>GET /books/3</code>. She likes it and sets a heart. <code>PUT /books/3/heart</code>. Why PUT and not POST? Because it is either set or not. If she taps twice because the network is slow, it is still one heart.</p>
<p>She writes a review. <code>POST /books/3/reviews</code>, 201, and the answer says <code>/reviews/881</code>. She finds a typing mistake, <code>PATCH /reviews/881</code> with only the text in it. In the end she thinks it is embarrassing, <code>DELETE /reviews/881</code>, 204.</p>
<p>Six requests, and you have understood each without any documentation. This is what it is about. If you design an API, write such an evening first, from the point of view of the person holding the telephone. If somewhere you would need three requests for one tap, then something is missing.</p>
''', kw=['REST', 'resources', 'HTTP methods', 'status codes', 'idempotent', '422'])

K.lesson('flow', 'Decode, validate, store, reply', f'''
<h3>The passport office</h3>
<p>You bring an application for a passport. First the officer looks at whether they can read it at all. Then whether it makes sense: date of birth in the future? Then it goes into the cabinet and gets a number. Then you get a slip with the number on it. If one step fails, then the ones after it do not take place at all.</p>
<p>Each writing request goes through these four steps. Read, check, store, answer.</p>
{viz('gorest')}
<h3>Playing it through</h3>
<p>In the animation a book is sent. The JSON can be read, there is a title, the year is plausible. It gets the number 2 and is stored. 201 comes back, &ldquo;created&rdquo;, and it says where it is standing now.</p>
<p>Now break the JSON, as the tip suggests. After &ldquo;year&rdquo; there is nothing. This cannot even be read. 400. Then an empty title. It can be read, but it breaks a rule. 422. Two different numbers for two different mistakes. With 400 there is something wrong in the program that is sending it. With 422 a person has forgotten something, and one can tell them what it is.</p>
<p>Get book 9, which does not exist: 404. Delete one: 204, &ldquo;done, there is nothing more to say&rdquo;.</p>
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
<h3>The core without the wrapping</h3>
<p>Look at what is missing in this program. No web, no router, no request. There is a Book that knows its own rules. A Store with a lock. And a loop that sends in four texts.</p>
<p>The first becomes 201 with the id 1. The second fails on the title, the third on the year 3000, the fourth on the JSON. Exactly as in the animation.</p>
<p>This separation is worth its weight in gold. You can go through the core line by line. You can test it with 50 cases in a moment. And if tomorrow books come not only over the web but also from a file, then you use the same core. The web is only one of the doors.</p>
<h3>Why the lock is there</h3>
<p>You remember: one goroutine per guest. If two bring a new book at the same time, then without a lock both would read <code>nextID</code> and both would get the 2. This is the registry office in Porto Novo. The lock surrounds reading the number, counting up and storing. Not more than that. The reading and checking take place before it, without a lock, because they take longer and concern nobody else.</p>
<h3>Collect all the complaints</h3>
<p><code>Validate</code> in the program stops at the first mistake. For a form with ten fields this is a nuisance. You know the better way from the chapter on errors: collect, then report all at once. The answer could then have a list, for each mistake the field and the reason. The app marks the three boxes in red, and the person corrects them in one go.</p>
<p>And check on the server even if the app has already checked. The app checks to be friendly. The server checks because it has to. Anybody can send you a request without your app, with one line on the command line. If the price comes from the app and you store it like that, then somebody will buy a television for one rupee. The price is always looked up on the server.</p>
''', kw=['decode', 'validate', 'RWMutex', 'store', 'errors.Is', 'sentinel error'])

K.lesson('api', 'The full API with net/http', f'''
<h3>Putting the doors in</h3>
<p>Now the core gets its three doors: bringing, looking and throwing away. And two small helpers, so that every answer looks the same.</p>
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
<h3>Reading the seven lines of output</h3>
<p><code>POST /books 201 /books/1</code>: created. Beside the number there is the address where it can be found from now on. The app does not have to guess it.</p>
<p><code>POST /books 422</code> with a title that consists of one space. <code>TrimSpace</code> has caught it. Without this there would be a book with the name &ldquo; &rdquo;, and in the list there would be an empty line on which one can click.</p>
<p><code>400 bad JSON</code>: &ldquo;not json&rdquo; is not JSON.</p>
<p><code>GET /books/1 200</code>: here it is. <code>GET /books/x 400</code>: x is not a number. One could also say 404, since a book x does not exist. Both can be justified. Choose one and stay with it.</p>
<p><code>DELETE 204</code>, with an empty body. And then <code>GET /books/1 404</code>. It is gone.</p>
<h3>The helpers</h3>
<p><code>writeJSON</code> puts on the label, writes the status, and then the content, in this order. <code>writeErr</code> uses it and always produces the same form, <code>{{"error": "..."}}</code>. Whoever builds an app for it writes the handling of errors once, and it fits everywhere. APIs in which each address reports errors differently are a torment, and nobody ever plans them like this. They come about because five people each quickly wrote something.</p>
<p><code>MaxBytesReader</code> with 1<<20, that is one megabyte. If somebody sends more, reading is broken off. A book with title and year needs 100 bytes. A megabyte is generous.</p>
<h3>What is still missing</h3>
<p>If you restart the program, all the books are gone, they are only in the memory. In the next chapter they move into a database. And anybody may delete anything. For this you put a layer around it, as in the last chapter. Both do not touch the handlers here. This shows that the parts are cut in the right places.</p>
<h3>A test for each number</h3>
<p>The seven lines at the end of the program are already half a test file. Make a table of them: method, path, body, expected number. For each door the good case, and for each way in which it can fail one row. In this example these are nine rows.</p>
<p>It takes less than a hundredth of a second for all of them together, as no network is involved. And these rows are at the same time the best documentation for a new colleague. They do not say what somebody once planned. They say what is true today, because otherwise they would be red.</p>
<p>One row is nearly always forgotten: a body that is too large. Send two megabytes and look at what comes. With <code>MaxBytesReader</code> reading fails, and here it becomes a 400. More exact would be 413, &ldquo;too large&rdquo;. For this one checks with <code>errors.As</code> for <code>*http.MaxBytesError</code>. Three lines.</p>
''', kw=['JSON API', 'writeJSON', 'MaxBytesReader', 'Location header', 'StatusCreated', 'httptest'])

K.lesson('design', 'Designing APIs people enjoy', f'''
<h3>Traffic signs in a foreign country</h3>
<p>You are driving in a country whose language you do not speak. You understand the signs nevertheless, because they look like the ones at home. A country that paints its stop signs blue would have a good reason for it, perhaps. But there would be accidents.</p>
<p>A good API surprises nobody. Whoever has guessed two addresses guesses the third correctly.</p>
{table(['Practice', 'Example'], [
    ['Plural nouns, no verbs in paths', '<code>POST /orders</code>, not <code>/createOrder</code>'],
    ['Pagination', '<code>GET /books?limit=20&amp;cursor=abc</code>'],
    ['Filtering and sorting', '<code>GET /books?year=2015&amp;sort=title</code>'],
    ['Versioning', '<code>/v1/books</code> or a header'],
    ['One error shape', '<code>{{"error": "title is required"}}</code>, or RFC 9457 problem details'],
    ['Idempotency keys for payments', '<code>Idempotency-Key: 7f3a...</code> header on POST']])}
<h3>Going through the lines</h3>
<p>Plural nouns. <code>/orders</code> and not <code>/createOrder</code>. The verb is already there, it is called POST.</p>
<p>Pages. <code>/books</code> works well as long as there are 40. With 400,000 your server sends 60 megabytes, and the telephone goes down on its knees. So always give out pages from the beginning, 20 at a time, at most 100. If you add it later, you break all the apps that expect everything.</p>
<p>How does one turn the page? With <code>page=3</code> one counts from the front each time. If in the meantime a new book comes in at the top, everything moves down by one, and one book appears twice. With a cursor one says, &ldquo;Go on after this one.&rdquo; This is steadier, and for the database it is much less work.</p>
<p>Versions. One day you have to change something that breaks old apps. On some telephones there is an app from three years ago. <code>/v1/</code> goes on living, <code>/v2/</code> is new. Adding a field is not a new version. Taking one away is.</p>
<h3>The key for paying</h3>
<p>A customer presses &ldquo;Pay&rdquo;. The connection breaks off. Was it paid or not? The app sends it once more. Without protection it is now paid twice.</p>
<p>So the app makes up a random number before it sends, and sends it with each attempt, the <code>Idempotency-Key</code>. The server remembers for a day which numbers it has already seen, and what it answered. If the same one comes again, it gives the same answer and does nothing. It is like the ticket at the cloakroom. If you show it twice, you do not get two coats.</p>
{versus('Standard library (Go 1.22+)', ['No dependencies', 'Methods and {id} in patterns', 'You write JSON helpers yourself', 'Most stable choice'],
        'Gin, Echo, chi', ['Extra packages to manage', 'Binding, validation, groups of routes', 'Large middleware collections', 'chi stays close to net/http'])}
<h3>Write down what you promise</h3>
<p>OpenAPI is a file in which all addresses, fields and numbers are described. From it one can produce a documentation, a test page, and even finished code for the app. It is worth it as soon as a second person uses your API. Even if this second person is you, in half a year.</p>
<h3>Two people change the same thing</h3>
<p>Asha and Ravi both have the same product open. She changes the price, he the description. She saves, then he saves, and he sends the old price along. Her change is gone, and nobody was told.</p>
<p>There is something in HTTP for this. The answer to the GET contains an <code>ETag</code>, a fingerprint of this version, &ldquo;v7&rdquo;. Whoever changes something sends <code>If-Match: "v7"</code> along. The server compares. With Asha it is right, saved, now it is v8. With Ravi it says v7, but it is v8 now. 412, &ldquo;precondition failed&rdquo;. His app fetches the new version and asks him, &ldquo;Somebody else has changed something in the meantime.&rdquo;</p>
<p>You do not need it everywhere. With a comment nobody minds. With prices, stocks and appointments you do, and it is better to have it from the beginning than after the first argument.</p>
''', kw=['API design', 'pagination', 'versioning', 'OpenAPI', 'Gin', 'Echo', 'chi'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Know GET, POST, PUT, DELETE and the main status codes.</p>',
        '<p>Build CRUD handlers with JSON helpers, validation and a mutex protected store.</p>',
        '<p>Pagination, versioning, consistent errors, body limits, idempotency, OpenAPI.</p>',
        '<p>Rate limits, caching with ETags, auth with OAuth 2 and JWT, API gateways, contract tests between teams.</p>')}
{grow('Call an API.', 'Build CRUD.', 'Design APIs for many teams.')}
<h3>Designing one yourself</h3>
<p>A sports club wants an app. Members, courses, registrations. What addresses?</p>
<p><code>GET /courses</code>, <code>GET /courses/7</code>. A registration: is it something of its own, or does it belong to a course? If it has a date and can be cancelled, then it is a thing. <code>POST /courses/7/registrations</code> with the member in it. Answer 201 and <code>/registrations/319</code>. Cancelling is <code>DELETE /registrations/319</code>.</p>
<p>What if the course is full? 409, &ldquo;conflict&rdquo;. The request was correct, only the world is not right for it. What if the member is already registered? 409 too, with a different text. What if the course begins yesterday? 422.</p>
<p>And then there is something for which no verb fits: &ldquo;Remind all of them.&rdquo; This is not a thing. Many people make a thing out of it, <code>POST /courses/7/reminders</code>. A reminder is created. It feels strange for one minute, and then suddenly one can also look up when the last one went out.</p>
<h3>A second example: the seed counter in Lucas do Rio Verde</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small town in Brazil Seu Anselmo runs a counter where farmers can bring and fetch seed. When he began, everybody came with their own way of saying it. &ldquo;Give me what I had last time.&rdquo; &ldquo;The thing with the red bag.&rdquo; &ldquo;I need to change something about that thing with my cousin.&rdquo;</p>
<p>He puts numbered shelves in, and above the counter he hangs a sign. &ldquo;Look. Bring. Exchange. Take away.&rdquo; Under it, &ldquo;Please with the number.&rdquo; After a month nobody explains anything any more. When he adds fertiliser in spring, he puts it on shelves with numbers as well, and nobody has to ask how it works.</p>
<p>He gives everybody a clear answer. &ldquo;Here you are.&rdquo; &ldquo;I cannot read this.&rdquo; &ldquo;I can read it, but you want seed for March, and we have June.&rdquo; &ldquo;We do not have this number.&rdquo; &ldquo;My scales are broken, please come back in an hour.&rdquo; His nephew, who stands in for him, says &ldquo;It does not work&rdquo; to everything. On that day three farmers go home and come back three times, although their form was wrong. And one goes home and does not come back, although it was only the scales.</p>
<p>A farmer wants to see &ldquo;everything&rdquo;. Anselmo begins to carry. After forty bags he stops. Since then he shows ten. &ldquo;Do you want to see more? Then tell me which one was the last.&rdquo;</p>
<p>One day the telephone line is bad. Dona Rute orders 20 bags. There is a crackle, then nothing. She rings again and orders 20 bags. On Friday 40 are standing in her yard. After this he asks everybody on the telephone to say a word at the beginning, any word. She says &ldquo;pineapple&rdquo;. When the line breaks off and she rings again, &ldquo;Pineapple, 20 bags,&rdquo; he looks at his slip and says, &ldquo;I have already got pineapple. It is on its way.&rdquo;</p>
<p>His daughter rearranges the store and changes the numbers. The older farmers have their numbers on slips in their wallets, for eleven years. She leaves the old signs up, beside the new ones. &ldquo;How long?&rdquo; asks Anselmo. &ldquo;Until nobody asks for an old one any longer.&rdquo; There is a tally sheet beside it. In the second year the last stroke is Dona Rute&rsquo;s.</p>
<h3>A wrong belief</h3>
<p>&ldquo;REST means that I send JSON over HTTP.&rdquo; Many so called REST APIs have one single address, <code>/api</code>, and in the JSON it says <code>"action": "deleteBook"</code>. This works. But all that the internet can do by itself is lost. No cache knows that this was only a look. No log shows at one glance what is failing. No tool knows whether it may repeat it. You do not have to follow everything to the letter. But if you use the verbs and the numbers for what they are there for, you get quite a lot as a gift.</p>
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
<p>Take an app that you use every day, and guess its API. Which things are there? What would the addresses be? What happens on the slip when you press the heart?</p>
<p>And decide on the number: the JSON is broken. The title is missing. The book does not exist. The course is full. The database is not answering. 400, 422, 404, 409, 500 or 503. For which of these does it make sense to try once more?</p>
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
