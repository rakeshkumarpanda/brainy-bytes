//@note The type url.Values writes and reads the text of a form. Go asks CheckRedirect before it follows a redirect, and ErrUseLastResponse means that it should not. In a project take golang.org/x/oauth2 for the print shop. Go serves requests at the same time, so a real login server would also need a lock around its maps.
//@varies Go sorts the names when it writes a map as JSON, so files stands before photos of.
// OAuth 2.0 with PKCE. A print shop wants to read Asha's photos, and it never sees her password.
package main

import (
	"cmp"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"maps"
	"net"
	"net/http"
	"net/url"
	"os"
	"slices"
	"strings"
)

type M map[string]any

type Client struct{ redirectURIs, scopes []string }

type Grant struct {
	user, scope string
	alive       bool
}

type Code struct {
	client, uri, challenge string
	used                   bool
	grant                  *Grant
}

type Refresh struct {
	grant *Grant
	used  bool
}

const back = "https://print.example/back"

var (
	port    = cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	clients = map[string]Client{"print-shop": {[]string{back}, []string{"photos.read"}}}
	codes   = map[string]*Code{} // what the login server remembers
	access  = map[string]*Grant{}
	refresh = map[string]*Refresh{}
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func token(size int) string {
	random := make([]byte, size)
	rand.Read(random) // this never fails
	return base64.RawURLEncoding.EncodeToString(random)
}

func s256(text string) string {
	hash := sha256.Sum256([]byte(text))
	return base64.RawURLEncoding.EncodeToString(hash[:])
}

func newTokens(grant *Grant) M {
	a, f := token(24), token(24)
	access[a], refresh[f] = grant, &Refresh{grant: grant}
	return M{"access_token": a, "token_type": "Bearer", "expires_in": 600, "refresh_token": f, "scope": grant.scope}
}

func authorize(w http.ResponseWriter, r *http.Request) { // the browser of Asha comes here, she is logged in and says yes
	q := r.FormValue
	client, known := clients[q("client_id")]
	//@ Compare the whole text. When it is wrong, do not redirect at all, but show an error.
	if !known || !slices.Contains(client.redirectURIs, q("redirect_uri")) {
		say(w, 400, M{"error": "unknown address, no redirect"})
		return
	}
	code := token(24)
	//@ The fingerprint is stored beside the code.
	codes[code] = &Code{q("client_id"), q("redirect_uri"), q("code_challenge"), false, &Grant{"asha", q("scope"), true}}
	w.Header().Set("Location", q("redirect_uri")+"?"+url.Values{"code": {code}, "state": {q("state")}}.Encode())
	w.WriteHeader(302)
}

func photos(w http.ResponseWriter, r *http.Request) { // the photo server
	grant, known := access[strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer ")]
	switch {
	case !known || !grant.alive:
		say(w, 401, M{"error": "invalid_token"})
	case r.URL.Path == "/photos" && slices.Contains(strings.Fields(grant.scope), "photos.read"):
		say(w, 200, M{"photos of": grant.user, "files": 3})
	default:
		say(w, 403, M{"error": "insufficient_scope"})
	}
}

func swapToken(w http.ResponseWriter, r *http.Request) { // called by the server of the print shop
	q := r.FormValue
	if q("grant_type") == "authorization_code" {
		c, known := codes[q("code")]
		switch {
		//@ Two people have the same code. We do not know which one is honest, so both lose.
		case known && c.used:
			c.grant.alive = false // a code came twice: somebody has a copy, so end everything
			say(w, 400, M{"error": "invalid_grant", "why": "code used twice"})
		//@ This is all of PKCE.
		case !known || c.client != q("client_id") || c.uri != q("redirect_uri") || s256(q("code_verifier")) != c.challenge:
			say(w, 400, M{"error": "invalid_grant", "why": "wrong verifier"})
		default:
			c.used = true
			say(w, 200, newTokens(c.grant))
		}
		return
	}
	f, known := refresh[q("refresh_token")]
	if !known || f.used || !f.grant.alive {
		if known {
			f.grant.alive = false
		}
		say(w, 400, M{"error": "invalid_grant", "why": "refresh token used twice"})
		return
	}
	//@ A refresh token works once and is replaced by a new one. This is called rotation.
	f.used = true
	say(w, 200, newTokens(f.grant))
}

func say(w http.ResponseWriter, status int, body M) {
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(body); err != nil {
		log.Print(err)
	}
}

var browser = http.Client{CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}

func call(method, path string, form url.Values, token string) (int, string) {
	request := must(http.NewRequest(method, "http://127.0.0.1:"+port+path, strings.NewReader(form.Encode())))
	request.Header.Set("Content-Type", "application/x-www-form-urlencoded")
	if token != "" {
		request.Header.Set("Authorization", "Bearer "+token)
	}
	answer := must(browser.Do(request))
	defer answer.Body.Close()
	text := strings.TrimSpace(string(must(io.ReadAll(answer.Body))))
	return answer.StatusCode, cmp.Or(text, answer.Header.Get("Location"))
}

func begin(uri string) (status int, code, verifier string) { // the print shop sends the browser away
	verifier, state := token(32), token(16)
	status, to := call("GET", "/authorize?"+url.Values{"response_type": {"code"}, "client_id": {"print-shop"}, "redirect_uri": {uri},
		"scope": {"photos.read"}, "state": {state}, "code_challenge": {s256(verifier)}, "code_challenge_method": {"S256"}}.Encode(), nil, "")
	if status != 302 {
		return status, to, ""
	}
	q := must(url.Parse(to)).Query()
	//@ The return belongs to our journey.
	if q.Get("state") != state {
		log.Fatal("this answer belongs to the question of another browser")
	}
	return status, q.Get("code"), verifier
}

func swap(code, verifier string) (int, string) {
	return call("POST", "/token", url.Values{"grant_type": {"authorization_code"}, "code": {code}, "code_verifier": {verifier},
		"client_id": {"print-shop"}, "redirect_uri": {back}}, "")
}

func again(refreshToken string) (int, string) {
	return call("POST", "/token", url.Values{"grant_type": {"refresh_token"}, "refresh_token": {refreshToken}}, "")
}

func tokens(text string) map[string]any {
	var t map[string]any
	if err := json.Unmarshal([]byte(text), &t); err != nil {
		log.Fatal(err)
	}
	return t
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /authorize", authorize)
	mux.HandleFunc("POST /token", swapToken)
	mux.HandleFunc("GET /", photos)
	server := &http.Server{Handler: mux}
	go server.Serve(must(net.Listen("tcp", "127.0.0.1:"+port)))
	defer server.Close()

	show := func(what string) func(int, string) {
		return func(status int, text string) { fmt.Println(what, status, text) }
	}
	fmt.Println("the example of RFC 7636:", s256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"))
	status, code, verifier := begin(back)
	fmt.Println("1 back in the browser:  ", status, "with a code of", len(code), "characters")
	status, text := swap(code, verifier)
	t := tokens(text)
	fmt.Println("2 code for tokens:      ", status, "["+strings.Join(slices.Sorted(maps.Keys(t)), ", ")+"]")
	show("3 the photos:           ")(call("GET", "/photos", nil, t["access_token"].(string)))
	show("  the mails:            ")(call("GET", "/mails", nil, t["access_token"].(string)))
	status, text = again(t["refresh_token"].(string))
	t2 := tokens(text)
	fmt.Println("4 a fresh pair:         ", status, "| new refresh token:", t2["refresh_token"] != t["refresh_token"])
	show("  the old one again:    ")(again(t["refresh_token"].(string)))
	show("  the photos now:       ")(call("GET", "/photos", nil, t2["access_token"].(string)))
	_, code, _ = begin(back)
	show("stolen code, no verifier:")(swap(code, token(32)))
	status, text, _ = begin("https://evil.example/back")
	fmt.Println("a foreign address:       ", status, text)
}
