package main

import (
	"context"
	"errors"
	"fmt"
)

func main() {
	root, stopAll := context.WithCancel(context.Background())
	db, stopDB := context.WithCancel(root)
	cache, stopCache := context.WithCancelCause(root)
	defer stopDB()

	stopCache(errors.New("cache server is down"))
	fmt.Println("cache:", cache.Err(), "|", context.Cause(cache))
	fmt.Println("db still fine:", db.Err() == nil, "root fine:", root.Err() == nil)

	stopAll()
	fmt.Println("after root cancel, db:", db.Err())
}
