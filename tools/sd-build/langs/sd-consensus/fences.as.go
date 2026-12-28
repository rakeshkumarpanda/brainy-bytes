//== starter
type Storage struct {
	// your fields here
}

func (s *Storage) Write(file string, token int, text string) string {
	// your code here
	return "ok"
}

// Read returns the text, or nil if there is none. A text for the answer needs its address, for example &text.
func (s *Storage) Read(file string, token int) *string {
	// your code here
	return nil
}

type call struct {
	name, file string // name is "write" or "read"
	token      int
	text       string
}

func play(calls []call) []*string {
	s := &Storage{}
	var answers []*string
	for _, c := range calls {
		if c.name == "write" {
			answer := s.Write(c.file, c.token, c.text)
			answers = append(answers, &answer)
		} else {
			answers = append(answers, s.Read(c.file, c.token))
		}
	}
	return answers
}
//== solution
type Storage struct {
	text    map[string]string
	highest map[string]int
}

func (s *Storage) seen(file string, token int) bool {
	if s.text == nil { // the first call makes the two maps
		s.text, s.highest = map[string]string{}, map[string]int{}
	}
	if token < s.highest[file] {
		return false
	}
	s.highest[file] = token
	return true
}

func (s *Storage) Write(file string, token int, text string) string {
	if !s.seen(file, token) {
		return "too old"
	}
	s.text[file] = text
	return "ok"
}

// Read returns the text, or nil if there is none. A text for the answer needs its address, for example &text.
func (s *Storage) Read(file string, token int) *string {
	if !s.seen(file, token) {
		answer := "too old"
		return &answer
	}
	text, ok := s.text[file]
	if !ok {
		return nil
	}
	return &text
}

type call struct {
	name, file string // name is "write" or "read"
	token      int
	text       string
}

func play(calls []call) []*string {
	s := &Storage{}
	var answers []*string
	for _, c := range calls {
		if c.name == "write" {
			answer := s.Write(c.file, c.token, c.text)
			answers = append(answers, &answer)
		} else {
			answers = append(answers, s.Read(c.file, c.token))
		}
	}
	return answers
}
//== tests
play([]call{{"write", "a", 33, "x"}, {"write", "a", 34, "y"}, {"write", "a", 33, "z"}, {"read", "a", 34, ""}})
play([]call{{"write", "a", 33, "x"}, {"read", "a", 34, ""}, {"write", "a", 33, "late"}})
play([]call{{"write", "a", 34, "x"}, {"write", "b", 33, "y"}})
play([]call{{"write", "a", 34, "x"}, {"write", "a", 34, "y"}, {"read", "a", 33, ""}})
play([]call{{"read", "c", 5, ""}, {"write", "c", 4, "x"}, {"write", "c", 5, "y"}})
