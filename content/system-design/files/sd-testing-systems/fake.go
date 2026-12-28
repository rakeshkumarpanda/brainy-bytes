// 6.9 Testing distributed systems
// Program "fake" in Go, from the Brainy Bytes System Design subject.
// Make a module and fetch the packages: go mod init demo, then go get modernc.org/sqlite.
// Run it with go run fake.go.

// The same small test against a stand-in that we wrote ourselves, and against a real database.
package main

import (
	"database/sql"
	"fmt"
	"log"
	"strings"

	_ "modernc.org/sqlite"
)

type Store interface {
	Add(email string) error
	Count() (int, error)
}

type FakeStore struct { // quick, polite, and only as clever as we were
	rows []string
}

func (s *FakeStore) Add(email string) error {
	s.rows = append(s.rows, email)
	return nil
}

func (s *FakeStore) Count() (int, error) {
	return len(s.rows), nil
}

type SqlStore struct {
	db *sql.DB
}

func NewSqlStore() (*SqlStore, error) {
	db, err := sql.Open("sqlite", ":memory:")
	if err != nil {
		return nil, err
	}
	db.SetMaxOpenConns(1) // each connection to :memory: would get a database of its own
	_, err = db.Exec("create table users (email text unique)")
	return &SqlStore{db}, err
}

func (s *SqlStore) Add(email string) error {
	_, err := s.db.Exec("insert into users values (?)", email)
	return err
}

func (s *SqlStore) Count() (n int, err error) {
	err = s.db.QueryRow("select count(*) from users").Scan(&n)
	return n, err
}

func register(store Store, email string) (string, error) { // the code that we want to test
	if err := store.Add(strings.TrimSpace(email)); err != nil {
		return "", err
	}
	return "welcome", nil
}

func check(name string, store Store) {
	var results []string
	for _, email := range []string{"rao@mail.example", " lee@mail.example ", "rao@mail.example"} {
		result, err := register(store, email)
		if err != nil {
			result = fmt.Sprintf("failed: %v", err)
		}
		results = append(results, result)
	}
	count, err := store.Count()
	if err != nil {
		log.Fatal(err)
	}
	fmt.Printf("%s\n   %q\n   %d\n", name, results, count)
}

func main() {
	check("FakeStore", &FakeStore{})
	store, err := NewSqlStore()
	if err != nil {
		log.Fatal(err)
	}
	defer store.db.Close()
	check("SqlStore", store)
}
