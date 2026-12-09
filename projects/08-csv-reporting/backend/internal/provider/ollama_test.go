package provider

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

func TestSelectorValidatesStructuredResponse(t *testing.T) {
	for _, test := range []struct {
		name, output string
		fail         bool
	}{{"valid", `{"selected_fact_ids":["coverage"]}`, false}, {"unknown", `{"selected_fact_ids":["invented"]}`, true}, {"duplicate", `{"selected_fact_ids":["coverage","coverage"]}`, true}, {"extra", `{"selected_fact_ids":["coverage"],"narrative":"Số tự bịa"}`, true}, {"trailing", `{"selected_fact_ids":["coverage"]} {}`, true}, {"malformed", "văn bản tự do", true}} {
		t.Run(test.name, func(t *testing.T) {
			server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if r.URL.Path == "/api/tags" {
					json.NewEncoder(w).Encode(map[string]any{"models": []map[string]string{{"name": "test", "digest": "sha:test"}}})
					return
				}
				var payload map[string]any
				if err := json.NewDecoder(r.Body).Decode(&payload); err != nil {
					t.Error(err)
				}
				if payload["stream"] != false || payload["keep_alive"] != float64(0) {
					t.Error("Sai giao thức Ollama")
				}
				json.NewEncoder(w).Encode(map[string]any{"done": true, "done_reason": "stop", "response": test.output})
			}))
			defer server.Close()
			adapter, err := NewOllama(server.URL, "test")
			if err != nil {
				t.Fatal(err)
			}
			ids, _, fingerprint, err := adapter.Select(context.Background(), []domain.Fact{{ID: "coverage", Text: "Có 3 dòng."}})
			if test.fail && err == nil {
				t.Fatal("Chấp nhận output sai")
			}
			if !test.fail && (err != nil || len(ids) != 1 || fingerprint != "fact-selector-v1:sha:test") {
				t.Fatalf("Không nhận kết quả hợp lệ: %v", err)
			}
		})
	}
}
func TestOnlyLoopbackURLs(t *testing.T) {
	for _, address := range []string{"https://127.0.0.1:11434", "http://example.com", "http://user:pass@localhost", "http://localhost/api", "http://localhost?token=x"} {
		if _, err := NewOllama(address, "model"); err == nil {
			t.Fatal("Chấp nhận URL không được phép")
		}
	}
}
func TestIncompleteOutputAndChangedModelRejected(t *testing.T) {
	for _, mode := range []string{"length", "changed", "missing"} {
		t.Run(mode, func(t *testing.T) {
			calls := 0
			server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				if r.URL.Path == "/api/tags" {
					calls++
					digest := "first"
					if calls > 1 && mode == "changed" {
						digest = "second"
					}
					models := []map[string]string{{"name": "test", "digest": digest}}
					if mode == "missing" {
						models = nil
					}
					json.NewEncoder(w).Encode(map[string]any{"models": models})
					return
				}
				reason := "stop"
				if mode == "length" {
					reason = "length"
				}
				json.NewEncoder(w).Encode(map[string]any{"done": true, "done_reason": reason, "response": `{"selected_fact_ids":["coverage"]}`})
			}))
			defer server.Close()
			adapter, _ := NewOllama(server.URL, "test")
			if _, _, _, err := adapter.Select(context.Background(), []domain.Fact{{ID: "coverage", Text: "Ba dòng"}}); err == nil {
				t.Fatal("Chấp nhận output chưa chắc nguồn model")
			}
		})
	}
}
