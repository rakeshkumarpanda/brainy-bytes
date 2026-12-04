package main

import (
	"fmt"
	"io"
	"os"
	"strings"
)

type Temp float64

func (t Temp) String() string {
	return fmt.Sprintf("%.1f°C", float64(t))
}

type Upper struct{ w io.Writer }

func (u Upper) Write(p []byte) (int, error) {
	return u.w.Write([]byte(strings.ToUpper(string(p))))
}

func main() {
	fmt.Println(Temp(36.6))

	r := strings.NewReader("hello from a reader\n")
	io.Copy(Upper{w: os.Stdout}, r)

	var _ io.Writer = Upper{}
}
