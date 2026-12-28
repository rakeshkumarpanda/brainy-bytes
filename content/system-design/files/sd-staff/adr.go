// 8.15 Staff level design
// Program "adr" in Go, from the Brainy Bytes System Design subject.
// Run it with go run adr.go.

// Small check for a folder of decision records, to run on every change. The records are shortened to what the check needs.
package main

import "fmt"

type decision struct {
	no       int
	title    string
	status   string
	replaces int // the number of the older record, 0 if there is none
	badNews  bool
}

var records = []decision{
	{1, "Use PostgreSQL for orders", "accepted", 0, true},
	{2, "Send mails from the web server", "superseded", 0, true},
	{3, "Send mails through a queue", "accepted", 2, true},
	{4, "Keep sessions in Redis", "accepted", 0, false},
	{6, "One repository for all services", "accepted", 1, true},
}

func problems(records []decision) (found []string) {
	byNo := map[int]decision{}
	for _, r := range records {
		byNo[r.no] = r
	}
	for i := range records {
		if _, there := byNo[i+1]; !there {
			found = append(found, fmt.Sprintf("%d: the number is missing. Was a record deleted?", i+1))
		}
	}
	for _, r := range records {
		if !r.badNews {
			found = append(found, fmt.Sprintf("%d: only good consequences are listed", r.no))
		}
		if old, there := byNo[r.replaces]; there && old.status != "superseded" {
			found = append(found, fmt.Sprintf("%d replaces %d, but %d still says %s", r.no, old.no, old.no, old.status))
		}
	}
	return found
}

func main() {
	for _, line := range problems(records) {
		fmt.Println(line)
	}
	valid := 0
	for _, r := range records {
		if r.status == "accepted" {
			valid++
		}
	}
	fmt.Println(valid, "decisions claim to be valid today")
}
