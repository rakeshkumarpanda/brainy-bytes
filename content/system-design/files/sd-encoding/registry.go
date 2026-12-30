// 3.4 Encoding and schema evolution
// Program "registry" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run registry.go.

// A small schema registry over HTTP: it gives every schema a number and refuses changes that break readers.
package main

import (
	"bytes"
	"cmp"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"reflect"
	"slices"
	"strconv"
	"strings"
	"sync"
)

type field struct {
	Name    string  `json:"name"`
	Type    string  `json:"type"`
	Default *string `json:"default,omitempty"`
}

type schema struct {
	Name   string  `json:"name"`
	Fields []field `json:"fields"`
}

var (
	address = "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	lock    sync.Mutex
	schemas []schema // all schemas
	history []int    // and the numbers in order
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func names(s schema) []string {
	var all []string
	for _, f := range s.Fields {
		all = append(all, f.Name)
	}
	return all
}

func breaks(old, fresh schema) (bad []string) { // can a new reader read old data?
	for _, f := range fresh.Fields {
		if !slices.Contains(names(old), f.Name) && f.Default == nil {
			bad = append(bad, f.Name)
		}
	}
	return bad
}

func answer(w http.ResponseWriter, status int, body any) {
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(body)
}

func register(w http.ResponseWriter, r *http.Request) {
	var fresh schema
	if err := json.NewDecoder(r.Body).Decode(&fresh); err != nil {
		answer(w, 400, map[string]string{"error": err.Error()})
		return
	}
	lock.Lock()
	defer lock.Unlock()
	for id, s := range schemas {
		if reflect.DeepEqual(s, fresh) { // known already: the same number again
			answer(w, 200, map[string]int{"id": id})
			return
		}
	}
	if len(history) > 0 {
		if bad := breaks(schemas[history[len(history)-1]], fresh); bad != nil {
			answer(w, 409, map[string]string{"error": "not backward compatible: " + strings.Join(bad, ", ") + " has no default"})
			return
		}
	}
	schemas = append(schemas, fresh)
	history = append(history, len(schemas)-1)
	answer(w, 200, map[string]int{"id": len(schemas) - 1})
}

func lookUp(w http.ResponseWriter, r *http.Request) {
	lock.Lock()
	defer lock.Unlock()
	id, err := strconv.Atoi(r.PathValue("id"))
	if err != nil || id < 0 || id >= len(schemas) {
		answer(w, 404, map[string]string{"error": "no such schema"})
		return
	}
	answer(w, 200, schemas[id])
}

// read puts the JSON of an answer into the value behind into and returns the status.
func read(resp *http.Response, err error, into any) int {
	must(err)
	defer resp.Body.Close()
	must(json.NewDecoder(resp.Body).Decode(into))
	return resp.StatusCode
}

func send(s schema) (int, map[string]any) {
	data, err := json.Marshal(s)
	must(err)
	resp, err := http.Post("http://"+address+"/schemas", "application/json", bytes.NewReader(data))
	var body map[string]any
	return read(resp, err, &body), body
}

func main() {
	http.HandleFunc("POST /schemas", register)
	http.HandleFunc("GET /schemas/{id}", lookUp)
	listener, err := net.Listen("tcp", address)
	must(err)
	go http.Serve(listener, nil)

	unknown := "unknown"
	base := []field{{"id", "int", nil}, {"item", "string", nil}}
	v1 := schema{"Order", base}
	v2 := schema{"Order", slices.Concat(base, []field{{"city", "string", nil}})}
	v3 := schema{"Order", slices.Concat(base, []field{{"city", "string", &unknown}})}
	for _, try := range []struct {
		name   string
		schema schema
	}{{"version 1", v1}, {"city, no default", v2}, {"city, default", v3}} {
		status, body := send(try.schema)
		for key, value := range body {
			fmt.Printf("%-17s %d {%s: %v}\n", try.name, status, key, value)
		}
	}

	// A message carries one marker byte, the number of its schema in 4 bytes, and then the data.
	_, body := send(v3)
	id, ok := body["id"].(float64) // a number of JSON without a type is a float64
	if !ok {
		log.Fatal("the registry gave no number")
	}
	message := []byte{0}
	message = binary.BigEndian.AppendUint32(message, uint32(id))
	message = append(message, "\x36\x08rice\x08Pune"...)
	fmt.Printf("message: % x\n", message)
	found := binary.BigEndian.Uint32(message[1:5])
	var writer schema
	resp, err := http.Get(fmt.Sprintf("http://%s/schemas/%d", address, found))
	read(resp, err, &writer)
	fmt.Println("the reader asks for schema", found, "->", names(writer))
}
