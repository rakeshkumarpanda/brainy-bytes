package main

import (
	"testing"
	"testing/synctest"
	"time"
)

type session struct{ until time.Time }

func newSession(d time.Duration) session { return session{time.Now().Add(d)} }
func (s session) valid() bool            { return time.Now().Before(s.until) }

func TestSessionEnds(t *testing.T) {
	synctest.Test(t, func(t *testing.T) {
		start := time.Now()
		s := newSession(15 * time.Minute)
		time.Sleep(14 * time.Minute)
		if !s.valid() {
			t.Error("ended too early")
		}
		time.Sleep(time.Minute)
		if s.valid() {
			t.Error("still valid after 15 minutes")
		}
		t.Log("time that passed for this test:", time.Since(start))
	})
}
