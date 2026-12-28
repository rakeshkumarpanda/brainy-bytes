//@note Each machine is this same program, started again with its name as an argument, so the six are real processes with memory of their own. A machine answers each question in a goroutine. The mutex is held only while it looks at its own data, never while it waits for another machine.
// A small key value store: six real processes, three copies, two confirmations. We kill machines and look at what is lost.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"fmt"
	"hash/crc32"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"time"
)

const copies, writes, reads = 3, 2, 2 // N, W and R

var names = []string{"A", "B", "C", "D", "E", "F"}

type version struct {
	Seen  []string `json:"seen"` // the names of all versions behind it
	Value []string `json:"value"`
}

type note struct {
	Owner, Key string
	Versions   []version
}

// question is what one asks a machine. Fields that a question does not need stay empty.
type question struct {
	Key      string
	For      string // the real owner of a copy, empty if it is the machine itself
	Versions []version
	Hints    bool
	Value    []string
	Context  []string
	Strict   bool
}

type stored struct {
	OK     bool     `json:"ok"`
	Stored []string `json:"stored"`
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

var client = &http.Client{Timeout: 3 * time.Second}

// call sends one message to one machine and puts the answer into result. It says false if nobody answers.
func call(port int, path string, q question, result any) bool {
	text, err := json.Marshal(q)
	must(err)
	reply, err := client.Post(fmt.Sprintf("http://127.0.0.1:%d%s", port, path), "application/json", bytes.NewReader(text))
	if err != nil {
		return false
	}
	defer reply.Body.Close()
	return json.NewDecoder(reply.Body).Decode(result) == nil
}

// knows says whether other has seen everything that v has seen, and more.
func knows(other, v version) bool {
	missing := slices.ContainsFunc(v.Seen, func(name string) bool { return !slices.Contains(other.Seen, name) })
	return !missing && len(other.Seen) > len(v.Seen)
}

// merge throws away every version that another one already knows.
func merge(versions []version) []version {
	out := []version{}
	for _, v := range versions {
		//@ A version is old if another one has seen everything that it has seen, and more.
		old := slices.ContainsFunc(versions, func(o version) bool { return knows(o, v) })
		twin := slices.ContainsFunc(out, func(o version) bool { return slices.Equal(o.Seen, v.Seen) })
		if !old && !twin {
			out = append(out, v)
		}
	}
	slices.SortFunc(out, func(a, b version) int { return slices.Compare(a.Value, b.Value) })
	return out
}

type machine struct {
	me    string
	ports map[string]int
	mu    sync.Mutex // guards all that follows
	data  map[string][]version
	hints map[string][]note
	diary *os.File
}

func newMachine(me string, ports map[string]int, folder string) *machine {
	m := &machine{me: me, ports: ports, data: map[string][]version{}, hints: map[string][]note{}}
	diary, err := os.OpenFile(filepath.Join(folder, me+".log"), os.O_CREATE|os.O_RDWR|os.O_APPEND, 0o644)
	must(err)
	m.diary = diary
	//@ After a kill the diary on the disk is read again.
	for lines := bufio.NewScanner(diary); lines.Scan(); {
		var n note
		must(json.Unmarshal(lines.Bytes(), &n))
		m.take(n)
	}
	return m
}

func (m *machine) take(n note) {
	if n.Owner == m.me {
		m.data[n.Key] = merge(slices.Concat(m.data[n.Key], n.Versions))
	} else {
		//@ The note: for whom, which key, which versions.
		m.hints[n.Owner] = append(m.hints[n.Owner], n) // kept apart for its real owner
	}
}

func (m *machine) keep(n note) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.take(n)
	line, err := json.Marshal(n)
	must(err)
	_, err = m.diary.Write(append(line, '\n'))
	must(err)
	//@ The value is forced to the disk before the machine says yes.
	must(m.diary.Sync()) // only now may we say yes
}

func (m *machine) look(q question) []version {
	m.mu.Lock()
	defer m.mu.Unlock()
	found := slices.Clone(m.data[q.Key])
	if q.Hints {
		for _, notes := range m.hints {
			for _, n := range notes {
				if n.Key == q.Key {
					found = append(found, n.Versions...)
				}
			}
		}
	}
	return merge(found)
}

// deliver gives the kept copies to owners that are back.
func (m *machine) deliver() []string {
	done := []string{}
	for _, owner := range names {
		m.mu.Lock()
		notes := slices.Clone(m.hints[owner])
		m.mu.Unlock()
		confirmed := 0
		for _, n := range notes {
			if call(m.ports[owner], "/copy", question{Key: n.Key, Versions: n.Versions}, &stored{}) {
				confirmed++
			}
		}
		if len(notes) == 0 || confirmed < len(notes) {
			continue
		}
		//@ A note is thrown away only after the owner has confirmed it.
		m.mu.Lock()
		m.hints[owner] = m.hints[owner][len(notes):]
		m.mu.Unlock()
		done = append(done, fmt.Sprintf("%s gives %d to %s", m.me, len(notes), owner))
	}
	return done
}

func (m *machine) get(walk []string, key string) []version {
	var found []version
	replies := 0
	for _, name := range walk {
		//@ The first two machines on the walk that answer.
		if replies == reads {
			break
		}
		var versions []version
		if call(m.ports[name], "/look", question{Key: key, Hints: true}, &versions) {
			found = append(found, versions...)
			replies++
		}
	}
	return merge(found)
}

func (m *machine) put(homes, others []string, q question) stored {
	//@ The new version lists what the customer had seen, and adds its own name.
	v := version{Seen: append(q.Context, fmt.Sprintf("%s%d", m.me, time.Now().UnixNano())), Value: q.Value}
	said, copied := []string{}, question{Key: q.Key, Versions: []version{v}}
	for _, home := range homes {
		copied.For = ""
		if call(m.ports[home], "/copy", copied, &stored{}) {
			said = append(said, home)
			continue
		}
		//@ Strict: a silent home is not replaced.
		for kept := q.Strict; !kept && len(others) > 0; { // the owner is silent: the next machine keeps it with a note
			other := others[0]
			others = others[1:]
			copied.For = home
			kept = call(m.ports[other], "/copy", copied, &stored{})
			if kept {
				said = append(said, other+" for "+home)
			}
		}
	}
	return stored{len(said) >= writes, said}
}

func (m *machine) answer(path string, q question) any {
	start := int(crc32.ChecksumIEEE([]byte(q.Key)) % uint32(len(names))) // here every machine has one piece of the ring
	walk := slices.Concat(names[start:], names[:start])
	switch path {
	case "/copy":
		owner := m.me
		if q.For != "" {
			owner = q.For
		}
		m.keep(note{owner, q.Key, q.Versions})
		return stored{OK: true}
	case "/look":
		return m.look(q)
	case "/deliver":
		return m.deliver()
	case "/homes":
		return walk[:copies]
	case "/get":
		return m.get(walk, q.Key)
	default:
		return m.put(walk[:copies], walk[copies:], q)
	}
}

func (m *machine) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	var q question
	if err := json.NewDecoder(r.Body).Decode(&q); err != nil {
		http.Error(w, err.Error(), http.StatusBadRequest)
		return
	}
	json.NewEncoder(w).Encode(m.answer(r.URL.Path, q))
}

const key = "cart:mia"

// shop starts the machines, kills some and talks to them.
type shop struct {
	ports    map[string]int
	machines map[string]*exec.Cmd
	folder   string
	front    string // the machine that we talk to
}

func (s *shop) start(name string) {
	self, err := os.Executable()
	must(err)
	ports, err := json.Marshal(s.ports)
	must(err)
	cmd := exec.Command(self, name, string(ports), s.folder)
	cmd.Stderr = os.Stderr
	must(cmd.Start())
	s.machines[name] = cmd
	for !call(s.ports[name], "/look", question{}, &[]version{}) {
		time.Sleep(50 * time.Millisecond)
	}
}

func (s *shop) kill(name string) {
	//@ A hard kill. The process cannot save anything any more.
	must(s.machines[name].Process.Kill())
	s.machines[name].Wait() // gives an error that says "killed", as we want
}

func (s *shop) put(q question) string {
	var answer stored
	q.Key = key
	call(s.ports[s.front], "/put", q, &answer)
	text, err := json.Marshal(answer)
	must(err)
	return string(text)
}

func (s *shop) get() (versions []version) {
	call(s.ports[s.front], "/get", question{Key: key}, &versions)
	return versions
}

func values(versions []version) string {
	var all [][]string
	for _, v := range versions {
		all = append(all, v.Value)
	}
	text, err := json.Marshal(all)
	must(err)
	return string(text)
}

func (s *shop) held(homes []string) string {
	var parts []string
	for _, name := range homes {
		var versions []version
		call(s.ports[name], "/look", question{Key: key}, &versions)
		parts = append(parts, name+": "+values(versions))
	}
	return "{" + strings.Join(parts, ", ") + "}"
}

func (s *shop) run() {
	for _, name := range names {
		s.start(name)
	}
	var homes []string
	call(s.ports["A"], "/homes", question{Key: key}, &homes)
	// we always talk to a machine that will not be killed
	s.front = names[slices.IndexFunc(names, func(name string) bool { return !slices.Contains(homes, name) })]
	fmt.Println("homes of", key, "are", homes, "and we talk to", s.front)
	fmt.Println("put tea:             ", s.put(question{Value: []string{"tea"}}))
	context := s.get()[0].Seen

	s.kill(homes[0])
	s.kill(homes[1])
	fmt.Printf("\n%s and %s are killed\n", homes[0], homes[1])
	fmt.Println("strict put:          ", s.put(question{Value: []string{"tea", "salt"}, Context: context, Strict: true}))
	fmt.Println("put tea and milk:    ", s.put(question{Value: []string{"tea", "milk"}, Context: context}))
	both := s.get()
	fmt.Println("get:                 ", values(both))
	var union, seen []string
	for _, v := range both {
		union, seen = append(union, v.Value...), append(seen, v.Seen...)
	}
	slices.Sort(union)
	slices.Sort(seen)
	//@ The union, with the packet of everything the shop had seen.
	fmt.Println("put the union:       ", s.put(question{Value: slices.Compact(union), Context: slices.Compact(seen)}))
	fmt.Println("get:                 ", values(s.get()))

	s.start(homes[0])
	s.start(homes[1])
	fmt.Printf("\n%s and %s are back\n", homes[0], homes[1])
	fmt.Println("what the homes hold: ", s.held(homes))
	var deliveries []string
	for _, name := range names {
		var done []string
		call(s.ports[name], "/deliver", question{}, &done)
		deliveries = append(deliveries, done...)
	}
	fmt.Printf("delivery:             [%s]\n", strings.Join(deliveries, ", "))
	fmt.Println("what the homes hold: ", s.held(homes))
}

func main() {
	if len(os.Args) > 1 { // this process is one of the six machines
		ports := map[string]int{}
		must(json.Unmarshal([]byte(os.Args[2]), &ports))
		me := os.Args[1]
		log.Fatal(http.ListenAndServe(fmt.Sprintf("127.0.0.1:%d", ports[me]), newMachine(me, ports, os.Args[3])))
	}
	folder, err := os.MkdirTemp("", "store")
	must(err)
	defer os.RemoveAll(folder)
	s := &shop{ports: map[string]int{}, machines: map[string]*exec.Cmd{}, folder: folder}
	defer func() {
		for _, m := range s.machines {
			m.Process.Kill()
		}
	}()
	for _, name := range names {
		listener, err := net.Listen("tcp", "127.0.0.1:0") // a free port
		must(err)
		s.ports[name] = listener.Addr().(*net.TCPAddr).Port
		must(listener.Close())
	}
	s.run()
}
