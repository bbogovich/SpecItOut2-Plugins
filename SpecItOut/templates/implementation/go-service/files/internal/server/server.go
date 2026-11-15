// Package server is the HTTP adapter: configuration, routes and the security middleware every
// route gets (policy impl-server). Domain logic stays in internal/core.
package server

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"log/slog"
	"net/http"
	"strconv"
	"time"

	"{{lower}}/internal/core"
)

// Config comes from the environment and is validated at start.
type Config struct {
	Addr           string
	RequestTimeout time.Duration
	MaxBodyBytes   int64
}

// ConfigFromEnv reads {{env}}_ADDR, {{env}}_REQUEST_TIMEOUT_SECS and {{env}}_MAX_BODY_BYTES.
func ConfigFromEnv(getenv func(string) string) (Config, error) {
	cfg := Config{Addr: "127.0.0.1:8080", RequestTimeout: 10 * time.Second, MaxBodyBytes: 1 << 20}
	if v := getenv("{{env}}_ADDR"); v != "" {
		cfg.Addr = v
	}
	if v := getenv("{{env}}_REQUEST_TIMEOUT_SECS"); v != "" {
		n, err := strconv.Atoi(v)
		if err != nil || n <= 0 {
			return cfg, fmt.Errorf("{{env}}_REQUEST_TIMEOUT_SECS=%q is not a positive integer", v)
		}
		cfg.RequestTimeout = time.Duration(n) * time.Second
	}
	if v := getenv("{{env}}_MAX_BODY_BYTES"); v != "" {
		n, err := strconv.ParseInt(v, 10, 64)
		if err != nil || n <= 0 {
			return cfg, fmt.Errorf("{{env}}_MAX_BODY_BYTES=%q is not a positive integer", v)
		}
		cfg.MaxBodyBytes = n
	}
	return cfg, nil
}

// New returns the service's handler: routes wrapped in the baseline middleware.
func New(cfg Config, log *slog.Logger) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, http.StatusOK, map[string]string{"status": "ok"})
	})
	mux.HandleFunc("GET /ready", func(w http.ResponseWriter, r *http.Request) {
		if !core.Ready() {
			writeJSON(w, http.StatusServiceUnavailable, map[string]string{"status": "not ready"})
			return
		}
		writeJSON(w, http.StatusOK, map[string]string{"status": "ready"})
	})

	var h http.Handler = mux
	h = http.MaxBytesHandler(h, cfg.MaxBodyBytes)
	h = http.TimeoutHandler(h, cfg.RequestTimeout, `{"error":"timeout"}`)
	// CSRF for browser callers: rejects cross-origin unsafe requests by Sec-Fetch-Site / Origin.
	h = http.NewCrossOriginProtection().Handler(h)
	h = securityHeaders(h)
	return requestLog(log, h)
}

// Server returns an http.Server with every timeout set (no zero-valued timeouts in production).
func Server(cfg Config, h http.Handler) *http.Server {
	return &http.Server{
		Addr:              cfg.Addr,
		Handler:           h,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       cfg.RequestTimeout,
		WriteTimeout:      cfg.RequestTimeout + 5*time.Second,
		IdleTimeout:       60 * time.Second,
		MaxHeaderBytes:    1 << 20,
	}
}

func securityHeaders(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		h := w.Header()
		h.Set("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
		h.Set("Strict-Transport-Security", "max-age=63072000; includeSubDomains")
		h.Set("X-Content-Type-Options", "nosniff")
		h.Set("Referrer-Policy", "no-referrer")
		h.Set("Cross-Origin-Opener-Policy", "same-origin")
		h.Set("Cache-Control", "no-store")
		next.ServeHTTP(w, r)
	})
}

type ctxKey struct{}

// RequestID returns the id the request log line carries.
func RequestID(ctx context.Context) string {
	id, _ := ctx.Value(ctxKey{}).(string)
	return id
}

type statusWriter struct {
	http.ResponseWriter
	status int
}

func (s *statusWriter) WriteHeader(code int) {
	s.status = code
	s.ResponseWriter.WriteHeader(code)
}

// requestLog gives each request an id and logs one JSON line: method, path, status, duration.
// Never headers, bodies or query strings: they carry credentials.
func requestLog(log *slog.Logger, next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		b := make([]byte, 8)
		_, _ = rand.Read(b)
		id := hex.EncodeToString(b)
		w.Header().Set("X-Request-Id", id)
		sw := &statusWriter{ResponseWriter: w, status: http.StatusOK}
		start := time.Now()
		next.ServeHTTP(sw, r.WithContext(context.WithValue(r.Context(), ctxKey{}, id)))
		log.LogAttrs(r.Context(), slog.LevelInfo, "request",
			slog.String("request_id", id), slog.String("method", r.Method), slog.String("path", r.URL.Path),
			slog.Int("status", sw.status), slog.Duration("duration", time.Since(start)))
	})
}

func writeJSON(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(v)
}
