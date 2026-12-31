// The gateway serves the anonymous tournament snapshot separately from the
// bounded queue for administrative work. Run it beside the Python service.
package main

import (
	"bytes"
	"compress/gzip"
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"crypto/tls"
	"encoding/hex"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

type snapshot struct {
	plain, compressed []byte
	created           time.Time
	etag              string
}

type feed struct {
	mu          sync.Mutex
	client      *http.Client
	origin      string
	saved       atomic.Pointer[snapshot]
	retryAfter  time.Time
	readBudget  *snapshotAdmission
	previewHost string
	invitation  []byte
	demoRedact bool
 spectatorProjection bool
}

// A short burst is allowed, but bulk copies must not monopolize the CPU.
type snapshotBudget struct {
	mu     sync.Mutex
	last   time.Time
	tokens float64
}

// Snapshot delivery is separate from authentication and acta queues.
type snapshotAdmission struct {
	requests, bodies snapshotBudget
	inFlight chan struct{}
}

func newSnapshotAdmission() *snapshotAdmission {
	now := time.Now()
	return &snapshotAdmission{
		requests: snapshotBudget{last: now, tokens: 80},
		bodies: snapshotBudget{last: now, tokens: 48},
		inFlight: make(chan struct{}, 12),
	}
}

func (b *snapshotBudget) allowRate(now time.Time, burst, refill float64) bool {
	return b.allowCost(now, burst, refill, 1)
}

func (b *snapshotBudget) allowCost(now time.Time, burst, refill, cost float64) bool {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.tokens = min(burst, b.tokens+max(0, now.Sub(b.last).Seconds())*refill)
	if now.After(b.last) {
		b.last = now
	}
	if b.tokens < cost {
		return false
	}
	b.tokens -= cost
	return true
}

const invitationCookie = "__Host-trofeu-ensayo"

const tournamentRenderHost = "trofeu-ibiza-preproduccion.onrender.com"
const tournamentOfficialHost = "app.trofeuibiza.com"

func (f *feed) acceptsHost(host string) bool {
	return host == f.previewHost ||
		(f.previewHost == tournamentRenderHost && host == tournamentOfficialHost)
}

func (f *feed) privateAccess(r *http.Request, now time.Time) bool {
	if !f.acceptsHost(r.Host) {
		return false
	}
	cookies := r.CookiesNamed(invitationCookie)
	if len(cookies) != 1 {
		return false
	}
	issued, digest, ok := strings.Cut(cookies[0].Value, ".")
	if !ok || len(issued) == 0 || len(issued) > 12 || strings.Trim(issued, "0123456789") != "" || len(digest) != 64 || strings.ToLower(digest) != digest {
		return false
	}
	timestamp, err := strconv.ParseInt(issued, 10, 64)
	if err != nil || now.Unix()-timestamp < 0 || now.Unix()-timestamp >= 14400 {
		return false
	}
	supplied, err := hex.DecodeString(digest)
	if err != nil {
		return false
	}
	mac := hmac.New(sha256.New, f.invitation)
	_, _ = mac.Write([]byte("trofeu-preprod:" + issued))
	return hmac.Equal(mac.Sum(nil), supplied)
}

const refreshInterval = 5 * time.Second
const maxSnapshotAge = 60 * time.Second

// refresh runs with mu held. Readers of a warm snapshot never wait for it.
func (f *feed) refresh(r *http.Request) (_ *snapshot, err error) {
	if time.Now().Before(f.retryAfter) {
		return nil, fmt.Errorf("upstream cooling down")
	}
	defer func() {
		if err != nil {
			f.retryAfter = time.Now().Add(refreshInterval)
		}
	}()
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, f.origin+"/api/publico", nil)
	if err != nil {
		return nil, err
	}
	if f.previewHost != "" {
		req.Host = f.previewHost
		cookie, _ := r.Cookie(invitationCookie)
		req.AddCookie(cookie)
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
	if f.spectatorProjection {
        body, err = projectSpectatorSnapshot(body)
        if err != nil {return nil, fmt.Errorf("invalid public snapshot")}
    } else if f.demoRedact {
        body, err = redactDemoSnapshot(body)
        if err != nil {return nil, fmt.Errorf("invalid demo snapshot")}
    }
	etag := fmt.Sprintf(`W/"%x"`, sha256.Sum256(body))
	if previous := f.saved.Load(); previous != nil && previous.etag == etag && bytes.Equal(previous.plain, body) {
		data := *previous
		data.created = time.Now()
		f.saved.Store(&data)
		return &data, nil
	}
	var zipped bytes.Buffer
	zw := gzip.NewWriter(&zipped)
	if _, err = zw.Write(body); err != nil {
		return nil, err
	}
	if err = zw.Close(); err != nil {
		return nil, err
	}
	data := &snapshot{plain: body, compressed: zipped.Bytes(), created: time.Now(),
		etag: etag}
	f.saved.Store(data)
	return data, nil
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

// Cold and expired readers wait for a usable copy, sharing any in-flight
// refresh. They do not occupy the capacity reserved for the organization.
func usableSnapshot(data *snapshot, now time.Time) bool {
 return data != nil && now.Sub(data.created) < maxSnapshotAge
}

func (f *feed) waitForColdSnapshot(ctx context.Context) *snapshot {
 ctx, cancel := context.WithTimeout(ctx, 3*time.Second)
 defer cancel()
 ticker := time.NewTicker(20*time.Millisecond)
 defer ticker.Stop()
 for {
  if data := f.saved.Load(); usableSnapshot(data, time.Now()) {
   return data
  }
  if f.mu.TryLock() {
   data := f.saved.Load()
   f.mu.Unlock()
   if usableSnapshot(data, time.Now()) {
    return data
   }
   return nil
  }
  select {
  case <-ctx.Done():
   return nil
  case <-ticker.C:
  }
 }
}

func snapshotLimited(w http.ResponseWriter) {
	w.Header().Set("Retry-After", "2")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(http.StatusTooManyRequests)
}

func (f *feed) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if f.previewHost != "" && !f.privateAccess(r, time.Now()) {
		w.Header().Set("Cache-Control", "no-store")
		http.Error(w, "Acceso de preproducción requerido", http.StatusUnauthorized)
		return
	}
	if r.Method != http.MethodGet && r.Method != http.MethodHead {
		w.Header().Set("Allow", "GET, HEAD")
		http.Error(w, "Method Not Allowed", http.StatusMethodNotAllowed)
		return
	}
	if f.readBudget != nil && !f.readBudget.requests.allowRate(time.Now(), 80, 320) {
		snapshotLimited(w)
		return
	}
	data := f.saved.Load()
	now := time.Now()
	if data == nil || now.Sub(data.created) >= refreshInterval {
		if f.mu.TryLock() {
			latest := f.saved.Load()
			lockedAt := time.Now()
			if latest != nil && lockedAt.Sub(latest.created) < refreshInterval {
				data = latest
				f.mu.Unlock()
			} else if lockedAt.Before(f.retryAfter) {
				data = latest
				f.mu.Unlock()
			} else if !usableSnapshot(latest, lockedAt) {
				// An expired copy is equivalent to a cache miss: wait for the
				// bounded refresh rather than returning an avoidable 503.
				data, _ = f.refresh(r)
				f.mu.Unlock()
			} else {
				data = latest
				go func(request *http.Request) {
					defer f.mu.Unlock()
					_, _ = f.refresh(request)
				}(r.Clone(context.Background()))
			}
		} else if !usableSnapshot(data, time.Now()) {
			data = f.waitForColdSnapshot(r.Context())
		}
	}
	// A warm response may cross its expiry while a refresh is in flight.
	if data != nil && !usableSnapshot(data, time.Now()) {
		data = f.waitForColdSnapshot(r.Context())
	}
	if !usableSnapshot(data, time.Now()) {
		w.Header().Set("Retry-After", "5")
		w.Header().Set("Cache-Control", "no-store")
		http.Error(w, "Calendario temporalmente no disponible", http.StatusServiceUnavailable)
		return
	}
	age := max(0, int(time.Since(data.created)/time.Second))
	w.Header().Set("X-Trofeu-Snapshot-Age", strconv.Itoa(age))
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Vary", "Accept-Encoding")
	if data.etag != "" {
		w.Header().Set("ETag", data.etag)
		for _, tag := range strings.Split(r.Header.Get("If-None-Match"), ",") {
			tag = strings.TrimSpace(tag)
			if tag == "*" || strings.TrimPrefix(tag, "W/") == strings.TrimPrefix(data.etag, "W/") {
				w.WriteHeader(http.StatusNotModified)
				return
			}
		}
	}
	body := data.plain
	compressed := allowsGzip(r.Header.Get("Accept-Encoding"))
	if compressed {
		body = data.compressed
	}
	if f.readBudget != nil && r.Method == http.MethodGet {
		// Budget bytes and concurrent writes, not conditional 304 or HEAD responses.
		// A normal gzip snapshot costs one token. Larger copies draw proportionally.
		budget := f.readBudget
		select {
		case budget.inFlight <- struct{}{}:
			defer func() { <-budget.inFlight }()
		default:
			snapshotLimited(w)
			return
		}
		cost := max(1, float64(len(body))/(16*1024))
		if !budget.bodies.allowCost(time.Now(), 48, 150, cost) {
			snapshotLimited(w)
			return
		}
	}
	if compressed {
		w.Header().Set("Content-Encoding", "gzip")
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

// Public reads use an exact allowlist; adding a private route to the backend
// does not make it public. Published squads have a separate, explicit gate.
func spectatorReadPath(path string) bool {
	switch path {
	case "/lib/trofeu-icon/manifest-b-v1.webmanifest", "/lib/trofeu-icon/app-b-v1-180.png", "/lib/trofeu-icon/app-b-v1-192.png", "/lib/trofeu-icon/app-b-v1-512.png", "/lib/trofeu-icon/favicon-b-v1.ico":
		return true
	case "/", "/index.html", "/api/publico", "/api/contenidos", "/api/escudos", "/api/equipaciones", "/planner-core.js", "/planner-ui.js",
		"/planificador/interfaz.js", "/planificador/estilos.css", "/lib/quiz/quiz-ui.mjs", "/lib/quiz/quiz-day.mjs", "/lib/quiz/Trofeu_Quiz_Challenge_2026.json", "/lib/audiencia.mjs", "/lib/descubre-ibiza.mjs", "/lib/actualizacion-publica.mjs",
		"/lib/premios.mjs", "/lib/acta-pendiente.mjs", "/lib/kit-image.mjs", "/lib/roster-admin.mjs",
		"/lib/roster-workbook.mjs", "/lib/roster-sheet.mjs", "/lib/roster-preview.mjs",
		"/lib/coach-preview.mjs", "/lib/roster-confirm.mjs",
		"/lib/ibiza/marca.webp", "/lib/ibiza/ultima-hora.webp", "/lib/ibiza/afb.webp",
		"/lib/ibiza/tribuna-sol.webp", "/lib/ibiza/veloviajes.webp", "/lib/ibiza/genova.webp",
		"/lib/ibiza/dalt-vila.webp", "/lib/ibiza/carrer-conquista.webp", "/lib/ibiza/ses-salines.webp":
		return true
	}
	return false
}

// The historical public-only listener cannot reach organization routes.
func publicOnly(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		audience := r.URL.Path == "/api/audiencia/visita" && r.Method == http.MethodPost
		read := spectatorReadPath(r.URL.Path) && (r.Method == http.MethodGet || r.Method == http.MethodHead)
		if (audience || read) && r.Header.Get("Authorization") == "" && r.URL.RawPath == "" {
			next.ServeHTTP(w, r)
			return
		}
		http.NotFound(w, r)
	})
}

// Official spectator mode on the existing Render host is opt-in. The internal
// invitation is minted only after the method, exact path and host are checked.
// Staff still require their original invitation AND their individual account.
type publicAccess struct {
	private *feed
	snapshot *feed
	publishedSquads bool
	control *spectatorSwitch
	until time.Time
	now func() time.Time
}

const spectatorControlPath = "/api/organizacion/ventana-publica"

// State is deliberately process-local and closed at startup. Nothing can
// reopen anonymous admission automatically after a restart or rollback.
type spectatorSwitch struct {
    opened atomic.Bool
    requests atomic.Uint64
    stateMu sync.Mutex
    lastChange uint64
    client *http.Client
    origin string
}

func (s *spectatorSwitch) change(w http.ResponseWriter, r *http.Request, allowed bool) {
    w.Header().Set("Cache-Control", "no-store")
    if !allowed || r.URL.RawPath != "" || r.Header.Get("Origin") != "https://"+r.Host ||
        !strings.HasPrefix(r.Header.Get("Authorization"), "Bearer ") {
        w.WriteHeader(http.StatusForbidden)
        return
    }
    if r.Method != http.MethodPost && r.Method != http.MethodDelete {
        w.Header().Set("Allow", "POST, DELETE")
        w.WriteHeader(http.StatusMethodNotAllowed)
        return
    }
    sequence:=s.requests.Add(1)
    q, err := http.NewRequestWithContext(r.Context(),http.MethodGet,s.origin+"/sandbox/rest/v1/user_roles",nil)
    if err != nil {
        w.WriteHeader(http.StatusServiceUnavailable)
        return
    }
    q.Host = r.Host
    q.Header.Set("Authorization",r.Header.Get("Authorization"))
    if cookie, err := r.Cookie(invitationCookie); err == nil {
        q.AddCookie(cookie)
    }
    reply, err := s.client.Do(q)
    if err != nil {
        w.WriteHeader(http.StatusServiceUnavailable)
        return
    }
    defer reply.Body.Close()
    if reply.StatusCode != http.StatusOK {
        if reply.StatusCode == 401 || reply.StatusCode == 403 {
            w.WriteHeader(reply.StatusCode)
        } else {
            w.WriteHeader(http.StatusServiceUnavailable)
        }
        return
    }
    body, err := io.ReadAll(io.LimitReader(reply.Body,4097))
    var rows []struct{ Role string }
    if err != nil || len(body)>4096 || json.Unmarshal(body, &rows) != nil || len(rows) != 1 {
        w.WriteHeader(http.StatusServiceUnavailable)
        return
    }
    if rows[0].Role != "admin" && rows[0].Role != "superadmin" {
        w.WriteHeader(http.StatusForbidden)
        return
    }
    s.stateMu.Lock()
    defer s.stateMu.Unlock()
    if sequence < s.lastChange {
        w.WriteHeader(http.StatusConflict)
        return
    }
    s.lastChange = sequence
    s.opened.Store(r.Method == http.MethodPost)
    w.WriteHeader(http.StatusNoContent)
}

// The portal admits these requests to the existing backend authentication.
// A Bearer header is not proof of identity.
func (f *feed) individualOrganizationRoute(r *http.Request) bool {
	if f.previewHost != tournamentRenderHost || r.Host != tournamentOfficialHost || r.URL.RawPath != "" {
		return false
	}
	switch r.Method {
	case http.MethodGet:
	case http.MethodPost, http.MethodPatch, http.MethodDelete:
		if r.Method == http.MethodDelete && r.URL.Path != spectatorControlPath {
			return false
		}
		if r.Header.Get("Origin") != "https://"+tournamentOfficialHost {
			return false
		}
	default:
		return false
	}
	if r.Method == http.MethodPost && r.URL.Path == "/sandbox/auth/v1/token" {
		return true
	}
	if !strings.HasPrefix(r.Header.Get("Authorization"), "Bearer ") {
		return false
	}
	p := r.URL.Path
	switch p {
	case "/sandbox/auth/v1/logout", "/api/escudos", "/api/equipaciones", spectatorControlPath:
		return true
	}
	parts := strings.Split(p, "/")
	for _, part := range parts[1:] {
		if part == "" || part == "." || part == ".." {
			return false
		}
	}
	return strings.HasPrefix(p, "/sandbox/rest/v1/") || strings.HasPrefix(p, "/api/organizacion/") ||
		strings.HasPrefix(p, "/api/planificador/") || strings.HasPrefix(p, "/api/plantillas/")
}

func (a publicAccess) middleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		now := a.now()
		// Platform readiness checks can use a local Host. This endpoint returns
		// only health, never tournament data or an invitation.
		if r.Method == http.MethodGet && r.URL.Path == "/healthz" {
			next.ServeHTTP(w, r)
			return
		}
		if !a.private.acceptsHost(r.Host) {
			http.Error(w, "Origen inválido", http.StatusForbidden)
			return
		}
        if r.URL.Path == spectatorControlPath && a.control != nil {
            if r.Method == http.MethodPost && !now.Before(a.until) {
                w.Header().Set("Cache-Control", "no-store")
                w.WriteHeader(http.StatusForbidden)
                return
            }
            a.control.change(w, r, a.private.privateAccess(r, now) || a.private.individualOrganizationRoute(r))
            return
        }
		if a.private.privateAccess(r, now) || a.private.individualOrganizationRoute(r) || r.URL.Path == "/acceso" {
			next.ServeHTTP(w, r)
			return
		}
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		deny := func() {
			if r.Method == http.MethodGet && r.URL.Path == "/" && r.URL.RawPath == "" &&
				strings.Contains(r.Header.Get("Accept"), "text/html") {
				http.Redirect(w, r, "/acceso", http.StatusSeeOther)
				return
			}
			w.Header().Set("Content-Type", "application/json; charset=utf-8")
			w.WriteHeader(http.StatusUnauthorized)
			_, _ = io.WriteString(w, `{"message":"Acceso de organización requerido. Entra primero por /acceso."}`)
		}
		if (a.private.previewHost == tournamentRenderHost && r.Host != tournamentOfficialHost) ||
			!now.Before(a.until) || (a.control != nil && !a.control.opened.Load()) || r.Header.Get("Authorization") != "" || r.URL.RawPath != "" {
			deny()
			return
		}
		audience := r.Method == http.MethodPost && r.URL.Path == "/api/audiencia/visita"
		roster := r.Method == http.MethodGet && r.URL.Path == "/api/plantilla-publicada"
		read := spectatorReadPath(r.URL.Path) && (r.Method == http.MethodGet || (r.Method == http.MethodHead && r.URL.Path == "/api/publico"))
		if !audience && !roster && !read {
			deny()
			return
		}
		if roster && !a.publishedSquads {
			w.Header().Set("Content-Type", "application/json; charset=utf-8")
			_, _ = io.WriteString(w, `{"players":[],"coaches":[]}`)
			return
		}
		q := r.Clone(r.Context())
		q.Header.Del("Cookie")
		q.Header.Del("Authorization")
		q.Header.Del("X-Trofeu-Audience")
		if audience {
			q = q.WithContext(context.WithValue(q.Context(), audienceSourceKey{}, "public"))
		}
		issued := strconv.FormatInt(now.Unix(), 10)
		mac := hmac.New(sha256.New, a.private.invitation)
		_, _ = mac.Write([]byte("trofeu-preprod:" + issued))
		q.AddCookie(&http.Cookie{Name: invitationCookie, Value: issued + "." + hex.EncodeToString(mac.Sum(nil))})
		if q.URL.Path == "/api/publico" {
			a.snapshot.ServeHTTP(w, q)
			return
		}
		next.ServeHTTP(w, q)
	})
}

type audienceSourceKey struct{}

func audienceLane(next http.Handler, private *feed, public bool) http.HandlerFunc {
	slots := make(chan struct{}, 1)
	budget := &snapshotBudget{last: time.Now(), tokens: 12}
	return func(w http.ResponseWriter, r *http.Request) {
		track := r.URL.Path == "/api/audiencia/visita"
		if track {
			if r.Method != http.MethodPost || r.ContentLength < 1 || r.ContentLength > 300 {
				w.WriteHeader(http.StatusBadRequest)
				return
			}
			if private.previewHost != "" && !private.privateAccess(r, time.Now()) {
				w.WriteHeader(http.StatusUnauthorized)
				return
			}
			if !budget.allowRate(time.Now(), 12, 12) {
				w.WriteHeader(http.StatusNoContent)
				return
			}
			source := "technical"
			if r.Context().Value(audienceSourceKey{}) == "demo" {
				source = "demo"
			} else if public || r.Context().Value(audienceSourceKey{}) == "public" {
				source = "public"
			}
			r.Header.Set("X-Trofeu-Audience", source)
		}
		select {
		case slots <- struct{}{}:
			defer func() { <-slots }()
			next.ServeHTTP(w, r)
		default:
			if track {
				w.WriteHeader(http.StatusNoContent)
			} else {
				w.WriteHeader(http.StatusServiceUnavailable)
			}
		}
	}
}

func main() {
	listen := flag.String("listen", "127.0.0.1:3012", "local address for the gateway")
	backend := flag.String("backend", "127.0.0.1:3011", "local address of the Python service")
	cert := flag.String("tls-cert", "", "PEM certificate chain")
	key := flag.String("tls-key", "", "PEM private key")
	previewHost := flag.String("render-private-host", "", "expected external host behind Render TLS termination")
	bounded := flag.Bool("limit-snapshot-reads", false, "bound spectator traffic on a loopback test listener")
	only := flag.Bool("public-only", false, "disable operations routes on the public listener")
	publicView := flag.Bool("render-public-view", false, "explicitly enable anonymous read-only spectator access on the private Render host")
	publicUntil := flag.String("render-public-until", "", "RFC3339 deadline for anonymous access")
	publicSquads := flag.Bool("render-public-squads", false, "explicitly enable published squad reads in public spectator mode")
	flag.Parse()
	if (*cert == "") != (*key == "") {
		log.Fatal("configure both tls-cert and tls-key")
	}
	host, _, err := net.SplitHostPort(*listen)
	ip := net.ParseIP(host)
	renderPrivate := *previewHost != ""
	if (*publicView && !renderPrivate) || (*publicSquads && !*publicView) {
		log.Fatal("invalid spectator configuration")
	}
    var publicDeadline time.Time
    if *publicView {
        deadline, err := time.Parse(time.RFC3339, *publicUntil)
        if err != nil {log.Fatal("invalid spectator deadline")}
        publicDeadline = deadline
    } else if *publicUntil != "" {
        log.Fatal("spectator deadline requires public mode")
    }
	invitation := os.Getenv("PREPROD_INVITATION")
	if renderPrivate && (!strings.HasSuffix(*previewHost, ".onrender.com") || strings.ContainsAny(*previewHost, "/: ") ||
		len(invitation) < 32 || len(invitation) > 128 || *only) {
		log.Fatal("invalid private Render configuration")
	}
	if err != nil || ip == nil || (ip.IsUnspecified() && !renderPrivate) || (!ip.IsLoopback() && *cert == "" && !renderPrivate) || !loopback(*backend) {
		log.Fatal("use a literal listener IP, TLS outside loopback, and a loopback backend")
	}
	target := &url.URL{Scheme: "http", Host: *backend}
	public := &feed{client: &http.Client{Timeout: 4 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }},
		origin: target.String(), previewHost: *previewHost, invitation: []byte(invitation)}
	if renderPrivate || *bounded {
		public.readBudget = newSnapshotAdmission()
	}
	reverse := &httputil.ReverseProxy{
		Rewrite: func(p *httputil.ProxyRequest) { p.SetURL(target); p.Out.Host = p.In.Host },
		ErrorHandler: func(w http.ResponseWriter, r *http.Request, err error) {
			w.Header().Set("Retry-After", "2")
			http.Error(w, "Servicio temporalmente no disponible", http.StatusServiceUnavailable)
		},
	}
	mux := http.NewServeMux()
	mux.Handle("/api/publico", public)
 audience:=audienceLane(reverse,public,*only)
 mux.Handle("/api/audiencia/visita",audience)
 mux.Handle("/api/organizacion/audiencia",audience)
	if renderPrivate {
		mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("X-Trofeu-Gateway", "private-v1")
			w.Header().Set("X-Trofeu-Individual-Login", "1")
			reverse.ServeHTTP(w, r)
		})
	}
    // Nine field operators, two directors and superadministration may all
    // reconnect after the same interruption. The lane remains bounded.
    mux.Handle("/", reserveOperations(reverse, 24, 12, 48))
	var handler http.Handler = mux
    if renderPrivate {
        spectatorBudget := newSnapshotAdmission()
        if *publicView {
            spectator := &feed{client: public.client, origin: public.origin, previewHost: public.previewHost,
                invitation: public.invitation, readBudget: spectatorBudget, spectatorProjection: true}
            admission := publicAccess{private: public, snapshot: spectator, publishedSquads: *publicSquads, control: &spectatorSwitch{origin: public.origin, client: public.client}, until: publicDeadline, now: time.Now}
            handler = admission.middleware(handler)
        }
        // Keep demo admission outside official spectator admission so that an
        // active demo cookie retains its deliberately redacted, restricted scope.
        deadline, err := time.Parse(time.RFC3339, demoDeadline)
        if err != nil {log.Fatal("invalid demo deadline")}
        viewer := &feed{client: public.client, origin: public.origin, previewHost: public.previewHost,
            invitation: public.invitation, readBudget: spectatorBudget, demoRedact:true}
        access := demoAccess{digest:demoTokenDigest(public.invitation),until:deadline,now:time.Now,private:public,snapshot:viewer}
        handler = access.middleware(handler)
    }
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


const demoCookie = "__Host-trofeu-demo"
const demoPath = "/demostracion/"
const demoContext = "trofeu-demo-readonly-2026-12-17-v1"
const demoDeadline = "2026-12-20T23:00:00Z"

// Demo access is narrowly scoped to the viewer. The invitation is minted only
// on the internal request, never sent to or accepted back from the demo client.
type demoAccess struct {
    digest [32]byte
    until time.Time
    now func() time.Time
    private *feed
    snapshot *feed
}

func demoTokenDigest(invitation []byte) [32]byte {
    mac := hmac.New(sha256.New, invitation)
    _, _ = mac.Write([]byte(demoContext+":"+demoDeadline))
    return sha256.Sum256([]byte(hex.EncodeToString(mac.Sum(nil))))
}

func (d demoAccess) accepts(token string, now time.Time) bool {
    if !now.Before(d.until) || len(token) != 64 || strings.Trim(token, "0123456789abcdef") != "" {
        return false
    }
    hashed := sha256.Sum256([]byte(token))
    return hmac.Equal(d.digest[:], hashed[:])
}

func demoReadPath(path string) bool {
    switch path {
    case "/", "/index.html", "/api/publico", "/api/contenidos", "/api/escudos", "/api/equipaciones",
        "/planner-core.js", "/planner-ui.js", "/planificador/interfaz.js", "/planificador/estilos.css",
        "/lib/quiz/quiz-ui.mjs", "/lib/quiz/quiz-day.mjs", "/lib/quiz/Trofeu_Quiz_Challenge_2026.json", "/lib/audiencia.mjs", "/lib/descubre-ibiza.mjs", "/lib/actualizacion-publica.mjs",
        "/lib/ibiza/marca.webp", "/lib/ibiza/ultima-hora.webp", "/lib/ibiza/afb.webp",
        "/lib/ibiza/tribuna-sol.webp", "/lib/ibiza/veloviajes.webp", "/lib/ibiza/genova.webp",
        "/lib/ibiza/dalt-vila.webp", "/lib/ibiza/carrer-conquista.webp", "/lib/ibiza/ses-salines.webp", "/lib/acta-pendiente.mjs", "/lib/kit-image.mjs",
        "/lib/roster-admin.mjs", "/lib/roster-workbook.mjs", "/lib/roster-sheet.mjs",
        "/lib/roster-preview.mjs", "/lib/coach-preview.mjs", "/lib/roster-confirm.mjs":
        return true
    }
    return false
}

func (d demoAccess) middleware(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        now := d.now()
        if !d.private.acceptsHost(r.Host) {
            next.ServeHTTP(w, r)
            return
        }
        if strings.HasPrefix(r.URL.Path, demoPath) {
            token := strings.TrimPrefix(r.URL.Path, demoPath)
            w.Header().Set("Cache-Control", "no-store")
            w.Header().Set("Referrer-Policy", "no-referrer")
            w.Header().Set("X-Robots-Tag", "noindex, nofollow, noarchive")
            if r.Method != http.MethodGet || !d.accepts(token, now) {
                http.NotFound(w, r)
                return
            }
            http.SetCookie(w, &http.Cookie{Name: demoCookie, Value: token, Path: "/", Secure: true,
                HttpOnly: true, SameSite: http.SameSiteLaxMode, Expires: d.until, MaxAge: int(d.until.Sub(now).Seconds())})
            http.Redirect(w, r, "/", http.StatusSeeOther)
            return
        }
        // An organizer's independently authorized invitation remains unchanged.
        if d.private.privateAccess(r, now) {
            next.ServeHTTP(w, r)
            return
        }
        cookies := r.CookiesNamed(demoCookie)
        if len(cookies) != 1 || !d.accepts(cookies[0].Value, now) {
            next.ServeHTTP(w, r)
            return
        }
        w.Header().Set("X-Robots-Tag", "noindex, nofollow, noarchive")
        w.Header().Set("Referrer-Policy", "no-referrer")
        audience := r.Method == http.MethodPost && r.URL.Path == "/api/audiencia/visita"
        if (r.Method != http.MethodGet && !audience) || r.Header.Get("Authorization") != "" {
            w.Header().Set("Cache-Control", "no-store")
            http.Error(w, "Demostración de solo lectura", http.StatusForbidden)
            return
        }
        if r.URL.Path == "/api/plantilla-publicada" {
            // Never disclose minors' names, even once the real roster is populated.
            w.Header().Set("Cache-Control", "no-store")
            w.Header().Set("Content-Type", "application/json; charset=utf-8")
            _, _ = io.WriteString(w, `{"players":[],"coaches":[]}`)
            return
        }
        if !audience && !demoReadPath(r.URL.Path) {
            w.Header().Set("Cache-Control", "no-store")
            http.Error(w, "Demostración de solo lectura", http.StatusForbidden)
            return
        }
        q := r.Clone(r.Context())
        if audience {q=q.WithContext(context.WithValue(q.Context(),audienceSourceKey{},"demo"))}
        q.Header.Del("Cookie")
        q.Header.Del("Authorization")
        issued := strconv.FormatInt(now.Unix(), 10)
        mac := hmac.New(sha256.New, d.private.invitation)
        _, _ = mac.Write([]byte("trofeu-preprod:" + issued))
        q.AddCookie(&http.Cookie{Name: invitationCookie, Value: issued+"."+hex.EncodeToString(mac.Sum(nil))})
        if q.URL.Path == "/api/publico" {
            d.snapshot.ServeHTTP(w, q)
            return
        }
        next.ServeHTTP(w, q)
    })
}

func redactDemoSnapshot(body []byte) ([]byte, error) {
    var doc map[string]json.RawMessage
    if err := json.Unmarshal(body, &doc); err != nil {
        return nil, err
    }
    var teams []map[string]json.RawMessage
    if err := json.Unmarshal(doc["teams"], &teams); err != nil {
        return nil, err
    }
    for _, team := range teams {
        delete(team, "photo_url")
    }
    cleaned, err := json.Marshal(teams)
    if err != nil {
        return nil, err
    }
    doc["teams"] = cleaned
    // Do not allow unexpected roster data from future snapshot revisions.
    delete(doc, "players")
    delete(doc, "coaches")
    delete(doc, "match_events")
    return json.Marshal(doc)
}


// The anonymous API has its own schema. New private fields must be explicitly
// approved for publication even when nested within a match or category.
func projectSpectatorSnapshot(body []byte) ([]byte, error) {
    var doc map[string]json.RawMessage
    if err := json.Unmarshal(body, &doc); err != nil {
        return nil, err
    }
    projected := make(map[string]json.RawMessage)
    if count, ok := doc["matchCount"]; ok {
        projected["matchCount"] = count
    }
    for key, fields := range map[string]string{
        "categories": "id name birth_years",
        "teams": "id category_id name group_name crest_url crest_revision",
        "venues": "id name address maps_url",
        "pitches": "id venue_id name formats active",
        "matches": "id category_id phase group_name home_team_id away_team_id home_source away_source kickoff_at pitch_id venue status home_score away_score home_penalties away_penalties home_fair_play away_fair_play",
        "groups": "category group complete confirmed order unresolved",
    } {
        value, ok := doc[key]
        if !ok {
            continue
        }
        var rows []map[string]json.RawMessage
        if err := json.Unmarshal(value, &rows); err != nil {
            return nil, err
        }
        for i, row := range rows {
            rows[i] = spectatorFields(row, fields)
        }
        clean, err := json.Marshal(rows)
        if err != nil {
            return nil, err
        }
        projected[key] = clean
    }
    if value, ok := doc["u11Second"]; ok {
        var second map[string]json.RawMessage
        if err := json.Unmarshal(value, &second); err != nil {
            return nil, err
        }
        clean := spectatorFields(second, "status group team criterion tied")
        var candidates []map[string]json.RawMessage
        if raw, ok := second["candidates"]; ok {
            if err := json.Unmarshal(raw, &candidates); err != nil {
                return nil, err
            }
            for i, row := range candidates {
                candidates[i] = spectatorFields(row, "group team played points gd fp against")
            }
            data, err := json.Marshal(candidates)
            if err != nil {
                return nil, err
            }
            clean["candidates"] = data
        }
        result, err := json.Marshal(clean)
        if err != nil {
            return nil, err
        }
        projected["u11Second"] = result
    }
    return json.Marshal(projected)
}

func spectatorFields(row map[string]json.RawMessage, fields string) map[string]json.RawMessage {
    result := make(map[string]json.RawMessage)
    for _, key := range strings.Fields(fields) {
        if value, ok := row[key]; ok {
            result[key] = value
        }
    }
    return result
}
