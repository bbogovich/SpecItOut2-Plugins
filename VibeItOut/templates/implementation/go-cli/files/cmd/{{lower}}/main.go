// Command {{lower}} is the process adapter: it passes the arguments and the standard streams to the
// core and exits with its status.
package main

import (
	"os"

	"{{lower}}/internal/cli"
)

func main() {
	os.Exit(cli.Run(os.Args[1:], os.Stdout, os.Stderr))
}
