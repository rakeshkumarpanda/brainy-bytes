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
<h3>The car with the good crumple zone</h3>
<p>A modern car protects you from a lot. The belt, the airbags, the bodywork that gives way in the right places. There are accidents that one would not have survived in the past. But the car does not stop anybody from leaving the key in it. Or from lending it to somebody who has no licence.</p>
<p>With Go it is similar. A whole class of the worst holes does not exist here. In C a program can write beyond the end of an array and in this way overwrite something that lies beside it. For decades this was the most frequent way in. In Go the program stops with a message. Memory that has been given back cannot be used once more. These are the airbags.</p>
<p>But Go cannot know that this page should only be seen by administrators. It does not know that a file name comes from a stranger. For this somebody has to think of it. This chapter is about protecting your own programs. Everything in it you should do with what belongs to you.</p>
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
<h3>The question behind each row</h3>
<p>Read down the left column. In nearly every row there is the same mistake in it. Something came from outside, and the program treated it as if it had come from inside. The text in a form became part of a command. The name of a file became a path. A comment became part of a page.</p>
<p>So draw a line around your program in your mind. Everything that comes over this line is a stranger, no matter how friendly it looks: form fields, addresses, headers, cookies, uploaded files, answers from other services. For each place where something comes over the line, ask one question. &ldquo;What if it is not what I expect?&rdquo; With this question you find more holes than with any tool.</p>
<h3>Allowed to do what</h3>
<p>One hole does not stand in any list of tools, and yet it is at the top of the statistics. The address is <code>/invoices/1041</code>. You are logged in, and it is your invoice. You type 1042. If somebody else&rsquo;s appears, then the program has checked who you are, and has forgotten to check whether this belongs to you.</p>
<p>No language and no scanner finds this, because nothing technical is wrong. So the condition belongs into the query itself, <code>WHERE id = ? AND customer_id = ?</code>. Then a stranger&rsquo;s invoice simply does not exist. And for each address write a test in which Ravi asks for something that belongs to Asha. The expected answer is 404. This one test is worth more than many an expensive tool.</p>
''', kw=['security', 'secure coding', 'OWASP', 'memory safety', 'govulncheck'])

K.lesson('secrets', 'Random tokens, HMAC and constant time compares', f'''
<h3>The number on the bicycle lock</h3>
<p>If you pick the number for your lock yourself, then it is your birthday. If you let a friend roll it with dice, then nobody can guess it. For a computer there are both of these too.</p>
<p><code>math/rand</code> produces numbers that look random. They are good for games. But they come from a calculation, and whoever knows its state also knows the next number. <code>crypto/rand</code> fetches them from the operating system, and that collects real chance, such as the tiny fluctuations between events in the machine. For everything that nobody is allowed to guess, a link for resetting a password, a session, a key, take only this one.</p>
{viz('gotiming')}
<h3>The lock that clicks</h3>
<p>There is an old trick in films. The burglar turns the dial and listens. With each correct number there is a small click. They do not have to try all 10,000 combinations then, only ten per place.</p>
<p>A normal comparison with <code>==</code> clicks. It compares from the front, and stops at the first difference. In the animation the secret is &ldquo;k3y9&rdquo; and the guess is &ldquo;k3a0&rdquo;. It takes three steps and then it says no. With &ldquo;xxxx&rdquo; it would only be one step. So the time says how far somebody was right. It is a matter of billionths of a second, but with enough attempts it can be measured.</p>
<p>Tick the box for the constant time comparison. Now it always looks at all four, even if the first one is already wrong. It always takes the same time. The lock no longer clicks. You use it by writing <code>hmac.Equal</code> or <code>subtle.ConstantTimeCompare</code> instead of <code>==</code>. More than this you do not have to do.</p>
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
<h3>A sealed letter</h3>
<p>In a cookie it says <code>user=42&amp;role=reader</code>. The user has this cookie on their own computer and can change it. What stops them from writing &ldquo;admin&rdquo; there?</p>
<p>A seal. The server calculates a signature from the text and a secret key that only it knows. It sends both along. When the cookie comes back, it calculates once more and compares. If somebody has changed a single letter, a completely different signature comes out. <code>genuine: true forged: false</code>.</p>
<p>The text itself can still be read. A seal is not an envelope. So nothing secret belongs into it. And the key must never be in the code, as it is here in the example, but comes from outside.</p>
<p>The last line: <code>rand.Text()</code> gives a token of 26 characters. There are 32 to the power of 26 possibilities, which is more than 10 to the power of 39. Nobody will guess this, and one line was enough for it.</p>
<h3>Keys have a date on them</h3>
<p>A key that is never changed is known to more and more people over the years. Somebody leaves the company, a laptop is lost, a log was too talkative. So plan from the beginning that it is changed.</p>
<p>For signatures this is easy. Have two keys, a new one and an old one. Sign with the new one, and when checking accept both. After a month throw away the old one. All the cookies that are still on the way remain valid, and nobody is logged out. If on the other hand there is only space for one, then changing it means logging everybody out at once. This is then put off until something has happened.</p>
''', kw=['crypto/rand', 'rand.Text', 'HMAC', 'hmac.Equal', 'ConstantTimeCompare', 'timing attack'])

K.lesson('passwords', 'Storing passwords', f'''
<h3>Mashed potatoes</h3>
<p>One can make mash out of potatoes. Nobody can make potatoes out of mash. But if somebody brings you a potato and claims that it was from this one that the mash was made, then you can mash it in the same way and compare.</p>
<p>Passwords are stored in this manner. Not the password, but the mash. If a customer logs in, then what they typed is mashed and compared. The site itself does not know what your password is. This is also how you recognise a bad one: if you click on &ldquo;forgotten&rdquo; and it sends you your old password, then it was lying there as a whole potato.</p>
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
<h3>Slow on purpose</h3>
<p><code>starts with: $2a$10$ length: 60</code>. This says how it was mashed: with bcrypt, at cost level 10. The two hashes from the same password are different. <code>same password, different hashes: true</code>. A little chance, the salt, is mixed in each time. If there were none, then all the people with the password &ldquo;sunshine&rdquo; would have the same hash, and whoever found out one would have all of them.</p>
<p>And now the most important thing. SHA 256 is also a mash. But it is built for speed. A single graphics card calculates billions of them per second. If somebody steals your table, then they try out all the common passwords in a few minutes. bcrypt at level 10 takes about 60 thousandths of a second. A normal person who logs in does not notice. Whoever wants to try out a billion is busy for about two years with one core. Each level more doubles the time.</p>
<p>There is a catch: bcrypt only takes 72 bytes, and with more than that Go gives you an error. For new projects argon2 is often recommended, which also uses a lot of memory and so makes graphics cards slow. Both are good. What is bad is to invent one yourself.</p>
<h3>The even better solution</h3>
<p>The best password table is none at all. If people log in with a passkey or through an account that they already have, then nothing is lying with you that could be stolen. If you do need passwords, then add a second step, and limit how often one may try. Five attempts per minute turn the slow mash into a very slow one.</p>
<h3>When the mash needs to be finer</h3>
<p>Computers become faster. Cost 10 was good years ago, in a few years 12 will be better. But you cannot convert the old hashes, since you do not know the passwords. You have to wait until the person comes by.</p>
<p>This is why the cost stands in the hash. When somebody logs in and the password is right, then for this one moment you have it in your hand. <code>bcrypt.Cost(hash)</code> tells you how it was made. If it is less than you want today, then calculate a new one quickly and store it. After half a year nearly everybody who still comes has been renewed, without anybody noticing. For all the others you can throw away the hash one day. If they do come back, then they click on &ldquo;forgotten&rdquo;.</p>
''', kw=['password hashing', 'bcrypt', 'salt', 'cost', 'argon2'])

K.lesson('web', 'Safe web pages and safe files', f'''
<h3>The notice board in the stairwell</h3>
<p>In a block of flats there is a notice board. Somebody pins up a note, &ldquo;Bicycle for sale.&rdquo; Everybody reads it. Now imagine a board which carries out everything that is written on it. Somebody writes, &ldquo;All doors open.&rdquo; You want a board that shows and does not carry out.</p>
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
<h3>The same comment twice</h3>
<p>The first line comes from <code>text/template</code>. The script tag is in the page as it was typed. The browser finds a command and carries it out, with every visitor.</p>
<p>The second comes from <code>html/template</code>. The angle brackets have become harmless code words. The browser shows precisely what somebody typed, and does nothing. One word in the import makes the difference. In the chapter on templates you saw that it chooses the right translation for each place on the page.</p>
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
<h3>The key for one floor</h3>
<p>In a hotel your key card opens your room and the pool. Not the room of somebody else, and not the office, even if you know where it is.</p>
<p>If somebody asks for a file and the name comes from outside, then two dots mean &ldquo;one floor up&rdquo;. With enough of them one leaves the folder with the pictures and arrives somewhere else completely. In the past one tried to filter this, and there was always one spelling that nobody had thought of.</p>
<p><code>os.OpenRoot(dir)</code> turns this round. You get a thing that can only do something in this one folder. <code>cat.png opened</code>. The two others: <code>path escapes from parent</code>. Even if in the folder there is a shortcut that leads outside, it does not go through it. Not because somebody checked the name, but because there is no way out.</p>
<p>Remember this pattern. It is always better to have something that can only do the right thing than to have a guard who recognises the wrong one.</p>
<h3>Better not to use the name at all</h3>
<p>If somebody uploads a picture, do not store it under the name that they gave it. Make up one of your own, with <code>rand.Text()</code>, and write the original one in the database. Then the question about the dots does not come up. And check at the beginning how large it is, and what it really is, with <code>http.DetectContentType</code>, and not what it says at the end of the name.</p>
''', kw=['XSS', 'html/template', 'path traversal', 'os.Root', 'Go 1.24', 'escaping'])

K.lesson('supply', 'Dependencies, TLS and a checklist', f'''
<h3>Where do the ingredients come from</h3>
<p>A restaurant cooks carefully. The kitchen shines. But the flour comes from a supplier, who gets it from a mill, which buys the grain from somewhere. If something is wrong with the flour, the clean kitchen does not help.</p>
<p>A Go program with 2,000 lines of its own quickly has 300,000 from other people. Each one runs with the same rights as yours.</p>
{steps('A Go security checklist', ['Run govulncheck ./... in CI and update modules quickly.', 'Run gosec or golangci-lint with security linters.', 'Use placeholders for SQL and html/template for HTML.', 'Hash passwords with bcrypt or argon2.', 'Use crypto/rand for tokens and ConstantTimeCompare or hmac.Equal for checks.', 'Use os.Root or careful path checks for user file names.', 'Set HTTP server timeouts and body size limits.', 'Keep secrets in environment variables or a secret manager, never in Git.', 'Fuzz parsers and run tests with -race.'])}
<h3>What Go does by itself</h3>
<p>In <code>go.sum</code> there is a fingerprint of each package. If tomorrow somebody gives you a different content under the same version number, then it does not match, and the build stops. There is also a public register that notes the fingerprints for everybody. So nobody can give only you something different.</p>
<p>What Go cannot see is whether the package was good in the first place. So before you add one: how many people are using it? When was the last change? How many others does it bring along? And, as on the slip on the kitchen wall: would twenty lines of your own be enough?</p>
{sh(['$ go install golang.org/x/vuln/cmd/govulncheck@latest',
     '$ govulncheck ./...',
     '$ go list -m all            # every module in the build',
     '$ go mod verify             # check modules match go.sum'], 'Checking dependencies')}
<h3>Why govulncheck rings less often</h3>
<p>Many tools report every known hole in every package that lies in your project. After the fortieth message nobody reads them any more. <code>govulncheck</code> looks at whether your program really calls the function in question. If you use a package only for reading dates and the hole is in the part for zip files, then it says so and leaves you in peace. If it reports something, then it concerns you. Then update on the same day.</p>
<p>Let it run not only with each change but also once a day. Your code does not change overnight. The list of the known holes does.</p>
''', kw=['supply chain', 'go.sum', 'checksum database', 'govulncheck', 'TLS', 'post quantum', 'checklist'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Know the common risks: injection, XSS, weak passwords, leaked secrets.</p>',
        '<p>Use placeholders, html/template, bcrypt, crypto/rand and timeouts by habit.</p>',
        '<p>HMAC signing, constant time checks, os.Root, govulncheck and gosec in CI.</p>',
        '<p>Threat modelling, TLS and mTLS setups, FIPS 140-3 mode, secure release pipelines with signed builds.</p>')}
{grow('Avoid the classic bugs.', 'Defend by habit.', 'Design secure systems.')}
<h3>What would happen if</h3>
<p>Nobody can close everything. So one asks for each part: how likely is it, and how bad would it be? A reading list in which something could be changed: a pity. The table with 40,000 customers and their addresses: very bad.</p>
<p>Then play through one evening. Somebody has got hold of the key of one of your services. What can they do with it? If the service that sends emails may also read the table with the customers, then a small hole has become a large one. If it is only allowed to send emails, then it stays small. This is called least privilege. It costs an hour when setting up, and it is what decides on the bad day whether there will be a short report or a long one.</p>
<p>And: would you notice at all? Write down who logged in, what failed, and who changed rights. Never the passwords or tokens themselves. An alarm at 1,000 failed logins per minute is written in ten minutes.</p>
<h3>A second example: the guest house of Mrs Okonjo in Calabar</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ekaette Okonjo runs a guest house with 14 rooms. The building is solid, with thick walls and new doors. &ldquo;So it is safe,&rdquo; said the man who built it. In the first month somebody walked in through the front door, said, &ldquo;I am the electrician,&rdquo; and walked out with a television. The walls had been excellent.</p>
<p>Since then she has asked one question about everything that comes through the gate. &ldquo;What if it is not what it says?&rdquo; The parcel. The electrician. The very polite gentleman who says that his wife is in room 6.</p>
<p>For the safe in the office she at first took 1960, the year of independence. Her grandson guessed it at the second attempt. Now the number was rolled with dice. In the beginning the guard at the gate had checked the password for tradesmen letter by letter, and shook his head at the first wrong one. A bored boy found out in one afternoon that he shook it later when the beginning was right. Now the guard always listens to the end, and then says yes or no.</p>
<p>Guests get a card for the breakfast. Somebody wrote &ldquo;and dinner&rdquo; on theirs. After this Mrs Okonjo put a stamp across the writing. Whoever adds something can be recognised, since the stamp does not run over it.</p>
<p>She does not keep the guests&rsquo; passports. She used to do so. Then she thought about what would happen if the cupboard were broken open. Now she compares the picture, writes down the number of the room, and gives it back. &ldquo;What I do not have nobody can steal from me.&rdquo;</p>
<p>In the hall there is a book in which guests may write. The helper, who was very obliging, once read in it, &ldquo;Please wake everybody at five,&rdquo; and did it. Since then it has been true that what is written in the book is for reading.</p>
<p>Each room key opens the room and the front door. In the past there was one key that opened everything, and each cleaner had one. When one of them was lost on the bus, 14 locks had to be changed. Now each opens only the floor on which its owner works. In March another one got lost. Two locks.</p>
<p>The gas cylinders come from a trader she has known for years. They have a seal. In spring one came whose number did not match the delivery note. She sent it back. The trader was offended. A week later he rang up and thanked her. Somebody had been exchanging cylinders in his yard.</p>
<p>On the radio they say when a type of cylinder is recalled. She does not run into the cellar each time. She has a list of which ones she really uses. &ldquo;Twice a year it is one of mine. Then I run.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Nobody is interested in my small site.&rdquo; Nobody has to be interested in it. Programs go through all the addresses in the internet and try out the same twenty things everywhere. A new server gets its first visitor of this kind after a few minutes. They do not want your data, they do not even know who you are. They want your computer for sending spam, or for calculating. This is why the simple things help so much: updates, a second step when logging in, time limits, and nothing open that does not have to be.</p>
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
<p>Draw a circle around one of your programs. Mark with an arrow everything that comes in. For each arrow write what would happen if the opposite of what you expect were to come.</p>
<p>Then answer without looking. Which random number for a password link? Why do two people with the same password have different hashes? Why is slow good here? What does a seal protect from, and from what does it not? The last one is the one with which most people hesitate. It protects from being changed, not from being read.</p>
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
