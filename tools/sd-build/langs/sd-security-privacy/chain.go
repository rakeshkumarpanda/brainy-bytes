//@note The hash and the signature come from the packages crypto/sha256 and crypto/ed25519.
// The live system accepts an image only with a signed note that names exactly this image, this source and our build server.
package main

import (
	"bytes"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"log"
)

func must[T any](value T, err error) T {
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func finger(data []byte) string {
	return fmt.Sprintf("%x", sha256.Sum256(data))
}

func newKeys() (public ed25519.PublicKey, private ed25519.PrivateKey) {
	public, private, err := ed25519.GenerateKey(nil) // nil stands for the secure random source
	if err != nil {
		log.Fatal(err)
	}
	return public, private
}

var (
	// written when we last read this library
	//@ The lock file: the content that we have once looked at.
	lock = map[string]string{"tea-lib 2.1": finger([]byte("def brew(): return 'tea'"))}
	// the live system knows trusted, and only the build server has buildKey
	//@ In real life this key lives in a key service, and nobody can read it, not even the build.
	trusted, buildKey = newKeys()
)

type note struct {
	Image      string `json:"image"`
	Repository string `json:"repository"`
	Branch     string `json:"branch"`
	Builder    string `json:"builder"`
}

type delivery struct{ image, note, signature []byte }

func build(source string, libraries map[string]string, key ed25519.PrivateKey) (delivery, error) {
	image := []byte(source)
	//@ Before anything is built, the ingredients are compared.
	for name, content := range libraries {
		if lock[name] != finger([]byte(content)) {
			return delivery{}, fmt.Errorf("library %s has another fingerprint than the list", name)
		}
		image = append(image, "\n"+content...)
	}
	//@ What was built, from which source, by whom.
	text, err := json.Marshal(note{finger(image), "tea-shop", "main", "build-server"})
	if err != nil {
		return delivery{}, err
	}
	return delivery{image, text, ed25519.Sign(key, text)}, nil
}

func admit(d delivery) string {
	//@ First: is the note itself genuine.
	if !ed25519.Verify(trusted, d.note, d.signature) {
		return "refused: the note was not signed by our build server"
	}
	var says note
	if err := json.Unmarshal(d.note, &says); err != nil {
		return "refused: the note cannot be read"
	}
	//@ Then: does it belong to exactly this image.
	if says.Image != finger(d.image) {
		return "refused: the note belongs to another image"
	}
	//@ Last: do we want programs from this source.
	if says.Repository != "tea-shop" || says.Branch != "main" {
		return "refused: built from another source"
	}
	return "started"
}

func main() {
	library := map[string]string{"tea-lib 2.1": "def brew(): return 'tea'"}
	ours := must(build("print(brew())", library, buildKey))
	fmt.Println("our image:              ", admit(ours))
	changed := append(bytes.Clone(ours.image), "\nprint('hello')"...)
	fmt.Println("changed in the registry:", admit(delivery{changed, ours.note, ours.signature}))
	_, laptop := newKeys()
	fmt.Println("built on a laptop:      ", admit(must(build("print(brew())", library, laptop))))
	//@ The changed note no longer fits the signature.
	edited := bytes.ReplaceAll(ours.note, []byte(finger(ours.image)), []byte(finger(changed)))
	fmt.Println("note edited by hand:    ", admit(delivery{changed, edited, ours.signature}))
	replaced := map[string]string{"tea-lib 2.1": "def brew(): return 'tea with a surprise'"}
	if _, err := build("print(brew())", replaced, buildKey); err != nil {
		fmt.Println("library replaced:        build stopped,", err)
	}
}
