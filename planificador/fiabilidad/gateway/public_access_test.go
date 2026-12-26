package main

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

func TestOfficialSpectatorPolicy(t *testing.T) {
	host := "example.onrender.com"
	key := []byte("fixture-invitation-do-not-use-on-render")
	now := time.Now().Truncate(time.Second)
	private := &feed{previewHost: host, invitation: key}
	backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !private.privateAccess(r, now) || r.Header.Get("Authorization") != "" {
			t.Error("invalid internal snapshot admission")
			w.WriteHeader(401)
			return
		}
		fmt.Fprint(w, `{"matchCount":1,"matches":[{"id":"fixture","internal_note":"non-approved-match"}],"teams":[{"id":"team","crest_url":"/api/escudos?id=team&v=1","photo_url":"non-approved-photo"}],"players":[{"full_name":"non-approved-player"}],"match_events":[{}],"private_future_field":"non-approved-root","u11Second":{"status":"pending","candidates":[{"team":"team","gd":2,"private":"non-approved-candidate"}]}}`)
	}))
	defer backend.Close()
	viewer := &feed{origin: backend.URL, client: backend.Client(), previewHost: host, invitation: key, spectatorProjection: true}
	access := publicAccess{private: private, snapshot: viewer, until: now.Add(time.Hour), now: func() time.Time { return now }}
	calls := 0
	upstream := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls++
		if r.URL.Path == "/acceso" || r.URL.Path == "/healthz" {
			if _, err := r.Cookie(invitationCookie); err == nil { t.Error("invitation minted for entry or health") }
			w.WriteHeader(200)
			return
		}
		if !private.privateAccess(r, now) { t.Error("missing valid internal invitation"); w.WriteHeader(401); return }
		if _, err := r.Cookie("untrusted"); err == nil { t.Error("public client cookie forwarded") }
		if r.URL.Path == "/api/plantilla-publicada" {
			fmt.Fprint(w, `{"players":[{"shirt_number":7,"full_name":"fixture approved"}],"coaches":[]}`)
			return
		}
		if r.URL.Path == "/api/audiencia/visita" && r.Header.Get("X-Trofeu-Audience") != "public" { t.Error("audience incorrectly classified") }
		if r.URL.Path == "/api/organizacion/premios" && r.Header.Get("Authorization") != "Bearer staff-fixture" { t.Error("staff authorization lost") }
		w.WriteHeader(204)
	})
	lane := audienceLane(upstream, private, false)
	mux := http.NewServeMux()
	mux.Handle("/api/audiencia/visita", lane)
	mux.Handle("/", upstream)
	hit := func(route http.Handler, method, path, auth string, cookie *http.Cookie) *httptest.ResponseRecorder {
		r := httptest.NewRequest(method, "https://"+host+path, strings.NewReader("{}"))
		if auth != "" { r.Header.Set("Authorization", auth) }
		if cookie != nil { r.AddCookie(cookie) }
		w := httptest.NewRecorder()
		route.ServeHTTP(w, r)
		return w
	}
	route := access.middleware(mux)
	for _, path := range []string{"/", "/index.html", "/api/escudos?id=team&v=1", "/api/equipaciones?team=team", "/api/contenidos", "/lib/quiz/quiz-ui.mjs", "/lib/quiz/Trofeu_Quiz_Challenge_2026.json", "/lib/ibiza/dalt-vila.webp", "/lib/actualizacion-publica.mjs"} {
		if out := hit(route, "GET", path, "", &http.Cookie{Name:"untrusted", Value:"fixture"}); out.Code != 204 || out.Header().Get("Set-Cookie") != "" { t.Errorf("public GET %s: %d", path, out.Code) }
	}
	if out := hit(route, "POST", "/api/audiencia/visita", "", nil); out.Code != 204 { t.Fatal("audience denied") }
	for _, path := range []string{"/acceso", "/healthz"} {
		if out := hit(route, "GET", path, "", nil); out.Code != 200 { t.Errorf("entry %s rejected", path) }
	}
	before := calls
	for _, tc := range []struct{method, path, auth string}{
		{"GET", "/api/organizacion/premios", ""}, {"POST", "/api/organizacion/voto-rival", ""},
		{"GET", "/api/organizacion/audiencia", ""}, {"GET", "/api/plantillas/existing?team=team", ""},
		{"GET", "/sandbox/rest/v1/players", ""}, {"GET", "/sandbox/rest/v1/match_events", "Bearer forged"},
		{"PATCH", "/sandbox/rest/v1/matches", ""}, {"POST", "/api/planificador/score", ""},
		{"POST", "/sandbox/rest/v1/rpc/operator_add_event", ""}, {"POST", "/sandbox/auth/v1/token", ""},
		{"POST", "/api/escudos", ""}, {"POST", "/api/equipaciones", ""},
		{"POST", "/api/plantilla-publicada", ""}, {"POST", "/api/publico", ""},
		{"GET", "/api/publico", "Bearer forged"}, {"GET", "/api/publico/../organizacion/premios", ""},
		{"GET", "/api/%70ublico", ""}, {"GET", "/api/organizacion/premios", "Bearer forged"},
	} {
		if out := hit(route, tc.method, tc.path, tc.auth, nil); out.Code != 401 { t.Errorf("%s %s got %d", tc.method, tc.path, out.Code) }
	}
	if calls != before { t.Fatal("blocked requests reached upstream") }
	if out := hit(route, "GET", "/api/plantilla-publicada?team=team", "", nil); out.Code != 200 || out.Body.String() != `{"players":[],"coaches":[]}` || calls != before { t.Fatal("disabled published squads reached database") }
	if out := hit(route, "GET", "/api/publico", "", nil); out.Code != 200 || !strings.Contains(out.Body.String(), "crest_url") || strings.Contains(out.Body.String(), "non-approved") || strings.Contains(out.Body.String(), "match_events") { t.Fatal("snapshot was not sanitized") }
	if out := hit(route, "GET", "/api/publico", "Bearer forged", nil); out.Code != 401 { t.Fatal("warm snapshot bypassed admission") }
	wrong := httptest.NewRequest("GET", "https://other.onrender.com/api/publico", nil)
	w := httptest.NewRecorder(); route.ServeHTTP(w, wrong)
	if w.Code != 403 { t.Fatal("wrong host accepted") }
	w = httptest.NewRecorder(); route.ServeHTTP(w, httptest.NewRequest("GET", "http://127.0.0.1:10000/healthz", nil))
	if w.Code != 200 { t.Fatal("platform health probe rejected") }
	access.publishedSquads = true
	route = access.middleware(mux)
	if out := hit(route, "GET", "/api/plantilla-publicada?team=team", "", nil); out.Code != 200 || !strings.Contains(out.Body.String(), "fixture approved") { t.Fatal("authorized published roster route not forwarded") }
	// An existing valid staff invitation passes through without modification.
	issued := fmt.Sprint(now.Unix())
	mac := hmac.New(sha256.New, key); fmt.Fprint(mac, "trofeu-preprod:"+issued)
	staff := &http.Cookie{Name: invitationCookie, Value: issued+"."+hex.EncodeToString(mac.Sum(nil))}
	if out := hit(route, "GET", "/api/organizacion/premios", "Bearer staff-fixture", staff); out.Code != 204 { t.Fatal("staff permission path disrupted") }
    access.until = now
    closed := access.middleware(mux)
    for _, path := range []string{"/", "/api/publico", "/api/escudos?id=team", "/api/plantilla-publicada?team=team"} {
        if out := hit(closed, "GET", path, "", nil); out.Code != 401 {
            t.Errorf("expired spectator window: %s returned %d", path, out.Code)
        }
    }
    if out := hit(closed, "GET", "/api/organizacion/premios", "Bearer staff-fixture", staff); out.Code != 204 {
        t.Fatal("deadline affected the staff")
    }
	// Even when squads are enabled, demonstration cookies must remain redacted.
	token := strings.Repeat("a", 64)
	demo := demoAccess{digest: sha256.Sum256([]byte(token)), until: now.Add(time.Hour), now: access.now, private: private, snapshot: viewer}
	if out := hit(demo.middleware(route), "GET", "/api/plantilla-publicada?team=team", "", &http.Cookie{Name:demoCookie, Value:token}); out.Code != 200 || out.Body.String() != `{"players":[],"coaches":[]}` { t.Fatal("demo exposed roster") }
}

func TestPublicOnlyCrestIsReadOnly(t *testing.T) {
	route := publicOnly(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }))
	for _, tc := range []struct{method, path string; want int}{
		{"GET", "/api/escudos?id=team&v=1", 204}, {"POST", "/api/escudos", 404},
		{"GET", "/api/plantilla-publicada?team=team", 404}, {"GET", "/api/organizacion/premios", 404},
	} {
		w := httptest.NewRecorder(); route.ServeHTTP(w, httptest.NewRequest(tc.method, tc.path, nil))
		if w.Code != tc.want { t.Errorf("%s %s: %d != %d", tc.method, tc.path, w.Code, tc.want) }
	}
}

func TestSpectatorQueueDoesNotConsumeStaffLane(t *testing.T) {
	now := time.Now().Truncate(time.Second)
	host := "example.onrender.com"
	private := &feed{previewHost: host, invitation: []byte("fixture-invitation-do-not-use-on-render")}
	access := publicAccess{private: private, until: now.Add(time.Hour), now: func() time.Time { return now }}
	entered, release, done := make(chan struct{}), make(chan struct{}), make(chan struct{})
	upstream := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !private.privateAccess(r, now) { t.Error("upstream invitation missing") }
		if r.URL.Path == "/api/escudos" { close(entered); <-release }
		w.WriteHeader(204)
	})
	route := access.middleware(reserveOperations(upstream, 1, 1, 1))
	go func() {
		defer close(done)
		route.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "https://"+host+"/api/escudos", nil))
	}()
	select { case <-entered: case <-time.After(time.Second): t.Fatal("spectator did not enter public lane") }
	defer func(){ close(release); <-done }()
	w := httptest.NewRecorder(); route.ServeHTTP(w, httptest.NewRequest("GET", "https://"+host+"/api/equipaciones", nil))
	if w.Code != 503 { t.Fatalf("public lane not saturated: %d", w.Code) }
	issued := fmt.Sprint(now.Unix())
	mac := hmac.New(sha256.New, private.invitation); fmt.Fprint(mac, "trofeu-preprod:"+issued)
	staff := httptest.NewRequest("POST", "https://"+host+"/api/organizacion/voto-rival", strings.NewReader("{}"))
	staff.AddCookie(&http.Cookie{Name: invitationCookie, Value: issued+"."+hex.EncodeToString(mac.Sum(nil))})
	staff.Header.Set("Authorization", "Bearer fixture")
	w = httptest.NewRecorder(); route.ServeHTTP(w, staff)
	if w.Code != 204 { t.Fatalf("staff lane blocked by spectators: %d", w.Code) }
}

func TestTournamentDomainsKeepIndependentOriginAndAdmissionChecks(t *testing.T) {
	now := time.Now().Truncate(time.Second)
	private := &feed{previewHost: tournamentRenderHost}
	access := publicAccess{private: private, control: &spectatorSwitch{}, until: now.Add(time.Hour), now: func() time.Time { return now }}
	handler := access.middleware(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusOK)
	}))
	for _, tc := range []struct {
		host, method, path, origin string
		want int
	}{
		{tournamentRenderHost, "GET", "/acceso", "", 200},
		{tournamentOfficialHost, "GET", "/acceso", "", 200},
		{tournamentOfficialHost, "GET", "/api/publico", "", 401},
		{tournamentRenderHost, "GET", "/api/publico", "", 401},
		{tournamentOfficialHost, "POST", spectatorControlPath, "https://" + tournamentRenderHost, 403},
		{tournamentOfficialHost + ".invalid.test", "GET", "/acceso", "", 403},
		{tournamentOfficialHost + ":443", "GET", "/acceso", "", 403},
	} {
		request := httptest.NewRequest(tc.method, "https://"+tc.host+tc.path, nil)
		request.Header.Set("Origin", tc.origin)
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		if response.Code != tc.want {
			t.Errorf("%s %s%s returned %d, want %d", tc.method, tc.host, tc.path, response.Code, tc.want)
		}
	}
	isolated := &feed{previewHost: "fixture.onrender.com"}
	if isolated.acceptsHost(tournamentOfficialHost) {
		t.Fatal("the isolated service must not accept the official domain")
	}
}

func TestClosedBrowserNavigationGetsAccessForm(t *testing.T) {
	now := time.Now()
	private := &feed{previewHost: tournamentRenderHost}
	access := publicAccess{private: private, control: &spectatorSwitch{}, until: now.Add(time.Hour), now: func() time.Time { return now }}
	handler := access.middleware(http.HandlerFunc(func(_ http.ResponseWriter, _ *http.Request) {
		t.Error("anonymous closed request reached the backend")
	}))
	for _, tc := range []struct {
		path string
		want int
	}{
		{"/", http.StatusSeeOther},
		{"/api/publico", http.StatusUnauthorized},
	} {
		request := httptest.NewRequest(http.MethodGet, "https://"+tournamentOfficialHost+tc.path, nil)
		request.Header.Set("Accept", "text/html")
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, request)
		if response.Code != tc.want {
			t.Errorf("%s returned %d, want %d", tc.path, response.Code, tc.want)
		}
		if tc.path == "/" && response.Header().Get("Location") != "/acceso" {
			t.Error("expected a same-origin access form")
		}
	}
}

func TestOpenTournamentLeavesRenderAliasPrivate(t *testing.T) {
	now := time.Now()
	private := &feed{previewHost: tournamentRenderHost, invitation: []byte("fixture")}
	control := &spectatorSwitch{}
	control.opened.Store(true)
	access := publicAccess{private: private, control: control, until: now.Add(time.Hour), now: func() time.Time { return now }}
	handler := access.middleware(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusOK)
	}))
	for host, expected := range map[string]int{tournamentOfficialHost: http.StatusOK, tournamentRenderHost: http.StatusUnauthorized} {
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "https://"+host+"/", nil))
		if w.Code != expected {
			t.Errorf("%s returned %d, want %d", host, w.Code, expected)
		}
	}
}

func TestOfficialIndividualOrganizationAdmission(t *testing.T) {
	now := time.Now()
	private := &feed{previewHost: tournamentRenderHost}
	access := publicAccess{private: private, until: now.Add(time.Hour), control: &spectatorSwitch{}, now: func() time.Time { return now }}
	route := access.middleware(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(202)
	}))
	for _, c := range []struct {
		host, method, path, auth, origin string
		want                             int
	}{
		{tournamentOfficialHost, "POST", "/sandbox/auth/v1/token", "", "https://" + tournamentOfficialHost, 202},
		{tournamentOfficialHost, "POST", "/sandbox/auth/v1/token", "", "https://other.invalid", 401},
		{tournamentRenderHost, "POST", "/sandbox/auth/v1/token", "", "https://" + tournamentRenderHost, 401},
		{tournamentOfficialHost, "GET", "/sandbox/rest/v1/field_assignments", "Bearer fixture", "", 202},
		{tournamentOfficialHost, "POST", "/sandbox/rest/v1/rpc/operator_match_status", "Bearer fixture", "https://" + tournamentOfficialHost, 202},
		{tournamentOfficialHost, "POST", "/sandbox/rest/v1/rpc/operator_match_status", "", "https://" + tournamentOfficialHost, 401},
		{tournamentOfficialHost, "POST", "/sandbox/rest/v1/rpc/operator_match_status", "Bearer fixture", "https://other.invalid", 401},
		{tournamentOfficialHost, "GET", "/sandbox/rest/v1/../auth/v1/token", "Bearer fixture", "", 401},
		{tournamentOfficialHost, "GET", "/sandbox/rest/v1/%70layers", "Bearer fixture", "", 401},
		{tournamentOfficialHost, "GET", "/api/publico", "Bearer fixture", "", 401},
	} {
		req := httptest.NewRequest(c.method, "https://"+c.host+c.path, nil)
		req.Header.Set("Authorization", c.auth)
		req.Header.Set("Origin", c.origin)
		w := httptest.NewRecorder()
		route.ServeHTTP(w, req)
		if w.Code != c.want {
			t.Errorf("%s %s: got %d want %d", c.method, c.path, w.Code, c.want)
		}
	}
}
