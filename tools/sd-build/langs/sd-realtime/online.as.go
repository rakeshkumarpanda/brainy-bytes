//== starter
type sign struct {
	second         int
	person, device string
}

type count [2]any // the person and the number of devices, for example count{"asha", 2}

func online(signs []sign, now, patience int) []count {
	result := []count{} // an empty slice and not nil, so the result is [] when nobody is online
	// your code here
	return append(result, count{"?", 0})
}
//== solution
import (
	"maps"
	"slices"
)

type sign struct {
	second         int
	person, device string
}

type count [2]any // the person and the number of devices, for example count{"asha", 2}

type device struct{ person, name string }

func online(signs []sign, now, patience int) []count {
	last := map[device]int{}
	for _, s := range signs {
		if s.second <= now {
			key := device{s.person, s.device}
			last[key] = max(last[key], s.second)
		}
	}
	devices := map[string]int{}
	for key, second := range last {
		if now-second < patience {
			devices[key.person]++
		}
	}
	result := []count{} // an empty slice and not nil, so the result is [] when nobody is online
	for _, person := range slices.Sorted(maps.Keys(devices)) {
		result = append(result, count{person, devices[person]})
	}
	return result
}
//== tests
online([]sign{{0, "asha", "phone"}, {5, "asha", "laptop"}, {5, "ben", "phone"}}, 10, 25)
online([]sign{{0, "asha", "phone"}, {20, "asha", "laptop"}, {5, "ben", "phone"}}, 30, 25)
online([]sign{{20, "ben", "phone"}, {0, "ben", "phone"}}, 30, 25)
online([]sign{{50, "ben", "phone"}}, 30, 25)
online([]sign{}, 30, 25)
