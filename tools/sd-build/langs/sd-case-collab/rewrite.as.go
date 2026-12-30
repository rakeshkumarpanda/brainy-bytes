//== starter
type span [2]int // start and length. The word range belongs to the language

func rewrite(start, length, q, n int) []span {
	// your code here
	return []span{}
}
//== solution
type span [2]int // start and length. The word range belongs to the language

func rewrite(start, length, q, n int) []span {
	if q <= start {
		return []span{{start + n, length}}
	}
	if q >= start+length {
		return []span{{start, length}}
	}
	left := q - start
	return []span{{start, left}, {start + n, length - left}}
}
//== tests
rewrite(5, 3, 2, 4)
rewrite(5, 3, 8, 4)
rewrite(5, 3, 5, 1)
rewrite(5, 3, 6, 2)
rewrite(0, 10, 9, 1)
