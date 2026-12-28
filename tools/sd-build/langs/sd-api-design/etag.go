//@note net/http runs a goroutine for each request, so a Mutex guards the page. Decoding JSON into a struct that has values already replaces only the fields that stand in the JSON, and that is just what this change needs.
//@varies Go writes the JSON without spaces, so the page has 755 bytes in place of 758, and the tags begin with 253c and 452f in place of 42e9 and 45f3.
// Version tags over real HTTP: they save bytes when we read, and they save work when two people write.
package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strings"
	"sync"
)

type Page struct {
	Title string `json:"title"`
	Text  string `json:"text"`
}

type API struct {
	mu   sync.Mutex
	page Page
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// content gives the page as JSON and its tag, a fingerprint of the content in quotes.
func (a *API) content() (string, string) {
	raw, err := json.Marshal(a.page)
	must(err)
	//@ The tag is a fingerprint of the content. Equal content gives an equal tag.
	return string(raw), fmt.Sprintf(`"%.5x"`, sha256.Sum256(raw))
}

func (a *API) get(w http.ResponseWriter, r *http.Request) {
	a.mu.Lock()
	raw, tag := a.content()
	a.mu.Unlock()
	w.Header().Set("ETag", tag)
	if r.Header.Get("If-None-Match") == tag { // you have this version already
		//@ The client has this version, so no body is sent.
		w.WriteHeader(http.StatusNotModified)
		return
	}
	io.WriteString(w, raw)
}

func (a *API) put(w http.ResponseWriter, r *http.Request) {
	want := r.Header.Get("If-Match")
	if want == "" {
		//@ This API insists on a tag for every change.
		w.WriteHeader(http.StatusPreconditionRequired) // say which version you have changed
		return
	}
	//@ Comparing and writing must be one step, or two savers could both pass the check.
	a.mu.Lock() // compare and write as one step
	defer a.mu.Unlock()
	if _, tag := a.content(); want != tag {
		w.Header().Set("ETag", tag)
		//@ Somebody was faster. Nothing is changed.
		w.WriteHeader(http.StatusPreconditionFailed)
		return
	}
	if err := json.NewDecoder(r.Body).Decode(&a.page); err != nil {
		w.WriteHeader(http.StatusBadRequest)
		return
	}
	_, tag := a.content()
	w.Header().Set("ETag", tag)
}

func call(address, who, method, body, header, value string) (string, string) {
	request, err := http.NewRequest(method, "http://"+address+"/pages/hours", strings.NewReader(body))
	must(err)
	note := ""
	if header != "" {
		request.Header.Set(header, value)
		note = header + " " + value
	}
	answer, err := http.DefaultClient.Do(request)
	must(err)
	defer answer.Body.Close()
	raw, err := io.ReadAll(answer.Body)
	must(err)
	tag := answer.Header.Get("ETag")
	shown := tag
	if shown == "" {
		shown = "none"
	}
	fmt.Printf("%-6s %s %-28s -> %s, %d bytes, ETag %s\n", who, method, note, answer.Status, len(raw), shown)
	return tag, string(raw)
}

func main() {
	port := os.Getenv("SD_HTTP_PORT")
	if port == "" {
		port = "8601"
	}
	api := &API{page: Page{"Opening hours", strings.Repeat("Open from 9 to 5. ", 40)}}
	router := http.NewServeMux()
	router.HandleFunc("GET /pages/hours", api.get)
	router.HandleFunc("PUT /pages/hours", api.put)
	listener, err := net.Listen("tcp", "127.0.0.1:"+port)
	must(err)
	server := &http.Server{Handler: router}
	go server.Serve(listener)
	defer server.Close()

	at := listener.Addr().String()
	old, _ := call(at, "phone", "GET", "", "", "")
	call(at, "phone", "GET", "", "If-None-Match", old)
	fmt.Println()
	tagA, _ := call(at, "Asha", "GET", "", "", "")
	tagB, _ := call(at, "Ben", "GET", "", "", "")
	call(at, "Asha", "PUT", `{"text": "Open from 8 to 5."}`, "If-Match", tagA)
	call(at, "Ben", "PUT", `{"title": "Hours"}`, "If-Match", tagB)
	fresh, raw := call(at, "Ben", "GET", "", "", "")
	var seen Page
	must(json.Unmarshal([]byte(raw), &seen))
	fmt.Println("Ben now sees:", seen.Text)
	call(at, "Ben", "PUT", `{"title": "Hours"}`, "If-Match", fresh)
	call(at, "Carl", "PUT", `{"text": "Closed."}`, "", "")
	end, _ := api.content()
	fmt.Println("at the end:", end)
}
