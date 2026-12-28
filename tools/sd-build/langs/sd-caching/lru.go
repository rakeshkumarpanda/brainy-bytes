//@note Go has no ordered map. The usual way is two parts: a linked list keeps the order, and a map finds the place of a key in the list at once.
// An LRU cache in a few lines. The list keeps the order, the oldest entry is at the front.
package main

import (
	"container/list"
	"fmt"
	"strings"
)

type entry struct{ key, value string }

type LRU struct {
	size  int
	order *list.List               // the entries, the oldest one first
	place map[string]*list.Element // key -> its place in the list
}

func NewLRU(size int) *LRU {
	return &LRU{size: size, order: list.New(), place: map[string]*list.Element{}}
}

func (c *LRU) Get(key string) (string, bool) {
	at, ok := c.place[key]
	if !ok {
		return "", false
	}
	//@ Used just now, so it goes to the back. The list only changes a few pointers.
	c.order.MoveToBack(at)
	return at.Value.(entry).value, true
}

// Put stores a value and says which key it threw out, or "" if there was room.
func (c *LRU) Put(key, value string) string {
	c.place[key] = c.order.PushBack(entry{key, value})
	if c.order.Len() <= c.size {
		return ""
	}
	//@ The front was not used for the longest time.
	old := c.order.Remove(c.order.Front()).(entry).key
	delete(c.place, old)
	return old
}

func (c *LRU) Keys() string {
	var keys []string
	for at := c.order.Front(); at != nil; at = at.Next() {
		keys = append(keys, at.Value.(entry).key)
	}
	return strings.Join(keys, " ")
}

func main() {
	cache := NewLRU(3)
	for _, key := range strings.Fields("A B C A D E A") {
		if _, ok := cache.Get(key); ok {
			fmt.Println(key, "hit ", "                    now", cache.Keys())
			continue
		}
		thrown := cache.Put(key, "page "+key)
		if thrown == "" {
			thrown = "nothing"
		}
		fmt.Println(key, "miss", "  throws out", thrown, "  now", cache.Keys())
	}
}
