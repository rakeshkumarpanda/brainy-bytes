//@note The client is go-redis. The options of a command are a struct, such as XAutoClaimArgs. If there is no new message, XReadGroup gives the error redis.Nil.
// A queue on a real Redis stream: receive, acknowledge, a crashed worker, and a message that never works.
package main

import (
	"cmp"
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"strings"
	"time"

	"github.com/redis/go-redis/v9"
)

const queue, team, dead = "mail", "senders", "mail:dead"

const (
	//@ After 300 ms without a sign of life others may take the message. In a real system this would be many seconds.
	visibility = 300 * time.Millisecond // how long a worker may be silent before others may take its message
	maxTries   = 3
)

var (
	ctx = context.Background()
	r   *redis.Client
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// receive gives first a message whose worker went silent, else a new one, or nil.
func receive(worker string) *redis.XMessage {
	//@ XAUTOCLAIM: give me a message whose worker has been silent for too long.
	old, _, err := r.XAutoClaim(ctx, &redis.XAutoClaimArgs{
		Stream: queue, Group: team, Consumer: worker, MinIdle: visibility, Start: "0", Count: 1,
	}).Result()
	must(err)
	if len(old) > 0 {
		return &old[0]
	}
	fresh, err := r.XReadGroup(ctx, &redis.XReadGroupArgs{
		//@ XREADGROUP with > means: only messages that nobody in the team has received yet. The -1 means: do not wait for one.
		Group: team, Consumer: worker, Streams: []string{queue, ">"}, Count: 1, Block: -1,
	}).Result()
	if errors.Is(err, redis.Nil) {
		return nil
	}
	must(err)
	return &fresh[0].Messages[0]
}

func work(worker string) bool {
	message := receive(worker)
	if message == nil {
		return false
	}
	id, text := message.ID, message.Values["text"].(string)
	//@ Redis counts how often each message was delivered.
	pending, err := r.XPendingExt(ctx, &redis.XPendingExtArgs{Stream: queue, Group: team, Start: id, End: id, Count: 1}).Result()
	must(err)
	tries := pending[0].RetryCount
	switch {
	case tries > maxTries:
		//@ Too many tries: put it aside and ack it, so that it leaves the stream of the team.
		must(r.XAdd(ctx, &redis.XAddArgs{Stream: dead, Values: []any{"text", text, "tries", tries - 1}}).Err())
		must(r.XAck(ctx, queue, team, id).Err())
		fmt.Printf("%s: '%s' failed %d times, moved to the dead letter queue\n", worker, text, tries-1)
	case strings.Contains(text, "{{"):
		//@ A failure needs no command. No ack is enough, and the time brings it back.
		fmt.Printf("%s: '%s' try %d fails, no ack\n", worker, text, tries)
	default:
		must(r.XAck(ctx, queue, team, id).Err())
		//@ The line above, XACK, removed the message from the pending list.
		fmt.Printf("%s: '%s' sent on try %d, ack\n", worker, text, tries)
	}
	return true
}

func withoutAck() int64 {
	pending, err := r.XPending(ctx, queue, team).Result()
	must(err)
	return pending.Count
}

func main() {
	options, err := redis.ParseURL(cmp.Or(os.Getenv("SD_REDIS_URL"), "redis://127.0.0.1:6379/0"))
	must(err)
	r = redis.NewClient(options)
	defer r.Close()
	//@ Create the stream and the team that reads from it.
	must(r.XGroupCreateMkStream(ctx, queue, team, "0").Err())
	for _, text := range []string{"welcome asha", "welcome ben", "BROKEN {{name}}", "welcome chen"} {
		must(r.XAdd(ctx, &redis.XAddArgs{Stream: queue, Values: []any{"text", text}}).Err())
	}

	fmt.Printf("ana: takes '%s' and crashes before the ack\n", receive("ana").Values["text"])
	fmt.Println("messages without an ack:", withoutAck())
	for work("bo") {
	}
	fmt.Println("bo: nothing to do")
	for withoutAck() > 0 {
		time.Sleep(visibility + 50*time.Millisecond) // silent messages become visible again
		for work("bo") {
		}
	}
	fmt.Println("without an ack:", withoutAck(), "  in the dead letter queue:", r.XLen(ctx, dead).Val())
}
