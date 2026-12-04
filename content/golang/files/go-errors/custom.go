package main

import (
	"errors"
	"fmt"
)

type FieldError struct {
	Field  string
	Reason string
}

func (e *FieldError) Error() string {
	return e.Field + ": " + e.Reason
}

func validate(name string, age int) error {
	var errs []error
	if name == "" {
		errs = append(errs, &FieldError{"name", "must not be empty"})
	}
	if age < 0 {
		errs = append(errs, &FieldError{"age", "must not be negative"})
	}
	return errors.Join(errs...)
}

func main() {
	fmt.Println(validate("Asha", 9) == nil)
	err := validate("", -1)
	fmt.Println(err)
	var fe *FieldError
	if errors.As(err, &fe) {
		fmt.Println("first bad field:", fe.Field)
	}
}
