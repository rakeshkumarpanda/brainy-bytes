package main

import (
	"errors"
	"fmt"
	"io/fs"
	"os"
)

func openConfig(path string) error {
	_, err := os.Open(path)
	if err != nil {
		return fmt.Errorf("open config: %w", err)
	}
	return nil
}

func start() error {
	if err := openConfig("/no/such/app.yaml"); err != nil {
		return fmt.Errorf("start server: %w", err)
	}
	return nil
}

func main() {
	err := start()
	fmt.Println(err)
	fmt.Println(errors.Is(err, fs.ErrNotExist))

	var pe *fs.PathError
	if errors.As(err, &pe) {
		fmt.Println("op:", pe.Op, "path:", pe.Path)
	}
	fmt.Println(errors.Unwrap(errors.Unwrap(err)) == pe)
}
