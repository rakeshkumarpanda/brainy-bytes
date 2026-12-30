//== starter
// noCopy is the age when there is no copy.
const noCopy = -1

func decide(age, soft, hard int, lockFree, dbOk bool) string {
	// your code here
	return ""
}
//== solution
// noCopy is the age when there is no copy.
const noCopy = -1

func decide(age, soft, hard int, lockFree, dbOk bool) string {
	switch {
	case age != noCopy && age < soft:
		return "fresh"
	case age != noCopy && age < hard && lockFree && dbOk:
		return "old and renew"
	case age != noCopy && age < hard:
		return "old"
	case !dbOk:
		return "error"
	case lockFree:
		return "build"
	default:
		return "wait"
	}
}
//== tests
decide(10, 60, 600, true, true)
decide(90, 60, 600, true, true)
decide(90, 60, 600, true, false)
decide(noCopy, 60, 600, false, true)
decide(700, 60, 600, true, false)
decide(600, 60, 600, true, true)
