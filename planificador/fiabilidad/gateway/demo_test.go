
package main

import (
    "crypto/sha256"
    "encoding/json"
    "fmt"
    "net/http"
    "net/http/httptest"
    "strings"
    "testing"
    "time"
)

func TestDemoScope(t *testing.T) {
    token := strings.Repeat("a",64)
    now := time.Now().Truncate(time.Second)
    host := "example.onrender.com"
    key := []byte("fixture-invitation-do-not-use-on-render")
    private := &feed{previewHost:host,invitation:key}
    backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter,r *http.Request) {
        if !private.privateAccess(r,now) {t.Error("missing valid internal invitation"); w.WriteHeader(401);return}
        if _,err:=r.Cookie(demoCookie);err==nil{t.Error("demo token leaked to backend")}
        if r.Header.Get("Authorization")!=""{t.Error("authorization forwarded")}
        fmt.Fprint(w,`{"matchCount":1,"matches":[{"id":"fixture"}],"teams":[{"id":"test","crest_url":"/api/escudos?id=test&v=1","photo_url":"private_photo"}],"players":[{"full_name":"fake minor"}]}`)
    }))
    defer backend.Close()
    viewer := &feed{origin:backend.URL,client:backend.Client(),previewHost:host,invitation:key,demoRedact:true}
    access:=demoAccess{digest:sha256.Sum256([]byte(token)),until:now.Add(time.Hour),now:func()time.Time{return now},private:private,snapshot:viewer}
    calls:=0
    original:=http.HandlerFunc(func(w http.ResponseWriter,r *http.Request){
        calls++
        if private.privateAccess(r,now){w.WriteHeader(204)}else{w.WriteHeader(401)}
    })
    route:=access.middleware(original)
    hit:=func(method,path,cookie,auth string)*httptest.ResponseRecorder{
        req:=httptest.NewRequest(method,"https://"+host+path,nil)
        if cookie!=""{req.AddCookie(&http.Cookie{Name:demoCookie,Value:cookie})}
        if auth!=""{req.Header.Set("Authorization",auth)}
        out:=httptest.NewRecorder()
        route.ServeHTTP(out,req)
        return out
    }
    out:=hit("GET",demoPath+token,"","")
    if out.Code!=303||out.Header().Get("Location")!="/"||out.Header().Get("X-Robots-Tag")==""{t.Fatal("demo link failed")}
    cookies:=out.Result().Cookies()
    if len(cookies)!=1||cookies[0].Name!=demoCookie||!cookies[0].Secure||!cookies[0].HttpOnly||cookies[0].Value!=token{t.Fatal("wrong demo cookie")}
    if hit("GET",demoPath+strings.Repeat("b",64),"","").Code!=404 {t.Fatal("wrong link accepted")}
    if hit("GET","/","","").Code!=401 {t.Fatal("root opened without demo link")}
    if hit("GET","/api/publico","","").Code!=401{t.Fatal("snapshot opened without demo")}
    if hit("GET","/api/publico",strings.Repeat("b",64),"").Code!=401{t.Fatal("bad demo cookie accepted")}
    for _,path:=range []string{"/","/index.html","/api/equipaciones?team=test","/api/escudos?id=test&v=1","/api/contenidos","/lib/actualizacion-publica.mjs","/lib/descubre-ibiza.mjs","/lib/ibiza/marca.webp","/lib/ibiza/dalt-vila.webp","/lib/ibiza/ses-salines.webp","/lib/ibiza/carrer-conquista.webp"}{
        if hit("GET",path,token,"").Code!=204{t.Errorf("viewer GET %s rejected",path)}
    }
    if hit("POST","/api/audiencia/visita",token,"").Code!=204 {t.Fatal("demo audience endpoint rejected")}
    if hit("GET","/api/organizacion/audiencia",token,"").Code!=403 {t.Fatal("demo could read audience report")}
    prior:=calls
    for _,tc:=range []struct{method,path,auth string}{
        {"POST","/sandbox/auth/v1/token",""}, {"POST","/api/escudos",""}, {"PATCH","/sandbox/rest/v1/matches",""},
        {"GET","/api/planificador/state",""}, {"GET","/api/plantillas/template",""}, {"GET","/sandbox/rest/v1/players",""},
        {"GET","/sandbox/rest/v1/match_events",""}, {"GET","/api/organizacion/incidencias",""}, {"POST","/acceso",""},
        {"GET","/api/publico","Bearer forged"}, {"GET","/api/publico/../api/planificador/state",""},
    }{
        if hit(tc.method,tc.path,token,tc.auth).Code!=403{t.Errorf("private path accepted: %s %s",tc.method,tc.path)}
    }
    if prior!=calls{t.Fatal("blocked routes reached real backend")}
    roster:=hit("GET","/api/plantilla-publicada?team=test",token,"")
    if roster.Code!=200||roster.Body.String()!=`{"players":[],"coaches":[]}`{t.Fatal("roster not blocked")}
    view:=hit("GET","/api/publico",token,"")
    if view.Code!=200||strings.Contains(view.Body.String(),"private_photo")||strings.Contains(view.Body.String(),"fake minor"){t.Fatalf("invalid sanitized snapshot: %d",view.Code)}
    var doc struct{Teams []struct{Crest string `json:"crest_url"`} `json:"teams"`; MatchCount int `json:"matchCount"`}
    if err:=json.Unmarshal(view.Body.Bytes(),&doc); err!=nil||doc.MatchCount!=1||len(doc.Teams)!=1||doc.Teams[0].Crest==""{t.Fatal("demo lost crest or match")}
    if hit("GET","/api/publico","","").Code!=401{t.Fatal("warm demo cache leaked")}
    expired:=access;expired.until=now
    x:=httptest.NewRecorder();r:=httptest.NewRequest("GET","https://"+host+demoPath+token,nil)
    expired.middleware(original).ServeHTTP(x,r)
    if x.Code!=404{t.Fatal("expired link accepted")}
    r=httptest.NewRequest("GET","https://"+host+"/",nil);r.AddCookie(&http.Cookie{Name:demoCookie,Value:token})
    x=httptest.NewRecorder();expired.middleware(original).ServeHTTP(x,r)
    if x.Code!=401{t.Fatal("expired demo cookie accepted")}
}
