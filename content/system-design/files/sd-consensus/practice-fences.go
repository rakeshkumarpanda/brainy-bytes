// 4.4 Consensus, leases and coordination
// Assignment: A storage with a fence for each file. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with go run practice-fences.go.

package main

import (
	bbytes "bytes"
	bjson "encoding/json"
	bfmt "fmt"
	bstrings "strings"
)

type Storage struct {
	// your fields here
}

func (s *Storage) Write(file string, token int, text string) string {
	// your code here
	return "ok"
}

// Read returns the text, or nil if there is none. A text for the answer needs its address, for example &text.
func (s *Storage) Read(file string, token int) *string {
	// your code here
	return nil
}

type call struct {
	name, file string // name is "write" or "read"
	token      int
	text       string
}

func play(calls []call) []*string {
	s := &Storage{}
	var answers []*string
	for _, c := range calls {
		if c.name == "write" {
			answer := s.Write(c.file, c.token, c.text)
			answers = append(answers, &answer)
		} else {
			answers = append(answers, s.Read(c.file, c.token))
		}
	}
	return answers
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
	bbCheck("play([]call{{\"write\", \"a\", 33, \"x\"}, {\"write\", \"a\", 34, \"y\"}, {\"write\", \"a\", 33, \"z\"}, {\"read\", \"a\", 34, \"\"}})", "[\"ok\",\"ok\",\"too old\",\"y\"]", func() any {
		return play([]call{{"write", "a", 33, "x"}, {"write", "a", 34, "y"}, {"write", "a", 33, "z"}, {"read", "a", 34, ""}})
	})
	bbCheck("play([]call{{\"write\", \"a\", 33, \"x\"}, {\"read\", \"a\", 34, \"\"}, {\"write\", \"a\", 33, \"late\"}})", "[\"ok\",\"x\",\"too old\"]", func() any {
		return play([]call{{"write", "a", 33, "x"}, {"read", "a", 34, ""}, {"write", "a", 33, "late"}})
	})
	bbCheck("play([]call{{\"write\", \"a\", 34, \"x\"}, {\"write\", \"b\", 33, \"y\"}})", "[\"ok\",\"ok\"]", func() any {
		return play([]call{{"write", "a", 34, "x"}, {"write", "b", 33, "y"}})
	})
	bbCheck("play([]call{{\"write\", \"a\", 34, \"x\"}, {\"write\", \"a\", 34, \"y\"}, {\"read\", \"a\", 33, \"\"}})", "[\"ok\",\"ok\",\"too old\"]", func() any {
		return play([]call{{"write", "a", 34, "x"}, {"write", "a", 34, "y"}, {"read", "a", 33, ""}})
	})
	bbCheck("play([]call{{\"read\", \"c\", 5, \"\"}, {\"write\", \"c\", 4, \"x\"}, {\"write\", \"c\", 5, \"y\"}})", "[null,\"too old\",\"ok\"]", func() any {
		return play([]call{{"read", "c", 5, ""}, {"write", "c", 4, "x"}, {"write", "c", 5, "y"}})
	})
}
