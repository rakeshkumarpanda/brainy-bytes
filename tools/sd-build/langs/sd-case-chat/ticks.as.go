//== starter
type mark [2]int // delivered and read

func ticks(n int, marks ...mark) string {
	// your code here
	return ""
}

func merge(old, fresh mark) mark {
	// your code here
	return old
}
//== solution
type mark [2]int // delivered and read

func ticks(n int, marks ...mark) string {
	delivered, read := true, true
	for _, m := range marks {
		delivered = delivered && m[0] >= n
		read = read && m[1] >= n
	}
	switch {
	case read:
		return "read"
	case delivered:
		return "delivered"
	default:
		return "sent"
	}
}

func merge(old, fresh mark) mark {
	return mark{max(old[0], fresh[0]), max(old[1], fresh[1])}
}
//== tests
ticks(5, mark{7, 6}, mark{5, 5})
ticks(5, mark{7, 6}, mark{5, 4})
ticks(5, mark{7, 6}, mark{4, 4})
merge(mark{5, 3}, mark{4, 4})
merge(merge(mark{0, 0}, mark{9, 9}), mark{2, 1})
