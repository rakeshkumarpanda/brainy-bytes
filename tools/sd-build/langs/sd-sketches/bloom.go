//@note The hash of 64 bits is a few lines of its own, so the program needs no package. The method places cuts it into two numbers of 32 bits.
//@varies The hash function is another one than in Python, so the false alarms differ a little. The sizes and the conclusions are the same.
package main

import (
	"fmt"
	"math"
	"math/bits"
)

const seed = 1

// hash makes 64 bits of a text: FNV-1a, and then the bits are mixed once more. Every seed gives another hash function.
func hash(text string) uint64 {
	h := uint64(0xcbf29ce484222325) ^ seed
	for i := range len(text) {
		h = (h ^ uint64(text[i])) * 0x100000001b3
	}
	h = (h ^ h>>33) * 0xff51afd7ed558ccd
	h = (h ^ h>>33) * 0xc4ceb9fe1a85ec53
	return h ^ h>>33
}

type Bloom struct {
	m, k uint64 // bits and hash functions
	bits []byte
}

func NewBloom(keys int, limit float64) *Bloom {
	m := math.Ceil(-float64(keys) * math.Log(limit) / (math.Ln2 * math.Ln2))
	k := max(1, math.Round(m/float64(keys)*math.Ln2))
	return &Bloom{uint64(m), uint64(k), make([]byte, int(m)/8+1)}
}

func (f *Bloom) places(key string) []uint64 {
	h := hash(key)
	a, b := h>>32, h&0xffffffff|1
	places := make([]uint64, f.k)
	for i := range places {
		places[i] = (a + uint64(i)*b) % f.m // two hashes make as many as we need
	}
	return places
}

func (f *Bloom) Add(key string) {
	for _, p := range f.places(key) {
		f.bits[p>>3] |= 1 << (p & 7)
	}
}

func (f *Bloom) Has(key string) bool {
	for _, p := range f.places(key) {
		if f.bits[p>>3]>>(p&7)&1 == 0 {
			return false
		}
	}
	return true
}

// Full is the share of the bits that are on.
func (f *Bloom) Full() float64 {
	on := 0
	for _, b := range f.bits {
		on += bits.OnesCount8(b)
	}
	return float64(on) / float64(f.m)
}

func user(i int) string     { return fmt.Sprintf("user%d@example.com", i) }
func stranger(i int) string { return fmt.Sprintf("stranger%d@example.com", i) }

func main() {
	const n = 20_000
	for _, limit := range []float64{0.1, 0.01, 0.001} {
		f := NewBloom(n, limit)
		for i := range n {
			f.Add(user(i))
		}
		forgotten, wrong := 0, 0
		for i := range n {
			if !f.Has(user(i)) {
				forgotten++
			}
			if f.Has(stranger(i)) {
				wrong++
			}
		}
		fmt.Printf("wanted %5.1f%%: %4.1f bits a key, %2d hashes, %4.1f KB, %.0f%% full, forgotten %d, false alarms %.2f%%\n",
			100*limit, float64(f.m)/n, f.k, float64(len(f.bits))/1000, 100*f.Full(), forgotten, 100*float64(wrong)/n)
	}

	f := NewBloom(n, 0.01) // the same filter, and far more keys than planned
	for i := 1; i <= 4*n; i++ {
		f.Add(user(i))
		if i%n == 0 {
			wrong := 0
			for s := range 5000 {
				if f.Has(stranger(s)) {
					wrong++
				}
			}
			fmt.Printf("%d,000 keys in a filter for 20,000: false alarms %.1f%%\n", i/1000, 100*float64(wrong)/5000)
		}
	}
}
