//== starter
// both puts the two results of line into one list, so that the tests can print them.
func both(chance bool, minutes int) []any { return []any{chance, minutes} }

func line(tickets, basket, share float64, number, perMinute int) (chance bool, minutes int) {
	// your code here
	return true, 0
}
//== solution
import "math"

// both puts the two results of line into one list, so that the tests can print them.
func both(chance bool, minutes int) []any { return []any{chance, minutes} }

func line(tickets, basket, share float64, number, perMinute int) (chance bool, minutes int) {
	last := tickets / basket / share
	if float64(number) > last {
		return false, 0
	}
	return true, int(math.Ceil(float64(number) / float64(perMinute)))
}
//== tests
both(line(60000, 2.5, 0.6, 5120, 3000))
both(line(60000, 2.5, 0.6, 40001, 3000))
both(line(100, 1, 0.5, 200, 50))
both(line(100, 1, 0.5, 201, 50))
