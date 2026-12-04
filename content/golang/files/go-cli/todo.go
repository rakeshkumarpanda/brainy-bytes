package main

import (
	"flag"
	"fmt"
	"os"
	"strings"
)

var tasks []string

func run(args []string) int {
	if len(args) == 0 {
		fmt.Fprintln(os.Stdout, "usage: todo add|list")
		return 2
	}
	switch args[0] {
	case "add":
		fs := flag.NewFlagSet("add", flag.ContinueOnError)
		urgent := fs.Bool("urgent", false, "mark as urgent")
		if err := fs.Parse(args[1:]); err != nil {
			return 2
		}
		text := strings.Join(fs.Args(), " ")
		if *urgent {
			text = "[!] " + text
		}
		tasks = append(tasks, text)
		return 0
	case "list":
		for i, t := range tasks {
			fmt.Printf("%d. %s\n", i+1, t)
		}
		return 0
	}
	fmt.Fprintf(os.Stdout, "unknown command %q\n", args[0])
	return 1
}

func main() {
	fmt.Println(run([]string{"add", "buy", "milk"}))
	fmt.Println(run([]string{"add", "-urgent", "pay", "rent"}))
	fmt.Println(run([]string{"list"}))
	fmt.Println(run([]string{"remove"}))
}
