// 7.8 Security and privacy architecture
// Program "rotate" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Make a module and fetch the packages: go mod init demo, then go get github.com/jackc/pgx/v5.
// Run it with go run rotate.go.

// Changing a database login while three copies of a service keep working. The two logins share the same rights.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"os"

	"github.com/jackc/pgx/v5"
)

var (
	ctx = context.Background()
	dsn = cmp.Or(os.Getenv("SD_PG_DSN"), "host=127.0.0.1 user=postgres dbname=postgres")
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func connectAs(user string) (*pgx.Conn, error) {
	config, err := pgx.ParseConfig(dsn)
	if err != nil {
		return nil, err
	}
	config.User = user
	return pgx.ConnectConfig(ctx, config)
}

func countOrders(c *pgx.Conn) (n int, err error) {
	err = c.QueryRow(ctx, "SELECT count(*) FROM orders").Scan(&n)
	return n, err
}

func loginAllowed(admin *pgx.Conn, name string, yes bool) {
	right := "NOLOGIN"
	if yes {
		right = "LOGIN"
	}
	must(admin.Exec(ctx, "ALTER ROLE "+name+" "+right))
}

// store is the place that hands out the secret.
type store struct{ user string }

type service struct {
	store *store
	user  string
}

func (s *service) reload() { s.user = s.store.user } // read the secret again

func (s *service) works() bool {
	c, err := connectAs(s.user)
	if err != nil {
		return false
	}
	defer c.Close(ctx)
	n, err := countOrders(c)
	return err == nil && n == 2
}

func failures(copies []*service) (failed int) {
	for _, c := range copies {
		if !c.works() {
			failed++
		}
	}
	return failed
}

func change(admin *pgx.Conn, overlap bool) int {
	loginAllowed(admin, "shop_a", true)
	loginAllowed(admin, "shop_b", false)
	secret := &store{"shop_a"}
	var copies []*service
	for range 3 {
		copies = append(copies, &service{secret, secret.user})
	}
	failed := 0
	loginAllowed(admin, "shop_b", true) // 1. the new login works
	secret.user = "shop_b"              // 2. the store hands it out
	if !overlap {
		loginAllowed(admin, "shop_a", false)
	}
	for _, c := range copies { // 3. the copies notice one after another
		failed += failures(copies)
		c.reload()
	}
	if overlap {
		loginAllowed(admin, "shop_a", false) // 4. only now the old login ends
	}
	return failed + failures(copies)
}

func main() {
	admin := must(pgx.Connect(ctx, dsn))
	defer admin.Close(ctx)
	must(admin.Exec(ctx, "CREATE TABLE orders (id int); INSERT INTO orders VALUES (1), (2)"))
	must(admin.Exec(ctx, "CREATE ROLE shop_rights NOLOGIN; GRANT SELECT ON orders TO shop_rights"))
	for _, name := range []string{"shop_a", "shop_b"} {
		must(admin.Exec(ctx, "CREATE ROLE "+name+" NOLOGIN IN ROLE shop_rights"))
	}

	fmt.Println("old login ends at once:      failed requests:", change(admin, false), "of 12")
	fmt.Println("old login ends when unused:  failed requests:", change(admin, true), "of 12")

	loginAllowed(admin, "shop_a", true)
	old := must(connectAs("shop_a"))
	loginAllowed(admin, "shop_a", false)
	fmt.Println("a connection that was open before still reads:", must(countOrders(old)), "orders")
	var ended int
	err := admin.QueryRow(ctx, "SELECT count(pg_terminate_backend(pid, 5000)) FROM pg_stat_activity WHERE usename = 'shop_a'").Scan(&ended)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("connections ended by the administrator:", ended)
	if _, err := old.Exec(ctx, "SELECT 1"); err != nil {
		fmt.Println("now the old connection is closed, too")
	} else {
		fmt.Println("the old connection still works")
	}
	must(admin.Exec(ctx, "DROP OWNED BY shop_rights; DROP ROLE shop_a, shop_b, shop_rights"))
}
