//@note A map in Go has no order, and the hash of a box depends on the order of its lines, so the keys are sorted first. The first 8 bytes of the hash are read as one uint64.
// Two copies of 4,096 keys. Three keys differ. How much must be sent to find them?
package main

import (
	"crypto/sha256"
	"encoding/binary"
	"fmt"
	"maps"
	"slices"
	"strings"
)

const leaves = 256

func h(text string) string {
	sum := sha256.Sum256([]byte(text))
	return fmt.Sprintf("%x", sum[:8])
}

func boxOf(key string) int {
	sum := sha256.Sum256([]byte(key))
	return int(binary.BigEndian.Uint64(sum[:8]) % leaves)
}

// tree returns all levels and the boxes. Level 0 is the top, the last level has 256 boxes.
func tree(data map[string]string) (levels [][]string, boxes [][]string) {
	boxes = make([][]string, leaves)
	for _, key := range slices.Sorted(maps.Keys(data)) {
		i := boxOf(key)
		boxes[i] = append(boxes[i], key+"="+data[key])
	}
	var level []string
	for _, box := range boxes {
		level = append(level, h(strings.Join(box, "|")))
	}
	levels = [][]string{level}
	for len(level) > 1 {
		var above []string
		for i := 0; i < len(level); i += 2 {
			above = append(above, h(level[i]+level[i+1]))
		}
		level = above
		levels = slices.Insert(levels, 0, level)
	}
	return levels, boxes
}

func main() {
	one := map[string]string{}
	for n := range 4096 {
		one[fmt.Sprintf("cart:%d", n)] = fmt.Sprintf("value %d", n)
	}
	two := maps.Clone(one)
	two["cart:77"], two["cart:3001"] = "old value", "old value"
	delete(two, "cart:1500")

	a, boxA := tree(one)
	b, boxB := tree(two)
	look, asked := []int{0}, 0 // begin with the single number at the top
	var bad []int
	for depth := range a {
		asked += len(look)
		bad = nil
		for _, i := range look {
			if a[depth][i] != b[depth][i] {
				bad = append(bad, i)
			}
		}
		fmt.Printf("level %d: %d numbers compared, %d differ\n", depth, len(look), len(bad))
		look = nil
		for _, i := range bad {
			look = append(look, 2*i, 2*i+1)
		}
	}
	sent, found := 0, map[string]bool{}
	for _, i := range bad {
		sent += len(boxA[i])
		for _, line := range slices.Concat(boxA[i], boxB[i]) {
			if !slices.Contains(boxA[i], line) || !slices.Contains(boxB[i], line) { // only one copy has this line
				key, _, _ := strings.Cut(line, "=")
				found[key] = true
			}
		}
	}
	fmt.Println("numbers compared in all:", asked, " keys sent:", sent, "of", len(one))
	fmt.Printf("the difference: [%s]\n", strings.Join(slices.Sorted(maps.Keys(found)), ", "))
}
