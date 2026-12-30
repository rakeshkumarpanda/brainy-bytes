//@varies The random numbers of Go are others than those of Python, so an average can differ by 0.1 s and the share that is too late by one or two percent. The conclusion is the same.
// Renewing early by chance. Each reader throws a die, and the closer the end, the more likely it renews.
package main

import (
	"fmt"
	"math"
	"math/rand/v2"
)

const (
	//@ The page takes half a second to build.
	delta     = 0.5
	perSecond = 100 // readers per second
)

var random = rand.New(rand.NewPCG(4, 4))

func firstRenewal(beta float64) float64 {
	t := -10.0 // seconds before the expiry at 0
	for t < 0 {
		//@ The rule of XFetch. The logarithm of a number below 1 is negative, so the clock seems to run ahead.
		if t-delta*beta*math.Log(random.Float64()) >= 0 {
			return -t
		}
		t += 1.0 / perSecond
	}
	return 0
}

func main() {
	for _, beta := range []float64{0.5, 1, 2} {
		sum, late := 0.0, 0
		for range 500 {
			early := firstRenewal(beta)
			sum += early
			//@ Too late means: the renewal began, but there was less than half a second left to finish it.
			if early < delta {
				late++
			}
		}
		fmt.Printf("beta %v: first renewal %.1f s before the end on average, too late in %.0f%% of the cases\n",
			beta, sum/500, 100*float64(late)/500)
	}
}
