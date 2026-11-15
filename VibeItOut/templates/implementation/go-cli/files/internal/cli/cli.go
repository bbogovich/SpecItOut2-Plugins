// Package cli is the {{name}} core: argument interpretation and the operations. It never calls
// os.Exit and writes only to the writers it is given (policy impl-headless).
package cli

import (
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"strings"
)

// Exit codes: the CLI's contract.
const (
	ExitOK     = 0
	ExitFailed = 1
	ExitUsage  = 2
)

const usage = `usage: {{lower}} <command> [options]

commands:
  greet -name NAME   print a greeting as JSON
`

// ErrEmpty is returned when a required value is blank.
var ErrEmpty = errors.New("name is empty")

// Greet is the domain operation: pure, so it is unit-tested directly.
func Greet(name string) (map[string]string, error) {
	name = strings.TrimSpace(name)
	if name == "" {
		return nil, ErrEmpty
	}
	return map[string]string{"greeting": "Hello, " + name}, nil
}

// Run interprets args (without the program name), writes JSON to stdout and errors as
// {"error": "..."} to stderr, and returns the exit code.
func Run(args []string, stdout, stderr io.Writer) int {
	if len(args) == 0 || args[0] == "-h" || args[0] == "--help" || args[0] == "help" {
		fmt.Fprint(stdout, usage)
		return ExitOK
	}
	switch args[0] {
	case "greet":
		fs := flag.NewFlagSet("greet", flag.ContinueOnError)
		fs.SetOutput(io.Discard)
		name := fs.String("name", "", "who to greet")
		if err := fs.Parse(args[1:]); err != nil {
			return fail(stderr, ExitUsage, err.Error())
		}
		if fs.NArg() > 0 {
			return fail(stderr, ExitUsage, "unexpected argument "+fs.Arg(0))
		}
		out, err := Greet(*name)
		if err != nil {
			return fail(stderr, ExitFailed, err.Error())
		}
		return emit(stdout, stderr, out)
	default:
		return fail(stderr, ExitUsage, "unknown command "+args[0])
	}
}

func emit(stdout, stderr io.Writer, v any) int {
	if err := json.NewEncoder(stdout).Encode(v); err != nil {
		return fail(stderr, ExitFailed, err.Error())
	}
	return ExitOK
}

func fail(stderr io.Writer, code int, msg string) int {
	_ = json.NewEncoder(stderr).Encode(map[string]string{"error": msg})
	return code
}
