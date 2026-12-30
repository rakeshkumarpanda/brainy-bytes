//@note CopyFrom of pgx sends the places with COPY. Postgres gives the plan as JSON, and pgx fills it into the struct step, whose tags carry the names of the plan.
//@varies The random places of Go are others than those of Python, so the numbers differ a little and the order of the four ways is the same.
// Half a million places in a real Postgres, and one question: what is within 4 km of me? Four ways to find out.
package main

import (
	"cmp"
	"context"
	"fmt"
	"log"
	"math"
	"math/rand/v2"
	"os"
	"strings"

	"github.com/jackc/pgx/v5"
)

const letters = "0123456789bcdefghjkmnpqrstuvwxyz"

var (
	ctx = context.Background()
	db  *pgx.Conn
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func run(sql string) {
	_, err := db.Exec(ctx, sql)
	must(err)
}

// geohash makes 5 letters out of 13 cuts of the longitude and 12 of the latitude.
func geohash(lat, lon float64) string {
	x, y := int((lon+180)/360*(1<<13)), int((lat+90)/180*(1<<12))
	bits := 0
	for i := 12; i >= 0; i-- {
		bits = bits<<1 | x>>i&1
		if i > 0 {
			bits = bits<<1 | y>>(i-1)&1
		}
	}
	out := ""
	for i := 20; i >= 0; i -= 5 {
		out += string(letters[bits>>i&31])
	}
	return out
}

func fill() {
	random := rand.New(rand.NewPCG(5, 5))
	run("CREATE TABLE place (id int, lat float8, lon float8, cell text)")
	// spread over about 1,000 km in each direction
	rows := pgx.CopyFromSlice(500_000, func(i int) ([]any, error) {
		lat, lon := 10+9*random.Float64(), 74+9*random.Float64()
		return []any{i, lat, lon, geohash(lat, lon)}, nil
	})
	_, err := db.CopyFrom(ctx, pgx.Identifier{"place"}, []string{"id", "lat", "lon", "cell"}, rows)
	must(err)
	//@ An ordinary index on one number.
	run("CREATE INDEX by_lat ON place (lat)")
	//@ An ordinary index on the geohash text.
	run("CREATE INDEX by_cell ON place (cell)")
	//@ A tree of boxes for points.
	run("CREATE INDEX by_point ON place USING gist (point(lon, lat))")
	//@ The exact distance on a globe in kilometres. This is the ruler.
	run(`CREATE FUNCTION km(a float8, b float8, c float8, d float8) RETURNS float8 IMMUTABLE LANGUAGE sql AS
		'SELECT 12742 * asin(sqrt(sin(radians(c - a) / 2) ^ 2 + cos(radians(a)) * cos(radians(c)) * sin(radians(d - b) / 2) ^ 2))'`)
	run("VACUUM ANALYZE place")
}

type step struct {
	Loops   float64 `json:"Actual Loops"`
	Removed float64 `json:"Rows Removed by Filter"`
	Hit     int     `json:"Shared Hit Blocks"`
	Read    int     `json:"Shared Read Blocks"`
	Below   []step  `json:"Plans"`
}

// thrown counts the rows that the ruler has thrown away, in this step of the plan and in all steps below it.
func (s step) thrown() float64 {
	sum := s.Removed * s.Loops
	for _, below := range s.Below {
		sum += below.thrown()
	}
	return sum
}

// thousands writes 500000 as 500,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	var err error
	db, err = pgx.Connect(ctx, cmp.Or(os.Getenv("SD_PG_DSN"), "dbname=postgres user=postgres host=127.0.0.1"))
	must(err)
	defer db.Close(ctx)
	fill()

	const lat, lon, r = 12.97, 77.60, 4.0
	const dlat = r / 111.2     // one degree of latitude is about 111.2 km
	const dlon = dlat / 0.9744 // degrees of longitude are narrower here: cos(12.97)
	var nine []string
	for i := -1.0; i <= 1; i++ {
		for j := -1.0; j <= 1; j++ {
			//@ Your cell and its neighbours, found by moving the point by one cell width.
			nine = append(nine, "'"+geohash(lat+i*180/(1<<12), lon+j*360/(1<<13))+"'")
		}
	}
	// These numbers come from our own program, so they may stand in the text. What a user has typed must be sent as a parameter.
	ring := fmt.Sprintf("km(%v, %v, lat, lon) <= %v", lat, lon, r)
	strip := fmt.Sprintf("lat BETWEEN %v AND %v", lat-dlat, lat+dlat)
	//@ A square around the circle. The ruler then removes the corners.
	box := fmt.Sprintf("box(point(%v, %v), point(%v, %v))", lon-dlon, lat-dlat, lon+dlon, lat+dlat)
	ways := []struct{ name, where string }{
		{"every row", ring},
		{"a strip by latitude", strip + " AND " + ring},
		{"nine geohash cells", "cell IN (" + strings.Join(nine, ", ") + ") AND " + ring},
		{"a tree of boxes", "point(lon, lat) <@ " + box + " AND " + ring},
	}

	fmt.Println("way                    rows looked at    found    pages read")
	for _, way := range ways {
		var explained []struct{ Plan step }
		must(db.QueryRow(ctx, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM place WHERE "+way.where).Scan(&explained))
		plan := explained[0].Plan
		var found int
		must(db.QueryRow(ctx, "SELECT count(*) FROM place WHERE "+way.where).Scan(&found))
		looked := found + int(math.Round(plan.thrown()))
		fmt.Printf("%-22s %14s   %6d   %11s\n", way.name, thousands(looked), found, thousands(plan.Hit+plan.Read))
	}

	//@ The same tree can also answer: the nearest three, whatever the distance.
	rows, err := db.Query(ctx, "SELECT km($1, $2, lat, lon) FROM place ORDER BY point(lon, lat) <-> point($2, $1) LIMIT 3", lat, lon)
	must(err)
	near, err := pgx.CollectRows(rows, pgx.RowTo[float64])
	must(err)
	fmt.Printf("the three nearest: %.2f km, %.2f km, %.2f km\n", near[0], near[1], near[2])
}
