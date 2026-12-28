//== starter
type cell [2]int

func cells(x, y, r, size int) []cell {
	// your code here
	return []cell{{x / size, y / size}}
}
//== solution
type cell [2]int

func cells(x, y, r, size int) []cell {
	left, right := max(0, x-r)/size, (x+r)/size
	low, high := max(0, y-r)/size, (y+r)/size
	out := []cell{}
	for i := left; i <= right; i++ {
		for j := low; j <= high; j++ {
			out = append(out, cell{i, j})
		}
	}
	return out
}
//== tests
cells(49, 45, 15, 25)
cells(12, 12, 5, 25)
len(cells(49, 45, 25, 10))
cells(2, 2, 5, 25)
