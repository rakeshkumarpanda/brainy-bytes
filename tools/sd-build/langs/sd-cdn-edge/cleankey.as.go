//== starter
type Param struct{ Name, Value string }

func cacheKey(path string, params []Param, language string, allowed []string) string {
	// your code here
	return ""
}
//== solution
import (
	"slices"
	"strings"
)

type Param struct{ Name, Value string }

func cacheKey(path string, params []Param, language string, allowed []string) string {
	var kept []string
	for _, p := range params {
		if slices.Contains(allowed, p.Name) {
			kept = append(kept, p.Name+"="+p.Value)
		}
	}
	slices.Sort(kept)
	query := ""
	if len(kept) > 0 {
		query = "?" + strings.Join(kept, "&")
	}
	lang := strings.ToLower(language[:2])
	if !slices.Contains([]string{"de", "fr", "en"}, lang) {
		lang = "en"
	}
	return path + query + "|" + lang
}
//== tests
cacheKey("/shoes", []Param{{"size", "42"}, {"utm", "mail"}, {"color", "red"}}, "de-AT,de", []string{"size", "color"})
cacheKey("/shoes", []Param{{"utm", "x"}}, "EN-us", []string{"size"})
cacheKey("/", []Param{}, "ja", []string{})
