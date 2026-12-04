package main

import (
	"database/sql"
	"fmt"

	_ "modernc.org/sqlite"
)

func count(db *sql.DB, q string, args ...any) int {
	rows, err := db.Query(q, args...)
	if err != nil {
		fmt.Println("error:", err)
		return -1
	}
	defer rows.Close()
	n := 0
	for rows.Next() {
		n++
	}
	return n
}

func main() {
	db, _ := sql.Open("sqlite", ":memory:")
	db.SetMaxOpenConns(1)
	db.Exec("CREATE TABLE users (name TEXT, secret TEXT)")
	db.Exec("INSERT INTO users VALUES ('asha', 's1'), ('ravi', 's2'), ('meena', 's3')")

	evil := "x' OR '1'='1"
	fmt.Println("glued:      ", count(db, "SELECT * FROM users WHERE name = '"+evil+"'"))
	fmt.Println("placeholder:", count(db, "SELECT * FROM users WHERE name = ?", evil))
	fmt.Println("normal:     ", count(db, "SELECT * FROM users WHERE name = ?", "ravi"))
}
