// 8.8 Design video streaming and file sync
// Program "sync" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run sync.go.

// Two laptops share a folder. The server keeps blocks by their fingerprint, and a list of files with numbers.
package main

import (
	"bytes"
	"cmp"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"maps"
	"net"
	"net/http"
	"os"
	"slices"
	"strings"
	"sync"

	"github.com/jackc/pgx/v5"
)

const blockSize = 4096

type commit struct {
	Path   string
	Blocks []string
	Parent int64
}

type answer struct {
	Need     []string
	Number   int64
	Conflict bool
}

type change struct {
	Path   string
	Number int64
	Blocks []string
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func fingerprint(data []byte) string {
	sum := sha256.Sum256(data)
	return hex.EncodeToString(sum[:])
}

type store struct {
	mu sync.Mutex // one connection for all requests
	db *pgx.Conn
}

func (s *store) commit(ctx context.Context, c commit) (answer, error) {
	rows, _ := s.db.Query(ctx, "SELECT hash FROM block WHERE hash = ANY($1)", c.Blocks)
	have, err := pgx.CollectRows(rows, pgx.RowTo[string]) // an error of Query comes out here
	if err != nil {
		return answer{}, err
	}
	var need []string
	for _, hash := range c.Blocks {
		if !slices.Contains(have, hash) && !slices.Contains(need, hash) {
			need = append(need, hash)
		}
	}
	if len(need) > 0 {
		return answer{Need: need}, nil
	}
	sql, args := "UPDATE file SET blocks = $2, number = nextval('journal') WHERE path = $1 AND number = $3 RETURNING number", []any{c.Path, c.Blocks, c.Parent}
	if c.Parent == 0 { // a new file
		sql, args = "INSERT INTO file VALUES ($1, nextval('journal'), $2) ON CONFLICT DO NOTHING RETURNING number", args[:2]
	}
	var number int64
	err = s.db.QueryRow(ctx, sql, args...).Scan(&number)
	if errors.Is(err, pgx.ErrNoRows) { // somebody was faster
		return answer{Conflict: true}, nil
	}
	return answer{Number: number}, err
}

func (s *store) changes(ctx context.Context, after int64) ([]change, error) {
	rows, _ := s.db.Query(ctx, "SELECT path, number, blocks FROM file WHERE number > $1 ORDER BY number", after)
	return pgx.CollectRows(rows, pgx.RowToStructByPos[change])
}

// handler reads the question from JSON, asks fn while it holds the lock, and writes the answer as JSON.
func handler[Q, A any](s *store, fn func(context.Context, Q) (A, error)) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		var question Q
		err := json.NewDecoder(r.Body).Decode(&question)
		if err != nil {
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		s.mu.Lock()
		result, err := fn(r.Context(), question)
		s.mu.Unlock()
		if err != nil {
			http.Error(w, err.Error(), http.StatusInternalServerError)
			return
		}
		json.NewEncoder(w).Encode(result)
	}
}

func (s *store) putBlock(w http.ResponseWriter, r *http.Request) {
	data, err := io.ReadAll(r.Body)
	if err == nil {
		s.mu.Lock()
		_, err = s.db.Exec(r.Context(), "INSERT INTO block VALUES ($1, $2) ON CONFLICT DO NOTHING", fingerprint(data), data)
		s.mu.Unlock()
	}
	if err != nil {
		http.Error(w, err.Error(), http.StatusInternalServerError)
	}
}

func (s *store) getBlock(w http.ResponseWriter, r *http.Request) {
	s.mu.Lock()
	defer s.mu.Unlock()
	var data []byte
	if err := s.db.QueryRow(r.Context(), "SELECT data FROM block WHERE hash = $1", r.PathValue("hash")).Scan(&data); err != nil {
		http.Error(w, err.Error(), http.StatusNotFound)
		return
	}
	w.Write(data)
}

type laptop struct {
	name, address string
	disk          map[string][]byte
	synced        map[string]int64  // path -> the version that both sides agreed on
	store         map[string][]byte // hash -> block
	seen          int64
}

func newLaptop(name, address string) *laptop {
	return &laptop{name: name, address: address, disk: map[string][]byte{}, synced: map[string]int64{}, store: map[string][]byte{}}
}

func (l *laptop) call(method, path string, data []byte) []byte {
	request, err := http.NewRequest(method, l.address+path, bytes.NewReader(data))
	must(err)
	reply, err := http.DefaultClient.Do(request)
	must(err)
	defer reply.Body.Close()
	body, err := io.ReadAll(reply.Body)
	must(err)
	if reply.StatusCode != http.StatusOK {
		log.Fatal(path, ": ", string(body))
	}
	return body
}

func (l *laptop) ask(path string, question, result any) {
	data, err := json.Marshal(question)
	must(err)
	must(json.Unmarshal(l.call("POST", path, data), result))
}

func (l *laptop) cut(path string) (hashes []string) {
	for part := range slices.Chunk(l.disk[path], blockSize) {
		hash := fingerprint(part)
		l.store[hash] = part
		hashes = append(hashes, hash)
	}
	return hashes
}

func (l *laptop) up(path string) {
	question, sent := commit{path, l.cut(path), l.synced[path]}, 0
	var a answer
	for l.ask("/commit", question, &a); len(a.Need) > 0; l.ask("/commit", question, &a) {
		for _, hash := range a.Need {
			l.call("POST", "/block", l.store[hash])
			sent++
		}
		a = answer{}
	}
	if a.Conflict {
		copied := strings.Replace(path, ".", " (copy of "+l.name+").", 1)
		l.disk[copied] = l.disk[path]
		delete(l.disk, path)
		fmt.Printf("  %s: somebody was faster, my version becomes '%s'\n", l.name, copied)
		l.up(copied)
		return
	}
	l.synced[path] = a.Number
	fmt.Printf("  %s up   %s: %d blocks, %d sent, number %d\n", l.name, path, len(question.Blocks), sent, a.Number)
}

func (l *laptop) down() {
	var news []change
	l.ask("/changes", l.seen, &news)
	for _, c := range news {
		l.seen = c.Number
		if l.synced[c.Path] == c.Number {
			continue
		}
		fetched, data := 0, []byte{}
		for _, hash := range c.Blocks {
			if _, ok := l.store[hash]; !ok {
				l.store[hash] = l.call("GET", "/block/"+hash, nil)
				fetched++
			}
			data = append(data, l.store[hash]...)
		}
		l.disk[c.Path], l.synced[c.Path] = data, c.Number
		fmt.Printf("  %s down %s: %d blocks fetched, number %d\n", l.name, c.Path, fetched, c.Number)
	}
}

func main() {
	ctx := context.Background()
	db, err := pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	_, err = db.Exec(ctx, `CREATE TABLE block (hash text PRIMARY KEY, data bytea NOT NULL);
		CREATE TABLE file (path text PRIMARY KEY, number bigint NOT NULL, blocks text[] NOT NULL);
		CREATE SEQUENCE journal`)
	must(err)
	s := &store{db: db}
	router := http.NewServeMux()
	router.HandleFunc("POST /block", s.putBlock)
	router.HandleFunc("GET /block/{hash}", s.getBlock)
	router.HandleFunc("POST /commit", handler(s, s.commit))
	router.HandleFunc("POST /changes", handler(s, s.changes))
	listener, err := net.Listen("tcp", "127.0.0.1:"+cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	must(err)
	server := &http.Server{Handler: router}
	go server.Serve(listener)
	defer server.Close()

	address := "http://" + listener.Addr().String()
	asha, bela := newLaptop("asha", address), newLaptop("bela", address)
	text := make([]byte, 40_000)
	rand.Read(text)

	fmt.Println("a new file")
	asha.disk["plan.doc"] = slices.Clone(text)
	asha.up("plan.doc")
	bela.down()
	fmt.Println("one word changed")
	copy(text[9000:], "hello")
	asha.disk["plan.doc"] = slices.Clone(text)
	asha.up("plan.doc")
	bela.down()
	fmt.Println("a copy of the file")
	bela.disk["old.doc"] = bela.disk["plan.doc"]
	bela.up("old.doc")
	fmt.Println("both change it while they are offline")
	asha.disk["plan.doc"] = slices.Concat(text, []byte("from asha"))
	bela.disk["plan.doc"] = slices.Concat(text, []byte("from bela"))
	asha.up("plan.doc")
	bela.up("plan.doc")
	bela.down()
	asha.down()
	names := slices.Sorted(maps.Keys(asha.disk))
	fmt.Printf("  equal: %t [%s]\n", maps.EqualFunc(asha.disk, bela.disk, bytes.Equal), strings.Join(names, ", "))
	fmt.Println("one letter put in at the front")
	asha.disk["plan.doc"] = slices.Concat([]byte("X"), asha.disk["plan.doc"])
	asha.up("plan.doc")
}
