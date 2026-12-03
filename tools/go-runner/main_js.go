//go:build js

package main

import (
	"syscall/js"
	"time"
)

// goRun(code, stdin, trace, maxSteps, timeoutMs) returns a Promise that resolves to the result as JSON text.
func main() {
	js.Global().Set("goRun", js.FuncOf(func(this js.Value, a []js.Value) any {
		code, stdin, trace := a[0].String(), a[1].String(), a[2].Bool()
		maxSteps, ms := 3000, 30000
		if len(a) > 3 && a[3].Type() == js.TypeNumber {
			maxSteps = a[3].Int()
		}
		if len(a) > 4 && a[4].Type() == js.TypeNumber {
			ms = a[4].Int()
		}
		var resolve js.Value
		p := js.Global().Get("Promise").New(js.FuncOf(func(this js.Value, r []js.Value) any { resolve = r[0]; return nil }))
		go func() {
			out := toJSON(runGo(code, stdin, trace, maxSteps, time.Duration(ms)*time.Millisecond))
			resolve.Invoke(out)
		}()
		return p
	}))
	js.Global().Call("postGoReady")
	select {}
}
