//== starter
type folder = map[string]string // path -> content

func decide(laptop, base, server folder) map[string]string {
	// your code here. here, ok := laptop[path] says whether the path is there
	return nil
}
//== solution
type folder = map[string]string // path -> content

func decide(laptop, base, server folder) map[string]string {
	actions := map[string]string{}
	for _, f := range []folder{laptop, base, server} {
		for path := range f {
			here, onLaptop := laptop[path]
			old, inBase := base[path]
			there, onServer := server[path]
			switch {
			case here == there && onLaptop == onServer:
				// both sides are equal, nothing to do
			case there == old && onServer == inBase: // only the laptop has changed it
				actions[path] = "delete on server"
				if onLaptop {
					actions[path] = "up"
				}
			case here == old && onLaptop == inBase: // only the server has changed it
				actions[path] = "delete on laptop"
				if onServer {
					actions[path] = "down"
				}
			case !onLaptop:
				actions[path] = "down"
			case !onServer:
				actions[path] = "up"
			default:
				actions[path] = "conflict"
			}
		}
	}
	return actions
}
//== tests
decide(folder{"a": "1"}, folder{"a": "1"}, folder{})
decide(folder{"a": "1"}, folder{}, folder{})
decide(folder{"a": "2", "b": "x"}, folder{"a": "1", "b": "x"}, folder{"a": "3", "b": "y"})
decide(folder{}, folder{"a": "1", "c": "1"}, folder{"a": "2", "c": "1"})
