//== starter
type token struct {
	alg    string
	sealOK bool
	iss    string
	aud    any // a string or a []string
	exp    int // 0 means that the claim is missing
	sub    string
}

func decide(t token, rules map[string]string, now int) string {
	// your code here
	return ""
}
//== solution
import "slices"

type token struct {
	alg    string
	sealOK bool
	iss    string
	aud    any // a string or a []string
	exp    int // 0 means that the claim is missing
	sub    string
}

func decide(t token, rules map[string]string, now int) string {
	method, known := rules[t.iss]
	if !known || t.iss == "me" {
		return "issuer"
	}
	if t.alg != method {
		return "method"
	}
	if !t.sealOK {
		return "seal"
	}
	audience, isList := t.aud.([]string)
	if text, isText := t.aud.(string); isText && !isList {
		audience = []string{text} // one text becomes a list
	}
	if !slices.Contains(audience, rules["me"]) {
		return "audience"
	}
	if t.exp == 0 || now >= t.exp+30 {
		return "expired"
	}
	return "ok " + t.sub
}
//== tests
decide(token{"RS256", true, "L", "orders", 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
decide(token{"none", false, "L", "orders", 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
decide(token{"RS256", true, "L", []string{"photos", "mail"}, 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
decide(token{"RS256", true, "L", "my-orders", 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
decide(token{"RS256", true, "L", []string{"orders"}, 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 129)
decide(token{"RS256", true, "L", []string{"orders"}, 0, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 5)
decide(token{"orders", true, "me", "orders", 100, "asha"}, map[string]string{"L": "RS256", "me": "orders"}, 50)
