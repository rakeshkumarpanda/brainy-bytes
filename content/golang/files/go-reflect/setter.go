package main

import (
	"fmt"
	"reflect"
	"strconv"
)

type Config struct {
	Port    int
	Host    string
	Debug   bool
	Workers int
}

func (c Config) Addr() string { return c.Host + ":" + strconv.Itoa(c.Port) }

// load fills any struct from text settings, the way env and flag libraries do
func load(dst any, settings map[string]string) error {
	v := reflect.ValueOf(dst)
	if v.Kind() != reflect.Pointer || v.Elem().Kind() != reflect.Struct {
		return fmt.Errorf("need a pointer to a struct, got %v", v.Type())
	}
	s := v.Elem()
	for f, fv := range s.Fields() {
		text, ok := settings[f.Name]
		if !ok {
			continue
		}
		switch fv.Kind() {
		case reflect.String:
			fv.SetString(text)
		case reflect.Int:
			n, err := strconv.Atoi(text)
			if err != nil {
				return fmt.Errorf("%s: %q is not a number", f.Name, text)
			}
			fv.SetInt(int64(n))
		case reflect.Bool:
			fv.SetBool(text == "true")
		}
	}
	return nil
}

func main() {
	var c Config
	err := load(&c, map[string]string{"Port": "8080", "Host": "localhost", "Debug": "true"})
	fmt.Printf("%+v %v\n", c, err)

	fmt.Println(load(c, nil))
	fmt.Println(load(&c, map[string]string{"Workers": "four"}))

	v := reflect.ValueOf(c)
	fmt.Println(v.Field(0).CanSet(), reflect.ValueOf(&c).Elem().Field(0).CanSet())

	m := v.MethodByName("Addr")
	out := m.Call(nil)
	fmt.Println(out[0])

	defer func() { fmt.Println("recovered:", recover()) }()
	v.Field(0).SetInt(9090)
}
