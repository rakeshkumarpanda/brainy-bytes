//@note Both sides use net/http from the standard library. A handler that panics with http.ErrAbortHandler cuts the connection without an answer, which is the official way to do it. The PART of the text is called partSize here.
// A small object store that accepts a file in parts. The connection breaks once, and only one part is sent again.
package main

import (
	"bytes"
	"crypto/md5"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strconv"
	"sync"
)

const (
	mb       = 1024 * 1024
	partSize = 5 * mb
)

type Tag struct {
	Number int
	MD5    string
}

type Store struct {
	mu        sync.Mutex                // every request runs in its own goroutine
	objects   map[string][]byte         // finished objects
	uploads   map[string]map[int][]byte // uploads that are still open
	received  int
	breakOnce map[int]bool // part 3 breaks the first time
}

func md5Hex(data []byte) string {
	return fmt.Sprintf("%x", md5.Sum(data))
}

func (s *Store) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	s.mu.Lock()
	defer s.mu.Unlock()
	switch r.Method {
	case http.MethodPost:
		s.post(w, r)
	case http.MethodPut:
		s.put(w, r)
	default:
		object, ok := s.objects[r.URL.Path]
		if !ok {
			http.Error(w, "no such object", http.StatusNotFound)
			return
		}
		w.Write(object)
	}
}

func (s *Store) post(w http.ResponseWriter, r *http.Request) {
	query := r.URL.Query()
	if query.Has("uploads") { // step 1: open an upload
		//@ Step one. The store opens an upload and remembers which parts arrive.
		s.uploads["u1"] = map[int][]byte{}
		fmt.Fprint(w, "u1")
		return
	}
	var listed []Tag
	if err := json.NewDecoder(r.Body).Decode(&listed); err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}
	parts := s.uploads[query.Get("uploadId")] // step 3: put the parts together
	var whole []byte
	for _, tag := range listed {
		part, ok := parts[tag.Number]
		if !ok || md5Hex(part) != tag.MD5 {
			http.Error(w, "a part is missing or different", http.StatusBadRequest)
			return
		}
		whole = append(whole, part...)
	}
	//@ The one moment in which the object begins to exist.
	s.objects[r.URL.Path] = whole
	delete(s.uploads, query.Get("uploadId"))
	fmt.Fprintf(w, "%x", sha256.Sum256(whole))
}

func (s *Store) put(w http.ResponseWriter, r *http.Request) { // step 2: one part, in any order
	query := r.URL.Query()
	n, err := strconv.Atoi(query.Get("partNumber"))
	if err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}
	if s.breakOnce[n] {
		delete(s.breakOnce, n)
		//@ The accident: half of the part is read, and then the connection is closed.
		half, _ := io.CopyN(io.Discard, r.Body, r.ContentLength/2)
		s.received += int(half)
		panic(http.ErrAbortHandler) // half of the part has arrived, then silence
	}
	data, err := io.ReadAll(r.Body)
	s.received += len(data)
	//@ The client sends a fingerprint along. A damaged part is refused at once.
	if err != nil || md5Hex(data) != r.Header.Get("X-MD5") {
		http.Error(w, "damaged on the way", http.StatusBadRequest)
		return
	}
	//@ The part is kept under its number. The same number again replaces it.
	s.uploads[query.Get("uploadId")][n] = data
	fmt.Fprint(w, md5Hex(data))
}

type Client struct{ base string }

func (c Client) call(method, path string, body []byte) (int, string, error) {
	request, err := http.NewRequest(method, c.base+path, bytes.NewReader(body))
	if err != nil {
		return 0, "", err
	}
	request.Header.Set("X-MD5", md5Hex(body))
	answer, err := http.DefaultClient.Do(request)
	if err != nil {
		return 0, "", err
	}
	defer answer.Body.Close()
	text, err := io.ReadAll(answer.Body)
	return answer.StatusCode, string(text), err
}

func (c Client) mustCall(method, path string, body []byte) (int, string) {
	status, text, err := c.call(method, path, body)
	if err != nil {
		log.Fatal(err)
	}
	return status, text
}

func main() {
	port := os.Getenv("SD_HTTP_PORT")
	if port == "" {
		port = "8601"
	}
	store := &Store{objects: map[string][]byte{}, uploads: map[string]map[int][]byte{}, breakOnce: map[int]bool{3: true}}
	listener, err := net.Listen("tcp", "127.0.0.1:"+port)
	if err != nil {
		log.Fatal(err)
	}
	server := &http.Server{Handler: store}
	go server.Serve(listener)
	defer server.Close()
	client := Client{base: "http://127.0.0.1:" + port}

	var video []byte
	for i := range 22 * mb / sha256.Size {
		sum := sha256.Sum256([]byte(strconv.Itoa(i)))
		video = append(video, sum[:]...)
	}
	fmt.Printf("the video has %d MB\n", len(video)/mb)
	_, upload := client.mustCall("POST", "/video.mp4?uploads", nil)
	var tags []Tag
	for n := 1; (n-1)*partSize < len(video); n++ {
		piece := video[(n-1)*partSize : min(n*partSize, len(video))]
		//@ Only this one part is tried again.
		for attempt := 1; attempt <= 3; attempt++ {
			status, tag, err := client.call("PUT", fmt.Sprintf("/video.mp4?partNumber=%d&uploadId=%s", n, upload), piece)
			if err != nil {
				fmt.Printf("  part %d, attempt %d: the connection broke\n", n, attempt)
				continue
			}
			fmt.Printf("  part %d, %d MB, attempt %d: %d\n", n, len(piece)/mb, attempt, status)
			tags = append(tags, Tag{n, tag})
			break
		}
	}
	before, _ := client.mustCall("GET", "/video.mp4", nil)
	fmt.Println("before the last step:", before)
	list, err := json.Marshal(tags)
	if err != nil {
		log.Fatal(err)
	}
	status, digest := client.mustCall("POST", "/video.mp4?uploadId="+upload, list)
	after, _ := client.mustCall("GET", "/video.mp4", nil)
	fmt.Println("complete:", status, " after it:", after)
	fmt.Println("same content:", digest == fmt.Sprintf("%x", sha256.Sum256(video)))
	store.mu.Lock()
	defer store.mu.Unlock()
	fmt.Printf("sent %.1f MB for a file of %d MB\n", float64(store.received)/mb, len(video)/mb)
}
