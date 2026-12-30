//== starter
type key struct {
	channel string
	bucket  int
}

// both puts the two results of newest into one list, so that the tests can print them.
func both(messages []int, asked int) []any { return []any{messages, asked} }

func newest(partitions map[key][]int, channel string, bucket, n int) ([]int, int) {
	// your code here
	return nil, 0
}
//== solution
type key struct {
	channel string
	bucket  int
}

// both puts the two results of newest into one list, so that the tests can print them.
func both(messages []int, asked int) []any { return []any{messages, asked} }

func newest(partitions map[key][]int, channel string, bucket, n int) ([]int, int) {
	found := []int{}
	asked := 0
	for ; bucket >= 0 && len(found) < n; bucket-- {
		rows := partitions[key{channel, bucket}] // nil when the partition does not exist
		asked++
		for i := len(rows) - 1; i >= 0 && len(found) < n; i-- {
			found = append(found, rows[i])
		}
	}
	return found, asked
}
//== tests
both(newest(map[key][]int{{"a", 2}: {21, 22}, {"a", 1}: {11, 12, 13}}, "a", 2, 3))
both(newest(map[key][]int{{"a", 2}: {21, 22, 23}}, "a", 2, 2))
both(newest(map[key][]int{{"a", 0}: {1}}, "a", 3, 5))
both(newest(map[key][]int{{"b", 1}: {5}}, "a", 1, 1))
