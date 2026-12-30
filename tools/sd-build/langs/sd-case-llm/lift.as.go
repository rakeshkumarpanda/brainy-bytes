//== starter
// Request says how many blocks the prompt and the answer need.
type Request struct{ Prompt, Answer int }

func serve(requests []Request, blocks int) []int {
	// your code here
	return []int{-1}
}
//== solution
// Request says how many blocks the prompt and the answer need.
type Request struct{ Prompt, Answer int }

func serve(requests []Request, blocks int) []int {
	ready := make([]int, len(requests))
	running := map[int]int{} // number of the request -> blocks it holds
	next, step := 0, 0
	for next < len(requests) || len(running) > 0 {
		step++
		free := blocks - len(running) // every running request takes one more block now
		for _, held := range running {
			free -= held
		}
		for next < len(requests) && requests[next].Prompt+1 <= free {
			running[next] = requests[next].Prompt
			free -= requests[next].Prompt + 1
			next++
		}
		for i := range running {
			running[i]++
			if running[i] == requests[i].Prompt+requests[i].Answer {
				ready[i] = step
				delete(running, i)
			}
		}
	}
	return ready
}
//== tests
serve([]Request{{2, 1}, {2, 2}, {2, 1}}, 6)
serve([]Request{{4, 2}, {4, 1}, {1, 1}}, 6)
serve([]Request{{1, 1}, {1, 1}, {1, 1}}, 100)
serve(nil, 5)
