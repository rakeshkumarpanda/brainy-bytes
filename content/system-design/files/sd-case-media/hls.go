// 8.8 Design video streaming and file sync
// Program "hls" in Go, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with go run hls.go.

// A tiny streaming service: cut a film into pieces, make three sizes, and play it over real HTTP.
package main

import (
	"cmp"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strings"
)

type size struct {
	name       string
	w, h, kbps int // width, height, kbit per second
}

var ladder = []size{{"144p", 256, 144, 100}, {"240p", 426, 240, 250}, {"360p", 640, 360, 600}}

var pieceNames = regexp.MustCompile(`(?m)^\S+\.ts$`)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func ffmpeg(args ...string) {
	cmd := exec.Command("ffmpeg", append([]string{"-loglevel", "error"}, args...)...)
	cmd.Stderr = os.Stderr
	must(cmd.Run())
}

func encode(home string) {
	film := filepath.Join(home, "upload.mp4") // 12 seconds, drawn by ffmpeg itself
	ffmpeg("-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=12", "-c:v", "libx264", "-preset", "ultrafast", film)
	main := "#EXTM3U\n"
	for _, s := range ladder {
		must(os.Mkdir(filepath.Join(home, s.name), 0o755))
		speed := fmt.Sprintf("%dk", s.kbps)
		ffmpeg("-i", film, "-vf", fmt.Sprintf("scale=%d:%d", s.w, s.h), "-c:v", "libx264", "-preset", "veryfast",
			"-b:v", speed, "-maxrate", speed, "-bufsize", speed, "-g", "48", "-keyint_min", "48", "-sc_threshold", "0",
			"-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod", filepath.Join(home, s.name, "list.m3u8"))
		main += fmt.Sprintf("#EXT-X-STREAM-INF:BANDWIDTH=%d,RESOLUTION=%dx%d\n%s/list.m3u8\n", s.kbps*1200, s.w, s.h, s.name)
	}
	must(os.WriteFile(filepath.Join(home, "film.m3u8"), []byte(main), 0o644))
}

type phone struct{ address string }

func (p phone) get(path string) []byte {
	answer, err := http.Get(p.address + "/" + path)
	must(err)
	defer answer.Body.Close()
	if answer.StatusCode != http.StatusOK {
		log.Fatal(path, ": ", answer.Status)
	}
	data, err := io.ReadAll(answer.Body)
	must(err)
	return data
}

func (p phone) play(net ...int) string { // net: kbit per second that the line gives for each piece
	speed := net[0]
	var shown []string
	for n, now := range net {
		choice := "144p"
		for _, s := range ladder {
			if float64(s.kbps)*1.2 <= float64(speed)*0.8 {
				choice = s.name
			}
		}
		p.get(fmt.Sprintf("%s/list%d.ts", choice, n)) // any size can follow any other, the cuts are at the same second
		shown = append(shown, choice)
		speed = now // measured while loading, used for the next piece
	}
	return strings.Join(shown, " ")
}

func main() {
	home, err := os.MkdirTemp("", "film")
	must(err)
	defer os.RemoveAll(home)
	encode(home)
	listener, err := net.Listen("tcp", "127.0.0.1:"+cmp.Or(os.Getenv("SD_HTTP_PORT"), "8601"))
	must(err)
	server := &http.Server{Handler: http.FileServer(http.Dir(home))}
	go server.Serve(listener)
	defer server.Close()

	p := phone{"http://" + listener.Addr().String()}
	fmt.Println(string(p.get("film.m3u8")))
	fmt.Println(string(p.get("144p/list.m3u8")))
	for _, s := range ladder {
		pieces, bytes := pieceNames.FindAllString(string(p.get(s.name+"/list.m3u8")), -1), 0
		for _, piece := range pieces {
			bytes += len(p.get(s.name + "/" + piece))
		}
		fmt.Printf("%s: %d pieces, %d KB\n", s.name, len(pieces), bytes/1000)
	}
	fmt.Println("good line:    ", p.play(2000, 2000, 2000, 2000, 2000, 2000))
	fmt.Println("train, tunnel:", p.play(2000, 2000, 300, 150, 1500, 1500))
}
