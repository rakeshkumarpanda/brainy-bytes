//@note The library is graphql-go. A resolver may return a function in place of a value. The library first asks all resolvers of one level and only then calls these functions, so the first call can load the keys of everybody. Go has no event loop that could do this at the end of a round.
//@varies A Go map has no order, so the names in the JSON are sorted: the author comes first and the title last.
// One GraphQL query on a real Postgres, first with the naive way to load authors, then with a DataLoader.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"os"

	"github.com/graphql-go/graphql"
	"github.com/jackc/pgx/v5"
)

type Author struct {
	ID   int    `json:"id"`
	Name string `json:"name"`
}

type Book struct {
	ID     int    `json:"id"`
	Title  string `json:"title"`
	Author int    `json:"-"`
}

var (
	db      *pgx.Conn
	queries []string
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

// ask sends a query and reads the rows into structs. Every query of this program goes through here.
func ask[T any](ctx context.Context, sql string, args ...any) ([]T, error) {
	queries = append(queries, sql)
	rows, err := db.Query(ctx, sql, args...)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowToStructByPos[T])
}

// authorsByID gives an author for every key that exists.
func authorsByID(ctx context.Context, ids []int) (map[int]Author, error) {
	//@ One query for many keys.
	rows, err := ask[Author](ctx, "SELECT id, name FROM author WHERE id = ANY($1)", ids)
	found := map[int]Author{}
	for _, row := range rows {
		//@ SQL promises no order, so the answers are sorted by their key. A missing author is simply not in the map.
		found[row.ID] = row
	}
	return found, err
}

// DataLoader collects the keys of one moment and loads them all with one call.
type DataLoader struct {
	waiting []int
	known   map[int]Author
}

func (d *DataLoader) Load(ctx context.Context, id int) func() (any, error) {
	d.waiting = append(d.waiting, id)
	//@ A place for the answer, handed out before the answer exists.
	return func() (any, error) {
		//@ Do not load before this moment. Now everybody in this round has asked.
		if len(d.waiting) > 0 {
			found, err := authorsByID(ctx, d.waiting)
			if err != nil {
				return nil, err
			}
			d.known, d.waiting = found, nil
		}
		//@ Each waiting field gets its own value.
		if author, ok := d.known[id]; ok {
			return author, nil
		}
		return nil, nil
	}
}

type loaderKey struct{}

func authorOf(p graphql.ResolveParams) (any, error) {
	id := p.Source.(Book).Author
	if loader, ok := p.Context.Value(loaderKey{}).(*DataLoader); ok {
		return loader.Load(p.Context, id), nil
	}
	found, err := authorsByID(p.Context, []int{id}) // the naive way
	return found[id], err
}

func priceOf(p graphql.ResolveParams) (any, error) {
	book := p.Source.(Book)
	if book.ID == 2 {
		//@ The price of book 2 cannot be found.
		return nil, errors.New("the price service is down")
	}
	return 100 + book.ID, nil
}

func newSchema() graphql.Schema {
	integer, text := graphql.NewNonNull(graphql.Int), graphql.NewNonNull(graphql.String)
	author := graphql.NewObject(graphql.ObjectConfig{Name: "Author", Fields: graphql.Fields{"id": {Type: integer}, "name": {Type: text}}})
	book := graphql.NewObject(graphql.ObjectConfig{Name: "Book", Fields: graphql.Fields{
		"id":     {Type: integer},
		"title":  {Type: text},
		//@ A resolver: it runs only when the query names this field.
		"author": {Type: author, Resolve: authorOf},
		"price":  {Type: graphql.Int, Resolve: priceOf},
	}})
	//@ The catalogue. NewNonNull means that the value can never be missing.
	query := graphql.NewObject(graphql.ObjectConfig{Name: "Query", Fields: graphql.Fields{"books": {
		Type: graphql.NewNonNull(graphql.NewList(graphql.NewNonNull(book))),
		Args: graphql.FieldConfigArgument{"first": {Type: graphql.Int, DefaultValue: 10}},
		Resolve: func(p graphql.ResolveParams) (any, error) {
			return ask[Book](p.Context, "SELECT id, title, author_id FROM book ORDER BY id LIMIT $1", p.Args["first"])
		},
	}}})
	schema, err := graphql.NewSchema(graphql.SchemaConfig{Query: query})
	must(err)
	return schema
}

func main() {
	ctx := context.Background()
	dsn := os.Getenv("SD_PG_DSN")
	if dsn == "" {
		dsn = "dbname=postgres"
	}
	var err error
	db, err = pgx.Connect(ctx, dsn)
	must(err)
	defer db.Close(ctx)
	_, err = db.Exec(ctx, `CREATE TABLE author (id int PRIMARY KEY, name text);
		CREATE TABLE book (id int PRIMARY KEY, title text, author_id int REFERENCES author);
		INSERT INTO author SELECT g, 'Author ' || g FROM generate_series(1, 20) g;
		INSERT INTO book SELECT g, 'Book ' || g, g % 20 + 1 FROM generate_series(1, 100) g`)
	must(err)
	schema := newSchema()

	show := func(name, query string, loader *DataLoader) *graphql.Result {
		queries = nil
		ctx := ctx
		if loader != nil {
			ctx = context.WithValue(ctx, loaderKey{}, loader)
		}
		result := graphql.Do(graphql.Params{Schema: schema, RequestString: query, Context: ctx})
		fmt.Printf("%s: %d queries at the database\n", name, len(queries))
		return result
	}

	list := "{ books(first: 50) { title author { name } } }"
	show("one by one", list, nil)
	show("DataLoader", list, &DataLoader{})
	show("titles only", "{ books(first: 50) { title } }", nil)
	fmt.Println(queries[len(queries)-1])
	fmt.Println()
	result := show("small query", "{ books(first: 2) { title price author { name } } }", &DataLoader{})
	data, err := json.Marshal(result.Data)
	must(err)
	fmt.Println(string(data))
	for _, e := range result.Errors {
		fmt.Println("errors:", e.Message, e.Path)
	}
	result = show("wrong field", "{ books { colour } }", nil)
	fmt.Println("errors:", result.Errors[0].Message, "| data:", result.Data)
}
