package httpapi

import (
	"context"
	"encoding/csv"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"mime/multipart"
	"net"
	"net/http"
	"strconv"
	"strings"
	"time"

	"github.com/ai-engineer/csv-reporting/data/samples"
	"github.com/ai-engineer/csv-reporting/internal/domain"
	"github.com/ai-engineer/csv-reporting/internal/ingest"
	"github.com/ai-engineer/csv-reporting/internal/service"
)

const LocalWorkspace = "local-workspace"

type ownerKey struct{}
type Server struct {
	Workspace *service.Workspace
	Origins   map[string]bool
}
type endpoint func(http.ResponseWriter, *http.Request) error

func Owner(r *http.Request) string {
	if value, ok := r.Context().Value(ownerKey{}).(string); ok && value != "" {
		return value
	}
	return LocalWorkspace
}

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

func (s *Server) Handler() http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /api/health/ready", wrap(func(w http.ResponseWriter, r *http.Request) error {
		if err := s.Workspace.Store.DB.PingContext(r.Context()); err != nil {
			return err
		}
		JSON(w, 200, map[string]string{"status": "ready", "database": "connected", "scope": "local_workspace"})
		return nil
	}))
	mux.HandleFunc("GET /api", func(w http.ResponseWriter, r *http.Request) {
		JSON(w, 200, map[string]any{
			"name": "Mây Reports",
			"endpoints": []string{
				"GET /api/workspace",
				"POST /api/datasets/upload",
				"POST /api/samples/{name}",
				"GET /api/datasets/{id}",
				"DELETE /api/datasets/{id}",
				"POST /api/datasets/{id}/analyses",
				"POST /api/datasets/{id}/ask",
				"POST /api/datasets/{id}/enrich",
				"GET /api/analyses/{id}",
				"GET /api/analyses/{id}/evidence",
				"POST /api/analyses/{id}/notes",
				"PUT /api/notes/{id}/review",
				"GET /api/analyses/{id}/export?format=json|csv|markdown|docx",
			},
		})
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
	mux.HandleFunc("POST /api/datasets/{id}/ask", wrap(s.ask))
	mux.HandleFunc("POST /api/datasets/{id}/enrich", wrap(s.enrich))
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
		r = r.WithContext(context.WithValue(r.Context(), ownerKey{}, LocalWorkspace))
		requestID := domain.ID()
		w.Header().Set("X-Request-ID", requestID)
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		limit := int64(65536)
		if r.URL.Path == "/api/datasets/upload" {
			limit = int64(ingest.MaxFilesPerBatch)*ingest.MaxBytes + 262144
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
	JSON(w, 200, map[string]any{
		"datasets": datasets,
		"ai":       s.Workspace.Worker.AI.Status(r.Context()),
		"samples": []map[string]string{
			{"id": "multi-orders-customers", "title": "2 bảng liên kết: Đơn hàng + Khách hàng"},
			{"id": "support-feedback", "title": "Phản hồi & hủy đơn (cột ghi chú tự do)"},
			{"id": "ecommerce-3months", "title": "Doanh số đa kênh 3 tháng (60 đơn)"},
			{"id": "sales", "title": "Doanh số 24 đơn cơ bản"},
			{"id": "data-quality", "title": "CSV có ô thiếu và sai số"},
		},
	})
	return nil
}

func (s *Server) upload(w http.ResponseWriter, r *http.Request) error {
	if err := r.ParseMultipartForm(int64(ingest.MaxFilesPerBatch) * ingest.MaxBytes); err != nil {
		return domain.Fail("invalid_upload", "Không đọc được upload hoặc tổng dung lượng vượt giới hạn.", 413)
	}
	defer r.MultipartForm.RemoveAll()
	headers := append(append([]*multipart.FileHeader{}, r.MultipartForm.File["files"]...), r.MultipartForm.File["file"]...)
	if len(headers) == 0 || len(headers) > ingest.MaxFilesPerBatch {
		return domain.Fail("invalid_upload", fmt.Sprintf("Chọn từ 1 đến %d file CSV/Excel (.xlsx) mỗi lần tải.", ingest.MaxFilesPerBatch), 422)
	}
	rawFiles := make([]ingest.RawFile, 0, len(headers))
	for _, fh := range headers {
		f, err := fh.Open()
		if err != nil {
			return domain.Fail("invalid_upload", "Không mở được file CSV/Excel tải lên.", 422)
		}
		data, readErr := io.ReadAll(io.LimitReader(f, ingest.MaxBytes+1))
		f.Close()
		if readErr != nil {
			return readErr
		}
		rawFiles = append(rawFiles, ingest.RawFile{Name: fh.Filename, Data: data})
	}
	delimiter := strings.TrimSpace(r.FormValue("delimiter"))
	if delimiter == "" {
		delimiter = "auto"
	}
	datasets, duplicate, err := s.Workspace.ImportFiles(r.Context(), Owner(r), r.FormValue("title"), delimiter, rawFiles)
	if err != nil {
		return err
	}
	autoRun := r.FormValue("auto_report") != "false"
	var primaryAnalysis *domain.Analysis
	var autoNote *domain.Note
	if autoRun {
		for idx, ds := range datasets {
			analyses, note, autoErr := s.Workspace.AutoReport(r.Context(), Owner(r), ds.ID)
			if autoErr == nil && idx == 0 && len(analyses) > 0 {
				copied := analyses[0]
				primaryAnalysis = &copied
				autoNote = note
			}
		}
	}
	for i := range datasets {
		datasets[i].Rows = nil
	}
	JSON(w, 201, map[string]any{
		"dataset":          datasets[0],
		"datasets":         datasets,
		"primary_analysis": primaryAnalysis,
		"auto_note":        autoNote,
		"duplicate":        duplicate,
	})
	return nil
}

func (s *Server) sample(w http.ResponseWriter, r *http.Request) error {
	name := r.PathValue("name")
	var rawFiles []ingest.RawFile
	var title string
	if name == "multi-orders-customers" {
		ordersData, err := samples.Files.ReadFile("multi-orders.csv")
		if err != nil {
			return err
		}
		customersData, err := samples.Files.ReadFile("multi-customers.csv")
		if err != nil {
			return err
		}
		title = "Đơn hàng + Khách hàng (Ghép 2 bảng)"
		rawFiles = []ingest.RawFile{
			{Name: "multi-orders.csv", Data: ordersData},
			{Name: "multi-customers.csv", Data: customersData},
		}
	} else {
		titles := map[string]string{
			"support-feedback":  "Phản hồi & lý do hủy đơn (có ghi chú tự do)",
			"ecommerce-3months": "Doanh số đa kênh 3 tháng (60 đơn)",
			"sales":             "Doanh số 24 đơn cơ bản",
			"data-quality":      "CSV có ô thiếu và sai số",
		}
		var ok bool
		title, ok = titles[name]
		if !ok {
			return domain.Fail("not_found", "Không có CSV mẫu này.", 404)
		}
		data, err := samples.Files.ReadFile(name + ".csv")
		if err != nil {
			return err
		}
		rawFiles = []ingest.RawFile{{Name: name + ".csv", Data: data}}
	}
	datasets, duplicate, err := s.Workspace.ImportFiles(r.Context(), Owner(r), title, "comma", rawFiles)
	if err != nil {
		return err
	}
	var primaryAnalysis *domain.Analysis
	var autoNote *domain.Note
	if r.URL.Query().Get("auto_report") != "false" {
		analyses, note, autoErr := s.Workspace.AutoReport(r.Context(), Owner(r), datasets[0].ID)
		if autoErr == nil && len(analyses) > 0 {
			copied := analyses[0]
			primaryAnalysis = &copied
			autoNote = note
		}
	}
	datasets[0].Rows = nil
	JSON(w, 201, map[string]any{
		"dataset":          datasets[0],
		"datasets":         datasets,
		"primary_analysis": primaryAnalysis,
		"auto_note":        autoNote,
		"duplicate":        duplicate,
	})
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

func (s *Server) ask(w http.ResponseWriter, r *http.Request) error {
	var input struct {
		Question string `json:"question"`
	}
	if err := Decode(r, &input); err != nil {
		return err
	}
	plan, analysis, duplicate, err := s.Workspace.Ask(r.Context(), Owner(r), r.PathValue("id"), input.Question)
	if err != nil {
		return err
	}
	JSON(w, 201, map[string]any{
		"plan":      plan,
		"analysis":  analysis,
		"duplicate": duplicate,
	})
	return nil
}

func (s *Server) enrich(w http.ResponseWriter, r *http.Request) error {
	var input struct {
		Column     string   `json:"column"`
		Categories []string `json:"categories"`
	}
	if err := Decode(r, &input); err != nil {
		return err
	}
	dataset, meta, analysis, err := s.Workspace.EnrichColumn(r.Context(), Owner(r), r.PathValue("id"), input.Column, input.Categories)
	if err != nil {
		return err
	}
	dataset.Rows = nil
	JSON(w, 200, map[string]any{
		"dataset":    dataset,
		"enrichment": meta,
		"analysis":   analysis,
	})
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

func renderMarkdownReport(d domain.Dataset, a domain.Analysis, notes []domain.Note, extraViews []domain.Analysis) string {
	var b strings.Builder
	b.WriteString(fmt.Sprintf("# Báo cáo phân tích dữ liệu: %s\n\n", d.Title))
	if d.Relation != nil && d.Relation.Summary != "" {
		b.WriteString(fmt.Sprintf("- **Nguồn dữ liệu:** %s\n", d.Relation.Summary))
	}
	missingTotal := 0
	outlierTotal := 0
	for _, c := range d.Columns {
		missingTotal += c.Missing
		outlierTotal += c.Outliers
	}
	b.WriteString(fmt.Sprintf("- **Chất lượng dữ liệu:** %d dòng · %d cột · %d ô trống · %d dòng trùng lặp · %d giá trị ngoại lai (IQR)\n", d.RowCount, len(d.Columns), missingTotal, d.DuplicateRows, outlierTotal))
	b.WriteString(fmt.Sprintf("- **Phép tính chính:** %s", domain.MetricLabel(a.Query.Metric)))
	if a.Query.ValueColumn != "" {
		b.WriteString(fmt.Sprintf(" (`%s`)", a.Query.ValueColumn))
	}
	b.WriteString("\n")
	if a.Query.GroupBy != "" {
		period := ""
		if a.Query.GroupByPeriod == "month" {
			period = " (theo tháng YYYY-MM)"
		}
		b.WriteString(fmt.Sprintf("- **Nhóm theo:** `%s`%s\n", a.Query.GroupBy, period))
	} else {
		b.WriteString("- **Nhóm theo:** Toàn bộ dữ liệu\n")
	}
	b.WriteString(fmt.Sprintf("- **Phạm vi dòng:** %d/%d dòng được dùng (%d ngoài bộ lọc, %d ô thiếu, %d ô sai số)\n", a.Result.UsedRows, a.Result.TotalRows, a.Result.FilteredRows, a.Result.MissingRows, a.Result.InvalidRows))
	b.WriteString(fmt.Sprintf("- **Kết quả toàn bộ:** **%s** *(chính xác: `%s`)*\n", a.Result.Overall.Display, a.Result.Overall.Exact))
	b.WriteString(fmt.Sprintf("- **Mã snapshot / SHA-256 nguồn:** `%s` / `%s`\n\n", a.ID[:8], a.DatasetHash[:16]))

	var readyNote *domain.Note
	for i := range notes {
		if notes[i].Status == "ready" {
			readyNote = &notes[i]
			break
		}
	}
	if readyNote != nil && readyNote.Brief != nil {
		b.WriteString("## I. Báo cáo điều hành\n\n")
		b.WriteString(readyNote.Brief.Summary + "\n\n")
		b.WriteString("### Các điểm nổi bật\n")
		for idx, h := range readyNote.Brief.Highlights {
			b.WriteString(fmt.Sprintf("%d. %s\n", idx+1, h.Text))
		}
		b.WriteString("\n")
		if readyNote.ReviewNote != "" {
			b.WriteString(fmt.Sprintf("> **Đối chiếu (%s):** %s\n\n", readyNote.ReviewStatus, readyNote.ReviewNote))
		}
	}

	writeGroupTable := func(heading string, target domain.Analysis) {
		b.WriteString(fmt.Sprintf("## %s\n\n", heading))
		valHeader := domain.MetricLabel(target.Query.Metric)
		if target.Query.ValueColumn != "" {
			valHeader = friendlyColumnName(target.Query.ValueColumn)
		}
		b.WriteString(fmt.Sprintf("| STT | %s | Số dòng | %s | Tỷ trọng |\n", friendlyColumnName(target.Query.GroupBy), valHeader))
		b.WriteString("| :---: | --- | ---: | ---: | ---: |\n")
		for idx, g := range target.Result.Groups {
			label := g.Key
			if target.Query.GroupBy == "" {
				label = "Toàn bộ"
			} else if g.Missing {
				label = "(chưa phân loại)"
			}
			share := "—"
			if g.SharePct != nil {
				share = strings.ReplaceAll(fmt.Sprintf("%.1f%%", *g.SharePct), ".", ",")
			}
			b.WriteString(fmt.Sprintf("| %d | %s | %d | %s | %s |\n", idx+1, strings.ReplaceAll(label, "|", "\\|"), g.Count, formatVNNumber(g.Value.Display), share))
		}
		if target.Query.GroupBy != "" && len(target.Result.Groups) > 1 {
			totalShare := "—"
			if target.Result.Groups[0].SharePct != nil {
				totalShare = "100,0%"
			}
			b.WriteString(fmt.Sprintf("| | **Tổng cộng** | **%d** | **%s** | **%s** |\n", target.Result.UsedRows, formatVNNumber(target.Result.Overall.Display), totalShare))
		}
		b.WriteString("\n")
	}

	primaryHeading := "Bảng tổng hợp số liệu"
	if a.Query.GroupBy != "" {
		primaryHeading = fmt.Sprintf("Phân bổ theo %s", friendlyColumnName(a.Query.GroupBy))
		if a.Query.GroupByPeriod == "month" {
			primaryHeading = "Diễn biến theo tháng"
		}
	}
	writeGroupTable(primaryHeading, a)

	for _, other := range extraViews {
		if other.ID == a.ID || other.Query.GroupBy == "" {
			continue
		}
		h := fmt.Sprintf("Phân bổ theo %s", friendlyColumnName(other.Query.GroupBy))
		if other.Query.GroupByPeriod == "month" {
			h = "Diễn biến theo tháng"
		}
		writeGroupTable(h, other)
	}

	cautions := []string{}
	if readyNote != nil && readyNote.Brief != nil && len(readyNote.Brief.Cautions) > 0 {
		cautions = readyNote.Brief.Cautions
	} else {
		cautions = a.Result.Warnings
	}
	if len(cautions) > 0 {
		b.WriteString("## Lưu ý chất lượng dữ liệu & phạm vi\n")
		for _, w := range cautions {
			b.WriteString("- " + w + "\n")
		}
	}
	return b.String()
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
	if format == "markdown" || format == "docx" {
		d, err := s.Workspace.Store.Dataset(r.Context(), Owner(r), a.DatasetID)
		if err != nil {
			return err
		}
		notes, err := s.Workspace.Store.Notes(r.Context(), Owner(r), a.ID)
		if err != nil {
			return err
		}
		var extraViews []domain.Analysis
		if r.URL.Query().Get("full") != "0" {
			if all, listErr := s.Workspace.Store.Analyses(r.Context(), Owner(r), a.DatasetID); listErr == nil {
				if len(all) > 4 {
					all = all[:4]
				}
				extraViews = all
				// Nếu góc nhìn đang mở chưa có Báo cáo điều hành, lấy bản ready gần nhất của dataset để báo cáo xuất ra luôn đầy đủ.
				hasReady := false
				for _, n := range notes {
					if n.Status == "ready" && n.Brief != nil {
						hasReady = true
						break
					}
				}
				if !hasReady {
					for _, other := range all {
						if other.ID == a.ID {
							continue
						}
						if otherNotes, nErr := s.Workspace.Store.Notes(r.Context(), Owner(r), other.ID); nErr == nil {
							for _, n := range otherNotes {
								if n.Status == "ready" && n.Brief != nil {
									notes = otherNotes
									hasReady = true
									break
								}
							}
						}
						if hasReady {
							break
						}
					}
				}
			}
		}
		if format == "docx" {
			docBytes, err := renderDocxReport(d, a, notes, extraViews)
			if err != nil {
				return err
			}
			w.Header().Set("Content-Type", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
			w.Header().Set("Content-Disposition", fmt.Sprintf(`attachment; filename="report-%s.docx"`, a.ID))
			_, err = w.Write(docBytes)
			return err
		}
		w.Header().Set("Content-Type", "text/markdown; charset=utf-8")
		w.Header().Set("Content-Disposition", fmt.Sprintf(`attachment; filename="report-%s.md"`, a.ID))
		_, err = io.WriteString(w, renderMarkdownReport(d, a, notes, extraViews))
		return err
	}
	if format != "csv" {
		return domain.Fail("invalid_format", "Chọn định dạng docx, markdown, csv hoặc json.", 422)
	}
	w.Header().Set("Content-Type", "text/csv; charset=utf-8")
	w.Header().Set("Content-Disposition", fmt.Sprintf(`attachment; filename="report-%s.csv"`, a.ID))
	writer := csv.NewWriter(w)
	if err = writer.Write([]string{"group", "metric", "value_exact", "value_display", "share_pct", "source_row_count"}); err != nil {
		return err
	}
	for _, g := range a.Result.Groups {
		label := g.Key
		if a.Query.GroupBy == "" {
			label = "Toàn bộ"
		} else if g.Missing {
			label = "(nhóm trống)"
		}
		share := ""
		if g.SharePct != nil {
			share = fmt.Sprintf("%.1f", *g.SharePct)
		}
		if err = writer.Write([]string{SafeCell(label), a.Query.Metric, g.Value.Exact, g.Value.Display, share, strconv.Itoa(g.Count)}); err != nil {
			return err
		}
	}
	writer.Flush()
	return writer.Error()
}
