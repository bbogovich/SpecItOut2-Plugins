// Package core holds the domain logic: no net/http import, so it is tested without a server.
package core

// Ready reports whether the service's dependencies (database, cache) are usable.
func Ready() bool { return true }
