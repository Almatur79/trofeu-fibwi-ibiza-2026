package main

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestPrivateSnapshotChecksInvitationBeforeWarmCache(t *testing.T) {
	host := "example.onrender.com"
	key := []byte("fixture-invitation-do-not-use-on-render")
	requests := 0
	upstream := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		requests++
		if r.Host != host {
			t.Errorf("wrong upstream host")
		}
		if _, err := r.Cookie(invitationCookie); err != nil {
			t.Errorf("upstream invitation absent")
		}
		fmt.Fprint(w, `{"matchCount":1,"matches":[{"id":"fixture"}]}`)
	}))
	defer upstream.Close()
	f := &feed{origin: upstream.URL, client: upstream.Client(), previewHost: host, invitation: key}
	signed := func(when time.Time) string {
		issued := fmt.Sprint(when.Unix())
		mac := hmac.New(sha256.New, key)
		fmt.Fprint(mac, "trofeu-preprod:"+issued)
		return issued + "." + hex.EncodeToString(mac.Sum(nil))
	}
	now := time.Now()
	for _, tc := range []struct {
		host, cookie string
		want, hits   int
	}{
		{host, "", 401, 0},
		{host, signed(now), 200, 1},
		{host, signed(now), 200, 1},
		{host, "", 401, 1},
		{host, signed(now.Add(-5 * time.Hour)), 401, 1},
		{"other.onrender.com", signed(now), 401, 1},
	} {
		req := httptest.NewRequest(http.MethodGet, "https://"+tc.host+"/api/publico", nil)
		if tc.cookie != "" {
			req.AddCookie(&http.Cookie{Name: invitationCookie, Value: tc.cookie})
		}
		out := httptest.NewRecorder()
		f.ServeHTTP(out, req)
		if out.Code != tc.want || requests != tc.hits || out.Header().Get("Cache-Control") != "no-store" {
			t.Fatalf("status=%d hits=%d, wanted %d and %d", out.Code, requests, tc.want, tc.hits)
		}
	}
	f.revision.Add(1)
	req := httptest.NewRequest(http.MethodGet, "https://"+host+"/api/publico", nil)
	req.AddCookie(&http.Cookie{Name: invitationCookie, Value: signed(now)})
	f.ServeHTTP(httptest.NewRecorder(), req)
	if requests != 2 {
		t.Fatal("a sports update must invalidate the cache")
	}
}
