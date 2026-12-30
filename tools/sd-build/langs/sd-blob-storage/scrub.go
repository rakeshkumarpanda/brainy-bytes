//@note The package hash/crc32 makes the checksum. When no copy is healthy, carefulRead returns an error, which is the usual way in Go to say that there is no result.
// Silent damage: a bit flips on a disk, nobody notices, and a patrol finds and repairs it.
package main

import (
	"bytes"
	"errors"
	"fmt"
	"hash/crc32"
	"log"
)

var errAllDamaged = errors.New("no healthy copy is left")

type diskCopy struct {
	data []byte
	sum  uint32
}

func write(text string) *diskCopy {
	return &diskCopy{data: []byte(text), sum: crc32.ChecksumIEEE([]byte(text))}
}

func (c *diskCopy) healthy() bool {
	return crc32.ChecksumIEEE(c.data) == c.sum
}

func carelessRead(disks []*diskCopy) string {
	return string(disks[0].data)
}

func carefulRead(disks []*diskCopy) (string, error) {
	for number, c := range disks {
		if c.healthy() {
			return fmt.Sprintf("%s (from disk %d)", c.data, number), nil
		}
	}
	return "", errAllDamaged
}

func patrol(disks []*diskCopy) (int, error) {
	var good *diskCopy
	for _, c := range disks {
		if c.healthy() {
			good = c
			break
		}
	}
	if good == nil {
		return 0, errAllDamaged
	}
	repaired := 0
	for _, c := range disks {
		if !c.healthy() {
			c.data = bytes.Clone(good.data)
			repaired++
		}
	}
	return repaired, nil
}

func main() {
	disks := []*diskCopy{write("salary 5000"), write("salary 5000"), write("salary 5000")}
	disks[0].data[7] ^= 0b0000100 // one single bit on disk 0 changes
	fmt.Println("disk 0 now says:", string(disks[0].data))

	fmt.Println("no check:       ", carelessRead(disks))
	text, err := carefulRead(disks)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("with a checksum:", text)
	repaired, err := patrol(disks)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("patrol repaired:", repaired)
	text, err = carefulRead(disks)
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println("after the patrol:", text)
}
