//@note The package net/url takes an address apart, and the method Parse of a page turns a relative link into a full one. Encode writes the values of the query sorted by name, so the sorting costs nothing.
// Six spellings, and how many pages are really behind them.
package main

import (
	"fmt"
	"log"
	"net/url"
	"strings"
)

var noise = []string{"utm_source", "utm_medium", "sessionid", "ref"} // parts that never change the page
var usualPort = map[string]string{"http": "80", "https": "443"}

func clean(link string, page *url.URL) (string, error) {
	u, err := page.Parse(link) // a relative link becomes a full address
	if err != nil {
		return "", err
	}
	host := strings.ToLower(u.Hostname())
	if port := u.Port(); port != "" && port != usualPort[u.Scheme] {
		host += ":" + port
	}
	query := u.Query()
	for _, name := range noise {
		query.Del(name)
	}
	path := u.Path
	if path == "" {
		path = "/"
	}
	address := url.URL{Scheme: u.Scheme, Host: host, Path: path, RawQuery: query.Encode()}
	return address.String(), nil // the part after # is dropped
}

func main() {
	page, err := url.Parse("https://shop.example/tea/")
	if err != nil {
		log.Fatal(err)
	}
	links := []string{"green?size=2&colour=red", "https://SHOP.example/tea/green?colour=red&size=2",
		"https://shop.example:443/tea/green?size=2&colour=red&utm_source=mail", "green?size=2&colour=red#price",
		"../coffee", "http://shop.example/coffee"}
	seen := map[string]bool{}
	for _, link := range links {
		address, err := clean(link, page)
		if err != nil {
			log.Fatal(err)
		}
		word := "new "
		if seen[address] {
			word = "seen"
		}
		fmt.Println(word, address)
		seen[address] = true
	}
	fmt.Println(len(links), "links,", len(seen), "addresses")
}
