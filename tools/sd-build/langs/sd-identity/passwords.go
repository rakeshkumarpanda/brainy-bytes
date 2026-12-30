//@note The package golang.org/x/crypto/argon2 computes the raw hash, so hash and verify are written out here and put the text together. In a project take github.com/alexedwards/argon2id, which has these functions.
// Passwords in Argon2id: store, check, and move an old account to the stronger form when its owner logs in.
package main

import (
	"crypto/rand"
	"crypto/sha1"
	"crypto/subtle"
	"encoding/base64"
	"encoding/hex"
	"fmt"
	"strings"
	"time"

	"golang.org/x/crypto/argon2"
)

type Costs struct {
	memory, rounds uint32
	lanes          uint8
}

//@ The smallest costs that OWASP recommends. Raise them until a login takes as long as you can afford.
var costs = Costs{19 * 1024, 2, 1} // 19 MiB, two rounds, one lane

func hash(password string, c Costs) string {
	salt := make([]byte, 16)
	rand.Read(salt) // this never fails
	result := argon2.IDKey([]byte(password), salt, c.rounds, c.memory, c.lanes, 32)
	b64 := base64.RawStdEncoding.EncodeToString
	return fmt.Sprintf("$argon2id$v=19$m=%d,t=%d,p=%d$%s$%s", c.memory, c.rounds, c.lanes, b64(salt), b64(result))
}

func parse(stored string) (c Costs, salt, result []byte, err error) {
	parts := strings.Split(stored, "$") // empty, method, version, costs, salt, result
	if len(parts) != 6 {
		return c, nil, nil, fmt.Errorf("not an entry of Argon2: %q", stored)
	}
	if _, err = fmt.Sscanf(parts[3], "m=%d,t=%d,p=%d", &c.memory, &c.rounds, &c.lanes); err != nil {
		return c, nil, nil, err
	}
	if salt, err = base64.RawStdEncoding.DecodeString(parts[4]); err != nil {
		return c, nil, nil, err
	}
	result, err = base64.RawStdEncoding.DecodeString(parts[5])
	return c, salt, result, err
}

func verify(stored, password string) bool {
	c, salt, result, err := parse(stored)
	if err != nil {
		return false
	}
	again := argon2.IDKey([]byte(password), salt, c.rounds, c.memory, c.lanes, uint32(len(result)))
	return subtle.ConstantTimeCompare(result, again) == 1
}

func needsRehash(stored string) bool {
	c, _, _, err := parse(stored)
	return err != nil || c != costs
}

func sha1Hex(text string) string {
	sum := sha1.Sum([]byte(text))
	return hex.EncodeToString(sum[:])
}

var users = map[string]string{
	"asha": "sha1$" + sha1Hex("tea-and-rain-7"), // how this company stored it in 2009
	"ben":  hash("river-stone-42", Costs{8 * 1024, 1, 1}),
}

func check(name, password string) bool {
	stored := users[name]
	var good bool
	if old, found := strings.CutPrefix(stored, "sha1$"); found {
		//@ Compares without stopping at the first difference, so the time tells nothing.
		good = subtle.ConstantTimeCompare([]byte(old), []byte(sha1Hex(password))) == 1
	} else {
		//@ Reads salt and costs from the stored text, hashes again and compares.
		good = verify(stored, password) // salt and costs stand inside the stored text
	}
	if good && needsRehash(stored) {
		//@ The only moment in which an old entry can be made stronger.
		users[name] = hash(password, costs) // now we know the password, so use the moment
		fmt.Printf("   %s: moved to the new form\n", name)
	}
	return good
}

func main() {
	fmt.Printf("the parts of a stored password: [%s]\n", strings.Join(strings.Split(hash("anything", costs), "$")[1:4], ", "))
	a, b := hash("same", costs), hash("same", costs)
	fmt.Println("the same password twice gives the same text:", a == b, "| both can be checked:", verify(a, "same"), verify(b, "same"))
	for _, login := range [][2]string{{"asha", "wrong"}, {"asha", "tea-and-rain-7"}, {"asha", "tea-and-rain-7"}, {"ben", "river-stone-42"}} {
		good := check(login[0], login[1])
		method, _, _ := strings.Cut(strings.TrimPrefix(users[login[0]], "$"), "$")
		fmt.Println(login[0], "->", good, "| stored as", method)
	}

	start := time.Now()
	for i := range 200_000 {
		sha1.Sum(fmt.Appendf(nil, "guess%d", i))
	}
	fast := time.Since(start).Seconds() / 200_000
	start = time.Now()
	for range 10 {
		hash("guess", costs)
	}
	slow := time.Since(start).Seconds() / 10
	fmt.Println("Argon2id costs at least 10,000 times as much as SHA-1 here:", slow/fast > 10_000)
	fmt.Println("and one login still takes less than half a second:", slow < 0.5)
}
