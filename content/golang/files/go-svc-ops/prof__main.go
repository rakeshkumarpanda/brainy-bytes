package main

import (
	"fmt"
	"io"
	"log"
	"net/http"
	"net/http/httptest"
	_ "net/http/pprof"
	"os"
	"regexp"
	"runtime"
	"sync"
	"sync/atomic"
	"time"

	"github.com/gin-gonic/gin"
)

const pattern = `^[A-Z]{2}[0-9]{2}(?: ?[0-9A-Z]{4}){3,7}$` // the form of an account number

var compiled = regexp.MustCompile(pattern)

func slow(c *gin.Context) {
	re := regexp.MustCompile(pattern) // compiled again for every request
	c.JSON(http.StatusOK, gin.H{"valid": re.MatchString(c.Query("iban"))})
}

func fast(c *gin.Context) {
	c.JSON(http.StatusOK, gin.H{"valid": compiled.MatchString(c.Query("iban"))})
}

// load sends requests from 8 clients for d and returns how many were answered.
func load(url string, d time.Duration) int64 {
	var n atomic.Int64
	var wg sync.WaitGroup
	client := &http.Client{Transport: &http.Transport{MaxIdleConnsPerHost: 8}}
	end := time.Now().Add(d)
	for range 8 {
		wg.Go(func() {
			for time.Now().Before(end) {
				res, err := client.Get(url)
				if err != nil {
					log.Print(err)
					return
				}
				io.Copy(io.Discard, res.Body)
				res.Body.Close()
				n.Add(1)
			}
		})
	}
	wg.Wait()
	return n.Load()
}

func main() {
	runtime.GOMAXPROCS(2)
	r := gin.New()
	r.GET("/slow", slow)
	r.GET("/fast", fast)
	api := httptest.NewServer(r)
	admin := httptest.NewServer(http.DefaultServeMux) // net/http/pprof put its pages there

	for _, name := range []string{"slow", "fast"} {
		done := make(chan int64)
		go func() { done <- load(api.URL+"/"+name+"?iban=DE89370400440532013000", 4*time.Second) }()
		time.Sleep(500 * time.Millisecond) // the load has begun

		// the same address that go tool pprof would ask
		res, err := http.Get(admin.URL + "/debug/pprof/profile?seconds=3")
		if err != nil {
			log.Fatal(err)
		}
		f, err := os.Create(name + ".prof")
		if err != nil {
			log.Fatal(err)
		}
		io.Copy(f, res.Body)
		f.Close()
		res.Body.Close()
		fmt.Printf("%s: about %d requests in each second\n", name, <-done/4)
	}
}
