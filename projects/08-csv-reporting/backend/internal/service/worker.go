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
	Store  *repository.Store
	AI     provider.AI
	queue  chan string
	ctx    context.Context
	cancel context.CancelFunc
	done   sync.WaitGroup
}

func NewWorker(store *repository.Store, ai provider.AI) (*Worker, error) {
	if err := store.Interrupt(context.Background()); err != nil {
		return nil, err
	}
	ctx, cancel := context.WithCancel(context.Background())
	w := &Worker{Store: store, AI: ai, queue: make(chan string, 8), ctx: ctx, cancel: cancel}
	w.done.Add(1)
	go w.loop()
	return w, nil
}

var requestID = regexp.MustCompile(`^[a-f0-9]{32}$`)

func (w *Worker) Start(ctx context.Context, owner, analysisID, key, providerName string) (domain.Note, bool, error) {
	if !requestID.MatchString(key) || (providerName != "template" && providerName != "cloudflare") {
		return domain.Note{}, false, domain.Fail("invalid_input", "Mã yêu cầu hoặc provider không hợp lệ (chỉ hỗ trợ template hoặc cloudflare).", 422)
	}
	if prior, err := w.Store.PriorNote(ctx, owner, analysisID, key, providerName); err != nil {
		return domain.Note{}, false, err
	} else if prior != nil {
		return *prior, true, nil
	}
	if providerName == "cloudflare" && !w.AI.Status(ctx).Ready {
		return domain.Note{}, false, domain.Fail("cloudflare_unavailable", "Cloudflare AI chưa cấu hình token; có thể dùng mẫu nhận xét xác định.", 503)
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
	var brief *domain.ExecutiveBrief
	engine, fingerprint := "verified-template-v1", "verified-template-v1"
	if note.Provider == "template" {
		highlights := []domain.BriefHighlight{}
		for i, f := range analysis.Result.Facts {
			if i >= 4 {
				break
			}
			ids = append(ids, f.ID)
			highlights = append(highlights, domain.BriefHighlight{FactID: f.ID, Text: f.Text})
		}
		summary := ""
		if len(analysis.Result.Facts) >= 2 {
			summary = analysis.Result.Facts[0].Text + " " + analysis.Result.Facts[1].Text
		} else if len(analysis.Result.Facts) == 1 {
			summary = analysis.Result.Facts[0].Text
		}
		cautions := append([]string{}, analysis.Result.Warnings...)
		if len(cautions) > 3 {
			cautions = cautions[:3]
		}
		brief = &domain.ExecutiveBrief{
			Summary:    summary,
			Highlights: highlights,
			Cautions:   cautions,
		}
	} else {
		brief, engine, fingerprint, err = w.AI.WriteBrief(ctx, analysis)
		if err == nil {
			err = domain.CheckBrief(brief, analysis.Result.Facts)
		}
		if err == nil {
			for _, h := range brief.Highlights {
				ids = append(ids, h.FactID)
			}
		}
	}
	if err == nil {
		err = domain.CheckSelection(ids, analysis.Result.Facts)
	}
	if err != nil {
		note.Status = "failed"
		note.Error = "Chưa tạo được báo cáo điều hành hợp lệ. Số liệu đã tính vẫn giữ nguyên."
		log.Printf("note_failed id=%s type=%T", id, err)
	} else {
		note.Status = "ready"
		note.SelectedFactIDs = ids
		note.Brief = brief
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
