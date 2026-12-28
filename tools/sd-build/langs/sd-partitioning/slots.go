//@note The package go-redis has its own client for clusters, which hides all redirections. Here three plain clients send the commands with Do, so we see the raw answers. Redis itself calls the errors MOVED, ASK and CROSSSLOT.
// A real Redis Cluster of three servers. We look at the slots, at the redirections, and move one slot while it is in use.
package main

import (
	"context"
	"fmt"
	"os"
	"os/exec"
	"strconv"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

// must stops the program with a panic, so that the deferred functions still stop the servers.
func must(err error) {
	if err != nil {
		panic(err)
	}
}

// slot looks only at the part in curly brackets, if there is one.
func slot(key string) int {
	if _, rest, found := strings.Cut(key, "{"); found {
		if part, _, found := strings.Cut(rest, "}"); found && part != "" {
			key = part
		}
	}
	//@ This check number is called CRC16. It takes a few lines by hand, and the result matches Redis.
	var crc uint16
	for _, b := range []byte(key) {
		crc ^= uint16(b) << 8
		for range 8 {
			if crc&0x8000 != 0 {
				crc = crc<<1 ^ 0x1021
			} else {
				crc <<= 1
			}
		}
	}
	return int(crc) % 16384
}

func main() {
	ctx := context.Background()
	first := 8601
	if text := os.Getenv("SD_HTTP_PORT"); text != "" {
		number, err := strconv.Atoi(text)
		must(err)
		first = number
	}
	folder, err := os.MkdirTemp("", "cluster-")
	must(err)
	defer os.RemoveAll(folder)

	var nodes [3]*redis.Client
	var address [3]string
	for i := range nodes {
		port := strconv.Itoa(first + i)
		home := folder + "/" + port
		must(os.Mkdir(home, 0o755))
		server := exec.Command("redis-server", "--port", port, "--bind", "127.0.0.1",
			//@ Each server now knows that it is one of several.
			"--cluster-enabled", "yes", "--dir", home, "--save", "")
		must(server.Start())
		defer func() {
			_ = server.Process.Kill()
			_ = server.Wait() // it always says that the process was killed
		}()
		address[i] = "127.0.0.1:" + port
		nodes[i] = redis.NewClient(&redis.Options{Addr: address[i]})
		defer nodes[i].Close()
		for nodes[i].Ping(ctx).Err() != nil {
			time.Sleep(50 * time.Millisecond)
		}
	}

	// send sends a command as it is, without the help of a cluster client.
	send := func(node int, command ...any) string {
		answer, err := nodes[node].Do(ctx, command...).Result()
		must(err)
		return fmt.Sprint(answer)
	}
	// ask does the same and shows an error as an answer.
	ask := func(node int, command ...any) string {
		answer, err := nodes[node].Do(ctx, command...).Result()
		if err == nil {
			return fmt.Sprint(answer)
		}
		text := err.Error()
		for i := range address {
			text = strings.ReplaceAll(text, address[i], fmt.Sprint("server ", i))
		}
		return text
	}

	for i := range nodes {
		//@ Slots 0 to 5461 go to the first server, and so on.
		send(i, "CLUSTER", "ADDSLOTSRANGE", i*5462, min(i*5462+5461, 16383))
		send(i, "CLUSTER", "SET-CONFIG-EPOCH", i+1)
		send(0, "CLUSTER", "MEET", "127.0.0.1", first+i)
	}
	var ids [3]string
	for i := range nodes {
		for !strings.Contains(send(i, "CLUSTER", "INFO"), "cluster_state:ok") {
			time.Sleep(100 * time.Millisecond)
		}
		ids[i] = send(i, "CLUSTER", "MYID")
	}

	fmt.Println("slot of basket:42 by hand", slot("basket:42"), "and by Redis", send(0, "CLUSTER", "KEYSLOT", "basket:42"))
	home := slot("basket:42") / 5462
	wrong := (home + 1) % 3
	fmt.Println("asking server", wrong, "->", ask(wrong, "SET", "basket:42", "milk"))
	fmt.Println("asking server", home, "->", ask(home, "SET", "basket:42", "milk"))
	other := slot("user:42:name") / 5462
	fmt.Println("two keys at once:   ", ask(other, "MSET", "user:42:name", "Asha", "user:42:city", "Pune"))
	same := slot("{user:42}")
	from, to := same/5462, (same/5462+1)%3
	fmt.Println("with a common part: ", ask(from, "MSET", "{user:42}:name", "Asha", "{user:42}:city", "Pune"), "in slot", same)

	fmt.Println("moving slot", same, "from server", from, "to server", to)
	//@ The new home gets ready to accept keys of this slot.
	send(to, "CLUSTER", "SETSLOT", same, "IMPORTING", ids[from])
	//@ The old home goes on answering for the keys that it still has.
	send(from, "CLUSTER", "SETSLOT", same, "MIGRATING", ids[to])
	send(from, "MIGRATE", "127.0.0.1", first+to, "{user:42}:name", 0, 1000)
	fmt.Println("   city, not moved yet:", ask(from, "GET", "{user:42}:city"))
	fmt.Println("   name, already gone: ", ask(from, "GET", "{user:42}:name"))
	send(from, "MIGRATE", "127.0.0.1", first+to, "{user:42}:city", 0, 1000)
	for _, i := range []int{to, from} {
		//@ The list on the wall is corrected.
		send(i, "CLUSTER", "SETSLOT", same, "NODE", ids[to])
	}
	fmt.Println("   after the move:     ", ask(from, "GET", "{user:42}:name"))
	fmt.Println("   the new home says:  ", ask(to, "GET", "{user:42}:name"))
}
