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
	f.saved.expires = time.Time{}
	for i := 0; i < 2; i++ {
		out := httptest.NewRecorder()
		f.ServeHTTP(out, request)
		if out.Code != 503 || out.Header().Get("Retry-After") == "" {
			t.Fatal("expected unavailable")
		}
	}
	if calls.Load() != 2 {
		t.Fatal("failed service contacted too frequently")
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
