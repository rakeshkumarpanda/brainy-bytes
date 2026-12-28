// 8.13 Object oriented design and patterns
// Program "wrap" in Go, from the Brainy Bytes System Design subject.
// Run it with go run wrap.go.

// Three wrappers with the same method as the service. Two orders of putting them on, and what the log sees.
package main

import (
	"errors"
	"fmt"
	"log"
)

type Menus interface {
	Get(day string) (string, error)
}

var errNoAnswer = errors.New("no answer")

type MenuService struct{ failures, calls int }

func (s *MenuService) Get(day string) (string, error) {
	s.calls++
	if s.failures > 0 {
		s.failures--
		return "", errNoAnswer
	}
	return "menu of " + day, nil
}

type Log struct {
	inner Menus
	lines []string
}

func (l *Log) Get(day string) (string, error) {
	l.lines = append(l.lines, day)
	return l.inner.Get(day)
}

type Cache struct {
	inner Menus
	kept  map[string]string
}

func (c *Cache) Get(day string) (string, error) {
	if menu, ok := c.kept[day]; ok {
		return menu, nil
	}
	menu, err := c.inner.Get(day)
	if err == nil {
		c.kept[day] = menu
	}
	return menu, err
}

type Retry struct {
	inner Menus
	times int
}

func (r *Retry) Get(day string) (menu string, err error) {
	for range r.times {
		if menu, err = r.inner.Get(day); err == nil {
			return menu, nil
		}
	}
	return "", err // the last error goes to the caller
}

func ask(menus Menus) {
	first, err := menus.Get("Monday")
	if err != nil {
		log.Fatal(err)
	}
	second, err := menus.Get("Monday")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println(first, "/", second)
}

func main() {
	service := &MenuService{failures: 2}
	outside := &Log{inner: &Cache{&Retry{service, 3}, map[string]string{}}}
	ask(outside)
	fmt.Println("log outside:", len(outside.lines), "lines,", service.calls, "real calls")

	service = &MenuService{failures: 2}
	inside := &Log{inner: service}
	ask(&Cache{&Retry{inside, 3}, map[string]string{}})
	fmt.Println("log inside: ", len(inside.lines), "lines,", service.calls, "real calls")
}
