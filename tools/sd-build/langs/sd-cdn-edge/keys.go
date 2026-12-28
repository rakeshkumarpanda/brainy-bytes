//@note The package net/url takes the address apart. Its method Encode writes the parameters sorted by name, so the program does not have to sort.
// The same picture under five addresses. A good cache key treats them as one.
package main

import (
	"fmt"
	"log"
	"net/url"
	"strings"
)

var ignore = []string{"utm_source", "utm_medium", "fbclid", "session"}

func key(address string) string {
	u, err := url.Parse(address)
	if err != nil {
		log.Fatal(err)
	}
	kept := u.Query()
	for _, name := range ignore {
		kept.Del(name)
	}
	short := strings.ToLower(u.Host) + u.Path
	if len(kept) > 0 {
		short += "?" + kept.Encode()
	}
	return short
}

func look(cache map[string]bool, key string) string {
	if cache[key] {
		return "hit "
	}
	cache[key] = true
	return "miss"
}

func main() {
	requests := []string{
		"https://Shop.example/shoes?size=42&color=red",
		"https://shop.example/shoes?color=red&size=42",
		"https://shop.example/shoes?color=red&size=42&utm_source=mail",
		"https://shop.example/shoes?color=red&size=42&fbclid=x81",
		"https://shop.example/shoes?color=red&size=43",
	}
	plain, clean := map[string]bool{}, map[string]bool{}
	for _, address := range requests {
		a, b := look(plain, address), look(clean, key(address))
		fmt.Printf("whole address: %s   clean key: %s   %s\n", a, b, key(address))
	}
	fmt.Println("copies stored:", len(plain), "against", len(clean))
}
