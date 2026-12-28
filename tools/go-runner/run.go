package main

import (
	"bytes"
	"context"
	"embed"
	"encoding/json"
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"reflect"
	"regexp"
	"sort"
	"strings"
	"sync"
	"time"
	"unsafe"

	"github.com/traefik/yaegi/interp"

	"gorunner/sym"
)

//go:embed gen/*.txt
var genFS embed.FS

type outPart struct {
	S string `json:"s"`
	E bool   `json:"e"`
}

type frameOut struct {
	Fn   string      `json:"fn"`
	Line int         `json:"line"`
	Vars [][3]string `json:"vars"`
}

type step struct {
	Line  int        `json:"line"`
	Ev    string     `json:"ev"`
	Out   int        `json:"out"`
	Stack []frameOut `json:"stack"`
	Msg   string     `json:"msg,omitempty"`
	G     int        `json:"g,omitempty"`
}

type result struct {
	Out     []outPart `json:"out"`
	Trace   []step    `json:"trace"`
	Error   *errInfo  `json:"error"`
	Compile *errInfo  `json:"compile"`
	Notes   []string  `json:"notes"`
	Stopped string    `json:"stopped,omitempty"`
	Exit    int       `json:"exit"`
}

type errInfo struct {
	Line int    `json:"line"`
	Msg  string `json:"msg"`
}

// collector gathers output from stdout and stderr in the order it was written.
type collector struct {
	mu    sync.Mutex
	parts []outPart
	n     int
	limit bool
}

func (c *collector) add(s string, e bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if sym.Exited {
		return
	}
	if c.n > 200000 {
		c.limit = true
		return
	}
	c.n += len(s)
	if k := len(c.parts); k > 0 && c.parts[k-1].E == e {
		c.parts[k-1].S += s
	} else {
		c.parts = append(c.parts, outPart{s, e})
	}
}

func (c *collector) size() int { c.mu.Lock(); defer c.mu.Unlock(); return c.n }

type wr struct {
	c *collector
	e bool
}

func (w wr) Write(p []byte) (int, error) { w.c.add(string(p), w.e); return len(p), nil }

var lineRe = regexp.MustCompile(`^(?:[^:]*:)?(\d+):(\d+): (.*)$`)

func extraSources(I *interp.Interpreter) error {
	files, _ := genFS.ReadDir("gen")
	for _, f := range files {
		b, err := genFS.ReadFile("gen/" + f.Name())
		if err != nil {
			return err
		}
		if _, err := I.Compile(string(b)); err != nil {
			return fmt.Errorf("%s: %v", f.Name(), err)
		}
	}
	return nil
}

func show(v reflect.Value, depth int) string {
	v = unwrap(v)
	if !v.IsValid() {
		return "nil"
	}
	defer func() { recover() }()
	var s string
	switch v.Kind() {
	case reflect.String:
		s = fmt.Sprintf("%q", v.String())
	case reflect.Func:
		if v.IsNil() {
			return "nil"
		}
		return "func"
	case reflect.Chan:
		if v.IsNil() {
			return "nil"
		}
		return fmt.Sprintf("chan (%d/%d)", v.Len(), v.Cap())
	case reflect.Ptr:
		if v.IsNil() {
			return "nil"
		}
		if depth > 0 {
			return "&{...}"
		}
		return "&" + show(v.Elem(), depth+1)
	case reflect.Interface:
		if v.IsNil() {
			return "nil"
		}
		return show(v.Elem(), depth)
	case reflect.Slice:
		if v.IsNil() {
			return "[] (nil)"
		}
		fallthrough
	case reflect.Array:
		if v.Kind() == reflect.Slice || v.Kind() == reflect.Array {
			if v.Type().Elem().Kind() == reflect.String {
				parts := []string{}
				for i := 0; i < v.Len() && i < 12; i++ {
					parts = append(parts, fmt.Sprintf("%q", v.Index(i).String()))
				}
				if v.Len() > 12 {
					parts = append(parts, "...")
				}
				s = "[" + strings.Join(parts, " ") + "]"
			} else {
				s = fmt.Sprintf("%v", v.Interface())
			}
		}
	default:
		if v.CanInterface() {
			s = fmt.Sprintf("%+v", v.Interface())
		} else {
			s = v.String()
		}
	}
	if len(s) > 90 {
		s = s[:87] + "..."
	}
	return s
}

var hiddenVar = regexp.MustCompile(`^(_|.*\.|#.*)$`)

// userInfo lists what the learner's own code declares: function names, type parameter names and,
// per name, the first line where a variable of that name is declared.
type userInfo struct {
	funcs   map[string]bool
	tparams map[string]bool
	decl    map[string]int
	fnLine  map[int]bool
}

func scanUser(code string) userInfo {
	u := userInfo{map[string]bool{}, map[string]bool{}, map[string]int{}, map[int]bool{}}
	fset := token.NewFileSet()
	f, err := parser.ParseFile(fset, "main.go", code, 0)
	if err != nil {
		return u
	}
	note := func(id *ast.Ident, line int) {
		if id == nil || id.Name == "_" {
			return
		}
		if old, ok := u.decl[id.Name]; !ok || line < old {
			u.decl[id.Name] = line
		}
	}
	fields := func(fl *ast.FieldList, line int) {
		if fl == nil {
			return
		}
		for _, fd := range fl.List {
			for _, n := range fd.Names {
				note(n, line)
			}
		}
	}
	ast.Inspect(f, func(n ast.Node) bool {
		switch x := n.(type) {
		case *ast.FuncDecl:
			u.funcs[x.Name.Name] = true
			line := fset.Position(x.Pos()).Line
			u.fnLine[line] = true
			fields(x.Recv, line)
			fields(x.Type.Params, line)
			fields(x.Type.Results, line)
			if x.Type.TypeParams != nil {
				for _, fd := range x.Type.TypeParams.List {
					for _, n := range fd.Names {
						u.tparams[n.Name] = true
					}
				}
			}
		case *ast.TypeSpec:
			if x.TypeParams != nil {
				for _, fd := range x.TypeParams.List {
					for _, n := range fd.Names {
						u.tparams[n.Name] = true
					}
				}
			}
		case *ast.FuncLit:
			line := fset.Position(x.Pos()).Line
			fields(x.Type.Params, line)
			fields(x.Type.Results, line)
		case *ast.AssignStmt:
			if x.Tok == token.DEFINE {
				for _, l := range x.Lhs {
					if id, ok := l.(*ast.Ident); ok {
						note(id, fset.Position(id.Pos()).Line)
					}
				}
			}
		case *ast.ValueSpec:
			for _, id := range x.Names {
				note(id, fset.Position(id.Pos()).Line)
			}
		case *ast.RangeStmt:
			if x.Tok == token.DEFINE {
				if id, ok := x.Key.(*ast.Ident); ok {
					note(id, fset.Position(id.Pos()).Line)
				}
				if id, ok := x.Value.(*ast.Ident); ok {
					note(id, fset.Position(id.Pos()).Line)
				}
			}
		}
		return true
	})
	return u
}

// unwrap turns the interpreter's own interface box into the value it holds.
func unwrap(v reflect.Value) reflect.Value {
	for i := 0; i < 4 && v.IsValid() && v.Kind() == reflect.Struct; i++ {
		t := v.Type()
		if t.NumField() != 2 || t.Field(0).Name != "node" || t.Field(1).Name != "value" {
			return v
		}
		tmp := reflect.New(t).Elem()
		tmp.Set(v)
		f := tmp.Field(1)
		inner := reflect.NewAt(f.Type(), unsafe.Pointer(f.UnsafeAddr())).Elem()
		rv, ok := inner.Interface().(reflect.Value)
		if !ok {
			return v
		}
		v = rv
	}
	return v
}

var dbgLog = false

// runGo runs a program once. When Run all stops with an error, it runs again quietly with line tracking to find the
// line, and it adds the text Go itself prints for a panic or a non zero exit.
func runGo(code, stdin string, trace bool, maxSteps int, timeout time.Duration) result {
	res := runOnce(code, stdin, trace, maxSteps, timeout)
	if res.Error != nil && res.Error.Line == 0 && !trace && res.Stopped == "" {
		again := runOnce(code, stdin, true, 50000, timeout)
		if again.Error != nil {
			res.Error.Line = again.Error.Line
		}
	}
	if res.Error != nil && strings.HasPrefix(res.Error.Msg, "exit status ") {
		tail := res.Error.Msg + "\n"
		res.Error = nil
		if k := len(res.Out); k > 0 && res.Out[k-1].E {
			res.Out[k-1].S += tail
		} else {
			res.Out = append(res.Out, outPart{tail, true})
		}
		if n := len(res.Trace); n > 0 && res.Trace[n-1].Ev == "error" {
			res.Trace[n-1].Ev = "end"
			res.Trace[n-1].Msg = ""
		}
	}
	if res.Error != nil {
		tail := res.Error.Msg + "\n"
		if strings.HasPrefix(res.Error.Msg, "panic: ") {
			tail = res.Error.Msg + "\n\ngoroutine 1 [running]:\nmain.main()\n"
			if res.Error.Line > 0 {
				tail += fmt.Sprintf("\tmain.go:%d\n", res.Error.Line)
			}
			tail += "exit status 2\n"
		}
		if k := len(res.Out); k > 0 && res.Out[k-1].E {
			res.Out[k-1].S += tail
		} else {
			res.Out = append(res.Out, outPart{tail, true})
		}
	}
	return res
}

// addBuiltins gives a program the builtins max and min of Go 1.21, which yaegi does not have: it adds two generic functions
// below the program, so the line numbers stay the same. yaegi takes the type from the first argument, so in max(0, x)
// the number trades places with x.
func addBuiltins(code string) string {
	fset := token.NewFileSet()
	f, err := parser.ParseFile(fset, "main.go", code, 0)
	if err != nil {
		return code
	}
	own := map[string]bool{}
	type swap struct{ a, b, c, d int }
	var swaps []swap
	used := map[string]bool{}
	var literal func(e ast.Expr) bool
	literal = func(e ast.Expr) bool {
		switch x := e.(type) {
		case *ast.BasicLit:
			return true
		case *ast.UnaryExpr:
			return literal(x.X)
		case *ast.ParenExpr:
			return literal(x.X)
		case *ast.BinaryExpr:
			return literal(x.X) && literal(x.Y)
		}
		return false
	}
	at := func(p token.Pos) int { return fset.Position(p).Offset }
	ast.Inspect(f, func(n ast.Node) bool {
		switch x := n.(type) {
		case *ast.FuncDecl:
			if x.Recv == nil {
				own[x.Name.Name] = true
			}
		case *ast.CallExpr:
			id, ok := x.Fun.(*ast.Ident)
			if !ok || (id.Name != "max" && id.Name != "min") || id.Obj != nil || len(x.Args) == 0 {
				return true
			}
			used[id.Name] = true
			if literal(x.Args[0]) {
				for _, y := range x.Args[1:] {
					if !literal(y) {
						swaps = append(swaps, swap{at(x.Args[0].Pos()), at(x.Args[0].End()), at(y.Pos()), at(y.End())})
						break
					}
				}
			}
		}
		return true
	})
	if own["max"] || own["min"] || len(used) == 0 {
		return code
	}
	// the last place first, so the earlier places keep their numbers. A max inside another max is skipped by the check
	sort.Slice(swaps, func(i, j int) bool { return swaps[i].a > swaps[j].a })
	low := len(code)
	for _, s := range swaps {
		if s.d > low {
			continue
		}
		code = code[:s.a] + code[s.c:s.d] + code[s.b:s.c] + code[s.a:s.b] + code[s.d:]
		low = s.a
	}
	types := "int | int8 | int16 | int32 | int64 | uint | uint8 | uint16 | uint32 | uint64 | uintptr | float32 | float64 | string"
	for _, name := range []string{"max", "min"} {
		if used[name] {
			op := map[string]string{"max": ">", "min": "<"}[name]
			code += "\nfunc " + name + "[T " + types + "](a T, rest ...T) T {\n\tfor _, b := range rest {\n\t\tif b " + op + " a {\n\t\t\ta = b\n\t\t}\n\t}\n\treturn a\n}\n"
		}
	}
	return code
}

func runOnce(code, stdin string, trace bool, maxSteps int, timeout time.Duration) (res result) {
	res.Out = []outPart{}
	res.Notes = []string{}
	col := &collector{}
	sym.Exited = false
	interp.BBStopping.Store(false)
	os.Setenv("YAEGI_SPECIAL_STDIO", "1")
	I := interp.New(interp.Options{
		Stdin:  strings.NewReader(stdin),
		Stdout: wr{col, false},
		Stderr: wr{col, true},
		Args:   []string{"main"},
	})
	if err := I.Use(sym.Symbols); err != nil {
		res.Compile = &errInfo{0, err.Error()}
		return
	}
	if err := extraSources(I); err != nil {
		res.Compile = &errInfo{0, err.Error()}
		return
	}
	defer func() {
		if r := recover(); r != nil {
			res.Error = &errInfo{0, fmt.Sprint(r)}
		}
		res.Out = tidyOut(col.parts, &res)
		if res.Out == nil {
			res.Out = []outPart{}
		}
		if col.limit {
			res.Stopped = "The program printed more than 200000 characters, so the playground stopped it. A loop may be printing forever"
		}
	}()
	prog, err := I.Compile(addBuiltins(code))
	if err != nil {
		msg := err.Error()
		line := 0
		first := strings.SplitN(msg, "\n", 2)[0]
		if m := lineRe.FindStringSubmatch(first); m != nil {
			fmt.Sscan(m[1], &line)
			msg = m[3]
		}
		res.Compile = &errInfo{line, msg}
		return
	}
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()

	if !trace {
		done := make(chan struct{})
		go func() {
			defer close(done)
			defer func() {
				if r := recover(); r != nil {
					res.Error = &errInfo{0, fmt.Sprint(r)}
					res.Exit = 2
				}
			}()
			_, err := I.ExecuteWithContext(ctx, prog)
			if err != nil {
				res.Error = runErr(err)
				res.Exit = exitOf(err)
			}
		}()
		select {
		case <-done:
		case <-ctx.Done():
			<-time.After(50 * time.Millisecond)
			res.Stopped = "The program ran for a very long time, so the playground stopped it. Check for a loop whose condition never becomes false, or a goroutine that waits forever"
		}
		return
	}

	user := scanUser(code)
	var mu sync.Mutex
	steps := []step{}
	last := map[int]string{}
	lastCol := map[int]int{}
	evCount := 0
	lastSig := ""
	stopped := false
	var dbg *interp.Debugger
	finished := make(chan struct{})
	var once sync.Once
	record := func(e *interp.DebugEvent, g int) (stop bool) {
		mu.Lock()
		defer mu.Unlock()
		defer func() {
			if r := recover(); r != nil {
				stop = false
			}
		}()
		evCount++
		if evCount > 300*maxSteps && !stopped {
			stopped = true
			interp.BBStopping.Store(true)
			dbg.Terminate()
			return false
		}
		frames := e.Frames(0, e.FrameDepth())
		var st []frameOut
		line, col0 := 0, 0
		for i, f := range frames {
			if f.Program() != prog {
				if i == 0 {
					break
				}
				continue
			}
			name := f.Name()
			if name == "<init>" {
				continue
			}
			if name != "<anonymous>" && name != "<closure>" && !user.funcs[name] {
				if i == 0 {
					break
				}
				continue
			}
			if name == "<anonymous>" || name == "<closure>" {
				name = "func literal"
			}
			pos := f.Position()
			if i == 0 {
				line = pos.Line
				col0 = pos.Column
			}
			fo := frameOut{Fn: name, Line: pos.Line, Vars: [][3]string{}}
			if i == 0 {
				seen := map[string]bool{}
				for _, sc := range f.Scopes() {
					for _, v := range sc.Variables() {
						if hiddenVar.MatchString(v.Name) || seen[v.Name] || user.tparams[v.Name] {
							continue
						}
						if d, ok := user.decl[v.Name]; ok && d > pos.Line {
							continue
						}
						seen[v.Name] = true
						fo.Vars = append(fo.Vars, [3]string{v.Name, show(v.Value, 0), ""})
					}
				}
				sort.Slice(fo.Vars, func(a, b int) bool { return fo.Vars[a][0] < fo.Vars[b][0] })
			}
			st = append(st, fo)
		}
		if line > 0 && len(st) > 0 && user.fnLine[line] && len(st[0].Vars) == 0 && len(steps) > 0 {
			return false
		}
		if line > 0 && len(st) > 0 {
			key := fmt.Sprint(line, len(st), st[0].Fn)
			if last[g] != key || col0 == lastCol[g] {
				last[g] = key
				lastCol[g] = col0
				s := step{Line: line, Ev: "line", Out: col.size(), Stack: st}
				if g > 1 {
					s.G = g
				}
				sig := fmt.Sprint(s.Line, s.Out, s.Stack)
				if sig != lastSig {
					lastSig = sig
					steps = append(steps, s)
				}
			}
			if len(steps) >= maxSteps && !stopped {
				stopped = true
				interp.BBStopping.Store(true)
			dbg.Terminate()
				return false
			}
		}
		return false
	}
	events := func(e *interp.DebugEvent) {
		if dbgLog {
			println("raw", e.Reason())
		}
		switch e.Reason() {
		case interp.DebugTerminate:
			once.Do(func() { close(finished) })
			return
		case interp.DebugEnterGoRoutine, interp.DebugExitGoRoutine:
			return
		}
		g := e.GoRoutine()
		if dbgLog {
			println("ev", e.Reason(), g)
		}
		record(e, g)
	}
	dbg = I.Debug(ctx, prog, events, &interp.DebugOptions{GoRoutineStartAt1: true})
	dbg.RecordOnly = true
	dbg.Step(1, interp.DebugEntry)
	select {
	case <-finished:
	case <-ctx.Done():
		stopped = true
		interp.BBStopping.Store(true)
		go dbg.Terminate()
	}
	_, err = dbg.Wait()
	mu.Lock()
	defer mu.Unlock()
	if stopped {
		if len(steps) >= maxSteps {
			res.Stopped = fmt.Sprintf("Step by step shows the first %d steps. Use Run all to run the whole program", maxSteps)
		} else {
			res.Stopped = "The program ran for a very long time, so the playground stopped it. Check for a loop whose condition never becomes false, or a goroutine that waits forever"
		}
	} else if err != nil {
		res.Error = runErr(err)
		res.Exit = exitOf(err)
		if len(steps) > 0 {
			s := steps[len(steps)-1]
			res.Error.Line = s.Line
			steps = append(steps, step{Line: s.Line, Ev: "error", Out: col.size(), Stack: s.Stack, Msg: res.Error.Msg})
		}
	} else if len(steps) > 0 {
		s := steps[len(steps)-1]
		steps = append(steps, step{Line: s.Line, Ev: "end", Out: col.size(), Stack: s.Stack})
	}
	res.Trace = steps
	return
}

var exitRe = regexp.MustCompile(`os\.Exit\((\d+)\)`)

func exitOf(err error) int {
	if m := exitRe.FindStringSubmatch(err.Error()); m != nil {
		n := 0
		fmt.Sscan(m[1], &n)
		return n
	}
	return 2
}

func runErr(err error) *errInfo {
	if m := exitRe.FindStringSubmatch(err.Error()); m != nil {
		return &errInfo{0, "exit status " + m[1]}
	}
	if p, ok := err.(interp.Panic); ok {
		msg := fmt.Sprint(p.Value)
		if er, ok := p.Value.(error); ok {
			msg = er.Error()
		}
		return &errInfo{0, "panic: " + goMsg(msg)}
	}
	msg := err.Error()
	line := 0
	if m := lineRe.FindStringSubmatch(strings.SplitN(msg, "\n", 2)[0]); m != nil {
		fmt.Sscan(m[1], &line)
		msg = m[3]
	}
	return &errInfo{line, msg}
}

var yPanic = regexp.MustCompile(`(?m)^(\d+):\d+: panic: [^\n]*\n?`)

// tidyOut removes the interpreter's own panic location lines and keeps the line number for the error.
func tidyOut(parts []outPart, res *result) []outPart {
	out := []outPart{}
	for _, p := range parts {
		if p.E {
			p.S = yPanic.ReplaceAllString(p.S, "")
			if p.S == "" {
				continue
			}
		}
		out = append(out, p)
	}
	return out
}

var goMsgs = []struct {
	re *regexp.Regexp
	to string
}{
	{regexp.MustCompile(`reflect: slice index out of range|index out of range.*`), "runtime error: index out of range"},
	{regexp.MustCompile(`reflect: string index out of range`), "runtime error: index out of range"},
	{regexp.MustCompile(`^(runtime error: )?assignment to entry in nil map`), "assignment to entry in nil map"},
	{regexp.MustCompile(`^(runtime error: )?invalid memory address or nil pointer dereference`), "runtime error: invalid memory address or nil pointer dereference"},
	{regexp.MustCompile(`^(runtime error: )?integer divide by zero`), "runtime error: integer divide by zero"},
	{regexp.MustCompile(`slice bounds out of range.*`), "runtime error: slice bounds out of range"},
}

func goMsg(m string) string {
	for _, g := range goMsgs {
		if g.re.MatchString(m) {
			return g.to
		}
	}
	return m
}

func toJSON(r result) string {
	var b bytes.Buffer
	enc := json.NewEncoder(&b)
	enc.SetEscapeHTML(false)
	enc.Encode(r)
	return b.String()
}
