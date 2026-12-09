package repository

import (
	"context"
	"database/sql"
	"encoding/json"
	"errors"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

func (s *Store) Notes(ctx context.Context, owner, analysisID string) ([]domain.Note, error) {
	if _, err := s.Analysis(ctx, owner, analysisID); err != nil {
		return nil, err
	}
	rows, err := s.DB.QueryContext(ctx, `SELECT payload FROM notes WHERE analysis_id=? ORDER BY created_at DESC,id`, analysisID)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	result := []domain.Note{}
	for rows.Next() {
		var raw string
		var n domain.Note
		if err = rows.Scan(&raw); err != nil {
			return nil, err
		}
		if err = json.Unmarshal([]byte(raw), &n); err != nil {
			return nil, err
		}
		result = append(result, n)
	}
	return result, rows.Err()
}
func (s *Store) PriorNote(ctx context.Context, owner, analysisID, requestID, provider string) (*domain.Note, error) {
	if _, err := s.Analysis(ctx, owner, analysisID); err != nil {
		return nil, err
	}
	var raw, priorProvider string
	err := s.DB.QueryRowContext(ctx, `SELECT payload,provider FROM notes WHERE analysis_id=? AND request_id=?`, analysisID, requestID).Scan(&raw, &priorProvider)
	if errors.Is(err, sql.ErrNoRows) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	if priorProvider != provider {
		return nil, domain.Fail("idempotency_conflict", "Mã yêu cầu đã dùng cho provider khác.", 409)
	}
	var note domain.Note
	err = json.Unmarshal([]byte(raw), &note)
	return &note, err
}
func (s *Store) ReserveNote(ctx context.Context, owner, analysisID, requestID, provider string) (domain.Note, bool, error) {
	n := domain.Note{ID: domain.ID(), AnalysisID: analysisID, Provider: provider, Status: "queued", SelectedFactIDs: []string{}, ReviewStatus: "draft", CreatedAt: domain.Now()}
	tx, err := s.DB.BeginTx(ctx, nil)
	if err != nil {
		return n, false, err
	}
	defer tx.Rollback()
	var id string
	err = tx.QueryRowContext(ctx, `SELECT a.id FROM analyses a JOIN datasets d ON d.id=a.dataset_id WHERE a.id=? AND d.owner=?`, analysisID, owner).Scan(&id)
	if err != nil {
		return n, false, missing(err)
	}
	var raw, priorProvider string
	err = tx.QueryRowContext(ctx, `SELECT payload,provider FROM notes WHERE analysis_id=? AND request_id=?`, analysisID, requestID).Scan(&raw, &priorProvider)
	if err == nil {
		if priorProvider != provider {
			return n, false, domain.Fail("idempotency_conflict", "Mã yêu cầu đã dùng cho provider khác.", 409)
		}
		err = json.Unmarshal([]byte(raw), &n)
		return n, false, err
	}
	if !errors.Is(err, sql.ErrNoRows) {
		return n, false, err
	}
	var active, total, allActive int
	err = tx.QueryRowContext(ctx, `SELECT count(*),COALESCE(sum(status IN ('queued','running')),0) FROM notes WHERE analysis_id=?`, analysisID).Scan(&total, &active)
	if err != nil {
		return n, false, err
	}
	if active > 0 {
		return n, false, domain.Fail("note_active", "Phân tích này đang tạo nhận xét.", 409)
	}
	if total >= 20 {
		return n, false, domain.Fail("note_limit", "Mỗi phân tích tối đa 20 lần tạo nhận xét.", 409)
	}
	if err = tx.QueryRowContext(ctx, `SELECT count(*) FROM notes WHERE status IN ('queued','running')`).Scan(&allActive); err != nil {
		return n, false, err
	}
	if allActive >= 8 {
		return n, false, domain.Fail("queue_full", "Hàng đợi local đang đầy; thử lại sau.", 429)
	}
	_, err = tx.ExecContext(ctx, `INSERT INTO notes VALUES(?,?,?,?,?,?,?)`, n.ID, n.AnalysisID, requestID, provider, n.Status, Encode(n), n.CreatedAt)
	if err != nil {
		return n, false, err
	}
	return n, true, tx.Commit()
}
func (s *Store) Claim(ctx context.Context, id string) (domain.Note, domain.Analysis, error) {
	var n domain.Note
	var a domain.Analysis
	tx, err := s.DB.BeginTx(ctx, nil)
	if err != nil {
		return n, a, err
	}
	defer tx.Rollback()
	var noteRaw, analysisRaw string
	err = tx.QueryRowContext(ctx, `SELECT n.payload,a.payload FROM notes n JOIN analyses a ON a.id=n.analysis_id WHERE n.id=? AND n.status='queued'`, id).Scan(&noteRaw, &analysisRaw)
	if err != nil {
		return n, a, missing(err)
	}
	if err = json.Unmarshal([]byte(noteRaw), &n); err != nil {
		return n, a, err
	}
	if err = json.Unmarshal([]byte(analysisRaw), &a); err != nil {
		return n, a, err
	}
	n.Status = "running"
	_, err = tx.ExecContext(ctx, `UPDATE notes SET status=?,payload=? WHERE id=?`, n.Status, Encode(n), id)
	if err != nil {
		return n, a, err
	}
	return n, a, tx.Commit()
}
func (s *Store) Finish(ctx context.Context, n domain.Note) error {
	result, err := s.DB.ExecContext(ctx, `UPDATE notes SET status=?,payload=? WHERE id=? AND status IN ('queued','running')`, n.Status, Encode(n), n.ID)
	if err != nil {
		return err
	}
	count, _ := result.RowsAffected()
	if count != 1 {
		return domain.Fail("note_interrupted", "Tác vụ không còn hoạt động; không ghi kết quả muộn.", 409)
	}
	return nil
}
func (s *Store) Interrupt(ctx context.Context) error {
	rows, err := s.DB.QueryContext(ctx, `SELECT payload FROM notes WHERE status IN ('queued','running')`)
	if err != nil {
		return err
	}
	pending := []domain.Note{}
	for rows.Next() {
		var raw string
		var n domain.Note
		if err = rows.Scan(&raw); err != nil {
			rows.Close()
			return err
		}
		if err = json.Unmarshal([]byte(raw), &n); err != nil {
			rows.Close()
			return err
		}
		pending = append(pending, n)
	}
	err = rows.Err()
	rows.Close()
	if err != nil {
		return err
	}
	for _, n := range pending {
		n.Status = "interrupted"
		n.Error = "Server đã dừng; dữ liệu tính toán giữ nguyên, có thể tạo nhận xét lại."
		if err = s.Finish(ctx, n); err != nil {
			return err
		}
	}
	return nil
}
func (s *Store) Review(ctx context.Context, owner, id string, revision int, status, note string) (domain.Note, error) {
	var n domain.Note
	tx, err := s.DB.BeginTx(ctx, nil)
	if err != nil {
		return n, err
	}
	defer tx.Rollback()
	var raw string
	err = tx.QueryRowContext(ctx, `SELECT n.payload FROM notes n JOIN analyses a ON a.id=n.analysis_id JOIN datasets d ON d.id=a.dataset_id WHERE n.id=? AND d.owner=?`, id, owner).Scan(&raw)
	if err != nil {
		return n, missing(err)
	}
	if err = json.Unmarshal([]byte(raw), &n); err != nil {
		return n, err
	}
	if n.Status != "ready" || n.Revision != revision {
		return n, domain.Fail("revision_conflict", "Nhận xét chưa sẵn sàng hoặc đã đổi. Tải bản mới trước khi lưu.", 409)
	}
	n.Revision++
	n.ReviewStatus = status
	n.ReviewNote = note
	_, err = tx.ExecContext(ctx, `UPDATE notes SET payload=? WHERE id=?`, Encode(n), id)
	if err != nil {
		return n, err
	}
	return n, tx.Commit()
}
