//== starter
import (
	"fmt"
	"maps"
	"strings"
)

// show writes the two results of post as text, with the accounts always in the same order.
func show(now map[string]int, refused []int) string {
	var parts []string
	for _, name := range []string{"bank", "asha", "shop", "fees"} {
		if balance, ok := now[name]; ok {
			parts = append(parts, fmt.Sprintf("%s: %d", name, balance))
		}
	}
	return fmt.Sprintf("({%s}, %v)", strings.Join(parts, ", "), refused)
}

func post(accounts map[string]int, transfers []map[string]int) (now map[string]int, refused []int) {
	// your code here
	return maps.Clone(accounts), []int{}
}
//== solution
import (
	"fmt"
	"maps"
	"strings"
)

// show writes the two results of post as text, with the accounts always in the same order.
func show(now map[string]int, refused []int) string {
	var parts []string
	for _, name := range []string{"bank", "asha", "shop", "fees"} {
		if balance, ok := now[name]; ok {
			parts = append(parts, fmt.Sprintf("%s: %d", name, balance))
		}
	}
	return fmt.Sprintf("({%s}, %v)", strings.Join(parts, ", "), refused)
}

func post(accounts map[string]int, transfers []map[string]int) (now map[string]int, refused []int) {
	now, refused = maps.Clone(accounts), []int{}
	for i, lines := range transfers {
		after, sum, below := map[string]int{}, 0, false
		for name, amount := range lines {
			after[name] = now[name] + amount
			sum += amount
			below = below || after[name] < 0 && name != "bank"
		}
		if sum != 0 || below {
			refused = append(refused, i+1)
		} else {
			maps.Copy(now, after)
		}
	}
	return now, refused
}
//== tests
show(post(map[string]int{"bank": 0, "asha": 0}, []map[string]int{{"bank": -500, "asha": 500}}))
show(post(map[string]int{"asha": 100, "shop": 0, "fees": 0}, []map[string]int{{"asha": -100, "shop": 98, "fees": 2}, {"asha": -1, "shop": 1}}))
show(post(map[string]int{"asha": 100, "shop": 0}, []map[string]int{{"asha": -50, "shop": 49}, {"asha": -60, "shop": 60}}))
