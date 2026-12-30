// 8.8 Design video streaming and file sync
// Assignment: The decision of a sync program. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-decide.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type folder = map[string]string // path -> content

func decide(laptop, base, server folder) map[string]string {
	actions := map[string]string{}
	for _, f := range []folder{laptop, base, server} {
		for path := range f {
			here, onLaptop := laptop[path]
			old, inBase := base[path]
			there, onServer := server[path]
			switch {
			case here == there && onLaptop == onServer:
				// both sides are equal, nothing to do
			case there == old && onServer == inBase: // only the laptop has changed it
				actions[path] = "delete on server"
				if onLaptop {
					actions[path] = "up"
				}
			case here == old && onLaptop == inBase: // only the server has changed it
				actions[path] = "delete on laptop"
				if onServer {
					actions[path] = "down"
				}
			case !onLaptop:
				actions[path] = "down"
			case !onServer:
				actions[path] = "up"
			default:
				actions[path] = "conflict"
			}
		}
	}
	return actions
}

func bbCheck(call, want string, test func() any) {
	defer func() {
		if problem := recover(); problem != nil {
			bfmt.Println("FAIL", call, "stopped with", problem)
		}
	}()
	var text bbytes.Buffer
	pen := bjson.NewEncoder(&text)
	pen.SetEscapeHTML(false)
	if problem := pen.Encode(test()); problem != nil {
		bfmt.Println("FAIL", call, "stopped with", problem)
		return
	}
	got := bstrings.TrimSpace(text.String())
	if got == want {
		bfmt.Println("PASS", call)
	} else {
		bfmt.Println("FAIL", call, "should give", want, "but it gave", got)
	}
}

func main() {
	bbCheck("decide(folder{\"a\": \"1\"}, folder{\"a\": \"1\"}, folder{})", "{\"a\":\"delete on laptop\"}", func() any {
		return decide(folder{"a": "1"}, folder{"a": "1"}, folder{})
	})
	bbCheck("decide(folder{\"a\": \"1\"}, folder{}, folder{})", "{\"a\":\"up\"}", func() any {
		return decide(folder{"a": "1"}, folder{}, folder{})
	})
	bbCheck("decide(folder{\"a\": \"2\", \"b\": \"x\"}, folder{\"a\": \"1\", \"b\": \"x\"}, folder{\"a\": \"3\", \"b\": \"y\"})", "{\"a\":\"conflict\",\"b\":\"down\"}", func() any {
		return decide(folder{"a": "2", "b": "x"}, folder{"a": "1", "b": "x"}, folder{"a": "3", "b": "y"})
	})
	bbCheck("decide(folder{}, folder{\"a\": \"1\", \"c\": \"1\"}, folder{\"a\": \"2\", \"c\": \"1\"})", "{\"a\":\"down\",\"c\":\"delete on server\"}", func() any {
		return decide(folder{}, folder{"a": "1", "c": "1"}, folder{"a": "2", "c": "1"})
	})
}
