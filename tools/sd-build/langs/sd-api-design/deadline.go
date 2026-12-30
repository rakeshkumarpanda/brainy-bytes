//@note In a real project the tool protoc writes the Go code from the contract. This program describes the service by hand, and its message is the ready made Int32Value, which is one whole number in field 1 and looks the same on the wire. The deadline lives in the context.Context that every call gets. Passing the context on passes the deadline on, and a new context.Background() forgets it.
//@varies Go writes the name of the code as DeadlineExceeded.
// Three real gRPC services in a row. The caller gives a deadline, and it travels with the call.
package main

import (
	"context"
	"fmt"
	"log"
	"net"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/types/known/wrapperspb"
)

type number = wrapperspb.Int32Value // message StockRequest { int32 product = 1; } and StockReply { int32 pieces = 1; }

// Stock is the contract: service Stock { rpc Check (StockRequest) returns (StockReply); }
type Stock interface {
	Check(ctx context.Context, product *number) (*number, error)
}

//@ The contract as data: the name of the service, its one method, and how to call it.
var contract = grpc.ServiceDesc{ServiceName: "shop.Stock", HandlerType: (*Stock)(nil), Methods: []grpc.MethodDesc{{
	MethodName: "Check",
	Handler: func(service any, ctx context.Context, decode func(any) error, _ grpc.UnaryServerInterceptor) (any, error) {
		request := new(number)
		if err := decode(request); err != nil {
			return nil, err
		}
		return service.(Stock).Check(ctx, request)
	},
}}}

// Client calls the service at the other end of a connection. It is a Stock itself.
type Client struct{ line *grpc.ClientConn }

func (c Client) Check(ctx context.Context, product *number) (*number, error) {
	reply := new(number)
	err := c.line.Invoke(ctx, "/shop.Stock/Check", product, reply)
	return reply, err
}

type Diary struct {
	mu    sync.Mutex
	lines []string
}

func (d *Diary) say(who, text string) {
	d.mu.Lock()
	defer d.mu.Unlock()
	d.lines = append(d.lines, fmt.Sprintf("  %-9s %s", who, text))
}

func (d *Diary) take() string {
	d.mu.Lock()
	defer d.mu.Unlock()
	text := strings.Join(d.lines, "\n")
	d.lines = nil
	return text
}

var diary Diary

func about(d time.Duration) string { return fmt.Sprintf("about %.1f s", d.Seconds()) }

type Warehouse struct{} // the last one: slow work in five pieces

func (Warehouse) Check(ctx context.Context, product *number) (*number, error) {
	if deadline, ok := ctx.Deadline(); ok {
		diary.say("warehouse", "has "+about(time.Until(deadline))+" left")
	} else {
		//@ Without a deadline the second value is false.
		diary.say("warehouse", "has no deadline at all")
	}
	for piece := 1; piece <= 5; piece++ {
		//@ The server asks before each piece whether anybody is still waiting.
		if ctx.Err() != nil { // nobody waits any more
			diary.say("warehouse", fmt.Sprintf("stops before piece %d of 5, the caller is gone", piece))
			return nil, ctx.Err()
		}
		time.Sleep(200 * time.Millisecond)
	}
	diary.say("warehouse", "did all 5 pieces")
	return wrapperspb.Int32(7), nil
}

type Middle struct { // calls the warehouse, passes the deadline on or forgets it
	next     Stock
	passesOn bool
}

func (m Middle) Check(ctx context.Context, product *number) (*number, error) {
	time.Sleep(200 * time.Millisecond) // its own work
	//@ gRPC has already subtracted the time that is gone.
	deadline, _ := ctx.Deadline()
	diary.say("middle", "has "+about(time.Until(deadline))+" left")
	//@ Pass on the rest, or forget it.
	if !m.passesOn {
		ctx = context.Background()
	}
	reply, err := m.next.Check(ctx, product)
	if err != nil {
		return nil, status.Error(status.Code(err), "the warehouse was too slow")
	}
	return reply, nil
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func serve(service Stock, port int) (*grpc.Server, Client) {
	address := fmt.Sprintf("127.0.0.1:%d", port)
	listener, err := net.Listen("tcp", address)
	must(err)
	server := grpc.NewServer()
	server.RegisterService(&contract, service)
	go server.Serve(listener)
	line, err := grpc.NewClient(address, grpc.WithTransportCredentials(insecure.NewCredentials()))
	must(err)
	return server, Client{line}
}

func main() {
	port := 8601
	if text := os.Getenv("SD_HTTP_PORT"); text != "" {
		var err error
		port, err = strconv.Atoi(text)
		must(err)
	}
	warehouse, toWarehouse := serve(Warehouse{}, port)
	polite, toPolite := serve(Middle{toWarehouse, true}, port+1)
	careless, toCareless := serve(Middle{toWarehouse, false}, port+2)

	for _, c := range []struct {
		name   string
		client Client
		limit  time.Duration
	}{
		{"deadline 2 s, passed on", toPolite, 2 * time.Second},
		{"deadline 0.7 s, passed on", toPolite, 700 * time.Millisecond},
		{"deadline 0.7 s, forgotten on the way", toCareless, 700 * time.Millisecond},
	} {
		fmt.Println(c.name)
		start := time.Now()
		//@ The deadline of the whole journey.
		ctx, cancel := context.WithTimeout(context.Background(), c.limit)
		reply, err := c.client.Check(ctx, wrapperspb.Int32(5))
		cancel()
		if code := status.Code(err); code == codes.OK {
			diary.say("client", fmt.Sprintf("gets %d pieces", reply.Value))
		} else {
			diary.say("client", fmt.Sprintf("gets %s after %s", code, about(time.Since(start))))
		}
		time.Sleep(1200 * time.Millisecond) // let the servers finish what they do
		fmt.Println(diary.take())
	}

	wire, err := proto.Marshal(wrapperspb.Int32(5))
	must(err)
	json := `{"product":5}`
	fmt.Printf("the request on the wire: % x (%d bytes), as JSON %s (%d bytes)\n", wire, len(wire), json, len(json))
	for _, server := range []*grpc.Server{warehouse, polite, careless} {
		server.Stop()
	}
}
