//== starter
// A Hit is {score, page}.
type Hit [2]int

// after is nil for the first page.
func nextPage(shards [][]Hit, size int, after *Hit) []Hit {
	// your code here. Begin with sent := []Hit{}, because nil is not an empty list in JSON
	return []Hit{{0, 0}}
}
//== solution
import "sort"

// A Hit is {score, page}.
type Hit [2]int

// before says whether a stands in front of b.
func before(a, b Hit) bool {
	if a[0] != b[0] {
		return a[0] > b[0]
	}
	return a[1] < b[1]
}

// after is nil for the first page.
func nextPage(shards [][]Hit, size int, after *Hit) []Hit {
	sent := []Hit{}
	for _, hits := range shards {
		taken := 0
		for _, hit := range hits {
			if taken < size && (after == nil || before(*after, hit)) {
				sent = append(sent, hit)
				taken++
			}
		}
	}
	sort.Slice(sent, func(i, j int) bool { return before(sent[i], sent[j]) })
	return sent[:min(size, len(sent))]
}
//== tests
nextPage([][]Hit{{{9, 1}, {5, 4}}, {{8, 2}, {7, 3}}}, 2, nil)
nextPage([][]Hit{{{9, 1}, {5, 4}}, {{8, 2}, {7, 3}}}, 2, &Hit{8, 2})
nextPage([][]Hit{{{5, 1}, {5, 3}}, {{5, 2}, {4, 9}}}, 2, &Hit{5, 1})
nextPage([][]Hit{{}, {{1, 7}}}, 5, nil)
nextPage([][]Hit{{{3, 1}}}, 2, &Hit{3, 1})
