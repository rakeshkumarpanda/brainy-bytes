//@note Go has no constructors, only functions that build things. The container gets these functions and reads their parameters with the package reflect. This is how the package go.uber.org/dig works. Clock is an interface, so a test can hand over its own clock.
// Dependency injection by hand and by a container of a few lines.
package main

import (
	"fmt"
	"reflect"
	"strings"
)

type Config struct{ db string }

func newConfig() *Config { return &Config{"db.internal"} }

type Pool struct{ name string }

func newPool(config *Config) *Pool { return &Pool{"pool to " + config.db} }

type Clock interface{ today() string }

type realClock struct{}

func (realClock) today() string { return "Monday" }

func newClock() Clock { return realClock{} }

type Orders struct {
	pool  *Pool
	clock Clock
}

func newOrders(pool *Pool, clock Clock) *Orders { return &Orders{pool, clock} }

func (o *Orders) place() string { return "saved with " + o.pool.name + " on " + o.clock.today() }

// by a container: it reads the parameters of each function and builds what is needed first
type Container struct {
	build map[reflect.Type]reflect.Value // the type of a part and the function that builds it
	ready map[reflect.Type]reflect.Value
}

func newContainer(functions ...any) Container {
	c := Container{map[reflect.Type]reflect.Value{}, map[reflect.Type]reflect.Value{}}
	for _, function := range functions {
		c.build[reflect.TypeOf(function).Out(0)] = reflect.ValueOf(function)
	}
	return c
}

func name(part reflect.Type) string {
	text := part.String()
	return text[strings.LastIndex(text, ".")+1:]
}

func (c Container) get(part reflect.Type) reflect.Value {
	if _, found := c.ready[part]; !found {
		function := c.build[part]
		var needs []reflect.Value
		var names []string
		for i := range function.Type().NumIn() {
			need := function.Type().In(i)
			needs, names = append(needs, c.get(need)), append(names, name(need))
		}
		c.ready[part] = function.Call(needs)[0]
		fmt.Printf("built    : %s from [%s]\n", name(part), strings.Join(names, ", "))
	}
	return c.ready[part]
}

// in a test: the same type, handed a false clock
type sunday struct{}

func (sunday) today() string { return "Sunday" }

func main() {
	// by hand: one place that builds everything
	byHand := newOrders(newPool(newConfig()), newClock())
	fmt.Println("by hand  :", byHand.place())
	c := newContainer(newConfig, newPool, newClock, newOrders)
	fmt.Println("container:", c.get(reflect.TypeFor[*Orders]()).Interface().(*Orders).place())
	fmt.Println("in a test:", newOrders(newPool(newConfig()), sunday{}).place())
}
