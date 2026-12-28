// @note The package encoding/binary appends a number as bytes in the order that we choose, as struct.pack does in Python.
// @varies The random numbers of Go are others than those of Python, and Go has its own version of zlib, so the sizes after the compression differ a little. The order of the columns is the same.
// 200,000 orders in two files: row after row, and column after column. One report needs only two of the columns.
package main

import (
	"bytes"
	"compress/zlib"
	"encoding/binary"
	"fmt"
	"log"
	"math/rand/v2"
	"os"
	"path/filepath"
	"slices"
)

const n = 200_000

var (
	names  = []string{"number", "day", "country", "amount", "comment"}
	random = rand.New(rand.NewPCG(7, 7))
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func read(path string) []byte {
	data, err := os.ReadFile(path)
	must(err)
	return data
}

// randomCountry gives India 60 percent of the orders, Germany 15 and so on.
func randomCountry() string {
	x := random.IntN(100)
	switch {
	case x < 60:
		return "IN"
	case x < 75:
		return "DE"
	case x < 90:
		return "US"
	case x < 97:
		return "BR"
	}
	return "JP"
}

// compressed returns the size after the compression in percent.
func compressed(raw []byte) float64 {
	var small bytes.Buffer
	w := zlib.NewWriter(&small)
	_, err := w.Write(raw)
	must(err)
	must(w.Close())
	return 100 * float64(small.Len()) / float64(len(raw))
}

// thousands writes 10000 as 10,000.
func thousands(n int) string {
	if n < 1000 {
		return fmt.Sprint(n)
	}
	return fmt.Sprintf("%s,%03d", thousands(n/1000), n%1000)
}

func main() {
	var rows []byte
	columns := make([][]byte, len(names))
	little := binary.LittleEndian
	for i := range n {
		//@ A comment of noise. It stands for text that cannot be compressed.
		var comment []byte
		for range 4 {
			comment = little.AppendUint64(comment, random.Uint64())
		}
		order := [][]byte{
			little.AppendUint64(nil, uint64(1_000_000+i)),            // order number, 8 bytes
			little.AppendUint32(nil, uint32(20_000+i/2_000)),         // day, 4 bytes, the orders arrive in order of time
			[]byte(randomCountry()),                                  // 2 bytes
			little.AppendUint32(nil, uint32(100+random.IntN(4_901))), // amount, 4 bytes
			comment, // 32 bytes of noise
		}
		//@ One order as 50 bytes, all five values side by side.
		rows = append(rows, slices.Concat(order...)...)
		for j, value := range order {
			columns[j] = append(columns[j], value...)
		}
	}

	folder, err := os.MkdirTemp("", "orders")
	must(err)
	must(os.WriteFile(filepath.Join(folder, "rows"), rows, 0o600))
	total := 0
	for j, name := range names {
		//@ One file for each column.
		must(os.WriteFile(filepath.Join(folder, name), columns[j], 0o600))
		total += len(columns[j])
	}
	fmt.Printf("row file %s bytes, column files %s bytes\n", thousands(len(rows)), thousands(total))

	//@ The whole file must be read to get two of the five values.
	data := read(filepath.Join(folder, "rows")) // question: total amount for India
	fromRows := 0
	for order := range slices.Chunk(data, 50) {
		if string(order[12:14]) == "IN" {
			fromRows += int(little.Uint32(order[14:]))
		}
	}
	//@ Two small files are enough. The position in the file connects them: entry 17 of both belongs to order 17.
	country, amount := read(filepath.Join(folder, "country")), read(filepath.Join(folder, "amount"))
	fromColumns := 0
	for i := range n {
		if string(country[2*i:2*i+2]) == "IN" {
			fromColumns += int(little.Uint32(amount[4*i:]))
		}
	}
	fmt.Println("same answer:", fromRows == fromColumns)
	fmt.Printf("bytes read: rows %s, columns %s\n", thousands(len(data)), thousands(len(country)+len(amount)))

	fmt.Println("compressed with zlib")
	//@ The same general compression for both, to be fair.
	fmt.Printf("  row file   %5.1f%% of its size\n", compressed(data))
	for _, name := range names {
		fmt.Printf("  %-9s  %5.1f%% of its size\n", name, compressed(read(filepath.Join(folder, name))))
	}
}
