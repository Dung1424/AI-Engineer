// Package provider tích hợp Cloudflare Workers AI cho NL-to-Query và Báo cáo điều hành có dẫn nguồn.
// AI không bao giờ tự tính số liệu hay sinh SQL; mọi số liệu đều do Go kiểm định và tính bằng math/big.Rat.
package provider

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"regexp"
	"strings"
	"time"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

const DefaultCloudflareModel = "@cf/meta/llama-3.1-8b-instruct-fast"

type Status struct {
	Ready    bool   `json:"ready"`
	Provider string `json:"provider"`
	Model    string `json:"model"`
	Message  string `json:"message"`
}

type AI interface {
	Status(context.Context) Status
	PlanQuery(ctx context.Context, dataset domain.Dataset, question string) (domain.NLQueryResponse, error)
	WriteBrief(ctx context.Context, analysis domain.Analysis) (*domain.ExecutiveBrief, string, string, error)
	ClassifyTexts(ctx context.Context, columnName string, items []domain.TextItem, hintCategories []string) (map[string]string, []string, string, error)
}

type Cloudflare struct {
	AccountID string
	APIToken  string
	Model     string
	BaseURL   string
	Client    *http.Client
}

func NewCloudflare(accountID, apiToken, model string) *Cloudflare {
	m := strings.TrimSpace(model)
	if m == "" {
		m = DefaultCloudflareModel
	}
	return &Cloudflare{
		AccountID: strings.TrimSpace(accountID),
		APIToken:  strings.TrimSpace(apiToken),
		Model:     m,
		BaseURL:   "https://api.cloudflare.com/client/v4",
		Client: &http.Client{
			Timeout: 60 * time.Second,
		},
	}
}

func (c *Cloudflare) Status(_ context.Context) Status {
	ready := c.AccountID != "" && c.APIToken != ""
	msg := fmt.Sprintf("Sẵn sàng (%s)", c.Model)
	if !ready {
		msg = "Chưa cấu hình REPORT_CLOUDFLARE_ACCOUNT_ID / REPORT_CLOUDFLARE_API_TOKEN trong backend/.env."
	}
	return Status{
		Ready:    ready,
		Provider: "cloudflare",
		Model:    c.Model,
		Message:  msg,
	}
}

var jsonFenceRe = regexp.MustCompile("(?s)```(?:json)?\\s*(\\{.*\\})\\s*```")

func extractJSONBlock(text string) string {
	raw := strings.TrimSpace(text)
	if m := jsonFenceRe.FindStringSubmatch(raw); len(m) == 2 {
		return strings.TrimSpace(m[1])
	}
	start := strings.Index(raw, "{")
	end := strings.LastIndex(raw, "}")
	if start >= 0 && end > start {
		return strings.TrimSpace(raw[start : end+1])
	}
	return raw
}

func (c *Cloudflare) callLLM(ctx context.Context, systemPrompt, userPrompt string, maxTokens int) (string, error) {
	if c.AccountID == "" || c.APIToken == "" {
		return "", domain.Fail("cloudflare_unavailable", "Chưa cấu hình Cloudflare AI token trong backend/.env.", 503)
	}
	endpoint := fmt.Sprintf("%s/accounts/%s/ai/run/%s", strings.TrimRight(c.BaseURL, "/"), c.AccountID, c.Model)
	payload, err := json.Marshal(map[string]any{
		"messages": []map[string]string{
			{"role": "system", "content": systemPrompt},
			{"role": "user", "content": userPrompt},
		},
		"temperature": 0.1,
		"max_tokens":  maxTokens,
	})
	if err != nil {
		return "", err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, endpoint, bytes.NewReader(payload))
	if err != nil {
		return "", err
	}
	req.Header.Set("Authorization", "Bearer "+c.APIToken)
	req.Header.Set("Content-Type", "application/json")

	resp, err := c.Client.Do(req)
	if err != nil {
		return "", domain.Fail("cloudflare_failed", "Không kết nối được Cloudflare AI hoặc quá thời gian; số liệu đã tính vẫn giữ nguyên.", 502)
	}
	defer resp.Body.Close()
	if resp.StatusCode != 200 {
		return "", domain.Fail("cloudflare_failed", fmt.Sprintf("Cloudflare AI trả mã %d; hãy thử lại sau giây lát.", resp.StatusCode), 502)
	}
	raw, err := io.ReadAll(io.LimitReader(resp.Body, 262144))
	if err != nil {
		return "", domain.Fail("cloudflare_failed", "Không đọc được phản hồi từ Cloudflare AI.", 502)
	}
	var envelope struct {
		Result json.RawMessage `json:"result"`
	}
	content := raw
	if json.Unmarshal(raw, &envelope) == nil && len(envelope.Result) > 0 {
		content = envelope.Result
	}
	var direct struct {
		Response json.RawMessage `json:"response"`
		Choices  []struct {
			Message struct {
				Content string `json:"content"`
			} `json:"message"`
		} `json:"choices"`
	}
	if json.Unmarshal(content, &direct) == nil {
		if len(direct.Response) > 0 && string(direct.Response) != "null" {
			var asStr string
			if json.Unmarshal(direct.Response, &asStr) == nil {
				if strings.TrimSpace(asStr) != "" {
					return asStr, nil
				}
			} else if trimmed := strings.TrimSpace(string(direct.Response)); trimmed != "" {
				// Cloudflare Workers AI đôi khi tự parse phản hồi JSON thành object thay vì chuỗi.
				return trimmed, nil
			}
		}
		if len(direct.Choices) > 0 && strings.TrimSpace(direct.Choices[0].Message.Content) != "" {
			return direct.Choices[0].Message.Content, nil
		}
	}
	var plain string
	if json.Unmarshal(content, &plain) == nil && strings.TrimSpace(plain) != "" {
		return plain, nil
	}
	return "", domain.Fail("invalid_output", "Phản hồi Cloudflare AI không chứa nội dung văn bản hợp lệ.", 502)
}

// PlanQuery dịch câu hỏi tiếng Việt/Anh thành Query JSON có cấu trúc; không bao giờ gửi dữ liệu thô CSV.
func (c *Cloudflare) PlanQuery(ctx context.Context, dataset domain.Dataset, question string) (domain.NLQueryResponse, error) {
	question = strings.TrimSpace(question)
	if len([]rune(question)) < 3 || len([]rune(question)) > 400 {
		return domain.NLQueryResponse{}, domain.Fail("invalid_question", "Câu hỏi cần từ 3 đến 400 ký tự.", 422)
	}
	type schemaCol struct {
		Name         string   `json:"name"`
		Kind         string   `json:"kind"`
		Missing      int      `json:"missing"`
		Numbers      int      `json:"numbers"`
		NonNumeric   int      `json:"non_numeric"`
		Dates        int      `json:"dates"`
		SampleValues []string `json:"sample_values,omitempty"`
	}
	cols := make([]schemaCol, 0, len(dataset.Columns))
	for _, col := range dataset.Columns {
		cols = append(cols, schemaCol{
			Name:         col.Name,
			Kind:         col.Kind,
			Missing:      col.Missing,
			Numbers:      col.Numbers,
			NonNumeric:   col.NonNumeric,
			Dates:        col.Dates,
			SampleValues: col.SampleValues,
		})
	}
	schemaJSON, _ := json.Marshal(map[string]any{
		"dataset_title": dataset.Title,
		"row_count":     dataset.RowCount,
		"columns":       cols,
	})
	systemPrompt := `Bạn là trợ lý chuyển câu hỏi tiếng Việt thành cấu hình truy vấn JSON cho công cụ phân tích CSV.
CHỈ trả về MỘT đối tượng JSON hợp lệ, KHÔNG thêm giải thích ngoài JSON, KHÔNG viết SQL.
Quy tắc bắt buộc:
1. "metric": chỉ chọn một trong "sum", "count", "mean", "min", "max".
2. "value_column": nếu metric là "count" thì bắt buộc để chuỗi rỗng ""; nếu là sum/mean/min/max thì chọn chính xác tên một cột số trong schema.
3. "group_by": tên chính xác một cột để nhóm, hoặc "" nếu tính toàn bảng.
4. "group_by_period": đặt là "month" NẾU câu hỏi yêu cầu theo từng tháng trên một cột kind="date"; ngược lại đặt "".
5. "invalid_policy": nếu value_column có missing > 0 hoặc non_numeric > 0 thì đặt "exclude", ngược lại đặt "reject".
6. "filters": mảng tối đa 3 điều kiện AND, mỗi phần tử {"column": "<tên cột>", "operator": "eq|contains|gte|lte", "value": "<chuỗi>"}.
   - Dùng đúng giá trị thực tế trong sample_values (ví dụ status="completed" thay vì "đã hoàn tất").
   - Với toán tử số gte/lte, value chỉ là số dùng dấu chấm thập phân (không dấu phẩy, không ký hiệu tiền).
   - Với cột kind="date", gte/lte dùng định dạng YYYY-MM-DD.
7. "explanation": 1 câu tiếng Việt ngắn gọn giải thích truy vấn sẽ tính gì.

Mẫu JSON đầu ra:
{
  "explanation": "Tính tổng cột amount của các đơn completed, nhóm theo category.",
  "query": {
    "metric": "sum",
    "value_column": "amount",
    "group_by": "category",
    "group_by_period": "",
    "invalid_policy": "reject",
    "filters": [{"column": "status", "operator": "eq", "value": "completed"}]
  }
}`
	userPrompt := fmt.Sprintf("Schema bảng CSV:\n%s\n\nCâu hỏi của người dùng:\n%s", string(schemaJSON), question)

	var parsed struct {
		Explanation string       `json:"explanation"`
		Query       domain.Query `json:"query"`
	}
	var lastErr error
	for attempt := 0; attempt < 2; attempt++ {
		text, err := c.callLLM(ctx, systemPrompt, userPrompt, 700)
		if err != nil {
			return domain.NLQueryResponse{}, err
		}
		block := extractJSONBlock(text)
		if err = json.Unmarshal([]byte(block), &parsed); err == nil && parsed.Query.Metric != "" {
			lastErr = nil
			break
		}
		lastErr = domain.Fail("invalid_output", "AI chưa dịch được câu hỏi sang cấu hình hợp lệ; hãy diễn đạt cụ thể hơn hoặc chọn trực tiếp trên form.", 502)
	}
	if lastErr != nil {
		return domain.NLQueryResponse{}, lastErr
	}
	// Chuẩn hóa nhẹ các trường để đảm bảo khớp quy ước Go.
	q := parsed.Query
	q.Metric = strings.ToLower(strings.TrimSpace(q.Metric))
	q.ValueColumn = strings.TrimSpace(q.ValueColumn)
	q.GroupBy = strings.TrimSpace(q.GroupBy)
	q.GroupByPeriod = strings.ToLower(strings.TrimSpace(q.GroupByPeriod))
	if q.GroupByPeriod != "month" {
		q.GroupByPeriod = ""
	}
	if q.Metric == "count" {
		q.ValueColumn = ""
	}
	if q.InvalidPolicy != "exclude" && q.InvalidPolicy != "reject" {
		q.InvalidPolicy = "reject"
	}
	if q.Filters == nil {
		q.Filters = []domain.Filter{}
	}
	if len(q.Filters) > 3 {
		q.Filters = q.Filters[:3]
	}
	for i := range q.Filters {
		q.Filters[i].Column = strings.TrimSpace(q.Filters[i].Column)
		q.Filters[i].Operator = strings.ToLower(strings.TrimSpace(q.Filters[i].Operator))
		q.Filters[i].Value = strings.TrimSpace(q.Filters[i].Value)
	}
	explanation := strings.TrimSpace(parsed.Explanation)
	if explanation == "" {
		explanation = "Đã chuyển câu hỏi thành cấu hình phân tích để Go tính chính xác."
	}
	return domain.NLQueryResponse{
		Question:    question,
		Explanation: explanation,
		Query:       q,
		Model:       c.Model,
	}, nil
}

// WriteBrief sinh Báo cáo điều hành tiếng Việt có gắn mã fact_id đã được Go tính toán chính xác.
func (c *Cloudflare) WriteBrief(ctx context.Context, analysis domain.Analysis) (*domain.ExecutiveBrief, string, string, error) {
	inputPayload, _ := json.Marshal(map[string]any{
		"query":         analysis.Query,
		"total_rows":    analysis.Result.TotalRows,
		"used_rows":     analysis.Result.UsedRows,
		"filtered_rows": analysis.Result.FilteredRows,
		"missing_rows":  analysis.Result.MissingRows,
		"invalid_rows":  analysis.Result.InvalidRows,
		"overall":       analysis.Result.Overall.Display,
		"facts":         analysis.Result.Facts,
		"warnings":      analysis.Result.Warnings,
	})
	systemPrompt := `Bạn là chuyên viên phân tích dữ liệu cao cấp viết Báo cáo điều hành gửi ban lãnh đạo bằng tiếng Việt chuẩn mực, súc tích.
CHỈ trả về MỘT đối tượng JSON hợp lệ, KHÔNG thêm chữ bên ngoài JSON.
Nguyên tắc bắt buộc:
1. Chỉ dùng con số có sẵn trong danh sách "facts"; TUYỆT ĐỐI không tự tính toán lại hoặc bịa thêm số mới. Giữ nguyên cách định dạng dấu chấm hàng nghìn và dấu phẩy thập phân (ví dụ: 101.550.000 và 77,9%).
2. Văn phong báo cáo quản trị tự nhiên, gãy gọn; KHÔNG lặp các cụm từ kỹ thuật kiểu "dòng nguồn", "fact_id" hay viết dính số không dấu chấm.
3. "summary": 2-3 câu tóm tắt bức tranh tổng thể (quy mô dữ liệu, tổng giá trị và nhóm dẫn đầu nổi bật nhất).
4. "highlights": 2 đến 4 nhận định trọng tâm, mỗi nhận định BẮT BUỘC gắn đúng một "fact_id" tồn tại trong mảng "facts" (không lặp fact_id) và diễn đạt rõ ràng, mạch lạc.
5. "cautions": tối đa 2 lưu ý ngắn gọn, thực tế về chất lượng dữ liệu nếu có dòng trùng, giá trị ngoại lai hoặc ô thiếu (nếu dữ liệu sạch có thể trả mảng rỗng []).

Mẫu JSON đầu ra:
{
  "summary": "Tổng giá trị toàn bộ dữ liệu đạt 101.550.000 trên 48 giao dịch hợp lệ. Nhóm Khóa học dẫn đầu tuyệt đối với tỷ trọng 77,9%, bỏ xa các nhóm còn lại.",
  "highlights": [
    {"fact_id": "overall", "text": "Tổng giá trị ghi nhận đạt 101.550.000 trên toàn bộ 48 bản ghi hợp lệ."},
    {"fact_id": "group-g001", "text": "Khóa học là nhóm đóng góp lớn nhất với 79.100.000 (chiếm 77,9% tổng giá trị từ 24 giao dịch)."}
  ],
  "cautions": ["Phát hiện 1 bản ghi trùng lặp và 2 giá trị ngoại lai cần rà soát trước khi chốt số liệu cuối kỳ."]
}`

	var brief domain.ExecutiveBrief
	var lastErr error
	for attempt := 0; attempt < 2; attempt++ {
		text, err := c.callLLM(ctx, systemPrompt, string(inputPayload), 1200)
		if err != nil {
			return nil, "", "", err
		}
		block := extractJSONBlock(text)
		if err = json.Unmarshal([]byte(block), &brief); err != nil {
			lastErr = domain.Fail("invalid_output", "Cloudflare AI trả JSON báo cáo chưa hợp lệ.", 502)
			continue
		}
		brief.Summary = strings.TrimSpace(brief.Summary)
		cleanedHighlights := make([]domain.BriefHighlight, 0, len(brief.Highlights))
		seen := map[string]bool{}
		known := map[string]bool{}
		for _, f := range analysis.Result.Facts {
			known[f.ID] = true
		}
		for _, h := range brief.Highlights {
			id := strings.TrimSpace(h.FactID)
			txt := strings.TrimSpace(h.Text)
			if !known[id] || seen[id] || len([]rune(txt)) < 5 {
				continue
			}
			seen[id] = true
			if len([]rune(txt)) > 360 {
				txt = string([]rune(txt)[:360])
			}
			cleanedHighlights = append(cleanedHighlights, domain.BriefHighlight{FactID: id, Text: txt})
			if len(cleanedHighlights) >= 4 {
				break
			}
		}
		brief.Highlights = cleanedHighlights
		cleanedCautions := make([]string, 0, len(brief.Cautions))
		for _, cItem := range brief.Cautions {
			cText := strings.TrimSpace(cItem)
			if cText != "" {
				cleanedCautions = append(cleanedCautions, cText)
			}
			if len(cleanedCautions) >= 3 {
				break
			}
		}
		brief.Cautions = cleanedCautions
		if err = domain.CheckBrief(&brief, analysis.Result.Facts); err != nil {
			lastErr = err
			continue
		}
		return &brief, "cloudflare:" + c.Model, "executive-brief-v1:" + c.Model, nil
	}
	return nil, "", "", lastErr
}

// ClassifyTexts phân loại một lô văn bản tự do ngắn thành 3-7 nhóm tiếng Việt ngắn gọn nhất quán để Go thống kê.
func (c *Cloudflare) ClassifyTexts(ctx context.Context, columnName string, items []domain.TextItem, hintCategories []string) (map[string]string, []string, string, error) {
	if len(items) == 0 {
		return map[string]string{}, hintCategories, c.Model, nil
	}
	hintRule := "Tự đề xuất từ 3 đến 7 tên nhóm tiếng Việt ngắn gọn (2-5 từ, rõ nghiệp vụ, không quá vụn) và dùng đúng các tên nhóm đó."
	if len(hintCategories) > 0 {
		hintRule = fmt.Sprintf("Ưu tiên gán vào danh sách nhóm đã cố định sau: %v (chỉ dùng thêm \"Khác\" nếu thực sự không phù hợp).", hintCategories)
	}
	systemPrompt := `Bạn là chuyên gia làm sạch và chuẩn hóa dữ liệu bảng (Data Enrichment) bằng tiếng Việt.
Nhiệm vụ: đọc danh sách các đoạn văn bản tự do từ một cột dữ liệu và phân loại mỗi đoạn vào ĐÚNG MỘT nhóm ngắn gọn để hệ thống Go tổng hợp tỷ lệ %.
CHỈ trả về MỘT đối tượng JSON hợp lệ, KHÔNG thêm giải thích ngoài JSON.
Quy tắc bắt buộc:
1. ` + hintRule + `
2. "categories": mảng các tên nhóm tiếng Việt ngắn gọn, viết hoa chữ cái đầu (ví dụ: "Giao hàng chậm", "Lỗi thanh toán", "Sản phẩm lỗi", "Hài lòng", "Khác").
3. "assignments": đối tượng ánh xạ chính xác từng "id" đầu vào sang 1 tên nhóm trong "categories". Bắt buộc có đủ mọi id đầu vào.
4. Không bịa nội dung, không gộp nhiều nhãn bằng dấu phẩy.

Mẫu JSON đầu ra:
{
  "categories": ["Giao hàng chậm", "Sản phẩm lỗi", "Đổi ý", "Khác"],
  "assignments": {
    "0": "Giao hàng chậm",
    "1": "Sản phẩm lỗi"
  }
}`
	payload, _ := json.Marshal(map[string]any{
		"column": columnName,
		"items":  items,
	})

	var parsed struct {
		Categories  []string          `json:"categories"`
		Assignments map[string]string `json:"assignments"`
	}
	var lastErr error
	for attempt := 0; attempt < 2; attempt++ {
		text, err := c.callLLM(ctx, systemPrompt, string(payload), 1400)
		if err != nil {
			return nil, nil, "", err
		}
		block := extractJSONBlock(text)
		if err = json.Unmarshal([]byte(block), &parsed); err == nil && len(parsed.Assignments) > 0 {
			lastErr = nil
			break
		}
		lastErr = domain.Fail("invalid_output", "Cloudflare AI trả JSON phân loại văn bản chưa hợp lệ.", 502)
	}
	if lastErr != nil {
		return nil, nil, "", lastErr
	}

	catSet := map[string]bool{}
	categories := make([]string, 0, len(parsed.Categories))
	addCat := func(raw string) string {
		clean := strings.TrimSpace(domain.NormalizeNFC(raw))
		if clean == "" {
			clean = "Khác"
		}
		runes := []rune(clean)
		if len(runes) > 48 {
			clean = string(runes[:48])
		}
		if !catSet[clean] {
			catSet[clean] = true
			categories = append(categories, clean)
		}
		return clean
	}
	for _, cat := range parsed.Categories {
		addCat(cat)
	}
	result := make(map[string]string, len(items))
	for _, it := range items {
		label := addCat(parsed.Assignments[it.ID])
		result[it.ID] = label
	}
	return result, categories, c.Model, nil
}
