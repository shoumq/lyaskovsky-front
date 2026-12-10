package main

import (
	"context"
	"crypto/tls"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"mime"
	"net"
	"net/http"
	"net/mail"
	"net/smtp"
	"os"
	"strings"
	"sync"
	"time"
	"unicode/utf8"
)

// The server must run behind HTTPS on a Russian host. It stores no leads or
// request bodies locally and sends each accepted inquiry over TLS to SMTP.
type config struct {
	ListenAddr        string
	SiteOrigin        string
	ContactEnabled    bool
	PrivacyPublished  bool
	TrustProxyHeaders bool
	SMTPHost          string
	SMTPPort          string
	SMTPUser          string
	SMTPPassword      string
	SMTPFrom          string
	ContactTo         string
}

func loadConfig() config {
	return config{
		ListenAddr:        envDefault("LISTEN_ADDR", "127.0.0.1:8080"),
		SiteOrigin:        strings.TrimRight(os.Getenv("SITE_ORIGIN"), "/"),
		ContactEnabled:    os.Getenv("CONTACT_ENABLED") == "true",
		PrivacyPublished:  os.Getenv("PRIVACY_PUBLISHED") == "true",
		TrustProxyHeaders: os.Getenv("TRUST_PROXY_HEADERS") == "true",
		SMTPHost:          os.Getenv("SMTP_HOST"),
		SMTPPort:          envDefault("SMTP_PORT", "587"),
		SMTPUser:          os.Getenv("SMTP_USER"),
		SMTPPassword:      os.Getenv("SMTP_PASSWORD"),
		SMTPFrom:          os.Getenv("SMTP_FROM"),
		ContactTo:         os.Getenv("CONTACT_TO"),
	}
}

func envDefault(name, fallback string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return fallback
}

func (c config) ready() bool {
	if !c.ContactEnabled || !c.PrivacyPublished || !strings.HasPrefix(c.SiteOrigin, "https://") {
		return false
	}
	if c.SMTPHost == "" || c.SMTPPort == "" || c.SMTPFrom == "" || c.ContactTo == "" {
		return false
	}
	if c.SMTPUser != "" && c.SMTPPassword == "" {
		return false
	}
	return validEmail(c.SMTPFrom) && validEmail(c.ContactTo)
}

type inquiry struct {
	Name    string `json:"name"`
	Email   string `json:"email"`
	Message string `json:"message"`
	Website string `json:"website"`
	Consent bool   `json:"consent"`
}

func validEmail(value string) bool {
	if strings.ContainsAny(value, "\r\n") || len(value) > 254 {
		return false
	}
	addr, err := mail.ParseAddress(value)
	return err == nil && addr.Address == value && strings.Contains(value, "@")
}

func (i *inquiry) validate() bool {
	i.Name = strings.TrimSpace(i.Name)
	i.Email = strings.TrimSpace(i.Email)
	i.Message = strings.TrimSpace(i.Message)
	nameLen, messageLen := utf8.RuneCountInString(i.Name), utf8.RuneCountInString(i.Message)
	return i.Consent && nameLen >= 2 && nameLen <= 80 &&
		messageLen >= 10 && messageLen <= 1500 && validEmail(i.Email) &&
		!strings.ContainsAny(i.Name, "\r\n")
}

type rateLimiter struct {
	mu     sync.Mutex
	hits   map[string][]time.Time
	window time.Duration
	max    int
}

func (l *rateLimiter) allow(ip string) bool {
	l.mu.Lock()
	defer l.mu.Unlock()
	now := time.Now()
	cutoff := now.Add(-l.window)
	for key, times := range l.hits {
		kept := times[:0]
		for _, when := range times {
			if when.After(cutoff) {
				kept = append(kept, when)
			}
		}
		if len(kept) == 0 {
			delete(l.hits, key)
		} else {
			l.hits[key] = kept
		}
	}
	if len(l.hits[ip]) >= l.max {
		return false
	}
	l.hits[ip] = append(l.hits[ip], now)
	return true
}

type app struct {
	config  config
	limiter *rateLimiter
	deliver func(context.Context, inquiry) error
}

func newApp(cfg config) *app {
	a := &app{
		config: cfg,
		limiter: &rateLimiter{hits: make(map[string][]time.Time), window: 15 * time.Minute, max: 5},
	}
	a.deliver = func(ctx context.Context, data inquiry) error { return cfg.send(ctx, data) }
	return a
}

func (a *app) handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("/api/health", a.health)
	mux.HandleFunc("/api/contact", a.contact)
	return mux
}

func writeJSON(w http.ResponseWriter, status int, value any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(value)
}

func (a *app) health(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet {
		w.Header().Set("Allow", "GET")
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method not allowed"})
		return
	}
	writeJSON(w, http.StatusOK, map[string]any{"service": "lyaskovsky-contact", "ready": a.config.ready()})
}

func (a *app) remoteIP(r *http.Request) string {
	if a.config.TrustProxyHeaders {
		if value := net.ParseIP(strings.TrimSpace(r.Header.Get("X-Real-IP"))); value != nil {
			return value.String()
		}
	}
	ip, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		return r.RemoteAddr
	}
	return ip
}

func (a *app) contact(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodPost {
		w.Header().Set("Allow", "POST")
		writeJSON(w, http.StatusMethodNotAllowed, map[string]string{"error": "method not allowed"})
		return
	}
	if !a.config.ready() {
		writeJSON(w, http.StatusServiceUnavailable, map[string]string{"error": "contact form disabled"})
		return
	}
	if r.Header.Get("Origin") != a.config.SiteOrigin {
		writeJSON(w, http.StatusForbidden, map[string]string{"error": "forbidden origin"})
		return
	}
	if typ, _, err := mime.ParseMediaType(r.Header.Get("Content-Type")); err != nil || typ != "application/json" {
		writeJSON(w, http.StatusUnsupportedMediaType, map[string]string{"error": "expected JSON"})
		return
	}
	if !a.limiter.allow(a.remoteIP(r)) {
		writeJSON(w, http.StatusTooManyRequests, map[string]string{"error": "too many requests"})
		return
	}
	decoder := json.NewDecoder(http.MaxBytesReader(w, r.Body, 8192))
	decoder.DisallowUnknownFields()
	var data inquiry
	if err := decoder.Decode(&data); err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "invalid request"})
		return
	}
	if err := decoder.Decode(new(any)); !errors.Is(err, io.EOF) {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "invalid request"})
		return
	}
	if data.Website != "" {
		writeJSON(w, http.StatusOK, map[string]bool{"accepted": true})
		return
	}
	if !data.validate() {
		writeJSON(w, http.StatusUnprocessableEntity, map[string]string{"error": "invalid form fields"})
		return
	}
	ctx, cancel := context.WithTimeout(r.Context(), 12*time.Second)
	defer cancel()
	if err := a.deliver(ctx, data); err != nil {
		log.Printf("contact delivery failed: %v", err)
		writeJSON(w, http.StatusBadGateway, map[string]string{"error": "delivery unavailable"})
		return
	}
	writeJSON(w, http.StatusOK, map[string]bool{"accepted": true})
}

func (c config) send(ctx context.Context, data inquiry) error {
	address := net.JoinHostPort(c.SMTPHost, c.SMTPPort)
	conn, err := (&net.Dialer{Timeout: 7 * time.Second}).DialContext(ctx, "tcp", address)
	if err != nil {
		return fmt.Errorf("smtp connect: %w", err)
	}
	defer conn.Close()
	if err := conn.SetDeadline(time.Now().Add(12 * time.Second)); err != nil {
		return err
	}
	tlsCfg := &tls.Config{ServerName: c.SMTPHost, MinVersion: tls.VersionTLS12}
	if c.SMTPPort == "465" {
		secure := tls.Client(conn, tlsCfg)
		if err := secure.HandshakeContext(ctx); err != nil {
			return fmt.Errorf("smtp TLS handshake: %w", err)
		}
		conn = secure
	}
	client, err := smtp.NewClient(conn, c.SMTPHost)
	if err != nil {
		return fmt.Errorf("smtp client: %w", err)
	}
	defer client.Close()
	if c.SMTPPort != "465" {
		if ok, _ := client.Extension("STARTTLS"); !ok {
			return errors.New("SMTP relay does not support required STARTTLS")
		}
		if err := client.StartTLS(tlsCfg); err != nil {
			return fmt.Errorf("smtp STARTTLS: %w", err)
		}
	}
	if c.SMTPUser != "" {
		if err := client.Auth(smtp.PlainAuth("", c.SMTPUser, c.SMTPPassword, c.SMTPHost)); err != nil {
			return fmt.Errorf("smtp auth: %w", err)
		}
	}
	if err := client.Mail(c.SMTPFrom); err != nil {
		return fmt.Errorf("smtp sender: %w", err)
	}
	if err := client.Rcpt(c.ContactTo); err != nil {
		return fmt.Errorf("smtp recipient: %w", err)
	}
	w, err := client.Data()
	if err != nil {
		return fmt.Errorf("smtp DATA: %w", err)
	}
	from := (&mail.Address{Name: "LYASKOVSKY", Address: c.SMTPFrom}).String()
	to := (&mail.Address{Address: c.ContactTo}).String()
	replyTo := (&mail.Address{Name: data.Name, Address: data.Email}).String()
	subject := mime.QEncoding.Encode("utf-8", "Новая заявка с сайта LYASKOVSKY")
	message := strings.Join([]string{
		"From: " + from,
		"To: " + to,
		"Reply-To: " + replyTo,
		"Subject: " + subject,
		"MIME-Version: 1.0",
		"Content-Type: text/plain; charset=UTF-8",
		"Content-Transfer-Encoding: 8bit",
		"",
		"Имя: " + data.Name,
		"Email: " + data.Email,
		"",
		"Задача:",
		data.Message,
		"",
	}, "\r\n")
	if _, err := io.WriteString(w, message); err != nil {
		_ = w.Close()
		return fmt.Errorf("smtp body: %w", err)
	}
	if err := w.Close(); err != nil {
		return fmt.Errorf("smtp finalize: %w", err)
	}
	// The relay has already accepted the message. A failed QUIT must not trigger a retry.
	_ = client.Quit()
	return nil
}

func main() {
	cfg := loadConfig()
	application := newApp(cfg)
	server := &http.Server{
		Addr:              cfg.ListenAddr,
		Handler:           application.handler(),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      18 * time.Second,
		IdleTimeout:       60 * time.Second,
		MaxHeaderBytes:    8192,
	}
	log.Printf("LYASKOVSKY contact API listening on %s; enabled=%t", cfg.ListenAddr, cfg.ready())
	log.Fatal(server.ListenAndServe())
}
