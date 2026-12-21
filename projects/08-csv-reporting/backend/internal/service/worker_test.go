package service

import (
	"context"
	"github.com/ai-engineer/csv-reporting/internal/domain"
	"github.com/ai-engineer/csv-reporting/internal/provider"
	"github.com/ai-engineer/csv-reporting/internal/repository"
	"path/filepath"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

type blocking struct {
	gate  chan struct{}
	calls atomic.Int32
	ready atomic.Bool
	bad   bool
}

func (b *blocking) Status(context.Context) provider.Status {
	return provider.Status{Ready: b.ready.Load(), Provider: "cloudflare", Model: "fake", Message: "test"}
}
func (b *blocking) PlanQuery(_ context.Context, _ domain.Dataset, question string) (domain.NLQueryResponse, error) {
	return domain.NLQueryResponse{
		Question:    question,
		Explanation: "Mock query",
		Query:       domain.Query{Metric: "sum", ValueColumn: "amount", InvalidPolicy: "reject", Filters: []domain.Filter{}},
		Model:       "fake",
	}, nil
}
func (b *blocking) WriteBrief(ctx context.Context, _ domain.Analysis) (*domain.ExecutiveBrief, string, string, error) {
	b.calls.Add(1)
	select {
	case <-b.gate:
	case <-ctx.Done():
		return nil, "", "", ctx.Err()
	}
	id := "coverage"
	if b.bad {
		id = "invented"
	}
	brief := &domain.ExecutiveBrief{
		Summary:    "Tóm tắt điều hành kiểm thử từ nguồn đã tính.",
		Highlights: []domain.BriefHighlight{{FactID: id, Text: "Điểm nổi bật gắn mã kết quả."}},
		Cautions:   []string{},
	}
	return brief, "cloudflare:fake", "test-only", nil
}
func (b *blocking) ClassifyTexts(_ context.Context, _ string, items []domain.TextItem, _ []string) (map[string]string, []string, string, error) {
	out := make(map[string]string, len(items))
	for _, it := range items {
		out[it.ID] = "Nhóm kiểm thử"
	}
	return out, []string{"Nhóm kiểm thử"}, "fake", nil
}
func fixture(t *testing.T) (*repository.Store, string, string) {
	t.Helper()
	store, err := repository.Open(filepath.Join(t.TempDir(), "test.sqlite3"))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { store.DB.Close() })
	d := domain.Dataset{ID: domain.ID(), Hash: "test", Title: "CSV test", Columns: []domain.Column{{Name: "category"}, {Name: "amount"}}, Rows: []domain.Row{{Record: 1, Line: 2, Cells: []string{"A", "1"}}}, RowCount: 1}
	if _, _, err = store.PutDataset(context.Background(), "owner", d); err != nil {
		t.Fatal(err)
	}
	workspace := Workspace{Store: store}
	a, _, err := workspace.Analyze(context.Background(), "owner", d.ID, domain.Query{Metric: "sum", ValueColumn: "amount", InvalidPolicy: "reject"})
	if err != nil {
		t.Fatal(err)
	}
	return store, d.ID, a.ID
}
func wait(t *testing.T, store *repository.Store, id string) domain.Note {
	t.Helper()
	deadline := time.Now().Add(3 * time.Second)
	for time.Now().Before(deadline) {
		notes, err := store.Notes(context.Background(), "owner", id)
		if err != nil {
			t.Fatal(err)
		}
		if len(notes) > 0 && notes[0].Status != "queued" && notes[0].Status != "running" {
			return notes[0]
		}
		time.Sleep(time.Millisecond)
	}
	t.Fatal("Tác vụ chưa hoàn tất")
	return domain.Note{}
}
func TestConcurrentIdempotencyActiveGuardAndReplayWithoutModel(t *testing.T) {
	store, datasetID, id := fixture(t)
	selector := &blocking{gate: make(chan struct{})}
	selector.ready.Store(true)
	worker, err := NewWorker(store, selector)
	if err != nil {
		t.Fatal(err)
	}
	defer worker.Close()
	key := domain.ID()
	var wg sync.WaitGroup
	ids := make(chan string, 6)
	for i := 0; i < 6; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			n, _, e := worker.Start(context.Background(), "owner", id, key, "cloudflare")
			if e != nil {
				t.Error(e)
			}
			ids <- n.ID
		}()
	}
	wg.Wait()
	close(ids)
	first := ""
	for value := range ids {
		if first == "" {
			first = value
		}
		if value != first {
			t.Fatal("Trùng yêu cầu tạo nhiều job")
		}
	}
	if _, _, err = worker.Start(context.Background(), "owner", id, domain.ID(), "template"); err == nil {
		t.Fatal("Nhận job mới khi cùng phân tích đang active")
	}
	if err = store.Delete(context.Background(), "owner", datasetID); err == nil {
		t.Fatal("Xóa nguồn khi job đang chạy")
	}
	close(selector.gate)
	n := wait(t, store, id)
	if n.Status != "ready" || selector.calls.Load() != 1 {
		t.Fatal("Model không chạy đúng một lần")
	}
	selector.ready.Store(false)
	replay, duplicate, err := worker.Start(context.Background(), "owner", id, key, "cloudflare")
	if err != nil || !duplicate || replay.ID != first {
		t.Fatal("Mất replay khi model không sẵn sàng")
	}
	if _, _, err = worker.Start(context.Background(), "owner", id, key, "template"); err == nil {
		t.Fatal("Cùng key khác provider phải lỗi")
	}
}
func TestInvalidSelectionFailsWithoutChangingAnalysis(t *testing.T) {
	store, _, id := fixture(t)
	selector := &blocking{gate: make(chan struct{}), bad: true}
	selector.ready.Store(true)
	close(selector.gate)
	worker, _ := NewWorker(store, selector)
	defer worker.Close()
	worker.Start(context.Background(), "owner", id, domain.ID(), "cloudflare")
	n := wait(t, store, id)
	if n.Status != "failed" || len(n.SelectedFactIDs) != 0 {
		t.Fatal("Lưu lựa chọn sai")
	}
	a, _ := store.Analysis(context.Background(), "owner", id)
	if a.Result.Overall.Exact != "1" {
		t.Fatal("Lỗi LLM làm đổi số liệu")
	}
}
func TestStartupInterruptsQueuedNotes(t *testing.T) {
	store, _, id := fixture(t)
	note, _, err := store.ReserveNote(context.Background(), "owner", id, domain.ID(), "template")
	if err != nil {
		t.Fatal(err)
	}
	worker, err := NewWorker(store, &blocking{})
	if err != nil {
		t.Fatal(err)
	}
	defer worker.Close()
	n := wait(t, store, id)
	if n.Status != "interrupted" || n.ID != note.ID {
		t.Fatal("Startup tự chạy lại thay vì đánh dấu gián đoạn")
	}
	if err = store.Finish(context.Background(), domain.Note{ID: n.ID, Status: "ready"}); err == nil {
		t.Fatal("Ghi kết quả muộn vào job đã dừng")
	}
}
