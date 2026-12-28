//@note The package crypto/rand makes the number, and math/rand would be wrong here. The type http.Cookie writes the header with all flags, in its own order. In a project take github.com/gorilla/sessions or github.com/alexedwards/scs.
//@varies Go writes the flags of the cookie in the order HttpOnly, Secure, SameSite.
// Sessions with a cookie: a random number in the browser, everything else on the server.
package main

import (
	"cmp"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"slices"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

type M map[string]string

const idle = 30 * time.Minute // half an hour without a request ends the session

var (
	port = cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	ctx  = context.Background()
	r    *redis.Client
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func key(sid string) string { // the store holds only a fingerprint of the number
	hash := sha256.Sum256([]byte(sid))
	//@ If the store is stolen, the thief gets fingerprints and no usable numbers. A fast hash is fine here, since the number is random and cannot be guessed.
	return "sess:" + hex.EncodeToString(hash[:])
}

func openSession(user string) (string, error) {
	random := make([]byte, 32) // 256 random bits
	//@ 32 random bytes. The package math/rand would be wrong here, because its numbers can be predicted.
	rand.Read(random)
	sid := base64.RawURLEncoding.EncodeToString(random)
	_, err := r.Pipelined(ctx, func(p redis.Pipeliner) error {
		p.HSet(ctx, key(sid), "user", user)
		p.Expire(ctx, key(sid), idle)
		p.SAdd(ctx, "sessions:"+user, key(sid))
		return nil
	})
	return sid, err
}

func act(w http.ResponseWriter, request *http.Request) {
	user := ""
	if cookie, err := request.Cookie("__Host-sid"); err == nil {
		user, err = r.HGet(ctx, key(cookie.Value), "user").Result()
		if err != nil && !errors.Is(err, redis.Nil) {
			say(w, 500, M{"error": "no store"}, nil)
			return
		}
		//@ The idle clock starts again with each request.
		r.Expire(ctx, key(cookie.Value), idle) // still in use, so the half hour starts again
	}
	//@ A second lock beside SameSite for everything that changes something.
	if request.Method == "POST" && request.Header.Get("Origin") != "https://shop.example" {
		say(w, 403, M{"error": "foreign page"}, nil)
		return
	}
	cookie := &http.Cookie{Name: "__Host-sid", Path: "/", Secure: true, HttpOnly: true, SameSite: http.SameSiteLaxMode}
	switch {
	case request.URL.Path == "/login": // the password was checked before, see the login program
		//@ The number the browser came with is ignored.
		fresh, err := openSession("asha") // always a new number, never the one the browser came with
		if err != nil {
			say(w, 500, M{"error": "no store"}, nil)
			return
		}
		cookie.Value = fresh
		say(w, 200, M{"hello": "asha"}, cookie)
	case user == "":
		say(w, 401, M{"error": "please log in"}, nil)
	case request.URL.Path == "/logout-everywhere":
		all := r.SMembers(ctx, "sessions:"+user).Val()
		if err := r.Del(ctx, append(all, "sessions:"+user)...).Err(); err != nil {
			say(w, 500, M{"error": "no store"}, nil)
			return
		}
		cookie.MaxAge = -1 // written as Max-Age=0
		say(w, 200, M{"bye": user}, cookie)
	default:
		say(w, 200, M{"orders of": user}, nil)
	}
}

func say(w http.ResponseWriter, status int, body M, cookie *http.Cookie) {
	if cookie != nil {
		http.SetCookie(w, cookie)
	}
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(body); err != nil {
		log.Print(err)
	}
}

type Browser struct{ sid, flags string }

func (b *Browser) visit(method, path, origin string) string {
	request, err := http.NewRequest(method, "http://127.0.0.1:"+port+path, nil)
	must(err)
	request.Header.Set("Cookie", "__Host-sid="+b.sid)
	request.Header.Set("Origin", origin)
	answer, err := http.DefaultClient.Do(request)
	must(err)
	defer answer.Body.Close()
	if cookie := answer.Header.Get("Set-Cookie"); cookie != "" {
		value, flags, _ := strings.Cut(cookie, ";")
		b.sid, b.flags = strings.TrimPrefix(value, "__Host-sid="), flags
	}
	body, err := io.ReadAll(answer.Body)
	must(err)
	return fmt.Sprint(answer.StatusCode, " ", strings.TrimSpace(string(body)))
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()
	listener, err := net.Listen("tcp", "127.0.0.1:"+port)
	must(err)
	server := &http.Server{Handler: http.HandlerFunc(act)}
	go server.Serve(listener)
	defer server.Close()

	const home, planted = "https://shop.example", "a-number-somebody-else-chose"
	laptop, phone := &Browser{sid: planted}, &Browser{}
	fmt.Println("before the login: ", laptop.visit("GET", "/orders", home))
	fmt.Println("login:            ", laptop.visit("POST", "/login", home), "| the old number was kept:", laptop.sid == planted)
	fmt.Println("the cookie:       ", len(laptop.sid), "characters |"+laptop.flags)
	fmt.Println("orders:           ", laptop.visit("GET", "/orders", home))
	fmt.Println("a foreign page:   ", laptop.visit("POST", "/pay", "https://evil.example"))
	phone.visit("POST", "/login", home)
	stored, err := r.SMembers(ctx, "sessions:asha").Result()
	must(err)
	known := slices.ContainsFunc(stored, func(s string) bool { return strings.Contains(s, laptop.sid) })
	fmt.Println("sessions of asha: ", len(stored), "| the store knows the number itself:", known)
	fmt.Println("logout everywhere:", phone.visit("POST", "/logout-everywhere", home))
	fmt.Println("the laptop now:   ", laptop.visit("GET", "/orders", home))
}
