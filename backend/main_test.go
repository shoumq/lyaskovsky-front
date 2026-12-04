package main

import (
	"context"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func testConfig() config {
	return config{
		SiteOrigin: "https://example.ru", ContactEnabled: true, PrivacyPublished: true,
		SMTPHost: "smtp.example.ru", SMTPPort: "465", SMTPFrom: "site@example.ru",
		ContactTo: "owner@example.ru",
	}
}

func TestHealthRequiresPublishedPolicy(t *testing.T) {
	cfg := testConfig()
	cfg.PrivacyPublished = false
	a := newApp(cfg)
	r := httptest.NewRecorder()
	a.handler().ServeHTTP(r, httptest.NewRequest(http.MethodGet, "/api/health", nil))
	if r.Code != http.StatusOK || !strings.Contains(r.Body.String(), `"ready":false`) {
		t.Fatalf("expected disabled health response; got %d %q", r.Code, r.Body.String())
	}
}

func TestValidInquiryDelivered(t *testing.T) {
	a := newApp(testConfig())
	called := 0
	a.deliver = func(_ context.Context, data inquiry) error {
		called++
		if data.Email != "person@example.ru" {
			t.Errorf("unexpected sender email")
		}
		return nil
	}
	r := postInquiry(a, `{"name":"Иван","email":"person@example.ru","message":"Нужно разработать систему заявок","consent":true}`, "https://example.ru")
	if r.Code != http.StatusOK || !strings.Contains(r.Body.String(), `"accepted":true`) || called != 1 {
		t.Fatalf("expected delivered inquiry; got %d %q, called=%d", r.Code, r.Body.String(), called)
	}
}

func TestContactRejectsInvalidRequests(t *testing.T) {
	base := `{"name":"Иван","email":"person@example.ru","message":"Нужно разработать систему заявок","consent":true}`
	for _, tc := range []struct {
		name string
		body string
		origin string
		status int
	}{
		{"foreign origin", base, "https://unrelated.example", http.StatusForbidden},
		{"consent missing", `{"name":"Иван","email":"person@example.ru","message":"Нужно разработать систему заявок"}`, "https://example.ru", http.StatusUnprocessableEntity},
		{"invalid email", `{"name":"Иван","email":"bad-address","message":"Нужно разработать систему заявок","consent":true}`, "https://example.ru", http.StatusUnprocessableEntity},
		{"unknown field", `{"name":"Иван","email":"person@example.ru","message":"Нужно разработать систему заявок","consent":true,"admin":true}`, "https://example.ru", http.StatusBadRequest},
	} {
		t.Run(tc.name, func(t *testing.T) {
			a := newApp(testConfig())
			a.deliver = func(context.Context, inquiry) error { t.Fatal("invalid request delivered"); return nil }
			r := postInquiry(a, tc.body, tc.origin)
			if r.Code != tc.status {
				t.Fatalf("expected %d, got %d (%s)", tc.status, r.Code, r.Body.String())
			}
		})
	}
}

func TestRateLimit(t *testing.T) {
	a := newApp(testConfig())
	a.deliver = func(context.Context, inquiry) error { return nil }
	data := `{"name":"Иван","email":"person@example.ru","message":"Нужно разработать систему заявок","consent":true}`
	for n := 0; n < 6; n++ {
		r := postInquiry(a, data, "https://example.ru")
		want := http.StatusOK
		if n == 5 {
			want = http.StatusTooManyRequests
		}
		if r.Code != want {
			t.Fatalf("request %d: expected %d, got %d", n+1, want, r.Code)
		}
	}
}

func postInquiry(a *app, body, origin string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(http.MethodPost, "/api/contact", strings.NewReader(body))
	r.Header.Set("Origin", origin)
	r.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()
	a.handler().ServeHTTP(w, r)
	return w
}
