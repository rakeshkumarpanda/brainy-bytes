//@note All that belongs to one site stands in one struct: its queue, its rules and its pause. A line of code in the Transport sends every connection to our own server, so the addresses stay as they are. Go has no reader for robots.txt, and ours knows only the rule Disallow for all robots.
// A small but complete crawler. The four sites are served by a real web server in this program, which keeps its own diary.
package main

import (
	"cmp"
	"container/heap"
	"context"
	"crypto/sha256"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

type visit struct {
	site, path string
	time       time.Time
}

// web plays four sites and writes down each visit.
type web struct {
	mu    sync.Mutex
	diary []visit // the visits as the web server sees them
}

var pages = map[string]map[string]string{
	"tea.example": {"/": "/green /black http://news.example/ /basket", "/green": "tea is green /", "/black": "tea is black /",
		"/print/green": "tea is green /", "/basket": "private"},
	"news.example": {"/": "/today http://tea.example/print/green http://cal.example/2026", "/today": "rain /"},
}
var robots = map[string]string{"tea.example": "User-agent: *\nDisallow: /basket\n"}

func (s *web) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	site, path := r.Host, r.URL.Path
	s.mu.Lock()
	s.diary = append(s.diary, visit{site, path, time.Now()})
	s.mu.Unlock()
	text, ok := pages[site][path]
	switch {
	case path == "/robots.txt" && site == "down.example":
		//@ The broken site cannot even tell us its rules.
		w.WriteHeader(http.StatusServiceUnavailable)
	case path == "/robots.txt":
		io.WriteString(w, robots[site])
	case site == "cal.example":
		//@ A trap: each page has a link to the next day, for ever.
		day, _ := strconv.Atoi(path[1:])
		fmt.Fprintf(w, "nothing on this day /%d", day+1)
	case !ok:
		w.WriteHeader(http.StatusNotFound)
	default:
		io.WriteString(w, text)
	}
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

const gap = 100 * time.Millisecond // between two visits

//@ A limit for each site, the only thing that helps against traps.
const limit = 8 // pages for each site

type site struct {
	name      string
	queue     []*url.URL
	ready     time.Time // may be asked again from this moment on
	knowRules bool
	forbidden []string // the beginnings of forbidden paths
	count     int
	inHeap    bool
}

// turns is the heap of sites. The one that may be asked first comes out first.
type turns []*site

func (t turns) Len() int           { return len(t) }
func (t turns) Less(i, j int) bool { return t[i].ready.Before(t[j].ready) }
func (t turns) Swap(i, j int)      { t[i], t[j] = t[j], t[i] }
func (t *turns) Push(x any)        { *t = append(*t, x.(*site)) }
func (t *turns) Pop() any {
	last := len(*t) - 1
	x := (*t)[last]
	*t = (*t)[:last]
	return x
}

type crawler struct {
	client                                *http.Client
	sites                                 []*site // in the order in which they were found
	heap                                  turns
	seen                                  map[string]bool
	prints                                map[[32]byte]bool
	page, same, forbidden, tooMany, wrong int
}

func (c *crawler) add(u *url.URL) {
	if c.seen[u.String()] {
		return
	}
	c.seen[u.String()] = true
	i := slices.IndexFunc(c.sites, func(s *site) bool { return s.name == u.Hostname() })
	if i < 0 {
		i = len(c.sites)
		c.sites = append(c.sites, &site{name: u.Hostname()})
	}
	s := c.sites[i]
	s.queue = append(s.queue, u)
	if !s.inHeap {
		s.inHeap = true
		heap.Push(&c.heap, s) // a site that rests keeps its rest
	}
}

func (c *crawler) fetch(address string) (int, string) {
	request, err := http.NewRequest("GET", address, nil)
	must(err)
	request.Header.Set("User-Agent", "TeaBot")
	reply, err := c.client.Do(request)
	must(err)
	defer reply.Body.Close()
	text, err := io.ReadAll(reply.Body)
	must(err)
	return reply.StatusCode, string(text)
}

var (
	links    = regexp.MustCompile(`(?:http:/)?/\S*`)
	disallow = regexp.MustCompile(`(?m)^Disallow: *(\S+)`)
)

func (c *crawler) readRules(s *site) {
	status, text := c.fetch("http://" + s.name + "/robots.txt")
	for _, rule := range disallow.FindAllStringSubmatch(text, -1) {
		s.forbidden = append(s.forbidden, rule[1])
	}
	if status >= 500 {
		//@ A server error means that everything is forbidden.
		s.forbidden = []string{"/"}
	}
	s.knowRules = true
}

// readPage fetches one page and puts its links into the queues.
func (c *crawler) readPage(u *url.URL) {
	status, text := c.fetch(u.String())
	//@ The check number of the content finds copies under other addresses.
	mark := sha256.Sum256([]byte(text))
	if status != http.StatusOK {
		c.wrong++
		return
	}
	if c.prints[mark] {
		c.same++
		return
	}
	c.prints[mark] = true
	c.page++
	for _, link := range links.FindAllString(text, -1) {
		full, err := u.Parse(link)
		must(err)
		c.add(full)
	}
}

// next takes addresses of a site until one of them was fetched, and says whether there was one.
func (c *crawler) next(s *site) bool {
	for len(s.queue) > 0 {
		u := s.queue[0]
		s.queue = s.queue[1:]
		switch {
		case slices.ContainsFunc(s.forbidden, func(start string) bool { return strings.HasPrefix(u.Path, start) }):
			c.forbidden++
		case s.count >= limit:
			c.tooMany++
		default:
			s.count++
			c.readPage(u)
			return true
		}
	}
	return false
}

func (c *crawler) run() {
	for c.heap.Len() > 0 {
		//@ The heap gives the site that may be asked first.
		s := heap.Pop(&c.heap).(*site)
		time.Sleep(time.Until(s.ready))
		asked := true
		if !s.knowRules { // the first visit reads the house rules
			c.readRules(s)
		} else {
			asked = c.next(s)
		}
		s.inHeap = asked // when nothing is left, the site leaves the heap
		if asked {
			//@ The pause begins again after each fetch.
			s.ready = time.Now().Add(gap)
			heap.Push(&c.heap, s)
		}
	}
}

func main() {
	address := "127.0.0.1:" + cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")
	listener, err := net.Listen("tcp", address)
	must(err)
	pretend := &web{}
	server := &http.Server{Handler: pretend}
	go server.Serve(listener)
	defer server.Close()

	toOurServer := func(ctx context.Context, network, _ string) (net.Conn, error) { return net.Dial(network, address) }
	c := &crawler{seen: map[string]bool{}, prints: map[[32]byte]bool{},
		client: &http.Client{Timeout: 5 * time.Second, Transport: &http.Transport{DialContext: toOurServer}}}
	for _, start := range []string{"http://tea.example/", "http://down.example/"} {
		u, err := url.Parse(start)
		must(err)
		c.add(u)
	}
	c.run()

	fmt.Printf("result: {page: %d, same content: %d, forbidden: %d, site limit: %d, error: %d}\n", c.page, c.same, c.forbidden, c.tooMany, c.wrong)
	var counts []string
	for _, s := range c.sites {
		if s.count > 0 {
			counts = append(counts, fmt.Sprintf("%s: %d", s.name, s.count))
		}
	}
	fmt.Printf("pages fetched for each site: {%s}\n", strings.Join(counts, ", "))
	shortest, basket, down := time.Hour, 0, 0
	last := map[string]time.Time{}
	for _, v := range pretend.diary {
		if before, ok := last[v.site]; ok {
			shortest = min(shortest, v.time.Sub(before))
		}
		last[v.site] = v.time
		if v.path == "/basket" {
			basket++
		}
		if v.site == "down.example" && v.path != "/robots.txt" {
			down++
		}
	}
	fmt.Println("the web server says: shortest pause for one site at least 0.1 s:", shortest >= gap)
	fmt.Println("the web server says: visits to /basket:", basket, "  visits to down.example besides robots.txt:", down)
}
