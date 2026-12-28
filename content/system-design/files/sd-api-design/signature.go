// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "signature" in Go, from the Brainy Bytes System Design subject.
// Run it with go run signature.go.

// How a receiver checks that a webhook is real, whole and fresh. The sender and the receiver share a secret.
package main

import (
	"bytes"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"strconv"
	"strings"
)

var secret = []byte("whsec_demo_only")

func seal(time string, body []byte) string {
	mac := hmac.New(sha256.New, secret)
	mac.Write([]byte(time + ".")) // the time is a part of what is signed
	mac.Write(body)
	return hex.EncodeToString(mac.Sum(nil))
}

func sign(body []byte, now int) string {
	return fmt.Sprintf("t=%d,v1=%s", now, seal(strconv.Itoa(now), body))
}

var handled = map[string]bool{}

func receive(header string, body []byte, eventID string, now int) string {
	parts := map[string]string{}
	for _, part := range strings.Split(header, ",") {
		name, value, _ := strings.Cut(part, "=")
		parts[name] = value
	}
	right := seal(parts["t"], body)
	if !hmac.Equal([]byte(right), []byte(parts["v1"])) { // takes equally long wherever the first difference is
		return "400 wrong signature"
	}
	sent, err := strconv.Atoi(parts["t"])
	if err != nil || max(now-sent, sent-now) > 300 {
		return "400 too old"
	}
	if handled[eventID] {
		return "200 already handled"
	}
	handled[eventID] = true
	return "200 put into the queue"
}

func main() {
	body := []byte(`{"id":"evt_1","type":"order.paid","amount":500}`)
	expensive := bytes.ReplaceAll(body, []byte("500"), []byte("900"))
	spaced := bytes.ReplaceAll(body, []byte(":"), []byte(": "))
	header := sign(body, 1000)
	fmt.Println(header[:30] + "...")
	fmt.Println("the real one        :", receive(header, body, "evt_1", 1002))
	fmt.Println("sent again          :", receive(sign(body, 1060), body, "evt_1", 1061))
	fmt.Println("amount changed      :", receive(header, expensive, "evt_1", 1002))
	fmt.Println("one space added     :", receive(header, spaced, "evt_1", 1002))
	fmt.Println("replayed an hour on :", receive(header, body, "evt_1", 4600))
	fmt.Println("new time, old seal  :", receive(strings.Replace(header, "t=1000", "t=4600", 1), body, "evt_1", 4600))
}
