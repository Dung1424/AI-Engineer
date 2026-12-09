package httpapi

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/csv"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"regexp"
	"strconv"
	"strings"
	"time"

	"github.com/ai-engineer/csv-reporting/data/samples"
	"github.com/ai-engineer/csv-reporting/internal/domain"
	"github.com/ai-engineer/csv-reporting/internal/ingest"
	"github.com/ai-engineer/csv-reporting/internal/service"
)

type ownerKey struct{}
type Server struct {
	Workspace *service.Workspace
	Origins   map[string]bool
}
type endpoint func(http.ResponseWriter, *http.Request) error

func Owner(r *http.Request) string { return r.Context().Value(ownerKey{}).(string) }
func JSON(w http.ResponseWriter, status int, data any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	if err := json.NewEncoder(w).Encode(data); err != nil {
		log.Printf("response_encode_failed type=%T", err)
	}
}
func Decode(r *http.Request, output any) error {
	decoder := json.NewDecoder(r.Body)
	decoder.DisallowUnknownFields()
	first := decoder.Decode(output)
	var tooLarge *http.MaxBytesError
	if errors.As(first, &tooLarge) {
		return domain.Fail("body_too_large", "Nội dung JSON vượt 64 KiB.", 413)
	}
	if first != nil || decoder.Decode(new(any)) != io.EOF {
		return domain.Fail("invalid_input", "JSON sai cấu trúc hoặc có trường không được hỗ trợ.", 422)
	}
	return nil
}
func wrap(handler endpoint) http.HandlerFunc {
	return func(w http.ResponseWriter, r *http.Request) {
		if err := handler(w, r); err != nil {
			var app *domain.Error
			if errors.As(err, &app) {
				JSON(w, app.Status, map[string]any{"error": map[string]string{"code": app.Code, "message": app.Message}})
			} else {
				log.Printf("request_failed method=%s pattern=%s type=%T", r.Method, r.Pattern, err)
				JSON(w, 500, map[string]any{"error": map[string]string{"code": "internal_error", "message": "Ứng dụng gặp lỗi; dữ liệu đã lưu vẫn giữ nguyên."}})
			}
		}
	}
}

var tokenPattern = regexp.MustCompile(`^[A-Za-z0-9_-]{43}$`)

func (s *Server) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /api/health/ready", wrap(func(w http.ResponseWriter, r *http.Request) error {
		if err := s.Workspace.Store.DB.PingContext(r.Context()); err != nil {
			return err
		}
		JSON(w, 200, map[string]string{"status": "ready", "database": "connected"})
		return nil
	}))
	mux.HandleFunc("GET /api", func(w http.ResponseWriter, r *http.Request) {
		JSON(w, 200, map[string]any{"name": "Mây Reports", "endpoints": []string{"GET /api/workspace", "POST /api/datasets/upload", "GET /api/datasets/{id}", "POST /api/datasets/{id}/analyses", "GET /api/analyses/{id}", "GET /api/analyses/{id}/evidence", "POST /api/analyses/{id}/notes", "PUT /api/notes/{id}/review", "GET /api/analyses/{id}/export?format=json|csv"}})
	})
	mux.HandleFunc("GET /api/workspace", wrap(s.workspace))
	mux.HandleFunc("POST /api/datasets/upload", wrap(s.upload))
	mux.HandleFunc("POST /api/samples/{name}", wrap(s.sample))
	mux.HandleFunc("GET /api/datasets/{id}", wrap(s.dataset))
	mux.HandleFunc("DELETE /api/datasets/{id}", wrap(func(w http.ResponseWriter, r *http.Request) error {
		if err := s.Workspace.Store.Delete(r.Context(), Owner(r), r.PathValue("id")); err != nil {
			return err
		}
		w.WriteHeader(204)
		return nil
	}))
	mux.HandleFunc("POST /api/datasets/{id}/analyses", wrap(s.analyze))
	mux.HandleFunc("GET /api/analyses/{id}", wrap(s.analysis))
	mux.HandleFunc("GET /api/analyses/{id}/evidence", wrap(s.evidence))
	mux.HandleFunc("POST /api/analyses/{id}/notes", wrap(s.note))
	mux.HandleFunc("PUT /api/notes/{id}/review", wrap(s.review))
	mux.HandleFunc("GET /api/analyses/{id}/export", wrap(s.export))
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		host := r.Host
		if h, _, err := net.SplitHostPort(host); err == nil {
			host = h
		}
		if host != "127.0.0.1" && host != "localhost" {
			JSON(w, 400, map[string]string{"error": "Host không được hỗ trợ."})
			return
		}
		if origin := r.Header.Get("Origin"); r.Method != "GET" && r.Method != "HEAD" && origin != "" && !s.Origins[origin] {
			JSON(w, 403, map[string]any{"error": map[string]string{"code": "origin_not_allowed", "message": "Nguồn gửi yêu cầu không được cho phép."}})
			return
		}
		cookie, _ := r.Cookie("csv_reports_session")
		token := ""
		if cookie != nil {
			token = cookie.Value
		}
		if !tokenPattern.MatchString(token) {
			var b [32]byte
			if _, err := rand.Read(b[:]); err != nil {
				JSON(w, 500, nil)
				return
			}
			token = base64.RawURLEncoding.EncodeToString(b[:])
			http.SetCookie(w, &http.Cookie{Name: "csv_reports_session", Value: token, Path: "/api", HttpOnly: true, SameSite: http.SameSiteStrictMode, MaxAge: 30 * 24 * 3600})
		}
		digest := sha256.Sum256([]byte(token))
		r = r.WithContext(context.WithValue(r.Context(), ownerKey{}, hex.EncodeToString(digest[:])))
		requestID := domain.ID()
		w.Header().Set("X-Request-ID", requestID)
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		limit := int64(65536)
		if r.URL.Path == "/api/datasets/upload" {
			limit = ingest.MaxBytes + 65536
		}
		r.Body = http.MaxBytesReader(w, r.Body, limit)
		started := time.Now()
		mux.ServeHTTP(w, r)
		log.Printf("request id=%s method=%s route=%s duration_ms=%d", requestID, r.Method, r.Pattern, time.Since(started).Milliseconds())
	})
}
func (s *Server) workspace(w http.ResponseWriter, r *http.Request) error {
	datasets, err := s.Workspace.Store.Datasets(r.Context(), Owner(r))
	if err != nil {
		return err
	}
	JSON(w, 200, map[string]any{"datasets": datasets, "ollama": s.Workspace.Worker.Selector.Status(r.Context()), "samples": []map[string]string{{"id": "sales", "title": "Doanh số 24 đơn hư cấu"}, {"id": "data-quality", "title": "CSV có ô thiếu và sai số"}}})
	return nil
}
func (s *Server) upload(w http.ResponseWriter, r *http.Request) error {
	if err := r.ParseMultipartForm(ingest.MaxBytes); err != nil {
		return domain.Fail("invalid_upload", "Không đọc được upload hoặc body vượt 2 MiB cộng phần form.", 413)
	}
	defer r.MultipartForm.RemoveAll()
	if len(r.MultipartForm.File["file"]) != 1 {
		return domain.Fail("invalid_upload", "Chọn đúng một file CSV.", 422)
	}
	file, _, err := r.FormFile("file")
	if err != nil {
		return domain.Fail("invalid_upload", "Chọn file CSV trước khi lưu.", 422)
	}
	defer file.Close()
	data, err := io.ReadAll(io.LimitReader(file, ingest.MaxBytes+1))
	if err != nil {
		return err
	}
	dataset, duplicate, err := s.Workspace.Import(r.Context(), Owner(r), r.FormValue("title"), r.FormValue("delimiter"), data)
	if err != nil {
		return err
	}
	dataset.Rows = nil
	JSON(w, 201, map[string]any{"dataset": dataset, "duplicate": duplicate})
	return nil
}
func (s *Server) sample(w http.ResponseWriter, r *http.Request) error {
	titles := map[string]string{"sales": "Doanh số 24 đơn hư cấu", "data-quality": "CSV có ô thiếu và sai số"}
	name := r.PathValue("name")
	title, ok := titles[name]
	if !ok {
		return domain.Fail("not_found", "Không có CSV mẫu này.", 404)
	}
	data, err := samples.Files.ReadFile(name + ".csv")
	if err != nil {
		return err
	}
	dataset, duplicate, err := s.Workspace.Import(r.Context(), Owner(r), title, "comma", data)
	if err != nil {
		return err
	}
	dataset.Rows = nil
	JSON(w, 201, map[string]any{"dataset": dataset, "duplicate": duplicate})
	return nil
}
func page(r *http.Request) (int, error) {
	text := r.URL.Query().Get("page")
	if text == "" {
		return 1, nil
	}
	number, err := strconv.Atoi(text)
	if err != nil || number < 1 || number > 100 {
		return 0, domain.Fail("invalid_page", "Trang cần từ 1 đến 100.", 422)
	}
	return number, nil
}
func sliceRows(rows []domain.Row, page int) []domain.Row {
	start := (page - 1) * 50
	if start >= len(rows) {
		return []domain.Row{}
	}
	end := start + 50
	if end > len(rows) {
		end = len(rows)
	}
	return rows[start:end]
}
func (s *Server) dataset(w http.ResponseWriter, r *http.Request) error {
	d, err := s.Workspace.Store.Dataset(r.Context(), Owner(r), r.PathValue("id"))
	if err != nil {
		return err
	}
	p, err := page(r)
	if err != nil {
		return err
	}
	d.Rows = sliceRows(d.Rows, p)
	analyses, err := s.Workspace.Store.Analyses(r.Context(), Owner(r), d.ID)
	if err != nil {
		return err
	}
	summaries := []map[string]any{}
	for _, a := range analyses {
		summaries = append(summaries, map[string]any{"id": a.ID, "query": a.Query, "overall": a.Result.Overall, "used_rows": a.Result.UsedRows, "created_at": a.CreatedAt})
	}
	JSON(w, 200, map[string]any{"dataset": d, "page": p, "page_size": 50, "analyses": summaries})
	return nil
}
func (s *Server) analyze(w http.ResponseWriter, r *http.Request) error {
	var query domain.Query
	if err := Decode(r, &query); err != nil {
		return err
	}
	a, duplicate, err := s.Workspace.Analyze(r.Context(), Owner(r), r.PathValue("id"), query)
	if err != nil {
		return err
	}
	JSON(w, 201, map[string]any{"analysis": a, "duplicate": duplicate})
	return nil
}
func (s *Server) analysis(w http.ResponseWriter, r *http.Request) error {
	a, err := s.Workspace.Store.Analysis(r.Context(), Owner(r), r.PathValue("id"))
	if err != nil {
		return err
	}
	notes, err := s.Workspace.Store.Notes(r.Context(), Owner(r), a.ID)
	if err != nil {
		return err
	}
	JSON(w, 200, map[string]any{"analysis": a, "notes": notes})
	return nil
}
func (s *Server) evidence(w http.ResponseWriter, r *http.Request) error {
	a, err := s.Workspace.Store.Analysis(r.Context(), Owner(r), r.PathValue("id"))
	if err != nil {
		return err
	}
	d, err := s.Workspace.Store.Dataset(r.Context(), Owner(r), a.DatasetID)
	if err != nil {
		return err
	}
	scope := r.URL.Query().Get("scope")
	if scope == "" {
		scope = "used"
	}
	selected := map[int]bool{}
	used := map[int]bool{}
	excluded := map[int]bool{}
	for _, g := range a.Result.Groups {
		for _, record := range g.Records {
			used[record] = true
			if scope == "used" || (scope == "group" && g.ID == r.URL.Query().Get("group_id")) {
				selected[record] = true
			}
		}
	}
	for _, row := range a.Result.Excluded {
		excluded[row.Record] = true
		if scope == "excluded" {
			selected[row.Record] = true
		}
	}
	switch scope {
	case "used", "group", "excluded":
	case "filtered":
		for _, row := range d.Rows {
			if !used[row.Record] && !excluded[row.Record] {
				selected[row.Record] = true
			}
		}
	default:
		return domain.Fail("invalid_scope", "Phạm vi dòng nguồn không hợp lệ.", 422)
	}
	if scope == "group" {
		found := false
		for _, g := range a.Result.Groups {
			if g.ID == r.URL.Query().Get("group_id") {
				found = true
			}
		}
		if !found {
			return domain.Fail("not_found", "Không có nhóm này trong snapshot.", 404)
		}
	}
	rows := []domain.Row{}
	for _, row := range d.Rows {
		if selected[row.Record] {
			rows = append(rows, row)
		}
	}
	p, err := page(r)
	if err != nil {
		return err
	}
	JSON(w, 200, map[string]any{"rows": sliceRows(rows, p), "total": len(rows), "page": p, "page_size": 50, "columns": d.Columns, "dataset_hash": d.Hash})
	return nil
}
func (s *Server) note(w http.ResponseWriter, r *http.Request) error {
	var input struct {
		RequestID string `json:"request_id"`
		Provider  string `json:"provider"`
	}
	if err := Decode(r, &input); err != nil {
		return err
	}
	note, duplicate, err := s.Workspace.Worker.Start(r.Context(), Owner(r), r.PathValue("id"), input.RequestID, input.Provider)
	if err != nil {
		return err
	}
	JSON(w, 202, map[string]any{"note": note, "duplicate": duplicate})
	return nil
}
func (s *Server) review(w http.ResponseWriter, r *http.Request) error {
	var input struct {
		Revision *int   `json:"revision"`
		Status   string `json:"status"`
		Note     string `json:"note"`
	}
	if err := Decode(r, &input); err != nil {
		return err
	}
	input.Note = strings.TrimSpace(input.Note)
	if input.Revision == nil || *input.Revision < 0 || (input.Status != "reviewed" && input.Status != "needs_changes") || len([]rune(input.Note)) < 5 || len([]rune(input.Note)) > 600 {
		return domain.Fail("invalid_review", "Trạng thái không hợp lệ hoặc ghi chú cần từ 5 đến 600 ký tự.", 422)
	}
	note, err := s.Workspace.Store.Review(r.Context(), Owner(r), r.PathValue("id"), *input.Revision, input.Status, input.Note)
	if err != nil {
		return err
	}
	JSON(w, 200, note)
	return nil
}

// CSV dùng để mở bảng tính; JSON giữ nguyên nhãn nguồn và phân số chính xác.
func SafeCell(value string) string {
	trim := strings.TrimLeft(value, " \t\r\n")
	if trim != "" && strings.ContainsRune("=+-@", rune(trim[0])) {
		return "'" + value
	}
	if strings.HasPrefix(value, "\t") || strings.HasPrefix(value, "\r") || strings.HasPrefix(value, "\n") {
		return "'" + value
	}
	return value
}
func (s *Server) export(w http.ResponseWriter, r *http.Request) error {
	a, err := s.Workspace.Store.Analysis(r.Context(), Owner(r), r.PathValue("id"))
	if err != nil {
		return err
	}
	format := r.URL.Query().Get("format")
	if format == "json" {
		notes, err := s.Workspace.Store.Notes(r.Context(), Owner(r), a.ID)
		if err != nil {
			return err
		}
		w.Header().Set("Content-Disposition", fmt.Sprintf(`attachment; filename="report-%s.json"`, a.ID))
		JSON(w, 200, map[string]any{"analysis": a, "notes": notes})
		return nil
	}
	if format != "csv" {
		return domain.Fail("invalid_format", "Chọn định dạng json hoặc csv.", 422)
	}
	w.Header().Set("Content-Type", "text/csv; charset=utf-8")
	w.Header().Set("Content-Disposition", fmt.Sprintf(`attachment; filename="report-%s.csv"`, a.ID))
	writer := csv.NewWriter(w)
	if err = writer.Write([]string{"group", "metric", "value_exact", "value_display", "source_row_count"}); err != nil {
		return err
	}
	for _, g := range a.Result.Groups {
		label := g.Key
		if a.Query.GroupBy == "" {
			label = "Toàn bộ"
		} else if g.Missing {
			label = "(nhóm trống)"
		}
		if err = writer.Write([]string{SafeCell(label), a.Query.Metric, g.Value.Exact, g.Value.Display, strconv.Itoa(g.Count)}); err != nil {
			return err
		}
	}
	writer.Flush()
	return writer.Error()
}
