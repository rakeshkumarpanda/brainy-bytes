//@note The standard library makes certificates and speaks TLS, so no package is needed. In TLS 1.3 the client learns of a refusal only when it reads, so the read is a part of the check.
// Mutual TLS: both sides show a certificate, and the service lets in only the callers on its list. Certificates live one hour.
package main

import (
	"cmp"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"fmt"
	"io"
	"log"
	"net"
	"net/url"
	"os"
	"strings"
	"time"
)

var port = cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601")

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func newKey() *ecdsa.PrivateKey { return must(ecdsa.GenerateKey(elliptic.P256(), rand.Reader)) }

type Authority struct {
	key  *ecdsa.PrivateKey
	cert *x509.Certificate
}

func newAuthority(title string) Authority {
	key := newKey()
	paper := &x509.Certificate{
		Subject:               pkix.Name{CommonName: title},
		NotBefore:             time.Now().Add(-time.Minute),
		NotAfter:              time.Now().Add(24 * time.Hour),
		BasicConstraintsValid: true,
		IsCA:                  true,
		MaxPathLenZero:        true,
		KeyUsage:              x509.KeyUsageCertSign | x509.KeyUsageCRLSign,
	}
	der := must(x509.CreateCertificate(rand.Reader, paper, paper, key.Public(), key)) // it signs itself
	return Authority{key, must(x509.ParseCertificate(der))}
}

func (a Authority) workload(who string, start, end time.Duration) *tls.Certificate { // the name of a workload, in the form of SPIFFE
	key := newKey()
	paper := &x509.Certificate{
		Subject:   pkix.Name{CommonName: who},
		NotBefore: time.Now().Add(start - time.Minute),
		NotAfter:  time.Now().Add(end),
		//@ The name of the program is written into the certificate as an address.
		URIs:      []*url.URL{must(url.Parse("spiffe://shop.internal/" + who))},
		DNSNames:  []string{who},
	}
	der := must(x509.CreateCertificate(rand.Reader, paper, a.cert, key.Public(), a.key))
	return &tls.Certificate{Certificate: [][]byte{der}, PrivateKey: key}
}

func (a Authority) pool() *x509.CertPool {
	pool := x509.NewCertPool()
	pool.AddCert(a.cert)
	return pool
}

func payments(door net.Listener, allowed map[string]bool) {
	for {
		line, err := door.Accept()
		if err != nil {
			return
		}
		s := line.(*tls.Conn)
		if s.Handshake() == nil { // otherwise the caller has already got an alarm
			who := s.ConnectionState().PeerCertificates[0].URIs[0].String()
			//@ After the papers have been checked, the list decides.
			if allowed[who] {
				fmt.Fprint(s, "200 paid")
			} else {
				fmt.Fprintf(s, "403 %s may not call payments", who)
			}
		}
		s.Close()
	}
}

func call(ca Authority, mine *tls.Certificate) string {
	config := &tls.Config{RootCAs: ca.pool(), ServerName: "payments"}
	if mine != nil {
		// Go would keep back papers of an authority that the server does not name, so we hand them over ourselves
		config.GetClientCertificate = func(*tls.CertificateRequestInfo) (*tls.Certificate, error) { return mine, nil }
	}
	s, err := tls.Dial("tcp", "127.0.0.1:"+port, config)
	if err == nil {
		defer s.Close()
		var answer []byte
		if answer, err = io.ReadAll(s); err == nil {
			return cmp.Or(string(answer), "the line was closed")
		}
	}
	switch text := err.Error(); {
	case strings.Contains(text, "certificate required"):
		return "no line: a certificate is required"
	case strings.Contains(text, "expired"):
		return "no line: expired"
	case strings.Contains(text, "unknown certificate authority"):
		return "no line: unknown authority"
	default:
		return "no line: certificate refused"
	}
}

func main() {
	ours, foreign := newAuthority("shop-ca"), newAuthority("other-ca")
	door := must(tls.Listen("tcp", "127.0.0.1:"+port, &tls.Config{
		Certificates: []tls.Certificate{*ours.workload("payments", 0, time.Hour)},
		ClientCAs:    ours.pool(),
		//@ This one line makes TLS mutual. Without it, the caller stays unknown.
		ClientAuth:   tls.RequireAndVerifyClientCert, // without this line only the server shows a certificate
	}))
	go payments(door, map[string]bool{"spiffe://shop.internal/orders": true})
	defer door.Close()

	fmt.Println("orders:                 ", call(ours, ours.workload("orders", 0, time.Hour)))
	fmt.Println("newsletter:             ", call(ours, ours.workload("newsletter", 0, time.Hour)))
	fmt.Println("without a certificate:  ", call(ours, nil))
	//@ The same name, issued by an office that we do not trust.
	fmt.Println("from another authority: ", call(ours, foreign.workload("orders", 0, time.Hour)))
	//@ A certificate whose hour was yesterday.
	fmt.Println("yesterday's certificate:", call(ours, ours.workload("orders", -25*time.Hour, -24*time.Hour)))
}
