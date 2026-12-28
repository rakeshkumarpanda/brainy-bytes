//@note The usual clients in Go are pgx for Postgres and go-redis for Redis. A key that is not there comes back as the error redis.Nil, and a row that is not there as pgx.ErrNoRows, so both are asked for by name.
// Cache-aside on a real Redis in front of a real Postgres. We count every query that reaches the database.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/redis/go-redis/v9"
)

type Product struct {
	Name  string `json:"name"`
	Price int    `json:"price"`
}

type Shop struct {
	cache   *redis.Client
	db      *pgx.Conn
	queries int
}

func env(name, fallback string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return fallback
}

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// Product returns the product as JSON text and says where it came from.
func (s *Shop) Product(ctx context.Context, id int) (string, string) {
	key := fmt.Sprintf("product:%d", id)
	//@ Step 1: look in the cache. The key names the kind of thing and its number.
	text, err := s.cache.Get(ctx, key).Result()
	if err == nil {
		return text, "hit"
	}
	if !errors.Is(err, redis.Nil) {
		log.Fatal(err)
	}
	s.queries++
	value := &Product{}
	keep := 60 * time.Second
	//@ Step 2: only a miss reaches the database.
	err = s.db.QueryRow(ctx, "SELECT name, price FROM product WHERE id = $1", id).Scan(&value.Name, &value.Price)
	if errors.Is(err, pgx.ErrNoRows) {
		value, keep = nil, 5*time.Second // a nil pointer becomes the text null
	} else {
		must(err)
	}
	data, err := json.Marshal(value)
	must(err)
	//@ Step 3: leave a copy with an expiry time. A product that does not exist is remembered too, for 5 seconds.
	must(s.cache.Set(ctx, key, data, keep).Err())
	return string(data), "miss"
}

func (s *Shop) SetPrice(ctx context.Context, id, price int) {
	//@ A write changes the database first.
	_, err := s.db.Exec(ctx, "UPDATE product SET price = $1 WHERE id = $2", price, id)
	must(err)
	//@ Then the copy is deleted, not corrected.
	must(s.cache.Del(ctx, fmt.Sprintf("product:%d", id)).Err())
}

func main() {
	ctx := context.Background()
	options, err := redis.ParseURL(env("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))
	must(err)
	db, err := pgx.Connect(ctx, env("SD_PG_DSN", "dbname=postgres"))
	must(err)
	defer db.Close(ctx)
	shop := &Shop{cache: redis.NewClient(options), db: db}
	defer shop.cache.Close()
	_, err = db.Exec(ctx, `CREATE TABLE product (id int PRIMARY KEY, name text, price int);
		INSERT INTO product VALUES (1, 'teapot', 450), (2, 'cup', 120)`)
	must(err)

	read := func(ids ...int) {
		for _, id := range ids {
			value, from := shop.Product(ctx, id)
			fmt.Println("read", id, value, from)
		}
	}
	read(1, 1, 2, 1)
	fmt.Println("seconds the copy may still live:", shop.cache.TTL(ctx, "product:1").Val().Seconds())
	shop.SetPrice(ctx, 1, 500)
	fmt.Println("price changed in the database, copy deleted")
	read(1, 1, 99, 99)
	fmt.Println("reads: 8, queries at the database:", shop.queries)
}
