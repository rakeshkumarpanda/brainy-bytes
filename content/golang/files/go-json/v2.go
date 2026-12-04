package main

import (
	jsonv1 "encoding/json"
	"encoding/json/v2"
	"fmt"
)

type P struct {
	Name string         `json:"name"`
	Tags []string       `json:"tags"`
	M    map[string]int `json:"m"`
}

func main() {
	b1, _ := jsonv1.Marshal(P{Name: "a"})
	b2, _ := json.Marshal(P{Name: "a"})
	fmt.Println("v1:", string(b1))
	fmt.Println("v2:", string(b2))

	var x, y P
	json.Unmarshal([]byte(`{"NAME":"z"}`), &x)
	jsonv1.Unmarshal([]byte(`{"NAME":"z"}`), &y)
	fmt.Printf("v2 %q, v1 %q\n", x.Name, y.Name)

	var z P
	fmt.Println(json.Unmarshal([]byte(`{"name":"a","name":"b"}`), &z))
}
