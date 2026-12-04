# Under the hood 2.2: security. Checked against the Go security best practices page (go.dev/doc/security/best-practices:
# govulncheck, fuzzing, the race detector, vet), crypto/rand (Text added in Go 1.24), crypto/subtle
# ConstantTimeCompare, crypto/hmac Equal, golang.org/x/crypto/bcrypt, html/template contextual escaping, os.Root
# added in Go 1.24 for directory limited file access, os/exec (no shell is used), the Go 1.24 notes (FIPS 140-3
# module, X25519MLKEM768 post quantum key exchange on by default in crypto/tls), the Go 1.26 notes (crypto/hpke,
# more hybrid post quantum TLS key exchanges, heap base randomisation) and OWASP guidance. Runs are real Go 1.27.4.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, gomodule, gofile, task, sh

chapter('go-security')
K = Kit()

K.lesson('why', 'Go and security', f'''
{talk('Go removes whole families of bugs by design. Memory is managed, array access is bounds checked, and strings cannot overflow a buffer, which are the mistakes behind many famous attacks on C programs. But a safe language does not make a safe app. You still have to protect passwords, compare secrets carefully, escape user text in web pages, use placeholders in SQL, limit file paths, and keep dependencies patched. This chapter is about defending your own programs.')}
{table(['Risk', 'Go defence'], [
    ['Buffer overflows', 'Bounds checks and managed memory by the language'],
    ['SQL injection', 'Placeholders in database/sql'],
    ['Cross site scripting', '<code>html/template</code> escapes by context'],
    ['Weak randomness', '<code>crypto/rand</code>, never <code>math/rand</code> for secrets'],
    ['Leaked passwords', 'bcrypt or argon2 hashing, never plain or fast hashes'],
    ['Timing attacks', '<code>crypto/subtle.ConstantTimeCompare</code>, <code>hmac.Equal</code>'],
    ['Path traversal', '<code>os.Root</code> (Go 1.24) keeps file access inside one folder'],
    ['Command injection', '<code>os/exec</code> runs programs without a shell'],
    ['Vulnerable dependencies', '<code>govulncheck</code> in CI']])}
''', kw=['security', 'secure coding', 'OWASP', 'memory safety', 'govulncheck'])

K.lesson('secrets', 'Random tokens, HMAC and constant time compares', f'''
{talk('A password reset link needs a token nobody can guess, so it must come from crypto slash rand, which reads secure randomness from the operating system. math slash rand is for games and simulations only. When you check a token or a signature, do not use double equals: it stops at the first different byte, and a patient attacker can measure that time to guess the secret byte by byte. The animation shows the leak and the fix.')}
{viz('gotiming')}
{gorun('hmac', """
package main

import (
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"crypto/subtle"
	"encoding/hex"
	"fmt"
)

func sign(key []byte, msg string) string {
	m := hmac.New(sha256.New, key)
	m.Write([]byte(msg))
	return hex.EncodeToString(m.Sum(nil))
}

func main() {
	key := []byte("server-side-secret-key")
	sig := sign(key, "user=42&role=reader")
	fmt.Println("signature:", sig[:16], "...")

	ok := hmac.Equal([]byte(sig), []byte(sign(key, "user=42&role=reader")))
	forged := hmac.Equal([]byte(sig), []byte(sign(key, "user=42&role=admin")))
	fmt.Println("genuine:", ok, "forged:", forged)

	fmt.Println(subtle.ConstantTimeCompare([]byte("k3y9"), []byte("k3y9")))

	token := rand.Text()
	fmt.Println("token length:", len(token))
}
""", {12: 'HMAC signs a message with a secret key.',
      19: 'The key stays on the server.',
      20: 'Sign the cookie or URL data.',
      23: 'Compare in constant time.',
      24: 'Changing the role breaks the signature.',
      27: 'ConstantTimeCompare returns 1 for equal.',
      29: 'Go 1.24: rand.Text gives a secure random token.'}, title='Signing data and checking it safely')}
''', kw=['crypto/rand', 'rand.Text', 'HMAC', 'hmac.Equal', 'ConstantTimeCompare', 'timing attack'])

K.lesson('passwords', 'Storing passwords', f'''
{talk('Never store passwords as plain text, and never with a fast hash like SHA 256. If the database leaks, attackers can try billions of fast hashes per second. Password hashing functions like bcrypt are slow on purpose and add a random salt, so two users with the same password get different hashes. The cost value sets how slow it is, and you can raise it as computers get faster.')}
{gomodule('bcrypt', {'go.mod': """
module example.com/auth

go 1.27

require golang.org/x/crypto v0.59.0
""", 'main.go': """
package main

import (
	"fmt"
	"strings"

	"golang.org/x/crypto/bcrypt"
)

func main() {
	pw := []byte("correct horse battery staple")
	h1, _ := bcrypt.GenerateFromPassword(pw, bcrypt.DefaultCost)
	h2, _ := bcrypt.GenerateFromPassword(pw, bcrypt.DefaultCost)

	fmt.Println("starts with:", string(h1[:7]), "length:", len(h1))
	fmt.Println("same password, different hashes:", string(h1) != string(h2))
	fmt.Println("right password:", bcrypt.CompareHashAndPassword(h1, pw) == nil)
	err := bcrypt.CompareHashAndPassword(h1, []byte("wrong"))
	fmt.Println("wrong password:", strings.Contains(err.Error(), "not the hash"))
	fmt.Println("default cost:", bcrypt.DefaultCost)
}
"""}, notes={'main.go': {12: 'Hash with a random salt and a cost factor.',
                         15: 'The hash records the algorithm and cost: $2a$10$.',
                         16: 'Salts make every hash different.',
                         17: 'Compare checks a login attempt.'}},
    title='bcrypt hashes and checks passwords (real run)')}
''', kw=['password hashing', 'bcrypt', 'salt', 'cost', 'argon2'])

K.lesson('web', 'Safe web pages and safe files', f'''
{talk('If a user writes a comment containing a script tag and your page shows it as is, the script runs in every visitor browser. That is cross site scripting. Go html slash template understands HTML and escapes data based on where it appears, inside text, an attribute or a URL, so the script is shown as harmless text. For files, a name like dot dot slash dot dot slash etc slash passwd can climb out of your upload folder. os dot Root, added in Go 1.24, opens files only inside one folder and refuses any path that escapes it.')}
{gorun('xss', """
package main

import (
	"html/template"
	"os"
	tt "text/template"
)

func main() {
	comment := `<script>alert("hacked")</script>`
	page := `<p>{{.}}</p>` + "\\n"

	unsafe := tt.Must(tt.New("t").Parse(page))
	unsafe.Execute(os.Stdout, comment)

	safe := template.Must(template.New("h").Parse(page))
	safe.Execute(os.Stdout, comment)
}
""", {10: 'Text a visitor typed into a comment box.',
      13: 'text/template does not know about HTML.',
      14: 'So the script would run in the browser.',
      16: 'html/template escapes by context.',
      17: 'The same text is now shown, not run.'}, title='text/template versus html/template')}
{gorun('root', """
package main

import (
	"fmt"
	"os"
	"path/filepath"
)

func main() {
	dir, _ := os.MkdirTemp("", "uploads")
	defer os.RemoveAll(dir)
	os.WriteFile(filepath.Join(dir, "cat.png"), []byte("image"), 0o644)

	root, err := os.OpenRoot(dir)
	if err != nil {
		fmt.Println(err)
		return
	}
	defer root.Close()

	for _, name := range []string{"cat.png", "../../etc/passwd", "/etc/passwd"} {
		f, err := root.Open(name)
		if err != nil {
			fmt.Printf("%-18s refused: %v\\n", name, err)
			continue
		}
		f.Close()
		fmt.Printf("%-18s opened\\n", name)
	}
}
""", {14: 'Go 1.24: every file operation stays inside dir.',
      21: 'Names come from users, so treat them as hostile.',
      22: 'Paths that climb out or are absolute are refused.'}, title='os.Root stops path traversal')}
''', kw=['XSS', 'html/template', 'path traversal', 'os.Root', 'Go 1.24', 'escaping'])

K.lesson('supply', 'Dependencies, TLS and a checklist', f'''
{talk('Most code in a program comes from modules you import, so their bugs are your bugs. go dot sum pins the exact content of every module and the checksum database at sum dot golang dot org makes sure everyone gets the same code. govulncheck tells you when a function you call has a known vulnerability. crypto slash tls has safe defaults, and since Go 1.24 it uses a post quantum hybrid key exchange by default, so recorded traffic stays protected even against future quantum computers.')}
{steps('A Go security checklist', ['Run govulncheck ./... in CI and update modules quickly.', 'Run gosec or golangci-lint with security linters.', 'Use placeholders for SQL and html/template for HTML.', 'Hash passwords with bcrypt or argon2.', 'Use crypto/rand for tokens and ConstantTimeCompare or hmac.Equal for checks.', 'Use os.Root or careful path checks for user file names.', 'Set HTTP server timeouts and body size limits.', 'Keep secrets in environment variables or a secret manager, never in Git.', 'Fuzz parsers and run tests with -race.'])}
{sh(['$ go install golang.org/x/vuln/cmd/govulncheck@latest',
     '$ govulncheck ./...',
     '$ go list -m all            # every module in the build',
     '$ go mod verify             # check modules match go.sum'], 'Checking dependencies')}
''', kw=['supply chain', 'go.sum', 'checksum database', 'govulncheck', 'TLS', 'post quantum', 'checklist'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Know the common risks: injection, XSS, weak passwords, leaked secrets.</p>',
        '<p>Use placeholders, html/template, bcrypt, crypto/rand and timeouts by habit.</p>',
        '<p>HMAC signing, constant time checks, os.Root, govulncheck and gosec in CI.</p>',
        '<p>Threat modelling, TLS and mTLS setups, FIPS 140-3 mode, secure release pipelines with signed builds.</p>')}
{grow('Avoid the classic bugs.', 'Defend by habit.', 'Design secure systems.')}
{task('cmp', 'e', 'Use a constant time check', '<p>Change <code>check</code> to use <code>subtle.ConstantTimeCompare</code>. It must print <code>true false</code>.</p>', """
package main

import (
	"crypto/subtle"
	"fmt"
)

func check(got, want string) bool {
	_ = subtle.ConstantTimeCompare
	return false
}

func main() {
	fmt.Println(check("s3cret", "s3cret"), check("guess", "s3cret"))
}
""", """
package main

import (
	"crypto/subtle"
	"fmt"
)

func check(got, want string) bool {
	return subtle.ConstantTimeCompare([]byte(got), []byte(want)) == 1
}

func main() {
	fmt.Println(check("s3cret", "s3cret"), check("guess", "s3cret"))
}
""", 'true false\n', 'Convert both to []byte and compare the result with 1.')}
''', kw=['beginner', 'expert', 'constant time task'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Go</b> removes memory bugs, but app level security is still your job.',
    '<b>Secrets</b>: crypto/rand (rand.Text), HMAC signing, hmac.Equal and ConstantTimeCompare.',
    '<b>Passwords</b>: bcrypt or argon2 with salts and a cost, never plain or SHA hashes.',
    '<b>Web and files</b>: html/template escapes, placeholders for SQL, os.Root against path traversal.',
    '<b>Supply chain</b>: go.sum, govulncheck, gosec, quick updates. TLS defaults include post quantum keys.'],
    'Under the hood 3.1: interviews and careers.')}
''', kw=['summary'])

K.quiz('e', 'Which package makes secure random tokens?', ['math/rand', 'crypto/rand', 'time', 'os'], 1, 'crypto/rand.', 'math/rand is predictable.')
K.quiz('e', 'Which template escapes HTML safely?', ['text/template', 'html/template', 'fmt', 'strings'], 1, 'html/template.', 'Escapes by context.')
K.quiz('e', 'How should passwords be stored?', ['Plain text', 'bcrypt or argon2 hashes', 'SHA-256', 'Base64'], 1, 'Slow hashes with salt.', 'Never reversible.')
K.quiz('e', 'Which tool reports vulnerable dependencies you call?', ['gofmt', 'govulncheck', 'pprof', 'dlv'], 1, 'govulncheck.', 'golang.org/x/vuln.')
K.quiz('m', 'Why not compare tokens with ==?', ['Slow', 'It can leak timing information', 'It fails on Unicode', 'It panics'], 1, 'Timing.', 'Use hmac.Equal or ConstantTimeCompare.')
K.quiz('m', 'What does a salt do?', ['Speeds hashing', 'Makes the same password hash differently for each user', 'Encrypts', 'Compresses'], 1, 'Uniqueness.', 'Stops precomputed tables.')
K.quiz('m', 'Which Go 1.24 feature blocks ../ escapes?', ['filepath.Clean', 'os.Root', 'io/fs', 'os.Chdir'], 1, 'os.Root.', 'Directory limited access.')
K.quiz('m', 'Does os/exec.Command run through a shell?', ['Yes', 'No, it starts the program directly', 'Only on Linux', 'Only with sudo'], 1, 'No shell.', 'So <code>;</code> and <code>|</code> are just text.')
K.quiz('h', 'What does go.sum protect against?', ['Slow builds', 'Silently changed module contents', 'Typos', 'Races'], 1, 'Integrity.', 'Plus the checksum database.')
K.quiz('h', 'Which TLS key exchange did Go 1.24 enable by default?', ['RSA only', 'X25519MLKEM768, a post quantum hybrid', 'DES', 'None'], 1, 'Post quantum.', 'Go 1.26 added more hybrids.')
K.quiz('x', 'Interview: how would you design a password reset token?', ['math/rand number', 'crypto/rand token, store only its hash with an expiry, compare in constant time, single use', 'User ID in the URL', 'Email the password'], 1, 'Layers.', 'Short lived and single use.')

K.calc('e', 'The timing demo: secret k3y9, guess k3a0. Steps for the early exit compare?', '3', 'Stops at the first difference.', ['k matches, 3 matches.', 'Byte 2 differs.', eq('3 steps')], check=3)
K.calc('e', 'Same guess with ConstantTimeCompare. Steps?', '4', 'Always the full length.', ['Every byte checked.', 'Length 4.', eq('4 steps')], check=4)
K.calc('m', 'A 4 character secret from 36 letters and digits. Guesses for brute force?', '1679616', '36^4.', ['36 &times; 36 = 1296.', '1296 &times; 1296.', eq('1,679,616')], check=1679616)
K.calc('m', 'With a timing leak, an attacker guesses one byte at a time: at most 36 tries per byte. Tries for 4 bytes?', '144', '36 &times; 4.', ['Each byte found separately.', '4 &times; 36.', eq('144 instead of 1,679,616')], check=144)
K.calc('h', 'bcrypt cost 10 means 2^10 rounds. Cost 12 is how many times slower?', '4', '2^12 / 2^10.', ['Each +1 doubles the work.', '2 &times; 2.', eq('4&times;')], check=4)
K.calc('h', 'rand.Text returns 26 base32 characters, 5 bits each. Bits of randomness?', '130', '26 &times; 5.', ['Base32 holds 5 bits per character.', '26 &times; 5.', eq('130 bits')], check=130)

K.must('Randomness', 'crypto/rand for anything secret. rand.Text() (Go 1.24) for tokens. Never math/rand for secrets.')
K.must('Comparing', 'hmac.Equal and subtle.ConstantTimeCompare(a, b) == 1 for tokens and signatures.')
K.must('Passwords', 'bcrypt.GenerateFromPassword and CompareHashAndPassword (or argon2). Salts and cost built in.')
K.must('Input', 'SQL placeholders, html/template, os.Root for user paths, os/exec without a shell, body size limits.')
K.must('Supply chain', 'go.sum, go mod verify, govulncheck ./..., gosec. Secrets in env or a secret manager.')

T = K.topic(
    slug='go-security', topic='go-security', step=(2, 'Writing great Go', 'go-p2', 'Design, security and careers.', 'Expert'),
    title='Secure Go programming', short='Security', badge='2.2', minutes=45,
    lead='Defend your Go programs: secure random tokens, HMAC signatures and constant time checks, bcrypt password storage, html/template and os.Root against injection and path traversal, and dependency scanning with govulncheck.',
    desc='Go security best practices, crypto/rand rand.Text, HMAC hmac.Equal, subtle.ConstantTimeCompare timing attack, bcrypt password hashing salt cost, html/template XSS, os.Root path traversal Go 1.24, os/exec, go.sum, govulncheck, gosec, TLS post quantum',
    summary='Tokens, signatures, passwords, safe templates and files, and dependency scanning.',
    keywords=['security', 'bcrypt', 'HMAC', 'os.Root', 'govulncheck'],
    recap='<p>Use crypto/rand, compare in constant time, hash passwords slowly, escape and confine user input, and scan dependencies.</p>',
    added='2026-12-04')
