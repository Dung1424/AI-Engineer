package httpapi

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"mime/multipart"
	"net/http"
	"net/http/cookiejar"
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

type offline struct{}

func (offline) Status(context.Context) provider.Status { return provider.Status{Model: "test"} }
func (offline) Select(context.Context, []domain.Fact) ([]string, string, string, error) {
	panic("Không được gọi model thật trong test này")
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
	worker, err := service.NewWorker(store, offline{})
	if err != nil {
		t.Fatal(err)
	}
	server := httptest.NewServer((&Server{Workspace: &service.Workspace{Store: store, Worker: worker}, Origins: map[string]bool{"http://localhost:5182": true}}).Handler())
	jar, _ := cookiejar.New(nil)
	f := &fixture{server.URL, &http.Client{Jar: jar}, store, worker}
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
	return asMap(call(t, f.client, "POST", f.url+"/api/samples/"+name, nil, 201)["dataset"])["id"].(string)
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
func TestImportAnalyzeEvidenceNotesReviewAndSnapshot(t *testing.T) {
	f := setup(t)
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
	evidence := call(t, f.client, "GET", f.url+"/api/analyses/"+analysisID+"/evidence?scope=group&group_id="+group["id"].(string), nil, 200)
	if int(evidence["total"].(float64)) != len(group["records"].([]any)) {
		t.Fatal("Dòng nguồn nhóm sai")
	}
	key := domain.ID()
	command := map[string]string{"request_id": key, "provider": "template"}
	ack := call(t, f.client, "POST", f.url+"/api/analyses/"+analysisID+"/notes", command, 202)
	note := awaitNote(t, f, analysisID)
	if note["status"] != "ready" || len(note["selected_fact_ids"].([]any)) == 0 {
		t.Fatal("Template không có fact")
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
	second := call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/analyses", domain.Query{Metric: "count", GroupBy: "channel", InvalidPolicy: "reject"}, 201)
	if asMap(second["analysis"])["id"] == analysisID {
		t.Fatal("Query khác bị ghép snapshot")
	}
	old := call(t, f.client, "GET", f.url+"/api/analyses/"+analysisID, nil, 200)
	if asMap(asMap(old["analysis"])["query"])["metric"] != "sum" {
		t.Fatal("Báo cáo cũ bị đổi")
	}
}
func TestRejectOrExcludeAndOwnerScope(t *testing.T) {
	f := setup(t)
	id := importSample(t, f, "data-quality")
	query := domain.Query{Metric: "sum", ValueColumn: "amount", GroupBy: "channel", InvalidPolicy: "reject"}
	call(t, f.client, "POST", f.url+"/api/datasets/"+id+"/analyses", query, 422)
	a := asMap(calculate(t, f, id, "exclude")["analysis"])
	analysisID := a["id"].(string)
	result := asMap(a["result"])
	if result["used_rows"] != float64(5) || result["missing_rows"] != float64(1) || result["invalid_rows"] != float64(2) || asMap(result["overall"])["display"] != "150.15" {
		t.Fatal("Loại ô lỗi sai", result)
	}
	call(t, f.client, "POST", f.url+"/api/analyses/"+analysisID+"/notes", map[string]string{"request_id": domain.ID(), "provider": "template"}, 202)
	note := awaitNote(t, f, analysisID)
	stranger := &http.Client{}
	paths := []string{"/api/datasets/" + id, "/api/analyses/" + analysisID, "/api/analyses/" + analysisID + "/evidence", "/api/analyses/" + analysisID + "/export?format=json", "/api/analyses/" + analysisID + "/export?format=csv"}
	for _, path := range paths {
		call(t, stranger, "GET", f.url+path, nil, 404)
	}
	call(t, stranger, "POST", f.url+"/api/datasets/"+id+"/analyses", query, 404)
	call(t, stranger, "POST", f.url+"/api/analyses/"+analysisID+"/notes", map[string]string{"request_id": domain.ID(), "provider": "template"}, 404)
	call(t, stranger, "PUT", f.url+"/api/notes/"+note["id"].(string)+"/review", map[string]any{"revision": 0, "status": "reviewed", "note": "Kiểm tra dữ liệu."}, 404)
	call(t, stranger, "DELETE", f.url+"/api/datasets/"+id, nil, 404)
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
