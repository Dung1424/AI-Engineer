package main

import (
	"context"
	"flag"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strings"
	"syscall"
	"time"

	"github.com/ai-engineer/csv-reporting/internal/httpapi"
	"github.com/ai-engineer/csv-reporting/internal/provider"
	"github.com/ai-engineer/csv-reporting/internal/repository"
	"github.com/ai-engineer/csv-reporting/internal/service"
)

func env(name, fallback string) string {
	if value := os.Getenv(name); value != "" {
		return value
	}
	return fallback
}
func main() {
	address := flag.String("addr", "127.0.0.1:8017", "Địa chỉ HTTP loopback")
	flag.Parse()
	host, _, err := net.SplitHostPort(*address)
	if err != nil || host != "127.0.0.1" {
		log.Fatal("Chỉ chạy API tại 127.0.0.1 với cổng cụ thể.")
	}
	listener, err := net.Listen("tcp", *address)
	if err != nil {
		log.Fatal(err)
	}
	defer listener.Close()
	store, err := repository.Open(env("REPORT_DATABASE_PATH", "runtime/reports.sqlite3"))
	if err != nil {
		log.Fatal(err)
	}
	defer store.DB.Close()
	ollama, err := provider.NewOllama(env("REPORT_OLLAMA_URL", "http://127.0.0.1:11434"), env("REPORT_OLLAMA_MODEL", "qwen2.5:1.5b"))
	if err != nil {
		log.Fatal(err)
	}
	worker, err := service.NewWorker(store, ollama)
	if err != nil {
		log.Fatal(err)
	}
	defer worker.Close()
	origins := map[string]bool{}
	for _, origin := range strings.Split(env("REPORT_ALLOWED_ORIGINS", "http://127.0.0.1:5182,http://localhost:5182,http://127.0.0.1:8017,http://localhost:8017"), ",") {
		origins[strings.TrimSpace(origin)] = true
	}
	app := &httpapi.Server{Workspace: &service.Workspace{Store: store, Worker: worker}, Origins: origins}
	server := &http.Server{Handler: app.Handler(), ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 20 * time.Second, WriteTimeout: 120 * time.Second, IdleTimeout: 60 * time.Second, MaxHeaderBytes: 16384}
	stopped := make(chan os.Signal, 1)
	signal.Notify(stopped, os.Interrupt, syscall.SIGTERM)
	go func() {
		<-stopped
		ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		if err := server.Shutdown(ctx); err != nil {
			log.Printf("shutdown_failed type=%T", err)
		}
	}()
	log.Printf("Mây Reports API: http://%s", *address)
	if err = server.Serve(listener); err != nil && err != http.ErrServerClosed {
		log.Fatal(err)
	}
}
