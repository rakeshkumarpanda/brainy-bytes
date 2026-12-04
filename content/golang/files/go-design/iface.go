package main

import (
	"errors"
	"fmt"
)

type Saver interface {
	Save(name string) error
}

type Signup struct {
	store Saver
}

func NewSignup(s Saver) *Signup {
	return &Signup{store: s}
}

func (s *Signup) Register(name string) error {
	if name == "" {
		return errors.New("name is required")
	}
	return s.store.Save(name)
}

type fakeStore struct {
	saved []string
}

func (f *fakeStore) Save(name string) error {
	f.saved = append(f.saved, name)
	return nil
}

func main() {
	fake := &fakeStore{}
	svc := NewSignup(fake)
	fmt.Println(svc.Register("Asha"))
	fmt.Println(svc.Register(""))
	fmt.Println(fake.saved)
}
