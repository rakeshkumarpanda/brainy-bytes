//@note In Go the names of a JSON object stand in the tags of a struct. If the program reads into the same struct, nothing is lost, because the types say what to expect. Here it reads into the type any, as a program does that does not know the data.
//@varies Without a type, Go reads every number as a float64, so the id is wrong after one round, and the names come back in the order of the alphabet. Raw bytes give no error. Go writes them as base64, a text that only fits if the reader expects it.
// JSON looks harmless. Four small surprises, and what each format weighs.
package main

import (
	"encoding/binary"
	"encoding/json"
	"fmt"
	"log"
	"math"
)

type order struct {
	ID    int64    `json:"id"`
	Price float64  `json:"price"`
	Tags  []string `json:"tags"`
	Seven string   `json:"7"` // a name in JSON is always a text
}

type reading struct {
	Sensor  int32   `json:"sensor"`
	At      int32   `json:"at"`
	Celsius float32 `json:"celsius"`
}

func toJSON(value any) string {
	text, err := json.Marshal(value)
	if err != nil {
		log.Fatal(err)
	}
	return string(text)
}

func fromJSON(text string) map[string]any {
	var value map[string]any
	if err := json.Unmarshal([]byte(text), &value); err != nil {
		log.Fatal(err)
	}
	return value
}

func main() {
	text := toJSON(order{9007199254740993, 0.1, []string{"new", "gift"}, "seven"})
	fmt.Println(text)
	again := toJSON(fromJSON(text))
	fmt.Println("same again?", again == text, "->", again)

	// JavaScript keeps every number as a 64 bit float, and so does Go when it does not know the type.
	browser := fromJSON(text)
	fmt.Printf("a browser reads the id as %.0f\n", browser["id"])
	fmt.Println("sent as text it is safe:", fromJSON(`{"id": "9007199254740993"}`)["id"])

	fmt.Println("bytes:", toJSON(map[string][]byte{"photo": []byte("\x89PNG")}))

	r := reading{1201, 1766620800, 21.5}
	var packed []byte // two whole numbers and a float, 4 bytes each
	packed = binary.LittleEndian.AppendUint32(packed, uint32(r.Sensor))
	packed = binary.LittleEndian.AppendUint32(packed, uint32(r.At))
	packed = binary.LittleEndian.AppendUint32(packed, math.Float32bits(r.Celsius))
	fmt.Printf("%d bytes as JSON, %d bytes packed: % x\n", len(toJSON(r)), len(packed), packed)
}
