//@note The program starts itself again as a second process with two arguments and reads what the worker prints. A goroutine would not do here, because the operating system freezes a whole process.
// A lock with a time limit, a worker that is really frozen, and a storage that can or cannot count.
package main

import (
	"bufio"
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"os/exec"
	"syscall"
	"time"

	"github.com/redis/go-redis/v9"
)

var getLock = redis.NewScript(`
//@ Only if nobody has the lock, and with an end after so many milliseconds.
if redis.call('SET', KEYS[1], ARGV[1], 'NX', 'PX', ARGV[2]) then
  //@ The number goes up with every lock, in the same step as the lock itself.
  return redis.call('INCR', 'token')
end
return 0
`)

var checkedWrite = redis.NewScript(`
local newest = tonumber(redis.call('HGET', KEYS[1], 'token') or '0')
//@ The storage does the check and the write in one step, so nothing can come in between.
if tonumber(ARGV[1]) < newest then return 0 end
redis.call('HSET', KEYS[1], 'token', ARGV[1], 'text', ARGV[2])
return 1
`)

var ctx = context.Background()

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// work runs in a process of its own. Its parent reads what it prints.
func work(db *redis.Client, name string, checked bool) {
	token, err := getLock.Run(ctx, db, []string{"lock"}, name, 300).Int() // the lock lives for 300 ms
	must(err)
	fmt.Println(token)
	if token == 0 {
		fmt.Println("no lock, no write")
		return
	}
	time.Sleep(50 * time.Millisecond) // prepare the new text
	text := "written by " + name
	answer := "saved"
	if checked {
		ok, err := checkedWrite.Run(ctx, db, []string{"file"}, token, text).Bool()
		must(err)
		if !ok {
			answer = "refused"
		}
	} else {
		must(db.HSet(ctx, "file", "text", text).Err())
	}
	fmt.Println(answer)
}

type worker struct {
	*exec.Cmd
	says *bufio.Scanner
}

func start(name string, checked bool) worker {
	myself, err := os.Executable()
	must(err)
	cmd := exec.Command(myself, name, fmt.Sprint(checked))
	cmd.Stderr = os.Stderr
	out, err := cmd.StdoutPipe()
	must(err)
	must(cmd.Start())
	return worker{cmd, bufio.NewScanner(out)}
}

func (w worker) hear() string {
	w.says.Scan() // waits for the next line
	return w.says.Text()
}

func story(db *redis.Client, checked bool) {
	must(db.FlushDB(ctx).Err())
	asha := start("Asha", checked)
	fmt.Println("   Asha gets the lock, token", asha.hear())
	//@ The operating system freezes the process between two lines.
	must(asha.Process.Signal(syscall.SIGSTOP)) // frozen between two lines of her program
	time.Sleep(500 * time.Millisecond)
	err := db.Get(ctx, "lock").Err()
	fmt.Println("   Asha is frozen, and her lock has run out:", errors.Is(err, redis.Nil))
	bilal := start("Bilal", checked)
	fmt.Println("   Bilal gets the lock, token", bilal.hear())
	fmt.Println("   Bilal's write:", bilal.hear())
	must(asha.Process.Signal(syscall.SIGCONT))
	fmt.Println("   Asha wakes up, her write:", asha.hear())
	must(asha.Wait())
	must(bilal.Wait())
	fmt.Println("   the file says:", db.HGet(ctx, "file", "text").Val())
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	db := redis.NewClient(options)
	defer db.Close()
	if len(os.Args) == 3 {
		work(db, os.Args[1], os.Args[2] == "true")
		return
	}
	fmt.Println("storage that takes everything")
	story(db, false)
	fmt.Println("storage that remembers the highest token")
	story(db, true)
}
