//== starter
// The three lists of the result.
type Blast struct {
	Down []string `json:"down"`
	Part []string `json:"part"`
	Fine []string `json:"fine"`
}

func blast(hands map[string][]int, bad string) Blast {
	// your code here
	return Blast{}
}
//== solution
import "sort"

// The three lists of the result.
type Blast struct {
	Down []string `json:"down"`
	Part []string `json:"part"`
	Fine []string `json:"fine"`
}

func blast(hands map[string][]int, bad string) Blast {
	dead := map[int]bool{}
	for _, server := range hands[bad] {
		dead[server] = true
	}
	out := Blast{[]string{}, []string{}, []string{}} // empty lists, not nil
	for name, hand := range hands {
		lost := 0
		for _, server := range hand {
			if dead[server] {
				lost++
			}
		}
		switch {
		case name == bad:
			continue
		case lost == 0:
			out.Fine = append(out.Fine, name)
		case lost == len(hand):
			out.Down = append(out.Down, name)
		default:
			out.Part = append(out.Part, name)
		}
	}
	sort.Strings(out.Down)
	sort.Strings(out.Part)
	sort.Strings(out.Fine)
	return out
}
//== tests
blast(map[string][]int{"a": {1, 4}, "b": {1, 2}, "c": {4, 1}, "d": {5, 6}}, "a")
blast(map[string][]int{"a": {1, 2}, "b": {1, 2}, "c": {3, 4}, "d": {3, 4}}, "c")
blast(map[string][]int{"a": {1}}, "a")
