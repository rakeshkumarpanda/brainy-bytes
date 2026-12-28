// 2.7 Search and typeahead
// Program "segments" in Go, from the Brainy Bytes System Design subject.
// Run it with go run segments.go.

// A tiny index made of segments that never change. New pages wait in a buffer until a refresh.
package main

import (
	"fmt"
	"slices"
	"strings"
)

type page struct {
	number int
	words  []string
}

type segment map[string][]int // word -> the pages that contain it

type Index struct {
	buffer   []page
	segments []segment
	deleted  map[int]bool
	next     int
}

func (x *Index) Add(text string) int {
	x.buffer = append(x.buffer, page{x.next, strings.Fields(text)})
	x.next++
	return x.next - 1
}

func (x *Index) Delete(number int) {
	x.buffer = slices.DeleteFunc(x.buffer, func(p page) bool { return p.number == number })
	x.deleted[number] = true // the segments stay as they are
}

func (x *Index) Refresh() {
	if len(x.buffer) == 0 {
		return
	}
	lists := segment{}
	for _, p := range x.buffer {
		for _, word := range p.words {
			if !slices.Contains(lists[word], p.number) {
				lists[word] = append(lists[word], p.number)
			}
		}
	}
	x.segments = append(x.segments, lists) // written once, never changed again
	x.buffer = nil
}

func (x *Index) Merge() {
	together := segment{}
	for _, lists := range x.segments { // old to new, so the lists stay sorted
		for word, pages := range lists {
			together[word] = append(together[word], x.alive(pages)...)
		}
	}
	x.segments = []segment{together}
	x.deleted = map[int]bool{}
}

func (x *Index) alive(pages []int) []int {
	var left []int
	for _, p := range pages {
		if !x.deleted[p] {
			left = append(left, p)
		}
	}
	return left
}

func (x *Index) Search(word string) []int {
	var found []int
	for _, lists := range x.segments {
		found = append(found, x.alive(lists[word])...)
	}
	return found
}

func (x *Index) show(what string) {
	size := 0
	for _, lists := range x.segments {
		for _, pages := range lists {
			size += len(pages)
		}
	}
	found := strings.ReplaceAll(fmt.Sprint(x.Search("teapot")), " ", ", ")
	fmt.Printf("%-26s teapot: %-13s segments %d, entries %d, deleted %d\n", what, found, len(x.segments), size, len(x.deleted))
}

func main() {
	index := &Index{deleted: map[int]bool{}}
	index.Add("red teapot")
	index.show("added a page")
	index.Refresh()
	index.show("refresh")
	index.Add("blue teapot")
	index.Add("blue cup")
	index.Refresh()
	index.show("two more and a refresh")
	index.Delete(0)
	index.Add("green teapot") // a change is a delete and an add
	index.Refresh()
	index.show("page 0 became page 3")
	index.Merge()
	index.show("merge")
}
