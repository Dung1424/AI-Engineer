package provider

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

func TestCloudflareStatusAndPlanQuery(t *testing.T) {
	offline := NewCloudflare("", "", "")
	if offline.Status(context.Background()).Ready {
		t.Fatal("Không được báo sẵn sàng khi thiếu token")
	}

	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Header.Get("Authorization") != "Bearer tok-demo" {
			t.Fatalf("Thiếu Bearer token: %s", r.Header.Get("Authorization"))
		}
		if !strings.Contains(r.URL.Path, "/accounts/acc-demo/ai/run/"+DefaultCloudflareModel) {
			t.Fatalf("Sai endpoint Cloudflare: %s", r.URL.Path)
		}
		json.NewEncoder(w).Encode(map[string]any{
			"success": true,
			"result": map[string]any{
				"response": "```json\n{\"explanation\":\"Tổng amount các đơn completed theo tháng.\",\"query\":{\"metric\":\"sum\",\"value_column\":\"amount\",\"group_by\":\"date\",\"group_by_period\":\"month\",\"invalid_policy\":\"reject\",\"filters\":[{\"column\":\"status\",\"operator\":\"eq\",\"value\":\"completed\"}]}}\n```",
			},
		})
	}))
	defer server.Close()

	client := NewCloudflare("acc-demo", "tok-demo", "")
	client.BaseURL = server.URL
	if !client.Status(context.Background()).Ready {
		t.Fatal("Phải báo sẵn sàng khi đủ credentials")
	}
	dataset := domain.Dataset{
		Title:    "Bán hàng",
		RowCount: 10,
		Columns: []domain.Column{
			{Name: "date", Kind: "date", Dates: 10},
			{Name: "amount", Kind: "number", Numbers: 10},
			{Name: "status", Kind: "text", SampleValues: []string{"completed", "cancelled"}},
		},
	}
	plan, err := client.PlanQuery(context.Background(), dataset, "Doanh thu đơn hoàn tất theo từng tháng?")
	if err != nil {
		t.Fatal(err)
	}
	if plan.Query.Metric != "sum" || plan.Query.GroupByPeriod != "month" || len(plan.Query.Filters) != 1 {
		t.Fatalf("Query dịch sai: %+v", plan)
	}
}

func TestCloudflareWriteBriefGroundedAndDropsFakeFactID(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		json.NewEncoder(w).Encode(map[string]any{
			"success": true,
			"result": map[string]any{
				"response": `{"summary":"Tổng doanh thu đạt 3.730.000 từ 24 đơn hàng, dẫn đầu là Khóa học.","highlights":[{"fact_id":"overall","text":"Tổng toàn bộ đạt 3.730.000 trên 24 dòng hợp lệ."},{"fact_id":"invented_fact","text":"Bịa mã phải bị lọc bỏ."},{"fact_id":"group-g001","text":"Nhóm Khóa học dẫn đầu với 2.390.000."}],"cautions":["Số liệu chưa bao gồm thuế VAT."]}`,
			},
		})
	}))
	defer server.Close()

	client := NewCloudflare("acc-demo", "tok-demo", "")
	client.BaseURL = server.URL
	analysis := domain.Analysis{
		Result: domain.Result{
			TotalRows: 24,
			UsedRows:  24,
			Overall:   domain.Value{Display: "3730000"},
			Facts: []domain.Fact{
				{ID: "coverage", Text: "Dùng 24/24 dòng nguồn."},
				{ID: "overall", Text: "Tổng trên toàn bộ dòng được dùng: 3730000."},
				{ID: "group-g001", GroupID: "g001", Text: "Nhóm Khóa học có tổng = 2390000."},
			},
		},
	}
	brief, engine, _, err := client.WriteBrief(context.Background(), analysis)
	if err != nil {
		t.Fatal(err)
	}
	if !strings.HasPrefix(engine, "cloudflare:") || len(brief.Highlights) != 2 {
		t.Fatalf("Brief không lọc đúng fact_id: %+v", brief)
	}
	if brief.Highlights[0].FactID != "overall" || brief.Highlights[1].FactID != "group-g001" {
		t.Fatalf("Thứ tự highlight sai: %+v", brief.Highlights)
	}
}

func TestCloudflareAcceptsObjectTypedResponsePayload(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		json.NewEncoder(w).Encode(map[string]any{
			"success": true,
			"result": map[string]any{
				"response": map[string]any{
					"explanation": "Tính tổng doanh thu theo danh mục.",
					"query": map[string]any{
						"metric":         "sum",
						"value_column":   "amount",
						"group_by":       "category",
						"invalid_policy": "reject",
						"filters":        []any{},
					},
				},
			},
		})
	}))
	defer server.Close()

	client := NewCloudflare("acc-demo", "tok-demo", "")
	client.BaseURL = server.URL
	dataset := domain.Dataset{
		Title:    "Bán hàng",
		RowCount: 5,
		Columns: []domain.Column{
			{Name: "category", Kind: "text"},
			{Name: "amount", Kind: "number", Numbers: 5},
		},
	}
	plan, err := client.PlanQuery(context.Background(), dataset, "Tổng doanh thu theo danh mục?")
	if err != nil {
		t.Fatal(err)
	}
	if plan.Query.Metric != "sum" || plan.Query.GroupBy != "category" {
		t.Fatalf("Không đọc được result.response dạng object: %+v", plan)
	}
}
