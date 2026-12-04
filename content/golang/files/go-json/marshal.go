package main

import (
	"encoding/json"
	"fmt"
)

type User struct {
	Name     string   `json:"name"`
	Age      int      `json:"age,omitempty"`
	Email    string   `json:"email"`
	Password string   `json:"-"`
	Tags     []string `json:"tags,omitempty"`
}

func main() {
	u := User{Name: "Asha", Email: "asha@example.com", Password: "secret"}
	b, err := json.Marshal(u)
	fmt.Println(string(b), err)

	u.Age = 30
	u.Tags = []string{"admin"}
	pretty, _ := json.MarshalIndent(u, "", "  ")
	fmt.Println(string(pretty))
}
