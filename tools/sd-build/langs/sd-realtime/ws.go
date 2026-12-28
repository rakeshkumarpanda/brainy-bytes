//@note A bufio.Reader with io.ReadFull reads exactly as many bytes as we ask for, and encoding/binary writes the numbers with the largest part first. In a project take the package github.com/gorilla/websocket or github.com/coder/websocket.
// A WebSocket by hand: the handshake, one frame in each direction, a ping and a polite goodbye.
package main

import (
	"bufio"
	"crypto/rand"
	"crypto/sha1"
	"encoding/base64"
	"encoding/binary"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"slices"
	"strings"
)

//@ Any server in the world uses this same text.
const magic = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11" // a constant from RFC 6455

const (
	TEXT, CLOSE = 1, 8
	PING, PONG  = 9, 10
)

func accept(key string) string {
	hash := sha1.Sum([]byte(key + magic))
	return base64.StdEncoding.EncodeToString(hash[:])
}

func xor(data, mask []byte) []byte {
	out := make([]byte, len(data))
	for i, b := range data {
		out[i] = b ^ mask[i%4]
	}
	return out
}

func frame(kind byte, data, mask []byte) []byte { // mask is nil for a server
	head := []byte{0x80 | kind} // 0x80: this frame is the whole message
	var bit byte
	if mask != nil {
		bit = 0x80
	}
	switch size := len(data); {
	case size < 126:
		head = append(head, bit|byte(size))
	case size < 65536:
		head = binary.BigEndian.AppendUint16(append(head, bit|126), uint16(size))
	default:
		head = binary.BigEndian.AppendUint64(append(head, bit|127), uint64(size))
	}
	if mask != nil {
		data = slices.Concat(mask, xor(data, mask))
	}
	return append(head, data...)
}

type Frame struct {
	kind   byte
	data   []byte
	masked bool
}

func readFrame(r io.Reader) (Frame, error) {
	head := make([]byte, 2)
	if _, err := io.ReadFull(r, head); err != nil {
		return Frame{}, err
	}
	size, masked, mask := uint64(head[1]&127), head[1]&0x80 != 0, make([]byte, 4)
	if size >= 126 {
		long := make([]byte, 8)
		part := long[6:] // the last 2 bytes for 126, all 8 bytes for 127
		if size == 127 {
			part = long
		}
		if _, err := io.ReadFull(r, part); err != nil {
			return Frame{}, err
		}
		size = binary.BigEndian.Uint64(long)
	}
	if masked {
		if _, err := io.ReadFull(r, mask); err != nil {
			return Frame{}, err
		}
	}
	data := make([]byte, size)
	_, err := io.ReadFull(r, data)
	return Frame{head[0] & 15, xor(data, mask), masked}, err
}

func serve(line net.Conn) error {
	defer line.Close()
	r := bufio.NewReader(line)
	request, err := http.ReadRequest(r)
	if err != nil {
		return err
	}
	//@ The browser writes here which page has opened the line. A page cannot fake it.
	if request.Header.Get("Origin") != "https://shop.example" { // a browser says which page wants to connect
		_, err := io.WriteString(line, "HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
		return err
	}
	//@ From the next byte on, this connection no longer speaks HTTP.
	_, err = fmt.Fprintf(line, "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"+
		"Sec-WebSocket-Accept: %s\r\n\r\n", accept(request.Header.Get("Sec-WebSocket-Key")))
	for err == nil {
		var got Frame
		if got, err = readFrame(r); err != nil {
			return err
		}
		switch got.kind {
		case TEXT:
			fmt.Printf("server got '%s', masked: %t\n", got.data, got.masked)
			_, err = line.Write(frame(TEXT, fmt.Appendf(nil, "You said %s", got.data), nil))
			if err == nil {
				//@ The server speaks without having been asked.
				_, err = line.Write(frame(PING, []byte("42"), nil)) // nobody asked, the server just speaks
			}
		case PONG:
			fmt.Printf("server got a pong with %s\n", got.data)
		case CLOSE:
			//@ A polite end: the other side answers the close frame, and then the line goes down.
			_, err = line.Write(frame(CLOSE, got.data, nil))
			return err
		}
	}
	return err
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func hello(address, origin string) (net.Conn, *bufio.Reader) {
	line, err := net.Dial("tcp", address)
	must(err)
	key := "dGhlIHNhbXBsZSBub25jZQ==" // random in real life, here the example of the RFC
	_, err = fmt.Fprintf(line, "GET /chat HTTP/1.1\r\nHost: shop.example\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"+
		"Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\nOrigin: %s\r\n\r\n", key, origin)
	must(err)
	r := bufio.NewReader(line)
	first, proof := "", ""
	for text := " "; strings.TrimSpace(text) != "" || first == ""; {
		text, err = r.ReadString('\n')
		must(err)
		if first == "" {
			first = strings.TrimSpace(text)
		}
		if strings.Contains(text, "Accept") {
			proof = strings.TrimSpace(text)
		}
	}
	fmt.Println(first, "|", proof)
	return line, r
}

func randomMask() []byte {
	//@ Real clients take four new random bytes for every frame.
	mask := make([]byte, 4)
	rand.Read(mask)
	return mask
}

func main() {
	port := os.Getenv("SD_HTTP_PORT")
	if port == "" {
		port = "8601"
	}
	server, err := net.Listen("tcp", "127.0.0.1:"+port)
	must(err)
	defer server.Close()
	go func() {
		for {
			line, err := server.Accept()
			if err != nil {
				return // the server was closed at the end of the program
			}
			go func() {
				if err := serve(line); err != nil {
					log.Print("a line broke: ", err)
				}
			}()
		}
	}()
	address := server.Addr().String()
	line, _ := hello(address, "https://evil.example")
	line.Close()
	line, r := hello(address, "https://shop.example")
	defer line.Close()
	send := func(bytes []byte) {
		_, err := line.Write(bytes)
		must(err)
	}
	receive := func() Frame {
		got, err := readFrame(r)
		must(err)
		return got
	}
	raw := frame(TEXT, []byte("Hi"), []byte{0x37, 0xFA, 0x21, 0x3D})
	fmt.Printf("client sends the bytes % x\n", raw)
	send(raw)
	reply := receive()
	fmt.Printf("client gets (%d, '%s')\n", reply.kind, reply.data)
	ping := receive()
	fmt.Printf("client gets a ping with %s\n", ping.data)
	send(frame(PONG, ping.data, randomMask()))
	send(frame(CLOSE, binary.BigEndian.AppendUint16(nil, 1000), randomMask()))
	fmt.Println("client gets a close with code", binary.BigEndian.Uint16(receive().data))
	fmt.Println("overhead of a frame with 100 bytes from the server:", len(frame(TEXT, make([]byte, 100), nil))-100, "bytes")
}
