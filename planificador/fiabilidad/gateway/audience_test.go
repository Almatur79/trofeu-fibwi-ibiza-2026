package main

import (
	"context"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestAudienceSourceOverridesClientHeader(t *testing.T) {
	for _, tc := range []struct {
		public bool
		demo   bool
		want   string
	}{
		{false, false, "technical"},
		{false, true, "demo"},
		{true, false, "public"},
	} {
		got := ""
		next := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			got = r.Header.Get("X-Trofeu-Audience")
			w.WriteHeader(204)
		})
		lane := audienceLane(next, &feed{}, tc.public)
		req := httptest.NewRequest(http.MethodPost, "/api/audiencia/visita", strings.NewReader("{}"))
		req.Header.Set("X-Trofeu-Audience", "forged")
		if tc.demo {
			req = req.WithContext(context.WithValue(req.Context(), audienceSourceKey{}, "demo"))
		}
		out := httptest.NewRecorder()
		lane(out, req)
		if out.Code != 204 || got != tc.want {
			t.Fatalf("status=%d channel=%q, expected 204 and %q", out.Code, got, tc.want)
		}
	}
}

func TestAudienceIPRejectsUnprovenHeaders(t *testing.T) {
    for _, tc := range []struct{cf, xff, want string}{
        {"8.8.8.8","198.51.100.1, 8.8.8.8","8.8.8.8"},
        {"8.8.8.8","8.8.4.4",""},
        {"8.8.8.8, 8.8.4.4","8.8.8.8",""},
        {"10.0.0.1","10.0.0.1",""},
        {"","8.8.8.8",""},
    } {
        h:=http.Header{}
        h.Set("CF-Connecting-IP",tc.cf)
        h.Set("X-Forwarded-For",tc.xff)
        if got:=audienceIP(h);got!=tc.want {t.Fatalf("expected %q, got %q",tc.want,got)}
    }
}

func TestAudienceClientCannotSetInternalAddress(t *testing.T) {
    next:=http.HandlerFunc(func(w http.ResponseWriter,r *http.Request){
        if r.Header.Get("X-Trofeu-Audience-IP")!="" {t.Fatal("untrusted header forwarded")}
        w.WriteHeader(204)
    })
    lane:=audienceLane(next,&feed{},false)
    req:=httptest.NewRequest(http.MethodPost,"/api/audiencia/visita",strings.NewReader("{}"))
    req.Header.Set("X-Trofeu-Audience-IP","8.8.8.8")
    out:=httptest.NewRecorder()
    lane(out,req)
    if out.Code!=204 {t.Fatal(out.Code)}
}
