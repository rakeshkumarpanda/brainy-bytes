// 8.5 Design nearby search and ride hailing
// Program "geohash" in Go, from the Brainy Bytes System Design subject.
// Run it with go run geohash.go.

// From two numbers to one short word: the geohash of a place, and the edge where the trick fails.
package main

import (
	"fmt"
	"strconv"
)

const letters = "0123456789bcdefghjkmnpqrstuvwxyz" // 32 letters, so each one stands for 5 bits

func geohash(lat, lon float64, length int) string {
	bits := length * 5 / 2             // half of the bits for each direction
	size := float64(int(1) << bits)    // so many columns and rows
	x := int((lon + 180) / 360 * size) // which column of the world, counted from the west
	y := int((lat + 90) / 180 * size)  // which row, counted from the south
	columns, rows := fmt.Sprintf("%0*b", bits, x), fmt.Sprintf("%0*b", bits, y)
	mixed := ""
	for i := range bits {
		mixed += string(columns[i]) + string(rows[i])
	}
	out := ""
	for i := 0; i < len(mixed); i += 5 {
		n, _ := strconv.ParseInt(mixed[i:i+5], 2, 64) // five binary digits always make a number
		out += string(letters[n])
	}
	return out
}

func main() {
	for _, place := range []struct {
		name     string
		lat, lon float64
	}{
		{"cafe", 12.9712, 77.6050},
		{"bank, 60 m away", 12.9716, 77.6054},
		{"park, 3 km away", 12.9760, 77.5790},
		{"Mysuru, 130 km away", 12.2958, 76.6394},
	} {
		fmt.Printf("%-22s %s\n", place.name, geohash(place.lat, place.lon, 6))
	}

	fmt.Println("two doors of one shop", geohash(12.9712, 77.60741, 6), geohash(12.9712, 77.60743, 6))
}
