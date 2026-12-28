// 6.5 Multi-tenancy: many customers on one system
// Program "keys" in Go, from the Brainy Bytes System Design subject.
// Run it with go run keys.go.

// The database is right, and still a customer sees foreign numbers. Three places that forgot the tenant.
package main

import (
	"context"
	"fmt"
)

type Order struct {
	tenant      string
	number, sum int
}

type Job struct {
	name   string
	order  int
	tenant string
}

type tenantKey struct{}

var (
	orders = []Order{{"north", 1, 40}, {"south", 1, 900}, {"south", 2, 70}}
	cache  = map[string]int{}
)

func with(tenant string) context.Context { // called once at the entrance of each request
	return context.WithValue(context.Background(), tenantKey{}, tenant)
}

func tenantOf(ctx context.Context) string {
	tenant, _ := ctx.Value(tenantKey{}).(string)
	return tenant
}

func total(ctx context.Context, key string) int {
	if _, found := cache[key]; !found {
		sum := 0
		for _, o := range orders {
			if o.tenant == tenantOf(ctx) {
				sum += o.sum
			}
		}
		cache[key] = sum
	}
	return cache[key]
}

func order(number int) *Order { // the lookup forgets the tenant
	for _, o := range orders {
		if o.number == number {
			return &o
		}
	}
	return nil
}

func orderSafe(ctx context.Context, number int) *Order {
	for _, o := range orders {
		if o.tenant == tenantOf(ctx) && o.number == number {
			return &o
		}
	}
	return nil
}

func show(o *Order) string {
	if o == nil {
		return "None"
	}
	return fmt.Sprintf("(%s, %d, %d)", o.tenant, o.number, o.sum)
}

func main() {
	for _, name := range []string{"north", "south"} {
		ctx := with(name)
		fmt.Printf("%s: key 'total' gives %d, key with tenant gives %d\n", name, total(ctx, "total"), total(ctx, name+":total"))
	}
	fmt.Println("south asks for order 1:", show(order(1)), "| with the tenant:", show(orderSafe(with("south"), 1)))

	queue := []Job{{"send invoice", 1, ""}} // which order 1?
	queueSafe := []Job{{"send invoice", 1, "south"}}
	job := queueSafe[0] // the worker runs later, outside of any request, so it makes a context from the job
	fmt.Println("the worker with the tenant in the job:", show(orderSafe(with(job.tenant), job.order)))
	fmt.Println("the worker without it: does not know whose order", queue[0].order, "is meant")
}
