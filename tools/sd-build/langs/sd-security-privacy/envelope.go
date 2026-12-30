//@note The encryption comes from the packages crypto/aes and crypto/cipher. Seal puts the result behind the slice that it gets first, so the random number stands in front of the box.
// Envelope encryption with real AES-256-GCM: a data key for each record, and a master key that stays in the safe.
package main

import (
	"bytes"
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"fmt"
	"log"
	"strings"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func random(size int) []byte {
	b := make([]byte, size)
	rand.Read(b) // it never fails, says the manual
	return b
}

func gcm(key []byte) cipher.AEAD {
	return must(cipher.NewGCM(must(aes.NewCipher(key))))
}

func lock(key, text []byte, label string) []byte {
	//@ A fresh random number for each locking. With GCM, using one twice under the same key destroys the protection.
	nonce := random(12) // never the same number twice for one key
	//@ The label is not secret, but it is sealed with the text.
	return gcm(key).Seal(nonce, nonce, text, []byte(label))
}

func unlock(key, box []byte, label string) ([]byte, error) {
	return gcm(key).Open(nil, box[:12], box[12:], []byte(label))
}

type wrapped struct {
	version int
	box     []byte
}

type opened struct{ who, what string }

// safe stands for a key service. The master keys are never given out.
type safe struct {
	masters map[int][]byte
	current int
	log     []opened
}

func (s *safe) wrap(key []byte, label string) wrapped {
	return wrapped{s.current, lock(s.masters[s.current], key, label)}
}

func (s *safe) newDataKey(label string) ([]byte, wrapped) {
	key := random(32)
	//@ The caller gets the key open for use at once, and locked for storing.
	return key, s.wrap(key, label)
}

func (s *safe) open(w wrapped, label, who string) ([]byte, error) {
	//@ Every opening is written down with the name of the caller.
	s.log = append(s.log, opened{who, label})
	return unlock(s.masters[w.version], w.box, label)
}

func (s *safe) rotate() {
	s.current++
	s.masters[s.current] = random(32)
}

func (s *safe) rewrap(w wrapped, label string) (wrapped, error) {
	//@ The small key is opened and locked again inside the safe.
	key, err := unlock(s.masters[w.version], w.box, label)
	if err != nil {
		return wrapped{}, err
	}
	return s.wrap(key, label), nil
}

type row struct {
	key wrapped
	box []byte
}

var (
	keys  = &safe{masters: map[int][]byte{1: random(32)}, current: 1}
	table = map[string]row{}
)

func save(name, text string) {
	key, w := keys.newDataKey(name) // the name ties the box to its place in the table
	table[name] = row{w, lock(key, []byte(text), name)}
}

func read(name, who string) (string, error) {
	r := table[name]
	key, err := keys.open(r.key, name, who)
	if err != nil {
		return "", err
	}
	text, err := unlock(key, r.box, name)
	return string(text), err
}

func main() {
	save("asha", "12 Lake Road, Pune")
	save("ben", "4 Hill Street, Leeds")
	fmt.Println("read by the app:   ", must(read("asha", "shop")))
	good, seen := table["asha"], "only noise"
	if bytes.Contains(good.box, []byte("Lake")) {
		seen = "the address is visible"
	}
	fmt.Printf("seen by a thief:    %s (%d bytes)\n", seen, len(good.box))

	//@ Two valid boxes change places.
	table["asha"] = table["ben"] // somebody with write access swaps two rows
	if text, err := read("asha", "shop"); err != nil {
		fmt.Println("after a swap:       refused, the box does not belong to this row")
	} else {
		fmt.Println("after a swap:      ", text)
	}
	table["asha"] = good

	for i := range 1000 {
		save(fmt.Sprint("customer ", i), strings.Repeat("x", 5000))
	}
	before := map[string][]byte{}
	for name, r := range table {
		before[name] = r.box
	}
	keys.rotate()
	for name, r := range table {
		//@ Only the small keys pass through the safe. The data is not touched.
		table[name] = row{must(keys.rewrap(r.key, name)), r.box}
	}
	//@ If anything still needed the old master key, it would now be lost.
	delete(keys.masters, 1) // the old master key is gone
	changed := false
	for name, r := range table {
		changed = changed || !bytes.Equal(before[name], r.box)
	}
	fmt.Println("new master key:    ", len(table), "small keys wrapped again, data changed:", changed)
	fmt.Println("still readable:    ", must(read("ben", "support desk")))
	fmt.Printf("who opened what:    %q\n", keys.log)
}
