//@note Each app server is a struct with a map of its own and a mutex, because net/http runs every request in its own goroutine. The method Close of http.Server stops at once and cuts all connections, like a crash.
// Two app servers, six users, one crash. First the sessions live in the memory of each server, then in Redis.
package main

import (
	"context"
	"crypto/rand"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync"
	"time"

	"github.com/redis/go-redis/v9"
)

type app struct {
	mu     sync.Mutex
	memory map[string]string // the private memory of this one server
	store  *redis.Client     // nil when the sessions stay in the memory
}

func (a *app) login(w http.ResponseWriter, r *http.Request) {
	session, name := rand.Text(), r.PathValue("name")
	if a.store != nil {
		//@ With a shared store the note goes to Redis and expires after 1,800 seconds, which is 30 minutes.
		if err := a.store.Set(r.Context(), "session:"+session, name, 30*time.Minute).Err(); err != nil {
			http.Error(w, err.Error(), http.StatusInternalServerError)
			return
		}
	} else {
		a.mu.Lock()
		defer a.mu.Unlock()
		a.memory[session] = name
	}
	fmt.Fprint(w, session)
}

// find returns the name behind a session, or "" when nobody knows it.
func (a *app) find(ctx context.Context, session string) (string, error) {
	//@ A request with a session id: look in Redis or in the private memory.
	if a.store != nil {
		name, err := a.store.Get(ctx, "session:"+session).Result()
		if errors.Is(err, redis.Nil) {
			return "", nil
		}
		return name, err
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.memory[session], nil
}

func (a *app) me(w http.ResponseWriter, r *http.Request) {
	name, err := a.find(r.Context(), r.PathValue("session"))
	switch {
	case err != nil:
		http.Error(w, err.Error(), http.StatusInternalServerError)
	case name == "":
		w.WriteHeader(http.StatusUnauthorized)
		fmt.Fprint(w, "please log in")
	default:
		fmt.Fprint(w, name)
	}
}

func startServer(port int, store *redis.Client) *http.Server {
	//@ Each server has a private map. It dies with the server.
	a := &app{memory: map[string]string{}, store: store}
	routes := http.NewServeMux()
	routes.HandleFunc("GET /login/{name}", a.login)
	routes.HandleFunc("GET /me/{session}", a.me)
	listener, err := net.Listen("tcp", fmt.Sprintf("127.0.0.1:%d", port))
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: routes}
	go server.Serve(listener)
	return server
}

func ask(port int, path string) (int, string) {
	answer, err := http.Get(fmt.Sprintf("http://127.0.0.1:%d%s", port, path))
	if err != nil {
		log.Fatal(err)
	}
	defer answer.Body.Close()
	text, err := io.ReadAll(answer.Body)
	if err != nil {
		log.Fatal(err)
	}
	return answer.StatusCode, string(text)
}

type user struct {
	name    string
	home    int
	session string
}

func round(ports []int, store *redis.Client) {
	servers := map[int]*http.Server{}
	for _, port := range ports {
		//@ Two servers on two ports, both with the same code.
		servers[port] = startServer(port, store)
	}
	var users []user
	for i, name := range []string{"asha", "bilal", "chen", "dina", "emil", "farah"} {
		//@ The load balancer takes turns.
		home := ports[i%2]
		_, session := ask(home, "/login/"+name)
		users = append(users, user{name, home, session})
	}
	//@ The crash: the server stops and its memory is gone.
	servers[ports[1]].Close()
	delete(servers, ports[1])
	out := 0
	for _, u := range users {
		port, where := u.home, "stays"
		if servers[port] == nil {
			//@ Users of the dead server are sent to one that is alive.
			port, where = ports[0], "moved"
		}
		status, text := ask(port, "/me/"+u.session)
		if status != http.StatusOK {
			out++
		}
		fmt.Printf("  %-6s %s  -> %d %s\n", u.name, where, status, text)
	}
	fmt.Printf("  logged out by the crash: %d of %d\n", out, len(users))
	servers[ports[0]].Close()
}

func env(name, fallback string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return fallback
}

func main() {
	port, err := strconv.Atoi(env("SD_HTTP_PORT", "8601"))
	if err != nil {
		log.Fatal(err)
	}
	options, err := redis.ParseURL(env("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))
	if err != nil {
		log.Fatal(err)
	}
	store := redis.NewClient(options)
	defer store.Close()
	ports := []int{port, port + 100}
	fmt.Println("sessions in the memory of each server")
	round(ports, nil)
	fmt.Println("sessions in Redis, shared by all servers")
	round(ports, store)
}
