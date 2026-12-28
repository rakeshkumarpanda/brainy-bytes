//@note Go can ask the kernel to mount a file system directly, with syscall.Mount, so no other command is needed.
// An image is a pile of thin layers. We build such a pile with the overlay file system of Linux.
package main

import (
	"fmt"
	"io/fs"
	"log"
	"os"
	"path/filepath"
	"syscall"
)

func must(err error) {
	if err != nil {
		log.Fatal(err)
	}
}

func put(layer, name, text string) {
	must(os.MkdirAll(layer, 0o755))
	must(os.WriteFile(filepath.Join(layer, name), []byte(text), 0o644))
}

func list(folder string) []fs.DirEntry {
	entries, err := os.ReadDir(folder) // sorted by name
	must(err)
	return entries
}

func show(folder string) map[string]string {
	texts := map[string]string{}
	for _, entry := range list(folder) {
		text, err := os.ReadFile(filepath.Join(folder, entry.Name()))
		must(err)
		texts[entry.Name()] = string(text)
	}
	return texts
}

func container(name string) {
	for _, part := range []string{"top", "work", "view"} {
		must(os.MkdirAll(filepath.Join(name, part), 0o755))
	}
	//@ Two layers that nobody can write to, and one empty top layer for each container.
	options := fmt.Sprintf("lowerdir=app:base,upperdir=%s/top,workdir=%s/work", name, name)
	//@ Linux shows all of them as one folder.
	must(syscall.Mount("overlay", name+"/view", "overlay", 0, options))
}

func main() {
	home, err := os.MkdirTemp("", "layers-")
	must(err)
	must(os.Chdir(home)) // from here on all paths begin in this folder
	defer os.RemoveAll(home)

	//@ The lower layer, like the image of Python.
	put("base", "python", "version 3")
	put("base", "readme", "from the base")
	put("app", "shop.py", "print('tea')")
	//@ The upper layer has a file of the same name. It covers the lower one.
	put("app", "readme", "from the app") // hides the file of the same name below

	for _, name := range []string{"one", "two"} {
		container(name)
		defer syscall.Unmount(name+"/view", 0)
	}
	fmt.Printf("container one sees: %q\n", show("one/view"))
	//@ Container one changes a file from the image.
	put("one/view", "shop.py", "print('coffee')")
	//@ And it deletes a file that lies in the lowest layer.
	must(os.Remove("one/view/python"))
	fmt.Println("after a change and a delete in container one")
	fmt.Printf("  one sees:        %q\n", show("one/view"))
	fmt.Printf("  two still sees:  %q\n", show("two/view"))
	fmt.Printf("  the image has:   %q %q\n", show("app"), show("base"))
	//@ We look at what is really in the top layer of container one.
	for _, entry := range list("one/top") {
		kind := "a changed copy"
		if entry.Type()&fs.ModeCharDevice != 0 {
			kind = "a marker that says deleted"
		}
		fmt.Printf("  top layer of one: %s, %s\n", entry.Name(), kind)
	}
}
