package main

import (
	"compress/gzip"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func snapshotJSON(count int) string {
	rows := make([]string, count)
	for i := range rows {
		rows[i] = fmt.Sprintf(`{"id":"test-%d"}`, i)
	}
	return fmt.Sprintf(`{"matchCount":%d,"matches":[%s]}`, count, strings.Join(rows, ","))
}

func TestSnapshotInventoryContract(t *testing.T) {
	for _, test := range []struct {
		body string
		want int
	}{
		{snapshotJSON(140), 200}, {snapshotJSON(143), 200}, {snapshotJSON(146), 200},
		{`{"matchCount":143,"matches":[{"id":"a"}]}`, 503},
		{`{"matchCount":2,"matches":[{"id":"a"},{"id":"a"}]}`, 503},
	} {
		up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
			fmt.Fprint(w, test.body)
		}))
		f := &feed{origin: up.URL, client: up.Client()}
		out := httptest.NewRecorder()
		f.ServeHTTP(out, httptest.NewRequest(http.MethodGet, "/api/publico", nil))
		up.Close()
		if out.Code != test.want {
			t.Fatalf("snapshot: got %d, want %d", out.Code, test.want)
		}
	}
}

func TestSnapshotCompressionAndFailure(t *testing.T) {
	body := snapshotJSON(146)
	var failed atomic.Bool
	var calls atomic.Int32
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls.Add(1)
		if failed.Load() {
			http.Error(w, "upstream offline", 503)
			return
		}
		fmt.Fprint(w, body)
	}))
	defer server.Close()
	f := &feed{origin: server.URL, client: server.Client()}
	request := httptest.NewRequest(http.MethodGet, "/api/publico", nil)
	request.Header.Set("Accept-Encoding", "gzip")
	first := httptest.NewRecorder()
	f.ServeHTTP(first, request)
	reader, err := gzip.NewReader(first.Body)
	if err != nil {
		t.Fatal(err)
	}
	decoded, err := io.ReadAll(reader)
	reader.Close()
	if err != nil || first.Code != 200 || string(decoded) != body {
		t.Fatal("invalid compressed snapshot")
	}
	failed.Store(true)
	second := httptest.NewRecorder()
	f.ServeHTTP(second, request)
	if second.Code != 200 || calls.Load() != 1 {
		t.Fatal("unexpected cache refresh")
	}
	old := f.saved.Load()
	f.saved.Store(&snapshot{plain: old.plain, compressed: old.compressed, created: time.Now().Add(-refreshInterval)})
	for i := 0; i < 20; i++ {
		out := httptest.NewRecorder()
		f.ServeHTTP(out, request)
		if out.Code != 200 || out.Header().Get("X-Trofeu-Snapshot-Age") == "" {
			t.Fatal("warm reads must keep serving the previous snapshot")
		}
	}
	f.mu.Lock()
	if calls.Load() != 2 {
		t.Fatal("expected a single background attempt")
	}
	f.saved.Store(&snapshot{plain: old.plain, compressed: old.compressed, created: time.Now().Add(-maxSnapshotAge)})
	f.mu.Unlock()
	out := httptest.NewRecorder()
	f.ServeHTTP(out, request)
	if out.Code != 503 || out.Header().Get("Retry-After") == "" || calls.Load() != 2 {
		t.Fatal("expired snapshot must fail closed during backoff")
	}
	failed.Store(false)
	f.mu.Lock()
	f.retryAfter = time.Time{}
	f.mu.Unlock()
	f.ServeHTTP(httptest.NewRecorder(), request)
	f.mu.Lock()
	defer f.mu.Unlock()
	out = httptest.NewRecorder()
	f.ServeHTTP(out, request)
	if out.Code != 200 || out.Header().Get("X-Trofeu-Snapshot-Age") != "0" || calls.Load() != 3 {
		t.Fatal("snapshot did not recover")
	}
}

func TestAnonymousPageSaturationLeavesLoginAndActaCapacity(t *testing.T) {
	entered := make(chan struct{})
	release := make(chan struct{})
	done := make(chan struct{})
	defer close(release)
	gateway := reserveOperations(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/" {
			close(entered)
			<-release
		}
		w.WriteHeader(http.StatusOK)
	}), 1, 1, 1)
	go func() {
		gateway.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest(http.MethodGet, "/", nil))
		close(done)
	}()
	select {
	case <-entered:
	case <-time.After(time.Second):
		t.Fatal("anonymous slot not occupied")
	}
	for _, check := range []struct {
		method, path, bearer string
		code                 int
	}{
		{http.MethodGet, "/index.html", "", 503},
		{http.MethodPost, "/sandbox/auth/v1/token", "", 200},
		{http.MethodPost, "/sandbox/rest/v1/rpc/operator_add_event", "Bearer test", 200},
	} {
		req := httptest.NewRequest(check.method, check.path, nil)
		req.Header.Set("Authorization", check.bearer)
		response := httptest.NewRecorder()
		gateway.ServeHTTP(response, req)
		if response.Code != check.code {
			t.Fatalf("%s: got %d want %d", check.path, response.Code, check.code)
		}
	}
}

func TestPublicListenerCannotReachOperations(t *testing.T) {
	next := http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusNoContent)
	})
	for _, c := range []struct {
		method, path, auth string
		want               int
	}{
		{"GET", "/", "", 204},
		{"GET", "/api/publico", "", 204},
		{"HEAD", "/api/contenidos", "", 204},
		{"GET", "/api/publico", "Bearer untrusted", 404},
		{"POST", "/api/publico", "", 404},
		{"POST", "/sandbox/auth/v1/token", "", 404},
		{"GET", "/sandbox/rest/v1/players", "", 404},
		{"PATCH", "/sandbox/rest/v1/matches", "", 404},
		{"GET", "/api/planificador/state", "", 404},
		{"POST", "/api/planificador/change", "", 404},
	} {
		r := httptest.NewRequest(c.method, c.path, nil)
		r.Header.Set("Authorization", c.auth)
		w := httptest.NewRecorder()
		publicOnly(next).ServeHTTP(w, r)
		if w.Code != c.want {
			t.Errorf("%s %s: got %d, want %d", c.method, c.path, w.Code, c.want)
		}
	}
}

func TestSlowSnapshotLeavesSportsRouteAvailable(t *testing.T) {
	entered := make(chan struct{})
	release := make(chan struct{})
	var refreshes atomic.Int32
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		refreshes.Add(1)
		close(entered)
		<-release
		fmt.Fprint(w, snapshotJSON(145))
	}))
	defer up.Close()
	defer close(release)
	f := &feed{origin: up.URL, client: up.Client()}
	f.saved.Store(&snapshot{plain: []byte(snapshotJSON(145)), created: time.Now().Add(-refreshInterval)})
	router := http.NewServeMux()
	router.Handle("/api/publico", f)
	router.Handle("/", reserveOperations(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(204)
	}), 1, 1, 1))

	view := func() {
		out := httptest.NewRecorder()
		router.ServeHTTP(out, httptest.NewRequest(http.MethodGet, "/api/publico", nil))
		if out.Code != 200 {
			t.Errorf("warm snapshot returned %d", out.Code)
		}
	}
	view()
	select {
	case <-entered:
	case <-time.After(time.Second):
		t.Fatal("refresh did not start")
	}
	done := make(chan struct{})
	go func() {
		defer close(done)
		for i := 0; i < 500; i++ {
			view()
		}
		req := httptest.NewRequest(http.MethodPost, "/sandbox/rest/v1/rpc/operator_add_event", nil)
		req.Header.Set("Authorization", "Bearer fixture")
		out := httptest.NewRecorder()
		router.ServeHTTP(out, req)
		if out.Code != 204 {
			t.Errorf("sports route returned %d", out.Code)
		}
	}()
	select {
	case <-done:
	case <-time.After(time.Second):
		t.Fatal("requests waited for the blocked upstream refresh")
	}
	if refreshes.Load() != 1 {
		t.Fatal("spectator requests multiplied upstream refreshes")
	}
}

func TestSnapshotBudgetPreservesCriticalCapacity(t *testing.T) {
	budget := newSnapshotAdmission()
	// Empty the body budget without exhausting the separate request budget.
	budget.bodies.tokens = 0
	f := &feed{readBudget: budget}
	f.saved.Store(&snapshot{created: time.Now(), plain: make([]byte, 128*1024), etag: `W/"fixture"`})
	out := httptest.NewRecorder()
	f.ServeHTTP(out, httptest.NewRequest(http.MethodGet, "/api/publico", nil))
	if out.Code != 429 || out.Header().Get("Retry-After") == "" || out.Body.Len() != 0 {
		t.Fatalf("unbounded public response: %d", out.Code)
	}
	conditional := httptest.NewRequest(http.MethodGet, "/api/publico", nil)
	conditional.Header.Set("If-None-Match", `"fixture"`)
	out = httptest.NewRecorder()
	f.ServeHTTP(out, conditional)
	if out.Code != 304 || out.Body.Len() != 0 {
		t.Fatalf("full copies starved conditional requests: %d", out.Code)
	}
	out = httptest.NewRecorder()
	f.ServeHTTP(out, httptest.NewRequest(http.MethodHead, "/api/publico", nil))
	if out.Code != 200 || out.Body.Len() != 0 {
		t.Fatalf("full copies starved HEAD: %d", out.Code)
	}
	if !budget.bodies.allowCost(time.Now().Add(time.Second), 48, 150, 8) {
		t.Fatal("body budget did not recover")
	}
}

func TestSnapshotETagAvoidsTransferringUnchangedBody(t *testing.T) {
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		fmt.Fprint(w, snapshotJSON(145))
	}))
	defer up.Close()
	f := &feed{origin: up.URL, client: up.Client()}
	first := httptest.NewRecorder()
	f.ServeHTTP(first, httptest.NewRequest(http.MethodGet, "/api/publico", nil))
	tag := first.Header().Get("ETag")
	if first.Code != 200 || tag == "" {
		t.Fatal("snapshot must carry an entity tag")
	}
	second := httptest.NewRecorder()
	req := httptest.NewRequest(http.MethodGet, "/api/publico", nil)
	req.Header.Set("If-None-Match", tag)
	f.ServeHTTP(second, req)
	if second.Code != 304 || second.Body.Len() != 0 || second.Header().Get("X-Trofeu-Snapshot-Age") == "" {
		t.Fatal("unchanged snapshot transferred a body or lost its age")
	}
}

func TestRevalidatedSnapshotReusesCompressedBytesUntilResultsChange(t *testing.T) {
	var scored atomic.Bool
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		score := 0
		if scored.Load() {
			score = 1
		}
		fmt.Fprintf(w, `{"matchCount":1,"matches":[{"id":"test","home_score":%d}]}`, score)
	}))
	defer up.Close()
	f := &feed{origin: up.URL, client: up.Client()}
	req := httptest.NewRequest(http.MethodGet, "/api/publico", nil)
	first, err := f.refresh(req)
	if err != nil {
		t.Fatal(err)
	}
	same, err := f.refresh(req)
	if err != nil {
		t.Fatal(err)
	}
	if same.etag != first.etag || &same.compressed[0] != &first.compressed[0] || same.created.Before(first.created) {
		t.Fatal("unchanged feed must reuse compressed content and renew age")
	}
	scored.Store(true)
	changed, err := f.refresh(req)
	if err != nil {
		t.Fatal(err)
	}
	if changed.etag == same.etag || &changed.compressed[0] == &same.compressed[0] {
		t.Fatal("a new score must generate a new response")
	}
}

func TestColdReadersShareOneRefresh(t *testing.T) {
 started, release := make(chan struct{}), make(chan struct{})
 var calls atomic.Int32
 backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
  if calls.Add(1)==1 {close(started)}
  <-release
  fmt.Fprint(w, `{"matchCount":1,"matches":[{"id":"test"}]}`)
 }))
 defer backend.Close()
 f := &feed{origin:backend.URL,client:backend.Client()}
 hits := make(chan int, 2)
 get := func() {
  w := httptest.NewRecorder()
  f.ServeHTTP(w,httptest.NewRequest(http.MethodGet,"/api/publico",nil))
  hits <- w.Code
 }
 go get()
 <-started
 go get()
 select {
 case status:=<-hits:
  close(release)
  t.Fatalf("cold reader did not wait for the in-flight request: %d",status)
 case <-time.After(100*time.Millisecond):
  close(release)
 }
 for i:=0;i<2;i++ {
  if status:=<-hits;status!=200 {t.Errorf("status=%d",status)}
 }
 if calls.Load()!=1 {t.Errorf("backend calls=%d",calls.Load())}
}

func TestExpiredReadersShareOneRefreshWithoutAvoidable503(t *testing.T) {
 started, release := make(chan struct{}), make(chan struct{})
 var calls atomic.Int32
 backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
  n := calls.Add(1)
  if n == 2 { close(started); <-release }
  fmt.Fprint(w, snapshotJSON(145))
 }))
 defer backend.Close()
 f := &feed{origin:backend.URL, client:backend.Client()}
 first := httptest.NewRecorder()
 f.ServeHTTP(first, httptest.NewRequest(http.MethodGet,"/api/publico",nil))
 if first.Code != 200 {t.Fatalf("prime status=%d",first.Code)}
 expired := *f.saved.Load()
 expired.created = time.Now().Add(-maxSnapshotAge-time.Second)
 f.saved.Store(&expired)

 hits := make(chan int, 6)
 get := func() {
  w := httptest.NewRecorder()
  f.ServeHTTP(w,httptest.NewRequest(http.MethodGet,"/api/publico",nil))
  hits <- w.Code
 }
 go get()
 select {
 case <-started:
 case <-time.After(time.Second):
  close(release)
  t.Fatal("no refresh began after expiry")
 }
 for i:=0;i<5;i++ {go get()}
 select {
 case code:=<-hits:
  close(release)
  t.Fatalf("expired reader returned before the refresh: %d",code)
 case <-time.After(100*time.Millisecond):
  close(release)
 }
 for i:=0;i<6;i++ {
  select {
  case code:=<-hits: if code != 200 {t.Errorf("status=%d",code)}
  case <-time.After(4*time.Second): t.Fatal("reader did not finish")
  }
 }
 if calls.Load()!=2 {t.Errorf("backend calls=%d, want initial+one refresh", calls.Load())}
}

func TestExpiredSnapshotStillFailsClosedOnRealOutage(t *testing.T) {
 var failing atomic.Bool
 backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
  if failing.Load() {http.Error(w,"unavailable",503); return}
  fmt.Fprint(w,snapshotJSON(145))
 }))
 defer backend.Close()
 f := &feed{origin:backend.URL,client:backend.Client()}
 f.ServeHTTP(httptest.NewRecorder(),httptest.NewRequest(http.MethodGet,"/api/publico",nil))
 expired := *f.saved.Load()
 expired.created = time.Now().Add(-maxSnapshotAge-time.Second)
 f.saved.Store(&expired)
 failing.Store(true)
 w := httptest.NewRecorder()
 f.ServeHTTP(w,httptest.NewRequest(http.MethodGet,"/api/publico",nil))
 if w.Code!=503 || w.Header().Get("Retry-After")!="5" {
  t.Fatalf("outage not failed closed: %d",w.Code)
 }
}
