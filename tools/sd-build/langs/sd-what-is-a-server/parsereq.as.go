//== starter
type Request struct {
	Method, Path, Query string
	Headers             []string // one text for each header, such as "host: s.example", because a map has no order
	Body                string
}

func parseRequest(raw string) Request {
	// your code here. strings.Cut splits a text at the first match
	return Request{}
}
//== solution
import "strings"

type Request struct {
	Method, Path, Query string
	Headers             []string // one text for each header, such as "host: s.example", because a map has no order
	Body                string
}

func parseRequest(raw string) Request {
	head, body, _ := strings.Cut(raw, "\r\n\r\n")
	lines := strings.Split(head, "\r\n")
	first := strings.Split(lines[0], " ")
	path, query, _ := strings.Cut(first[1], "?")
	var headers []string
	for _, line := range lines[1:] {
		name, value, _ := strings.Cut(line, ":")
		headers = append(headers, strings.ToLower(strings.TrimSpace(name))+": "+strings.TrimSpace(value))
	}
	return Request{Method: first[0], Path: path, Query: query, Headers: headers, Body: body}
}
//== tests
parseRequest("GET /a?x=1 HTTP/1.1\r\nHost: s.example\r\n\r\n")
parseRequest("POST /orders HTTP/1.1\r\nHost: s\r\nContent-Type: text/plain\r\n\r\ntwo pizzas")
parseRequest("DELETE /x HTTP/1.1\r\nX-Id:   7  \r\n\r\n").Headers
