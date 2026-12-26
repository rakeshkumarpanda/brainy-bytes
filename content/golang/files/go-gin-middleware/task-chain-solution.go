package main

import (
	"fmt"
	"strings"
)

type ctx struct {
	chain []func(*ctx)
	index int
	log   []string
}

func (c *ctx) next() {
	c.index++
	for c.index < len(c.chain) {
		c.chain[c.index](c)
		c.index++
	}
}

func mw(name string) func(*ctx) {
	return func(c *ctx) {
		c.log = append(c.log, "in "+name)
		c.next()
		c.log = append(c.log, "out "+name)
	}
}

func main() {
	c := &ctx{index: -1}
	c.chain = []func(*ctx){mw("A"), mw("B"), func(c *ctx) { c.log = append(c.log, "handler") }}
	c.next()
	fmt.Println(strings.Join(c.log, ", "))
}
