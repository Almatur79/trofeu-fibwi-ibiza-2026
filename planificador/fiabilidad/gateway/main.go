// The gateway serves the anonymous tournament snapshot separately from the
// bounded queue for administrative work. Run it beside the Python service.
package main

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/tls"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"strings"
	"sync"
	"time"
)

type snapshot struct {
	plain, compressed []byte
	expires           time.Time
}

type feed struct {
	mu         sync.Mutex
	client     *http.Client
	origin     string
	saved      *snapshot
	retryAfter time.Time
}

func (f *feed) refresh() (_ *snapshot, err error) {
	f.mu.Lock()
	defer f.mu.Unlock()
	if f.saved != nil && time.Now().Before(f.saved.expires) {
		return f.saved, nil
	}
	if time.Now().Before(f.retryAfter) {
		return nil, fmt.Errorf("upstream cooling down")
	}
	defer func() {
		if err != nil {
			f.retryAfter = time.Now().Add(time.Second)
		}
	}()
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, f.origin+"/api/publico", nil)
	if err != nil {
		return nil, err
	}
	res, err := f.client.Do(req)
	if err != nil {
		return nil, err
	}
	defer res.Body.Close()
	if res.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("upstream returned %d", res.StatusCode)
	}
	body, err := io.ReadAll(io.LimitReader(res.Body, 512*1024+1))
	if err != nil || len(body) > 512*1024 {
		return nil, fmt.Errorf("invalid feed size: %d bytes: %v", len(body), err)
	}
	var value struct {
		Count   int `json:"matchCount"`
		Matches []struct {
			ID string `json:"id"`
		} `json:"matches"`
	}
	if err = json.Unmarshal(body, &value); err != nil || value.Count < 1 || value.Count != len(value.Matches) {
		return nil, fmt.Errorf("invalid match snapshot")
	}
	ids := make(map[string]bool, value.Count)
	for _, match := range value.Matches {
		if match.ID == "" || ids[match.ID] {
			return nil, fmt.Errorf("invalid match identifier")
		}
		ids[match.ID] = true
	}
	var zipped bytes.Buffer
	zw := gzip.NewWriter(&zipped)
	if _, err = zw.Write(body); err != nil {
		return nil, err
	}
	if err = zw.Close(); err != nil {
		return nil, err
	}
	f.saved = &snapshot{body, zipped.Bytes(), time.Now().Add(time.Second)}
	return f.saved, nil
}

func allowsGzip(header string) bool {
	for _, rule := range strings.Split(header, ",") {
		encoding, parameters, _ := strings.Cut(strings.TrimSpace(rule), ";")
		if encoding != "gzip" {
			continue
		}
		switch strings.TrimSpace(parameters) {
		case "q=0", "q=0.0", "q=0.00", "q=0.000":
			return false
		default:
			return true
		}
	}
	return false
}

func (f *feed) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet && r.Method != http.MethodHead {
		w.Header().Set("Allow", "GET, HEAD")
		http.Error(w, "Method Not Allowed", http.StatusMethodNotAllowed)
		return
	}
	data, err := f.refresh()
	if err != nil {
		w.Header().Set("Retry-After", "3")
		http.Error(w, "Calendario temporalmente no disponible", http.StatusServiceUnavailable)
		return
	}
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Vary", "Accept-Encoding")
	body := data.plain
	if allowsGzip(r.Header.Get("Accept-Encoding")) {
		w.Header().Set("Content-Encoding", "gzip")
		body = data.compressed
	}
	w.Header().Set("Content-Length", fmt.Sprint(len(body)))
	w.WriteHeader(http.StatusOK)
	if r.Method == http.MethodGet {
		_, _ = w.Write(body)
	}
}

func loopback(address string) bool {
	host, _, err := net.SplitHostPort(address)
	ip := net.ParseIP(host)
	return err == nil && ip != nil && ip.IsLoopback()
}

// Keep anonymous page and asset traffic out of the acta queue. The API
// still authorizes each request; this admission split does not validate tokens.
func reserveOperations(next http.Handler, publicLimit, loginLimit, privateLimit int) http.Handler {
	public := make(chan struct{}, publicLimit)
	login := make(chan struct{}, loginLimit)
	private := make(chan struct{}, privateLimit)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		slots := public
		if r.Method == http.MethodPost && r.URL.Path == "/sandbox/auth/v1/token" {
			slots = login
		} else if strings.HasPrefix(r.Header.Get("Authorization"), "Bearer ") {
			slots = private
		}
		select {
		case slots <- struct{}{}:
			defer func() { <-slots }()
			next.ServeHTTP(w, r)
		default:
			w.Header().Set("Retry-After", "2")
			http.Error(w, "Capacidad temporalmente superada", http.StatusServiceUnavailable)
		}
	})
}

// The public interface cannot reach authentication, private reads or writes.
// Keep its listener separate from the operations listener at the network edge.
func publicOnly(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/", "/index.html", "/api/publico", "/api/contenidos", "/api/equipaciones", "/planner-core.js", "/planner-ui.js",
			"/planificador/interfaz.js", "/planificador/estilos.css":
			if (r.Method == http.MethodGet || r.Method == http.MethodHead) &&
				r.Header.Get("Authorization") == "" {
				next.ServeHTTP(w, r)
				return
			}
		}
		http.NotFound(w, r)
	})
}

func main() {
	listen := flag.String("listen", "127.0.0.1:3012", "local address for the gateway")
	backend := flag.String("backend", "127.0.0.1:3011", "local address of the Python service")
	cert := flag.String("tls-cert", "", "PEM certificate chain")
	key := flag.String("tls-key", "", "PEM private key")
	only := flag.Bool("public-only", false, "disable operations routes on the public listener")
	flag.Parse()
	if (*cert == "") != (*key == "") {
		log.Fatal("configure both tls-cert and tls-key")
	}
	host, _, err := net.SplitHostPort(*listen)
	ip := net.ParseIP(host)
	if err != nil || ip == nil || ip.IsUnspecified() || (!ip.IsLoopback() && *cert == "") || !loopback(*backend) {
		log.Fatal("use a literal listener IP, TLS outside loopback, and a loopback backend")
	}
	target := &url.URL{Scheme: "http", Host: *backend}
	reverse := &httputil.ReverseProxy{
		Rewrite: func(p *httputil.ProxyRequest) { p.SetURL(target) },
		ErrorHandler: func(w http.ResponseWriter, r *http.Request, err error) {
			w.Header().Set("Retry-After", "2")
			http.Error(w, "Servicio temporalmente no disponible", http.StatusServiceUnavailable)
		},
	}
	public := &feed{client: &http.Client{Timeout: 4 * time.Second}, origin: target.String()}
	mux := http.NewServeMux()
	mux.Handle("/api/publico", public)
	mux.Handle("/", reserveOperations(reverse, 24, 8, 48))
	var handler http.Handler = mux
	if *only {
		handler = publicOnly(handler)
	}
	server := &http.Server{Addr: *listen, Handler: handler,
		TLSConfig: &tls.Config{MinVersion: tls.VersionTLS12}, ReadHeaderTimeout: 4 * time.Second, ReadTimeout: 8 * time.Second,
		WriteTimeout: 45 * time.Second, IdleTimeout: 15 * time.Second, MaxHeaderBytes: 16 << 10}
	if *cert != "" {
		log.Fatal(server.ListenAndServeTLS(*cert, *key))
	}
	log.Fatal(server.ListenAndServe())
}
