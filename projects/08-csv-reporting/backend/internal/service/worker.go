package service

import (
	"context"
	"log"
	"regexp"
	"sync"
	"time"

	"github.com/ai-engineer/csv-reporting/internal/domain"
	"github.com/ai-engineer/csv-reporting/internal/provider"
	"github.com/ai-engineer/csv-reporting/internal/repository"
)

type Worker struct {
	Store    *repository.Store
	Selector provider.Selector
	queue    chan string
	ctx      context.Context
	cancel   context.CancelFunc
	done     sync.WaitGroup
}

func NewWorker(store *repository.Store, selector provider.Selector) (*Worker, error) {
	if err := store.Interrupt(context.Background()); err != nil {
		return nil, err
	}
	ctx, cancel := context.WithCancel(context.Background())
	w := &Worker{Store: store, Selector: selector, queue: make(chan string, 8), ctx: ctx, cancel: cancel}
	w.done.Add(1)
	go w.loop()
	return w, nil
}

var requestID = regexp.MustCompile(`^[a-f0-9]{32}$`)

func (w *Worker) Start(ctx context.Context, owner, analysisID, key, providerName string) (domain.Note, bool, error) {
	if !requestID.MatchString(key) || (providerName != "template" && providerName != "ollama") {
		return domain.Note{}, false, domain.Fail("invalid_input", "Mã yêu cầu hoặc provider không hợp lệ.", 422)
	}
	if prior, err := w.Store.PriorNote(ctx, owner, analysisID, key, providerName); err != nil {
		return domain.Note{}, false, err
	} else if prior != nil {
		return *prior, true, nil
	}
	if providerName == "ollama" && !w.Selector.Status(ctx).Ready {
		return domain.Note{}, false, domain.Fail("ollama_unavailable", "Ollama/model chưa sẵn sàng. Dùng mẫu nhận xét xác định.", 503)
	}
	if w.ctx.Err() != nil {
		return domain.Note{}, false, domain.Fail("server_stopping", "Server đang dừng.", 503)
	}
	note, created, err := w.Store.ReserveNote(ctx, owner, analysisID, key, providerName)
	if err != nil || !created {
		return note, !created, err
	}
	select {
	case w.queue <- note.ID:
		return note, false, nil
	default:
		note.Status = "failed"
		note.Error = "Hàng đợi đang đầy; chạy lại bằng yêu cầu mới."
		if err = w.Store.Finish(context.Background(), note); err != nil {
			log.Printf("note_finish_failed id=%s", note.ID)
		}
		return domain.Note{}, false, domain.Fail("queue_full", "Hàng đợi đang đầy.", 429)
	}
}
func (w *Worker) loop() {
	defer w.done.Done()
	for {
		select {
		case <-w.ctx.Done():
			return
		case id := <-w.queue:
			w.execute(id)
		}
	}
}
func (w *Worker) execute(id string) {
	ctx, cancel := context.WithTimeout(w.ctx, 90*time.Second)
	defer cancel()
	note, analysis, err := w.Store.Claim(ctx, id)
	if err != nil {
		log.Printf("note_claim_failed id=%s", id)
		return
	}
	ids := []string{}
	engine, fingerprint := "verified-template-v1", "verified-template-v1"
	if note.Provider == "template" {
		for i, f := range analysis.Result.Facts {
			if i >= 4 {
				break
			}
			ids = append(ids, f.ID)
		}
	} else {
		ids, engine, fingerprint, err = w.Selector.Select(ctx, analysis.Result.Facts)
	}
	if err == nil {
		err = domain.CheckSelection(ids, analysis.Result.Facts)
	}
	if err != nil {
		note.Status = "failed"
		note.Error = "Chưa tạo được nhận xét hợp lệ. Số liệu đã tính vẫn giữ nguyên."
		log.Printf("note_failed id=%s type=%T", id, err)
	} else {
		note.Status = "ready"
		note.SelectedFactIDs = ids
		note.Engine = engine
		note.Fingerprint = fingerprint
	}
	if w.ctx.Err() != nil {
		note.Status = "interrupted"
		note.SelectedFactIDs = []string{}
		note.Error = "Server đã dừng; có thể tạo nhận xét lại."
	}
	if err = w.Store.Finish(context.Background(), note); err != nil {
		log.Printf("note_finish_failed id=%s type=%T", id, err)
	}
}
func (w *Worker) Close() error {
	w.cancel()
	w.done.Wait()
	return w.Store.Interrupt(context.Background())
}
