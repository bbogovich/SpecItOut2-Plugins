package cli

import (
	"bytes"
	"encoding/json"
	"errors"
	"testing"
)

func run(args ...string) (int, string, string) {
	var out, errOut bytes.Buffer
	code := Run(args, &out, &errOut)
	return code, out.String(), errOut.String()
}

func TestGreetPrintsJSON(t *testing.T) {
	code, out, _ := run("greet", "-name", "Ada")
	if code != ExitOK {
		t.Fatalf("exit %d", code)
	}
	var v map[string]string
	if err := json.Unmarshal([]byte(out), &v); err != nil || v["greeting"] != "Hello, Ada" {
		t.Fatalf("output %q (%v)", out, err)
	}
}

func TestUsageErrorsExitTwo(t *testing.T) {
	for _, args := range [][]string{{"nope"}, {"greet", "-bogus"}, {"greet", "extra"}} {
		if code, _, errOut := run(args...); code != ExitUsage || errOut == "" {
			t.Errorf("%v: exit %d, stderr %q", args, code, errOut)
		}
	}
}

func TestBlankNameFails(t *testing.T) {
	if _, err := Greet("  "); !errors.Is(err, ErrEmpty) {
		t.Fatalf("got %v", err)
	}
	if code, _, _ := run("greet", "-name", " "); code != ExitFailed {
		t.Fatalf("exit %d", code)
	}
}
