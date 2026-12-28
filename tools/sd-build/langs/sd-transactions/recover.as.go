//== starter
const lost = "lost" // stands for a log that cannot be read

func decide(states []string, log string) string {
	// your code here
	return "wait"
}
//== solution
import "slices"

const lost = "lost" // stands for a log that cannot be read

func decide(states []string, log string) string {
	yes := log == "commit" || slices.Contains(states, "committed")
	no := log == "abort" || log == "" || slices.Contains(states, "aborted") || slices.Contains(states, "working")
	switch {
	case yes && no:
		return "broken"
	case yes:
		return "commit"
	case no:
		return "abort"
	default:
		return "wait"
	}
}
//== tests
decide([]string{"yes", "yes"}, "commit")
decide([]string{"yes", "yes"}, "")
decide([]string{"yes", "yes"}, lost)
decide([]string{"yes", "committed"}, lost)
decide([]string{"yes", "working"}, lost)
decide([]string{"yes", "aborted"}, lost)
decide([]string{"committed", "aborted"}, lost)
decide([]string{"committed", "yes"}, "")
decide([]string{"working", "yes"}, "commit")
