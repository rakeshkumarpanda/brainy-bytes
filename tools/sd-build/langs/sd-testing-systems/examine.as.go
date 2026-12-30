//== starter
import (
	"fmt"
	"strings"
)

// answer is "ok", "refused" or "unknown".
type operation struct {
	key    int
	answer string
}

// examine returns the lists lost, invented and double.
func examine(history []operation, final []int) (lost, invented, double []int) {
	// your code here
	return []int{-1}, []int{-1}, []int{-1}
}

// show writes the three lists as text for the tests
func show(lost, invented, double []int) string {
	return fmt.Sprintf("{lost: %s, invented: %s, double: %s}", list(lost), list(invented), list(double))
}

func list(numbers []int) string {
	return "[" + strings.Trim(strings.Join(strings.Fields(fmt.Sprint(numbers)), ", "), "[]") + "]"
}
//== solution
import (
	"fmt"
	"sort"
	"strings"
)

// answer is "ok", "refused" or "unknown".
type operation struct {
	key    int
	answer string
}

// examine returns the lists lost, invented and double.
func examine(history []operation, final []int) (lost, invented, double []int) {
	count := map[int]int{}
	for _, key := range final {
		count[key]++
	}
	answers := map[int]string{}
	for _, op := range history {
		answers[op.key] = op.answer
		if op.answer == "ok" && count[op.key] == 0 {
			lost = append(lost, op.key)
		}
	}
	for key, times := range count {
		if answers[key] != "ok" && answers[key] != "unknown" {
			invented = append(invented, key)
		}
		if times > 1 {
			double = append(double, key)
		}
	}
	sort.Ints(lost)
	sort.Ints(invented)
	sort.Ints(double)
	return lost, invented, double
}

// show writes the three lists as text for the tests
func show(lost, invented, double []int) string {
	return fmt.Sprintf("{lost: %s, invented: %s, double: %s}", list(lost), list(invented), list(double))
}

func list(numbers []int) string {
	return "[" + strings.Trim(strings.Join(strings.Fields(fmt.Sprint(numbers)), ", "), "[]") + "]"
}
//== tests
show(examine([]operation{{1, "ok"}, {2, "unknown"}, {3, "ok"}}, []int{1, 3}))
show(examine([]operation{{1, "ok"}, {2, "unknown"}, {3, "ok"}}, []int{1, 2}))
show(examine([]operation{{1, "refused"}, {2, "ok"}}, []int{1, 2, 2, 9}))
show(examine([]operation{}, []int{}))
