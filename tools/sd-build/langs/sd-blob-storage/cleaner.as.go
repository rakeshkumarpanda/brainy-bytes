//== starter
type Row struct {
	State string
	Time  int
}

func audit(rows map[string]Row, objects map[string]int, now int) [][]string {
	// your code here. Return [][]string{remove, report} and start both with []string{}, because nil is not an empty list in JSON
	return [][]string{{"?"}, {"?"}}
}
//== solution
import "slices"

type Row struct {
	State string
	Time  int
}

func audit(rows map[string]Row, objects map[string]int, now int) [][]string {
	remove, report := []string{}, []string{}
	for key, written := range objects {
		row, ok := rows[key]
		if ok && row.State == "deleted" || !ok && now-written > 24 {
			remove = append(remove, key)
		}
	}
	for key, row := range rows {
		if _, ok := objects[key]; row.State == "ready" && !ok {
			report = append(report, key)
		}
	}
	slices.Sort(remove) // a map has no order
	slices.Sort(report)
	return [][]string{remove, report}
}
//== tests
audit(map[string]Row{"a": {"ready", 0}, "b": {"ready", 0}}, map[string]int{"a": 1}, 50)
audit(map[string]Row{}, map[string]int{"x": 10, "y": 40}, 50)
audit(map[string]Row{"d": {"deleted", 45}}, map[string]int{"d": 1}, 50)
audit(map[string]Row{"w": {"waiting", 49}}, map[string]int{}, 50)
