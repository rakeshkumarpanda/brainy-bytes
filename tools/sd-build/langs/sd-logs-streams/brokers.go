//@note Kafka runs in a Java machine of its own, and the program only starts its scripts. The other programs of this chapter that need several brokers carry the same type with them, so that each file runs on its own.
// Starts and stops a small family of Kafka servers on this machine.
package main

import (
	"cmp"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

func must(err error) {
	if err != nil {
		panic(err) // panic and not log.Fatal, so that the servers are still stopped
	}
}

type family struct {
	dir     string
	address string
	running map[int]*exec.Cmd
}

type server struct {
	n    int
	role string //@ A server can be a broker, a controller or both.
}

func script(name, logs string, args ...string) *exec.Cmd {
	home, err := os.UserHomeDir()
	must(err)
	cmd := exec.Command(filepath.Join(cmp.Or(os.Getenv("SD_KAFKA_HOME"), home+"/kafka"), "bin", name), args...)
	cmd.Env = append(os.Environ(), "KAFKA_HEAP_OPTS=-Xmx384m -Xms128m", "LOG_DIR="+logs)
	return cmd
}

func newFamily(servers ...server) *family {
	ports := strings.Fields(cmp.Or(os.Getenv("SD_KAFKA_PORTS"), "9192 9193 9194 9195 9196 9197"))
	dir, err := os.MkdirTemp("", "kafka-family-")
	must(err)
	f := &family{dir: dir, running: map[int]*exec.Cmd{}}
	shift := 0
	if len(servers) < 4 {
		shift = 3
	}
	var brokers, voters []string
	for i, s := range servers {
		if strings.Contains(s.role, "broker") {
			brokers = append(brokers, "127.0.0.1:"+ports[i])
		}
		if strings.Contains(s.role, "controller") {
			voters = append(voters, fmt.Sprintf("%d@127.0.0.1:%s", s.n, ports[i+shift]))
		}
	}
	f.address = strings.Join(brokers, ",")
	for i, s := range servers {
		var listeners []string
		if strings.Contains(s.role, "broker") {
			listeners = append(listeners, "PLAINTEXT://127.0.0.1:"+ports[i])
		}
		if strings.Contains(s.role, "controller") {
			listeners = append(listeners, "CONTROLLER://127.0.0.1:"+ports[i+shift])
		}
		//@ The voters are the servers that decide together who leads. The last setting means that we want crashes, no polite goodbyes.
		settings := fmt.Sprintf(`process.roles=%s
node.id=%d
controller.quorum.voters=%s
listeners=%s
controller.listener.names=CONTROLLER
log.dirs=%s/data-%d
controlled.shutdown.enable=false
`, s.role, s.n, strings.Join(voters, ","), strings.Join(listeners, ","), dir, s.n)
		must(os.WriteFile(f.conf(s.n), []byte(settings), 0o600))
		//@ Each server gets an empty data folder with the same cluster id.
		_, err := f.tool("kafka-storage.sh", "format", "-t", "c3lzdGVtZGVzaWduMTIzNA", "-c", f.conf(s.n))
		must(err)
	}
	for _, s := range servers {
		f.start(s.n)
	}
	for _, s := range servers {
		f.ready(s.n)
	}
	return f
}

func (f *family) conf(n int) string { return fmt.Sprintf("%s/server-%d.properties", f.dir, n) }
func (f *family) out(n int) string  { return fmt.Sprintf("%s/out-%d.log", f.dir, n) }

func (f *family) tool(name string, args ...string) (string, error) {
	text, err := script(name, f.dir, args...).Output()
	return string(text), err
}

func (f *family) start(n int) {
	out, err := os.Create(f.out(n))
	must(err)
	defer out.Close()
	cmd := script("kafka-server-start.sh", fmt.Sprintf("%s/logs-%d", f.dir, n), f.conf(n))
	cmd.Stdout, cmd.Stderr = out, out
	must(cmd.Start())
	f.running[n] = cmd
}

func (f *family) ready(n int) {
	for {
		text, err := os.ReadFile(f.out(n))
		must(err)
		if strings.Contains(string(text), "Kafka Server started") {
			return
		}
		time.Sleep(200 * time.Millisecond)
	}
}

func (f *family) kill(n int) {
	//@ The process is ended from outside and cannot tidy up.
	must(f.running[n].Process.Kill()) // like pulling the plug
	_ = f.running[n].Wait()           // its exit code says only that it was killed
	delete(f.running, n)
}

func (f *family) close() {
	for n := range f.running {
		f.kill(n)
	}
	must(os.RemoveAll(f.dir))
}

func main() {
	f := newFamily(server{1, "broker,controller"})
	fmt.Println("a Kafka server is ready at", f.address)
	f.close()
	fmt.Println("stopped, and its files are gone")
}
