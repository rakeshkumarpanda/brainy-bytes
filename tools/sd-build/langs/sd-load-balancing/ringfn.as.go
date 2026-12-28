//== starter
type Point struct {
	At     int
	Server string
}

func owner(ring []Point, position int) *string {
	// your code here. Return nil when the ring is empty, and &ring[i].Server for the point with the index i
	wrong := "?"
	return &wrong
}
//== solution
import "sort"

type Point struct {
	At     int
	Server string
}

func owner(ring []Point, position int) *string {
	if len(ring) == 0 {
		return nil
	}
	sort.Slice(ring, func(i, j int) bool { return ring[i].At < ring[j].At })
	// the first point that is equal or larger, or len(ring) if there is none
	i := sort.Search(len(ring), func(i int) bool { return ring[i].At >= position })
	return &ring[i%len(ring)].Server
}
//== tests
owner([]Point{{50, "A"}, {150, "B"}, {300, "C"}}, 60)
owner([]Point{{300, "C"}, {50, "A"}, {150, "B"}}, 150)
owner([]Point{{50, "A"}, {150, "B"}, {300, "C"}}, 310)
owner([]Point{}, 5)
