//== starter
type Table struct {
	Name            string
	Rows, Dead, Age int
	Scale           float64 // 0 means that nothing was set, then take 0.2
}

func inDanger(tables []Table, oldestTxMinutes int) []string {
	// your code here
	return nil
}
//== solution
type Table struct {
	Name            string
	Rows, Dead, Age int
	Scale           float64 // 0 means that nothing was set, then take 0.2
}

func inDanger(tables []Table, oldestTxMinutes int) []string {
	out := []string{}
	dirty := false
	for _, t := range tables {
		scale := t.Scale
		if scale == 0 {
			scale = 0.2
		}
		due := float64(t.Dead) > 50+scale*float64(t.Rows)
		bloated := t.Dead > t.Rows
		dirty = dirty || due || bloated
		if due {
			out = append(out, t.Name+": vacuum due")
		}
		if bloated {
			out = append(out, t.Name+": bloated")
		}
		if t.Age > 500_000_000 {
			out = append(out, t.Name+": freeze now")
		}
	}
	if dirty && oldestTxMinutes > 30 {
		out = append(out, "close the old transaction first")
	}
	return out
}
//== tests
inDanger([]Table{{Name: "a", Rows: 1000, Dead: 250, Age: 5}}, 0)
inDanger([]Table{{Name: "a", Rows: 1000, Dead: 251, Age: 5}}, 0)
inDanger([]Table{{Name: "a", Rows: 10, Dead: 40, Age: 5}}, 90)
inDanger([]Table{{Name: "big", Rows: 1_000_000, Dead: 20_000, Age: 600_000_000, Scale: 0.01}}, 5)
inDanger([]Table{{Name: "x", Rows: 100, Dead: 0, Age: 500_000_001}}, 90)
