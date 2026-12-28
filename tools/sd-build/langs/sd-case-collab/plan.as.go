//== starter
type files map[string]int // file name -> version. A file that does not exist gives 0

// plan returns texts such as "a: download", because a map of Go has no order.
// Begin with the files of the laptop and go on with the files that only the server has.
func plan(agreed, laptop, server files) []string {
	// your code here
	return []string{"?"}
}
//== solution
type files map[string]int // file name -> version. A file that does not exist gives 0

func action(agreed, laptop, server int) string {
	switch {
	case laptop == server:
		return ""
	case laptop == agreed && server == 0:
		return "delete here"
	case laptop == agreed:
		return "download"
	case server == agreed && laptop == 0:
		return "delete there"
	case server == agreed:
		return "upload"
	case laptop == 0:
		return "download"
	case server == 0:
		return "upload"
	}
	return "keep both"
}

// plan returns texts such as "a: download", because a map of Go has no order.
// It begins with the files of the laptop and goes on with the files that only the server has.
// A file that is only in agreed is gone on both sides and needs nothing.
func plan(agreed, laptop, server files) []string {
	out := []string{}
	add := func(name string) {
		if todo := action(agreed[name], laptop[name], server[name]); todo != "" {
			out = append(out, name+": "+todo)
		}
	}
	for name := range laptop {
		add(name)
	}
	for name := range server {
		if laptop[name] == 0 {
			add(name)
		}
	}
	return out
}
//== tests
plan(files{"a": 1}, files{"a": 1}, files{"a": 2})
plan(files{"a": 1, "b": 1}, files{"a": 1}, files{"b": 1})
plan(files{}, files{"n": 1}, files{"m": 1})
plan(files{"p": 1}, files{"p": 2}, files{"p": 3})
plan(files{"p": 1, "q": 1}, files{"p": 2}, files{"q": 2})
plan(files{"s": 1}, files{"s": 5}, files{"s": 5})
