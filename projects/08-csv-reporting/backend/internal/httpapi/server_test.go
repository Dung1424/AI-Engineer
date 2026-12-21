package httpapi

import (
	"archive/zip"
	"bytes"
	"context"
	"encoding/json"
	"io"
	"mime/multipart"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/ai-engineer/csv-reporting/internal/domain"
	"github.com/ai-engineer/csv-reporting/internal/provider"
	"github.com/ai-engineer/csv-reporting/internal/repository"
	"github.com/ai-engineer/csv-reporting/internal/service"
)

type mockAI struct {
	ready bool
}

func (m mockAI) Status(context.Context) provider.Status {
	return provider.Status{Ready: m.ready, Provider: "cloudflare", Model: "mock-llama", Message: "mock"}
}
func (m mockAI) PlanQuery(_ context.Context, _ domain.Dataset, question string) (domain.NLQueryResponse, error) {
	return domain.NLQueryResponse{
		Question:    question,
		Explanation: "Tính tổng doanh thu theo từng tháng cho các đơn completed.",
		Query: domain.Query{
			Metric:        "sum",
			ValueColumn:   "amount",
			GroupBy:       "date",
			GroupByPeriod: "month",
			InvalidPolicy: "reject",
			Filters:       []domain.Filter{{Column: "status", Operator: "eq", Value: "completed"}},
		},
		Model: "mock-llama",
	}, nil
}
func (m mockAI) WriteBrief(_ context.Context, a domain.Analysis) (*domain.ExecutiveBrief, string, string, error) {
	id := "coverage"
	if len(a.Result.Facts) > 1 {
		id = a.Result.Facts[1].ID
	}
	return &domain.ExecutiveBrief{
		Summary:    "Báo cáo điều hành kiểm thử bám sát số liệu Go tính.",
		Highlights: []domain.BriefHighlight{{FactID: id, Text: "Tổng số liệu hợp lệ đã kiểm chứng."}},
		Cautions:   []string{"Kiểm tra kỹ phạm vi bộ lọc."},
	}, "cloudflare:mock-llama", "executive-brief-v1:mock", nil
}
func (m mockAI) ClassifyTexts(_ context.Context, _ string, items []domain.TextItem, _ []string) (map[string]string, []string, string, error) {
	out := make(map[string]string, len(items))
	for _, it := range items {
		low := strings.ToLower(it.Text)
		switch {
		case strings.Contains(low, "giao") || strings.Contains(low, "chậm") || strings.Contains(low, "trễ"):
			out[it.ID] = "Giao hàng chậm"
		case strings.Contains(low, "thanh toán") || strings.Contains(low, "thẻ") || strings.Contains(low, "lỗi"):
			out[it.ID] = "Lỗi thanh toán"
		default:
			out[it.ID] = "Đổi ý / Khác"
		}
	}
	return out, []string{"Giao hàng chậm", "Lỗi thanh toán", "Đổi ý / Khác"}, "mock-llama", nil
}

type fixture struct {
	url    string
	client *http.Client
	store  *repository.Store
	worker *service.Worker
}

func setup(t *testing.T) *fixture {
	t.Helper()
	store, err := repository.Open(filepath.Join(t.TempDir(), "test.sqlite3"))
	if err != nil {
		t.Fatal(err)
	}
	worker, err := service.NewWorker(store, mockAI{ready: true})
	if err != nil {
		t.Fatal(err)
	}
	server := httptest.NewServer((&Server{Workspace: &service.Workspace{Store: store, Worker: worker}, Origins: map[string]bool{"http://localhost:5182": true}}).Handler())
	f := &fixture{server.URL, &http.Client{}, store, worker}
	t.Cleanup(func() { server.Close(); worker.Close(); store.DB.Close() })
	return f
}

func call(t *testing.T, client *http.Client, method, address string, payload any, status int) map[string]any {
	t.Helper()
	var body io.Reader
	if payload != nil {
		raw, _ := json.Marshal(payload)
		body = bytes.NewReader(raw)
	}
	req, err := http.NewRequest(method, address, body)
	if err != nil {
		t.Fatal(err)
	}
	if payload != nil {
		req.Header.Set("Content-Type", "application/json")
	}
	response, err := client.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	defer response.Body.Close()
	raw, _ := io.ReadAll(response.Body)
	if response.StatusCode != status {
		t.Fatalf("%s %s: %d muốn %d: %s", method, address, response.StatusCode, status, raw)
	}
	result := map[string]any{}
	if len(raw) > 0 {
		if err = json.Unmarshal(raw, &result); err != nil {
			t.Fatalf("JSON lỗi: %s", raw)
		}
	}
	return result
}

func asMap(value any) map[string]any { return value.(map[string]any) }

func importSample(t *testing.T, f *fixture, name string) string {
	return asMap(call(t, f.client, "POST", f.url+"/api/samples/"+name+"?auto_report=false", nil, 201)["dataset"])["id"].(string)
}

func calculate(t *testing.T, f *fixture, id, policy string) map[string]any {
	return call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/analyses", domain.Query{Metric: "sum", ValueColumn: "amount", GroupBy: "category", InvalidPolicy: policy, Filters: []domain.Filter{}}, 201)
}

func awaitNote(t *testing.T, f *fixture, id string) map[string]any {
	t.Helper()
	deadline := time.Now().Add(3 * time.Second)
	for time.Now().Before(deadline) {
		result := call(t, f.client, "GET", f.url+"/api/analyses/"+id, nil, 200)
		notes := result["notes"].([]any)
		if len(notes) > 0 {
			note := asMap(notes[0])
			if note["status"] != "queued" && note["status"] != "running" {
				return note
			}
		}
		time.Sleep(5 * time.Millisecond)
	}
	t.Fatal("Job chưa hoàn tất")
	return nil
}

func TestImportAnalyzeEvidenceNotesReviewAndMarkdownExport(t *testing.T) {
	f := setup(t)
	ws := call(t, f.client, "GET", f.url+"/api/workspace", nil, 200)
	if len(ws["samples"].([]any)) != 5 {
		t.Fatalf("Thiếu 5 mẫu dữ liệu: %v", ws["samples"])
	}
	id := importSample(t, f, "sales")
	first := calculate(t, f, id, "reject")
	a := asMap(first["analysis"])
	analysisID := a["id"].(string)
	result := asMap(a["result"])
	if asMap(result["overall"])["display"] != "3730000" {
		t.Fatalf("Sai tổng mẫu: %v", result["overall"])
	}
	duplicate := calculate(t, f, id, "reject")
	if duplicate["duplicate"] != true || asMap(duplicate["analysis"])["id"] != analysisID {
		t.Fatal("Snapshot bị tạo trùng")
	}
	group := asMap(result["groups"].([]any)[0])
	if group["share_pct"] == nil {
		t.Fatal("Thiếu tỷ trọng share_pct cho nhóm")
	}
	evidence := call(t, f.client, "GET", f.url+"/api/analyses/"+analysisID+"/evidence?scope=group&group_id="+group["id"].(string), nil, 200)
	if int(evidence["total"].(float64)) != len(group["records"].([]any)) {
		t.Fatal("Dòng nguồn nhóm sai")
	}
	key := domain.ID()
	command := map[string]string{"request_id": key, "provider": "cloudflare"}
	ack := call(t, f.client, "POST", f.url+"/api/analyses/"+analysisID+"/notes", command, 202)
	note := awaitNote(t, f, analysisID)
	if note["status"] != "ready" || note["brief"] == nil {
		t.Fatalf("Cloudflare brief chưa sẵn sàng: %+v", note)
	}
	retry := call(t, f.client, "POST", f.url+"/api/analyses/"+analysisID+"/notes", command, 202)
	if retry["duplicate"] != true || asMap(retry["note"])["id"] != asMap(ack["note"])["id"] {
		t.Fatal("Retry sinh job mới")
	}
	review := map[string]any{"revision": 0, "status": "reviewed", "note": "Đã kiểm các dòng đóng góp."}
	reviewURL := f.url + "/api/notes/" + note["id"].(string) + "/review"
	call(t, f.client, "PUT", reviewURL, review, 200)
	call(t, f.client, "PUT", reviewURL, review, 409)
	exported := call(t, f.client, "GET", f.url+"/api/analyses/"+analysisID+"/export?format=json", nil, 200)
	if asMap(exported["analysis"])["dataset_hash"] != a["dataset_hash"] {
		t.Fatal("Export mất nguồn")
	}
	mdRes, err := f.client.Get(f.url + "/api/analyses/" + analysisID + "/export?format=markdown")
	if err != nil || mdRes.StatusCode != 200 {
		t.Fatalf("Export markdown lỗi: %v", err)
	}
	mdBody, _ := io.ReadAll(mdRes.Body)
	mdRes.Body.Close()
	if !strings.Contains(string(mdBody), "# Báo cáo phân tích dữ liệu:") || !strings.Contains(string(mdBody), "Báo cáo điều hành") {
		t.Fatalf("Markdown thiếu nội dung: %s", string(mdBody))
	}
	docxRes, err := f.client.Get(f.url + "/api/analyses/" + analysisID + "/export?format=docx")
	if err != nil || docxRes.StatusCode != 200 {
		t.Fatalf("Export docx lỗi: %v", err)
	}
	docxBytes, _ := io.ReadAll(docxRes.Body)
	docxRes.Body.Close()
	zr, err := zip.NewReader(bytes.NewReader(docxBytes), int64(len(docxBytes)))
	if err != nil {
		t.Fatalf("File docx không phải gói ZIP OOXML hợp lệ: %v", err)
	}
	foundDoc := false
	for _, zf := range zr.File {
		if zf.Name == "word/document.xml" {
			rc, _ := zf.Open()
			xmlRaw, _ := io.ReadAll(rc)
			rc.Close()
			if strings.Contains(string(xmlRaw), "BÁO CÁO PHÂN TÍCH DỮ LIỆU") && strings.Contains(string(xmlRaw), "TÓM TẮT ĐIỀU HÀNH") {
				foundDoc = true
			}
		}
	}
	if !foundDoc {
		t.Fatal("File docx thiếu nội dung báo cáo trong word/document.xml")
	}
}

func TestMultiCSVUploadAutoJoinAutoReportAndSample(t *testing.T) {
	f := setup(t)

	// 1. Nạp mẫu 2 bảng liên kết (orders + customers) -> tự ghép và tự chạy báo cáo
	sampleRes := call(t, f.client, "POST", f.url+"/api/samples/multi-orders-customers", nil, 201)
	ds := asMap(sampleRes["dataset"])
	rel := asMap(ds["relation"])
	if rel["mode"] != "left_join" || rel["join_key"] != "customer_id" {
		t.Fatalf("Mẫu 2 bảng không tự ghép theo customer_id: %+v", rel)
	}
	if sampleRes["primary_analysis"] == nil {
		t.Fatal("Không tự chạy phân tích chính khi nạp mẫu")
	}
	primary := asMap(sampleRes["primary_analysis"])
	note := awaitNote(t, f, primary["id"].(string))
	if note["status"] != "ready" || note["brief"] == nil {
		t.Fatalf("Không tự sinh Báo cáo điều hành: %+v", note)
	}

	// 2. Upload 2 file CSV liên kết cùng lúc -> tự Left Join + Auto-Report
	var buffer bytes.Buffer
	writer := multipart.NewWriter(&buffer)
	f1, _ := writer.CreateFormFile("files", "don-hang.csv")
	io.WriteString(f1, "order_id,customer_id,amount\nO1,C1,500\nO2,C2,300\nO3,C1,200\n")
	f2, _ := writer.CreateFormFile("files", "khach-hang.csv")
	io.WriteString(f2, "customer_id,segment\nC1,VIP\nC2,Thường\n")
	writer.Close()
	req, _ := http.NewRequest("POST", f.url+"/api/datasets/upload", &buffer)
	req.Header.Set("Content-Type", writer.FormDataContentType())
	resp, err := f.client.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	var up map[string]any
	json.NewDecoder(resp.Body).Decode(&up)
	resp.Body.Close()
	if resp.StatusCode != 201 {
		t.Fatalf("Upload 2 file lỗi: %d %+v", resp.StatusCode, up)
	}
	upRel := asMap(asMap(up["dataset"])["relation"])
	if upRel["mode"] != "left_join" || up["primary_analysis"] == nil {
		t.Fatalf("Upload 2 file không tự join/auto-report: %+v", up)
	}
}

func TestNLToQueryAskAndEcommerce3MonthsSample(t *testing.T) {
	f := setup(t)
	id := importSample(t, f, "ecommerce-3months")
	detail := call(t, f.client, "GET", f.url+"/api/datasets/"+id, nil, 200)
	ds := asMap(detail["dataset"])
	if int(ds["duplicate_rows"].(float64)) != 1 {
		t.Fatalf("Mẫu 3 tháng phải có 1 dòng trùng: %v", ds["duplicate_rows"])
	}
	asked := call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/ask", map[string]string{
		"question": "Tổng doanh thu đơn hoàn tất theo từng tháng?",
	}, 201)
	analysis := asMap(asked["analysis"])
	result := asMap(analysis["result"])
	groups := result["groups"].([]any)
	if len(groups) != 3 {
		t.Fatalf("Kỳ vọng 3 nhóm tháng (2026-09, 2026-10, 2026-11), nhận %d", len(groups))
	}
	plan := asMap(asked["plan"])
	if plan["explanation"] == "" {
		t.Fatal("Thiếu lời giải thích query")
	}
}

func TestRejectOrExcludeAndFormulaProtection(t *testing.T) {
	f := setup(t)
	id := importSample(t, f, "data-quality")
	query := domain.Query{Metric: "sum", ValueColumn: "amount", GroupBy: "channel", InvalidPolicy: "reject"}
	call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/analyses", query, 422)
	a := asMap(calculate(t, f, id, "exclude")["analysis"])
	result := asMap(a["result"])
	if result["used_rows"] != float64(5) || result["missing_rows"] != float64(1) || result["invalid_rows"] != float64(2) || asMap(result["overall"])["display"] != "150.15" {
		t.Fatal("Loại ô lỗi sai", result)
	}
	channel := asMap(call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/analyses", domain.Query{Metric: "sum", ValueColumn: "amount", GroupBy: "channel", InvalidPolicy: "exclude"}, 201)["analysis"])
	response, err := f.client.Get(f.url + "/api/analyses/" + channel["id"].(string) + "/export?format=csv")
	if err != nil {
		t.Fatal(err)
	}
	raw, _ := io.ReadAll(response.Body)
	response.Body.Close()
	if !strings.Contains(string(raw), "'=SUM(A1:A2)") {
		t.Fatal("CSV export không bảo vệ formula")
	}
}

func TestUploadStrictJSONOriginAndCascade(t *testing.T) {
	f := setup(t)
	var buffer bytes.Buffer
	writer := multipart.NewWriter(&buffer)
	writer.WriteField("title", "CSV từ upload")
	writer.WriteField("delimiter", "comma")
	writer.WriteField("auto_report", "false")
	file, _ := writer.CreateFormFile("file", "test.csv")
	io.WriteString(file, "category,amount\nA,0.1\nB,0.2\n")
	writer.Close()
	req, _ := http.NewRequest("POST", f.url+"/api/datasets/upload", &buffer)
	req.Header.Set("Content-Type", writer.FormDataContentType())
	response, err := f.client.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	var uploaded map[string]any
	json.NewDecoder(response.Body).Decode(&uploaded)
	response.Body.Close()
	if response.StatusCode != 201 {
		t.Fatal(uploaded)
	}
	id := asMap(uploaded["dataset"])["id"].(string)
	call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/analyses", map[string]any{"metric": "count", "invalid_policy": "reject", "sql": "DROP TABLE datasets"}, 422)
	req, _ = http.NewRequest("POST", f.url+"/api/samples/sales", nil)
	req.Header.Set("Origin", "https://example.com")
	response, err = f.client.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	response.Body.Close()
	if response.StatusCode != 403 {
		t.Fatal("Origin không bị chặn")
	}
	a := asMap(calculate(t, f, id, "reject")["analysis"])
	analysisID := a["id"].(string)
	call(t, f.client, "POST", f.url+"/api/analyses/"+analysisID+"/notes", map[string]string{"request_id": domain.ID(), "provider": "template"}, 202)
	awaitNote(t, f, analysisID)
	call(t, f.client, "DELETE", f.url+"/api/datasets/"+id, nil, 204)
	for _, table := range []string{"datasets", "analyses", "notes"} {
		var count int
		if err = f.store.DB.QueryRow("SELECT count(*) FROM " + table).Scan(&count); err != nil {
			t.Fatal(err)
		}
		if count != 0 {
			t.Fatal("Cascade không đầy đủ", table)
		}
	}
}

func TestSpreadsheetFormulaMitigation(t *testing.T) {
	for _, value := range []string{"=1+1", " +CMD", "-1+1", "@SUM(A1)", "\t=1", "\n@A"} {
		if !strings.HasPrefix(SafeCell(value), "'") {
			t.Fatal("Không bảo vệ ô", value)
		}
	}
	if SafeCell("Sách") != "Sách" {
		t.Fatal("Đổi nhãn an toàn")
	}
}

func TestEnrichFreeTextColumnWithCacheAndDocxTotalRow(t *testing.T) {
	f := setup(t)
	id := importSample(t, f, "support-feedback")
	detail := call(t, f.client, "GET", f.url+"/api/datasets/"+id, nil, 200)
	cols := asMap(detail["dataset"])["columns"].([]any)
	foundFreeText := false
	for _, raw := range cols {
		col := asMap(raw)
		if col["name"] == "customer_note" && col["free_text"] == true {
			foundFreeText = true
		}
	}
	if !foundFreeText {
		t.Fatalf("Không tự phát hiện cột văn bản tự do customer_note: %+v", cols)
	}

	// Lần 1: gọi AI phân loại -> bỏ qua 3 ô trống/ngắn ("", "-", "không") -> 17 dòng xử lý
	res1 := call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/enrich", map[string]any{
		"column": "customer_note",
	}, 200)
	meta1 := asMap(res1["enrichment"])
	if meta1["target_column"] != "customer_note_ai_group" || int(meta1["skipped_empty"].(float64)) != 3 || int(meta1["processed"].(float64)) != 17 {
		t.Fatalf("Kết quả phân loại lần 1 sai: %+v", meta1)
	}
	if res1["analysis"] == nil {
		t.Fatal("Không tự chạy thống kê Go trên cột phân loại mới")
	}
	analysisID := asMap(res1["analysis"])["id"].(string)

	// Kiểm tra file Word .docx có dòng Tổng cộng và 100,0%
	docxRes, err := f.client.Get(f.url + "/api/analyses/" + analysisID + "/export?format=docx")
	if err != nil || docxRes.StatusCode != 200 {
		t.Fatalf("Export docx lỗi: %v", err)
	}
	docxBytes, _ := io.ReadAll(docxRes.Body)
	docxRes.Body.Close()
	zr, err := zip.NewReader(bytes.NewReader(docxBytes), int64(len(docxBytes)))
	if err != nil {
		t.Fatal(err)
	}
	hasTotal := false
	for _, zf := range zr.File {
		if zf.Name == "word/document.xml" {
			rc, _ := zf.Open()
			raw, _ := io.ReadAll(rc)
			rc.Close()
			if strings.Contains(string(raw), "Tổng cộng") && strings.Contains(string(raw), "100,0%") {
				hasTotal = true
			}
		}
	}
	if !hasTotal {
		t.Fatal("File Word .docx thiếu dòng Tổng cộng hoặc 100,0%")
	}

	// Lần 2: chạy lại cùng cột -> toàn bộ văn bản duy nhất phải trúng SQLite cache
	res2 := call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/enrich", map[string]any{
		"column": "customer_note",
	}, 200)
	meta2 := asMap(res2["enrichment"])
	if int(meta2["cache_hits"].(float64)) == 0 {
		t.Fatalf("Chạy lại không dùng SQLite cache: %+v", meta2)
	}
}
