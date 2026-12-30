//@note The package crypto/tls is the TLS of Go itself, written in Go, and it names the versions and ciphers in its own way. The relay passes the pieces of data through a channel, and each piece carries the time when it may leave.
//@varies The TLS library of Go writes or chooses the ciphers in its own way, and the times can differ by a few ms. The number of round trips is the same.
// TLS 1.2 against TLS 1.3 through a relay that adds 25 ms each way, so one round trip is 50 ms.
package main

import (
	"bytes"
	"cmp"
	"crypto/tls"
	"crypto/x509"
	"fmt"
	"io"
	"log"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"time"
)

//@ Each direction adds 25 ms, so one round trip costs 50 ms.
const oneWay = 25 * time.Millisecond

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// 1. a throwaway certificate for localhost, made with the openssl command
func certificate() (tls.Certificate, *x509.CertPool) {
	dir, err := os.MkdirTemp("", "tls")
	must(err)
	defer os.RemoveAll(dir)
	certFile, keyFile := filepath.Join(dir, "cert.pem"), filepath.Join(dir, "key.pem")
	//@ A throwaway certificate for localhost, made with the openssl command.
	must(exec.Command("openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
		"-nodes", "-keyout", keyFile, "-out", certFile, "-days", "1", "-subj", "/CN=localhost",
		"-addext", "subjectAltName=DNS:localhost").Run())
	cert, err := tls.LoadX509KeyPair(certFile, keyFile)
	must(err)
	trusted := x509.NewCertPool()
	trusted.AddCert(cert.Leaf)
	return cert, trusted
}

// 2. a tiny HTTPS server
func serve(backend net.Listener) {
	for {
		conn, err := backend.Accept()
		must(err)
		if _, err := conn.Read(make([]byte, 1000)); err == nil {
			fmt.Fprint(conn, "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok")
		}
		conn.Close()
	}
}

// 3. the relay: every chunk is delivered oneWay later than it was read, like a long cable
type chunk struct {
	due  time.Time
	data []byte
}

func pipe(from, to *net.TCPConn) {
	cable := make(chan chunk, 100)
	go func() {
		defer close(cable)
		for {
			buffer := make([]byte, 65536)
			n, err := from.Read(buffer)
			if err != nil {
				return
			}
			//@ Each chunk is stamped with the moment it may be delivered, 25 ms later, like on a long cable.
			cable <- chunk{time.Now().Add(oneWay), buffer[:n]}
		}
	}()
	go func() {
		for c := range cable {
			time.Sleep(time.Until(c.due))
			to.Write(c.data)
		}
		to.CloseWrite()
	}()
}

func relay(front net.Listener, backend string) {
	for {
		client, err := front.Accept()
		must(err)
		server, err := net.Dial("tcp", backend)
		must(err)
		pipe(client.(*net.TCPConn), server.(*net.TCPConn))
		pipe(server.(*net.TCPConn), client.(*net.TCPConn))
	}
}

// 4. the client: one request with this TLS version
func request(address string, trusted *x509.CertPool, version uint16) {
	raw, err := net.Dial("tcp", address)
	must(err)
	defer raw.Close()
	//@ The client caps the TLS version to compare the two.
	conn := tls.Client(raw, &tls.Config{RootCAs: trusted, ServerName: "localhost", MaxVersion: version})
	t0 := time.Now()
	//@ Handshake performs the whole TLS handshake. Its time is the handshake cost.
	must(conn.Handshake())
	t1 := time.Now()
	//@ The request and the reply take one more round trip in both versions.
	fmt.Fprint(conn, "GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
	answer := make([]byte, 1000)
	n, err := conn.Read(answer)
	if err != io.EOF {
		must(err)
	}
	t2 := time.Now()
	first, _, _ := bytes.Cut(answer[:n], []byte("\r\n"))
	state, handshake := conn.ConnectionState(), t1.Sub(t0)
	fmt.Printf("%s: handshake %4d ms = %.1f round trips, request %3d ms, got '%s', cipher %s\n",
		tls.VersionName(state.Version), handshake.Milliseconds(), float64(handshake)/float64(2*oneWay),
		t2.Sub(t1).Milliseconds(), first, tls.CipherSuiteName(state.CipherSuite))
}

func main() {
	//@ The relay listens on this port and passes bytes to the TLS server on the next one.
	port, err := strconv.Atoi(cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	must(err)
	front, back := fmt.Sprintf("127.0.0.1:%d", port), fmt.Sprintf("127.0.0.1:%d", port+1)
	cert, trusted := certificate()
	//@ The server side has the certificate and the key.
	backend, err := tls.Listen("tcp", back, &tls.Config{Certificates: []tls.Certificate{cert}})
	must(err)
	cable, err := net.Listen("tcp", front)
	must(err)
	go serve(backend)
	go relay(cable, back)

	fmt.Printf("one round trip through the relay: %d ms\n", (2 * oneWay).Milliseconds())
	request(front, trusted, tls.VersionTLS12)
	request(front, trusted, tls.VersionTLS13)
}
