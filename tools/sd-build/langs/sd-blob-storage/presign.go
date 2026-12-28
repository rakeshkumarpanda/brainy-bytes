//@note The package crypto/hmac makes the HMAC, and hmac.Equal compares it without telling by its speed how many letters were right. A struct is copied when it is assigned, so the forged addresses at the end do not change the real one.
// A signed address: the app writes a permission into the URL, and the store checks it without asking the app.
package main

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
)

var secret = []byte("known to the app and the store only")

type SignedURL struct {
	Method, Key  string
	Max, Expires int
	Sig          string
}

func sign(method, key string, maxBytes, expires int) string {
	mac := hmac.New(sha256.New, secret)
	fmt.Fprintf(mac, "%s %s %d %d", method, key, maxBytes, expires)
	return hex.EncodeToString(mac.Sum(nil))[:16]
}

func makeURL(method, key string, maxBytes, now, seconds int) SignedURL {
	expires := now + seconds
	return SignedURL{method, key, maxBytes, expires, sign(method, key, maxBytes, expires)}
}

func storeCheck(url SignedURL, method string, size, now int) string {
	good := sign(method, url.Key, url.Max, url.Expires)
	switch {
	case !hmac.Equal([]byte(good), []byte(url.Sig)):
		return "403 wrong signature"
	case now > url.Expires:
		return "403 too late"
	case size > url.Max:
		return "413 too large"
	}
	return "200 stored"
}

func main() {
	url := makeURL("PUT", "users/17/cat.jpg", 5_000_000, 1000, 300)
	fmt.Println("signature", url.Sig)
	fmt.Println("as agreed        ", storeCheck(url, "PUT", 2_000_000, 1100))
	fmt.Println("ten minutes later", storeCheck(url, "PUT", 2_000_000, 1600))
	fmt.Println("a huge file      ", storeCheck(url, "PUT", 9_000_000, 1100))
	fmt.Println("DELETE instead   ", storeCheck(url, "DELETE", 0, 1100))
	otherFile := url
	otherFile.Key = "users/18/cat.jpg"
	fmt.Println("other user's file", storeCheck(otherFile, "PUT", 2_000_000, 1100))
	longer := url
	longer.Expires = 9999
	fmt.Println("longer time      ", storeCheck(longer, "PUT", 2_000_000, 1600))
}
