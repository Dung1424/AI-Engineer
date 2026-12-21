// Package repository giữ truy vấn SQL và transaction. Mọi endpoint phải truyền owner.
package repository

import (
	"context"
	"crypto/sha256"
	"database/sql"
	_ "embed"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"

	"github.com/ai-engineer/csv-reporting/internal/domain"
	_ "modernc.org/sqlite"
)

//go:embed schema.sql
var schema string

type Store struct{ DB *sql.DB }

func Open(path string) (*Store, error) {
	if err := os.MkdirAll(filepath.Dir(path), 0700); err != nil {
		return nil, err
	}
	db, err := sql.Open("sqlite", path)
	if err != nil {
		return nil, err
	}
	// Một connection tránh phụ thuộc pragma theo connection và tuần tự hóa writer local.
	db.SetMaxOpenConns(1)
	if _, err = db.Exec(`PRAGMA foreign_keys=ON; PRAGMA busy_timeout=5000;`); err != nil {
		db.Close()
		return nil, err
	}
	var exists int
	if err = db.QueryRow(`SELECT count(*) FROM sqlite_master WHERE name='schema_versions'`).Scan(&exists); err != nil {
		db.Close()
		return nil, err
	}
	if exists > 0 {
		var version int
		err = db.QueryRow(`SELECT MAX(version) FROM schema_versions`).Scan(&version)
		if err != nil || version != 1 {
			db.Close()
			return nil, errors.New("database có phiên bản chưa được hỗ trợ")
		}
	}
	tx, err := db.Begin()
	if err != nil {
		db.Close()
		return nil, err
	}
	if _, err = tx.Exec(schema); err != nil {
		tx.Rollback()
		db.Close()
		return nil, err
	}
	if err = tx.Commit(); err != nil {
		db.Close()
		return nil, err
	}
	return &Store{db}, nil
}
func Encode(value any) string {
	data, err := json.Marshal(value)
	if err != nil {
		panic(err)
	}
	return string(data)
}
func Hash(text string) string { sum := sha256.Sum256([]byte(text)); return hex.EncodeToString(sum[:]) }
func missing(err error) error {
	if errors.Is(err, sql.ErrNoRows) {
		return domain.Fail("not_found", "Không tìm thấy dữ liệu trong phiên này.", 404)
	}
	return err
}
func (s *Store) Datasets(ctx context.Context, owner string) ([]domain.Dataset, error) {
	rows, err := s.DB.QueryContext(ctx, `SELECT id,title,hash,row_count,created_at FROM datasets WHERE owner=? ORDER BY created_at DESC,id`, owner)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	result := []domain.Dataset{}
	for rows.Next() {
		var d domain.Dataset
		if err = rows.Scan(&d.ID, &d.Title, &d.Hash, &d.RowCount, &d.CreatedAt); err != nil {
			return nil, err
		}
		result = append(result, d)
	}
	return result, rows.Err()
}
func (s *Store) Dataset(ctx context.Context, owner, id string) (domain.Dataset, error) {
	var raw string
	var d domain.Dataset
	err := s.DB.QueryRowContext(ctx, `SELECT payload FROM datasets WHERE id=? AND owner=?`, id, owner).Scan(&raw)
	if err != nil {
		return d, missing(err)
	}
	err = json.Unmarshal([]byte(raw), &d)
	return d, err
}
func (s *Store) PutDataset(ctx context.Context, owner string, d domain.Dataset) (domain.Dataset, bool, error) {
	tx, err := s.DB.BeginTx(ctx, nil)
	if err != nil {
		return d, false, err
	}
	defer tx.Rollback()
	var raw string
	err = tx.QueryRowContext(ctx, `SELECT payload FROM datasets WHERE owner=? AND hash=?`, owner, d.Hash).Scan(&raw)
	if err == nil {
		err = json.Unmarshal([]byte(raw), &d)
		return d, true, err
	}
	if !errors.Is(err, sql.ErrNoRows) {
		return d, false, err
	}
	var count int
	if err = tx.QueryRowContext(ctx, `SELECT count(*) FROM datasets WHERE owner=?`, owner).Scan(&count); err != nil {
		return d, false, err
	}
	if count >= 20 {
		return d, false, domain.Fail("dataset_limit", "Phiên local nhận tối đa 20 bộ dữ liệu.", 409)
	}
	_, err = tx.ExecContext(ctx, `INSERT INTO datasets VALUES(?,?,?,?,?,?,?)`, d.ID, owner, d.Hash, d.Title, d.RowCount, d.CreatedAt, Encode(d))
	if err != nil {
		return d, false, err
	}
	return d, false, tx.Commit()
}

// UpdateDataset cập nhật payload của bộ dữ liệu (dùng khi AI bổ sung cột phân loại mới từ cột văn bản tự do).
func (s *Store) UpdateDataset(ctx context.Context, owner string, d domain.Dataset) error {
	res, err := s.DB.ExecContext(ctx, `UPDATE datasets SET payload=?, row_count=? WHERE id=? AND owner=?`, Encode(d), d.RowCount, d.ID, owner)
	if err != nil {
		return err
	}
	affected, err := res.RowsAffected()
	if err != nil {
		return err
	}
	if affected == 0 {
		return domain.Fail("not_found", "Không tìm thấy dữ liệu trong phiên này.", 404)
	}
	return nil
}

// GetTextCache đọc các nhãn phân loại văn bản đã lưu cache để tránh gọi AI lặp lại.
func (s *Store) GetTextCache(ctx context.Context, keys []string) (map[string]string, error) {
	out := make(map[string]string, len(keys))
	for _, k := range keys {
		var label string
		err := s.DB.QueryRowContext(ctx, `SELECT label FROM ai_text_cache WHERE cache_key=?`, k).Scan(&label)
		if err == nil {
			out[k] = label
		} else if !errors.Is(err, sql.ErrNoRows) {
			return nil, err
		}
	}
	return out, nil
}

// PutTextCache lưu kết quả phân loại văn bản vào SQLite cache.
func (s *Store) PutTextCache(ctx context.Context, entries map[string]string, model string) error {
	if len(entries) == 0 {
		return nil
	}
	tx, err := s.DB.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	now := domain.Now()
	for k, label := range entries {
		if _, err = tx.ExecContext(ctx, `INSERT OR REPLACE INTO ai_text_cache(cache_key,label,model,created_at) VALUES(?,?,?,?)`, k, label, model, now); err != nil {
			return err
		}
	}
	return tx.Commit()
}
func (s *Store) Analysis(ctx context.Context, owner, id string) (domain.Analysis, error) {
	var raw string
	var a domain.Analysis
	err := s.DB.QueryRowContext(ctx, `SELECT a.payload FROM analyses a JOIN datasets d ON d.id=a.dataset_id WHERE a.id=? AND d.owner=?`, id, owner).Scan(&raw)
	if err != nil {
		return a, missing(err)
	}
	err = json.Unmarshal([]byte(raw), &a)
	return a, err
}
func (s *Store) Analyses(ctx context.Context, owner, datasetID string) ([]domain.Analysis, error) {
	if _, err := s.Dataset(ctx, owner, datasetID); err != nil {
		return nil, err
	}
	rows, err := s.DB.QueryContext(ctx, `SELECT a.payload FROM analyses a JOIN datasets d ON d.id=a.dataset_id WHERE d.id=? AND d.owner=? ORDER BY a.created_at DESC,a.id`, datasetID, owner)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	result := []domain.Analysis{}
	for rows.Next() {
		var raw string
		var a domain.Analysis
		if err = rows.Scan(&raw); err != nil {
			return nil, err
		}
		if err = json.Unmarshal([]byte(raw), &a); err != nil {
			return nil, err
		}
		result = append(result, a)
	}
	return result, rows.Err()
}
func (s *Store) PutAnalysis(ctx context.Context, owner string, a domain.Analysis) (domain.Analysis, bool, error) {
	tx, err := s.DB.BeginTx(ctx, nil)
	if err != nil {
		return a, false, err
	}
	defer tx.Rollback()
	var id string
	if err = tx.QueryRowContext(ctx, `SELECT id FROM datasets WHERE id=? AND owner=?`, a.DatasetID, owner).Scan(&id); err != nil {
		return a, false, missing(err)
	}
	hash := Hash(a.Result.Engine + Encode(a.Query))
	var raw string
	err = tx.QueryRowContext(ctx, `SELECT payload FROM analyses WHERE dataset_id=? AND query_hash=?`, a.DatasetID, hash).Scan(&raw)
	if err == nil {
		err = json.Unmarshal([]byte(raw), &a)
		return a, true, err
	}
	if !errors.Is(err, sql.ErrNoRows) {
		return a, false, err
	}
	var count int
	if err = tx.QueryRowContext(ctx, `SELECT count(*) FROM analyses WHERE dataset_id=?`, a.DatasetID).Scan(&count); err != nil {
		return a, false, err
	}
	if count >= 30 {
		return a, false, domain.Fail("analysis_limit", "Mỗi CSV tối đa 30 cấu hình phân tích đã lưu.", 409)
	}
	_, err = tx.ExecContext(ctx, `INSERT INTO analyses VALUES(?,?,?,?,?)`, a.ID, a.DatasetID, hash, Encode(a), a.CreatedAt)
	if err != nil {
		return a, false, err
	}
	return a, false, tx.Commit()
}
func (s *Store) Delete(ctx context.Context, owner, id string) error {
	tx, err := s.DB.BeginTx(ctx, nil)
	if err != nil {
		return err
	}
	defer tx.Rollback()
	var found string
	if err = tx.QueryRowContext(ctx, `SELECT id FROM datasets WHERE id=? AND owner=?`, id, owner).Scan(&found); err != nil {
		return missing(err)
	}
	var count int
	err = tx.QueryRowContext(ctx, `SELECT count(*) FROM notes n JOIN analyses a ON a.id=n.analysis_id WHERE a.dataset_id=? AND n.status IN ('queued','running')`, id).Scan(&count)
	if err != nil {
		return err
	}
	if count > 0 {
		return domain.Fail("note_active", "Đợi tác vụ nhận xét hoàn tất trước khi xóa CSV.", 409)
	}
	if _, err = tx.ExecContext(ctx, `DELETE FROM datasets WHERE id=? AND owner=?`, id, owner); err != nil {
		return err
	}
	return tx.Commit()
}
