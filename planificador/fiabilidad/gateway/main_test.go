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

func TestSnapshotCompressionAndFailure(t *testing.T) {
	body := `{"matches":[` + strings.Repeat(`{},`, 145) + `{}]}`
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
