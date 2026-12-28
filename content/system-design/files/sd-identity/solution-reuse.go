// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Assignment: Who holds the same refresh token?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with go run solution-reuse.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

func replay(events [][]string) []string {
	out := []string{}             // an empty slice and not nil, so the result is [] when there is no refresh
	family := map[string]string{} // token -> the login it goes back to
	used, dead := map[string]bool{}, map[string]bool{}
	for _, event := range events {
		old := event[1]
		first, known := family[old]
		switch {
		case event[0] == "login":
			family[old] = old
		case !known:
			out = append(out, "unknown")
		case dead[first]:
			out = append(out, "dead")
		case used[old]:
			dead[first] = true
			out = append(out, "reuse")
		default:
			used[old] = true
			family[event[2]] = first
			out = append(out, "ok")
		}
	}
	return out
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
	bbCheck("replay([][]string{{\"login\", \"a\"}, {\"refresh\", \"a\", \"b\"}, {\"refresh\", \"b\", \"c\"}})", "[\"ok\",\"ok\"]", func() any {
		return replay([][]string{{"login", "a"}, {"refresh", "a", "b"}, {"refresh", "b", "c"}})
	})
	bbCheck("replay([][]string{{\"login\", \"a\"}, {\"refresh\", \"a\", \"b\"}, {\"refresh\", \"a\", \"x\"}, {\"refresh\", \"b\", \"c\"}})", "[\"ok\",\"reuse\",\"dead\"]", func() any {
		return replay([][]string{{"login", "a"}, {"refresh", "a", "b"}, {"refresh", "a", "x"}, {"refresh", "b", "c"}})
	})
	bbCheck("replay([][]string{{\"login\", \"a\"}, {\"login\", \"k\"}, {\"refresh\", \"a\", \"b\"}, {\"refresh\", \"a\", \"x\"}, {\"refresh\", \"k\", \"l\"}, {\"refresh\", \"x\", \"y\"}})", "[\"ok\",\"reuse\",\"ok\",\"unknown\"]", func() any {
		return replay([][]string{{"login", "a"}, {"login", "k"}, {"refresh", "a", "b"}, {"refresh", "a", "x"}, {"refresh", "k", "l"}, {"refresh", "x", "y"}})
	})
	bbCheck("replay([][]string{{\"refresh\", \"z\", \"q\"}})", "[\"unknown\"]", func() any {
		return replay([][]string{{"refresh", "z", "q"}})
	})
	bbCheck("replay([][]string{})", "[]", func() any {
		return replay([][]string{})
	})
}
