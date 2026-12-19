package main

import (
 "fmt"
 "net/http"
 "net/http/httptest"
 "strings"
 "testing"
 "time"
)

func TestReleaseSeparatesSpectatorsAndOrganization(t *testing.T) {
 backend:=httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter,_ *http.Request){
  fmt.Fprint(w,`{"matchCount":1,"matches":[{"id":"test"}],"teams":[]}`)
 }))
 defer backend.Close()
 now:=time.Now()
 private:=&feed{origin:backend.URL,client:backend.Client(),previewHost:"fixture.onrender.com", invitation:[]byte(strings.Repeat("x",32))}
 viewer:=&feed{origin:backend.URL,client:backend.Client(),previewHost:private.previewHost,invitation:private.invitation,demoRedact:true}
 release:=demoAccess{private:private,snapshot:viewer,now:func()time.Time{return now}}
 handler:=release.releaseSpectators(http.HandlerFunc(func(w http.ResponseWriter,r *http.Request){
  if private.privateAccess(r,now) {w.WriteHeader(204);return}
  w.WriteHeader(401)
 }))
 for _,tc:=range []struct{method,path,bearer string; expected int}{
  {"GET","/","",204},{"GET","/api/publico","",200},{"GET","/api/plantilla-publicada","",200},
  {"GET","/api/organizacion/premios","",401},{"GET","/api/organizacion/audiencia","",401},
  {"GET","/sandbox/rest/v1/players","",401},{"POST","/sandbox/rest/v1/match_events","",401},
  {"POST","/api/publico","",401},{"GET","/api/publico","invalid",401},
  {"GET","/demostracion/anything","",401},
 }{
  r:=httptest.NewRequest(tc.method,"https://"+private.previewHost+tc.path,nil)
  if tc.bearer!=""{r.Header.Set("Authorization","Bearer "+tc.bearer)}
  w:=httptest.NewRecorder()
  handler.ServeHTTP(w,r)
  if w.Code!=tc.expected || w.Header().Get("Set-Cookie")!="" {t.Errorf("%s %s: %d",tc.method,tc.path,w.Code)}
  if tc.path=="/api/plantilla-publicada" && w.Body.String()!=`{"players":[],"coaches":[]}` {t.Fatal("roster response was not empty")}
 }
}
