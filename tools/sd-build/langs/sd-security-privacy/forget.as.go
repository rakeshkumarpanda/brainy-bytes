//== starter
type place struct {
	name                 string
	canChange, encrypted bool
}

type action [2]string // the name of the place and what is done there

func plan(places []place, keyBackupDays int) (actions []action, days int) {
	// your code here
	return nil, -1
}

// both puts the two results into one list, so that a test can compare them.
func both(actions []action, days int) []any { return []any{actions, days} }
//== solution
type place struct {
	name                 string
	canChange, encrypted bool
}

type action [2]string // the name of the place and what is done there

func plan(places []place, keyBackupDays int) (actions []action, days int) {
	actions = []action{}
	for _, p := range places {
		what := "wait"
		if p.canChange {
			what = "delete"
		} else if p.encrypted {
			what = "shred"
			days = keyBackupDays
		}
		actions = append(actions, action{p.name, what})
	}
	return actions, days
}

// both puts the two results into one list, so that a test can compare them.
func both(actions []action, days int) []any { return []any{actions, days} }
//== tests
both(plan([]place{{"database", true, true}, {"event log", false, true}, {"search", true, false}, {"old archive", false, false}}, 7))
both(plan([]place{{"database", true, false}}, 7))
both(plan(nil, 7))
both(plan([]place{{"backup", false, true}}, 0))
