package service

import (
	"context"
	"fmt"
	"sort"
	"strconv"
	"strings"

	"github.com/ai-engineer/csv-reporting/internal/analytics"
	"github.com/ai-engineer/csv-reporting/internal/domain"
	"github.com/ai-engineer/csv-reporting/internal/ingest"
	"github.com/ai-engineer/csv-reporting/internal/repository"
)

type Workspace struct {
	Store  *repository.Store
	Worker *Worker
}

func (s *Workspace) Import(ctx context.Context, owner, title, delimiter string, data []byte) (domain.Dataset, bool, error) {
	dataset, err := ingest.Parse(data, title, delimiter)
	if err != nil {
		return dataset, false, err
	}
	return s.Store.PutDataset(ctx, owner, dataset)
}

// ImportFiles đọc 1 hoặc nhiều file CSV, tự nhận diện gộp kỳ (Union) / ghép bảng (Left Join) hoặc tách riêng, rồi lưu vào kho.
func (s *Workspace) ImportFiles(ctx context.Context, owner, title, delimiter string, files []ingest.RawFile) ([]domain.Dataset, bool, error) {
	combined, err := ingest.Combine(files, title, delimiter)
	if err != nil {
		return nil, false, err
	}
	stored := make([]domain.Dataset, 0, len(combined))
	allDuplicate := true
	for _, ds := range combined {
		saved, dup, err := s.Store.PutDataset(ctx, owner, ds)
		if err != nil {
			return nil, false, err
		}
		if !dup {
			allDuplicate = false
		}
		stored = append(stored, saved)
	}
	return stored, allDuplicate, nil
}

func (s *Workspace) Analyze(ctx context.Context, owner, id string, query domain.Query) (domain.Analysis, bool, error) {
	dataset, err := s.Store.Dataset(ctx, owner, id)
	if err != nil {
		return domain.Analysis{}, false, err
	}
	query = analytics.Normalize(query)
	result, err := analytics.Analyze(dataset, query)
	if err != nil {
		return domain.Analysis{}, false, err
	}
	analysis := domain.Analysis{ID: domain.ID(), DatasetID: id, DatasetHash: dataset.Hash, CreatedAt: domain.Now(), Query: query, Result: result}
	return s.Store.PutAnalysis(ctx, owner, analysis)
}

// AutoReport tự động chọn cột giá trị chính, chạy tối đa 3 góc nhìn phân tích chuẩn bằng Go
// và tự khởi tạo Báo cáo điều hành (Cloudflare AI nếu sẵn sàng, không thì mẫu xác định).
func (s *Workspace) AutoReport(ctx context.Context, owner, datasetID string) ([]domain.Analysis, *domain.Note, error) {
	dataset, err := s.Store.Dataset(ctx, owner, datasetID)
	if err != nil {
		return nil, nil, err
	}
	queries := buildAutoQueries(dataset)
	analyses := make([]domain.Analysis, 0, len(queries))
	for _, q := range queries {
		a, _, err := s.Analyze(ctx, owner, datasetID, q)
		if err != nil {
			continue
		}
		analyses = append(analyses, a)
	}
	if len(analyses) == 0 {
		// Fallback an toàn luôn chạy được: đếm toàn bộ dòng.
		a, _, err := s.Analyze(ctx, owner, datasetID, domain.Query{Metric: "count", InvalidPolicy: "reject", Filters: []domain.Filter{}})
		if err != nil {
			return nil, nil, err
		}
		analyses = append(analyses, a)
	}
	var autoNote *domain.Note
	if s.Worker != nil {
		primary := analyses[0]
		existing, _ := s.Store.Notes(ctx, owner, primary.ID)
		hasReadyOrActive := false
		for _, n := range existing {
			if n.Status == "ready" || n.Status == "queued" || n.Status == "running" {
				hasReadyOrActive = true
				copied := n
				autoNote = &copied
				break
			}
		}
		if !hasReadyOrActive {
			prov := "template"
			if s.Worker.AI != nil && s.Worker.AI.Status(ctx).Ready {
				prov = "cloudflare"
			}
			if note, _, err := s.Worker.Start(ctx, owner, primary.ID, domain.ID(), prov); err == nil {
				autoNote = &note
			}
		}
	}
	return analyses, autoNote, nil
}

func buildAutoQueries(dataset domain.Dataset) []domain.Query {
	var valCol *domain.Column
	preferredVals := []string{"amount", "revenue", "total", "sales", "price", "value", "cost", "profit", "doanh_thu", "so_tien"}
	for _, pref := range preferredVals {
		for i := range dataset.Columns {
			c := &dataset.Columns[i]
			if strings.EqualFold(c.Name, pref) && c.Numbers > 0 {
				valCol = c
				break
			}
		}
		if valCol != nil {
			break
		}
	}
	if valCol == nil {
		for i := range dataset.Columns {
			c := &dataset.Columns[i]
			low := strings.ToLower(c.Name)
			if c.Numbers > 0 && !strings.HasSuffix(low, "_id") && low != "id" {
				valCol = c
				break
			}
		}
	}

	metric := "count"
	valueColumn := ""
	invalidPolicy := "reject"
	if valCol != nil {
		metric = "sum"
		valueColumn = valCol.Name
		if valCol.Missing > 0 || valCol.NonNumeric > 0 {
			invalidPolicy = "exclude"
		}
	}

	// Tìm các cột phân nhóm tốt (ưu tiên danh mục, phân khúc, khu vực, kênh, nguồn file).
	preferredGroups := []string{"category", "segment", "region", "channel", "product", "status", "_source_file"}
	groupCols := []string{}
	seenGroup := map[string]bool{}
	isGoodGroup := func(c domain.Column) bool {
		if c.Kind != "text" || c.Distinct < 2 || c.Distinct > 30 {
			return false
		}
		low := strings.ToLower(c.Name)
		if strings.HasSuffix(low, "_id") || low == "id" || strings.Contains(low, "name") || strings.Contains(low, "email") || strings.Contains(low, "phone") {
			return false
		}
		return true
	}
	for _, pref := range preferredGroups {
		for _, c := range dataset.Columns {
			if strings.EqualFold(c.Name, pref) && isGoodGroup(c) && !seenGroup[c.Name] {
				groupCols = append(groupCols, c.Name)
				seenGroup[c.Name] = true
			}
		}
	}
	for _, c := range dataset.Columns {
		if isGoodGroup(c) && !seenGroup[c.Name] {
			groupCols = append(groupCols, c.Name)
			seenGroup[c.Name] = true
		}
	}

	var dateCol string
	for _, c := range dataset.Columns {
		if c.Kind == "date" && c.Distinct >= 2 {
			dateCol = c.Name
			break
		}
	}

	queries := []domain.Query{}
	if len(groupCols) > 0 {
		queries = append(queries, domain.Query{
			Metric:        metric,
			ValueColumn:   valueColumn,
			GroupBy:       groupCols[0],
			InvalidPolicy: invalidPolicy,
			Filters:       []domain.Filter{},
		})
	} else {
		queries = append(queries, domain.Query{
			Metric:        metric,
			ValueColumn:   valueColumn,
			InvalidPolicy: invalidPolicy,
			Filters:       []domain.Filter{},
		})
	}
	if dateCol != "" {
		queries = append(queries, domain.Query{
			Metric:        metric,
			ValueColumn:   valueColumn,
			GroupBy:       dateCol,
			GroupByPeriod: "month",
			InvalidPolicy: invalidPolicy,
			Filters:       []domain.Filter{},
		})
	}
	if len(groupCols) > 1 {
		queries = append(queries, domain.Query{
			Metric:        metric,
			ValueColumn:   valueColumn,
			GroupBy:       groupCols[1],
			InvalidPolicy: invalidPolicy,
			Filters:       []domain.Filter{},
		})
	}
	return queries
}

// Ask dùng Cloudflare AI dịch câu hỏi tiếng Việt thành Query JSON, sau đó Go kiểm định và tính chính xác bằng big.Rat.
func (s *Workspace) Ask(ctx context.Context, owner, id, question string) (domain.NLQueryResponse, domain.Analysis, bool, error) {
	dataset, err := s.Store.Dataset(ctx, owner, id)
	if err != nil {
		return domain.NLQueryResponse{}, domain.Analysis{}, false, err
	}
	plan, err := s.Worker.AI.PlanQuery(ctx, dataset, question)
	if err != nil {
		return domain.NLQueryResponse{}, domain.Analysis{}, false, err
	}
	analysis, duplicate, err := s.Analyze(ctx, owner, id, plan.Query)
	if err != nil {
		return plan, domain.Analysis{}, false, err
	}
	return plan, analysis, duplicate, nil
}

const enrichBatchSize = 25

// isEnrichCandidate lọc bỏ ô rỗng/rác quá ngắn để tiết kiệm token trước khi gửi AI (học từ pattern ai_extractor).
func isEnrichCandidate(raw string) bool {
	s := strings.TrimSpace(domain.NormalizeNFC(raw))
	if len([]rune(s)) < 4 {
		return false
	}
	switch strings.ToLower(s) {
	case "-", "--", "n/a", "na", "null", "none", "không", "khong", "không có", "khong co":
		return false
	default:
		return true
	}
}

// EnrichColumn dùng Cloudflare AI phân loại một cột văn bản tự do theo lô (có lọc dòng trống + cache SQLite),
// ghi thành cột chuẩn hóa `<column>_ai_group`, rồi tự động chạy phân tích Go trên cột mới này.
func (s *Workspace) EnrichColumn(ctx context.Context, owner, datasetID, sourceColumn string, hintCategories []string) (domain.Dataset, domain.ColumnEnrichment, *domain.Analysis, error) {
	if s.Worker == nil || s.Worker.AI == nil || !s.Worker.AI.Status(ctx).Ready {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, domain.Fail("cloudflare_unavailable", "Cloudflare AI chưa sẵn sàng để phân loại cột văn bản.", 503)
	}
	dataset, err := s.Store.Dataset(ctx, owner, datasetID)
	if err != nil {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, err
	}
	sourceColumn = strings.TrimSpace(domain.NormalizeNFC(sourceColumn))
	srcIdx := -1
	for i, c := range dataset.Columns {
		if c.Name == sourceColumn {
			srcIdx = i
			break
		}
	}
	if srcIdx < 0 {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, domain.Fail("invalid_column", "Không tìm thấy cột cần phân loại trong bảng dữ liệu.", 422)
	}
	if dataset.Columns[srcIdx].Kind != "text" {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, domain.Fail("invalid_column", "Chỉ hỗ trợ AI phân loại cho cột dạng văn bản.", 422)
	}

	targetColumn := sourceColumn + "_ai_group"
	targetIdx := -1
	for i, c := range dataset.Columns {
		if c.Name == targetColumn {
			targetIdx = i
			break
		}
	}
	if targetIdx < 0 && len(dataset.Columns) >= 30 {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, domain.Fail("column_limit", "Bảng đã đạt tối đa 30 cột, không thể thêm cột phân loại AI.", 422)
	}

	cleanHints := make([]string, 0, len(hintCategories))
	for _, h := range hintCategories {
		if t := strings.TrimSpace(domain.NormalizeNFC(h)); t != "" {
			cleanHints = append(cleanHints, t)
		}
	}
	modelName := s.Worker.AI.Status(ctx).Model
	hintKey := strings.ToLower(strings.Join(cleanHints, "|"))

	// 1. Lọc dòng ứng viên và khử trùng lặp văn bản để tiết kiệm token.
	skippedEmpty := 0
	rowCacheKeys := make([]string, len(dataset.Rows))
	uniqueKeyToText := map[string]string{}
	uniqueOrder := []string{}
	for i, r := range dataset.Rows {
		raw := r.Cells[srcIdx]
		if !isEnrichCandidate(raw) {
			skippedEmpty++
			continue
		}
		norm := strings.TrimSpace(domain.NormalizeNFC(raw))
		ck := repository.Hash(modelName + "|" + sourceColumn + "|" + hintKey + "|" + strings.ToLower(norm))
		rowCacheKeys[i] = ck
		if _, exists := uniqueKeyToText[ck]; !exists {
			uniqueKeyToText[ck] = norm
			uniqueOrder = append(uniqueOrder, ck)
		}
	}
	if len(uniqueOrder) == 0 {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, domain.Fail("no_candidates", "Cột này không có văn bản đủ dài để AI phân loại.", 422)
	}

	// 2. Tra cứu SQLite cache trước khi gọi AI.
	cached, err := s.Store.GetTextCache(ctx, uniqueOrder)
	if err != nil {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, err
	}
	cacheHits := 0
	uncachedKeys := make([]string, 0, len(uniqueOrder))
	for _, ck := range uniqueOrder {
		if _, ok := cached[ck]; ok {
			cacheHits++
		} else {
			uncachedKeys = append(uncachedKeys, ck)
		}
	}

	// 3. Gửi các văn bản chưa có trong cache theo lô (batch 25), tái sử dụng danh mục giữa các lô.
	activeHints := append([]string{}, cleanHints...)
	if len(activeHints) == 0 && len(cached) > 0 {
		seenCat := map[string]bool{}
		for _, lbl := range cached {
			if lbl != "" && !seenCat[lbl] {
				seenCat[lbl] = true
				activeHints = append(activeHints, lbl)
			}
		}
		sort.Strings(activeHints)
	}
	newlyClassified := map[string]string{}
	usedModel := modelName
	for start := 0; start < len(uncachedKeys); start += enrichBatchSize {
		end := start + enrichBatchSize
		if end > len(uncachedKeys) {
			end = len(uncachedKeys)
		}
		batchKeys := uncachedKeys[start:end]
		items := make([]domain.TextItem, len(batchKeys))
		for i, ck := range batchKeys {
			items[i] = domain.TextItem{ID: strconv.Itoa(i), Text: uniqueKeyToText[ck]}
		}
		assignments, cats, mName, aiErr := s.Worker.AI.ClassifyTexts(ctx, sourceColumn, items, activeHints)
		if aiErr != nil {
			return domain.Dataset{}, domain.ColumnEnrichment{}, nil, aiErr
		}
		if mName != "" {
			usedModel = mName
		}
		if len(activeHints) == 0 && len(cats) > 0 {
			activeHints = cats
		}
		for i, ck := range batchKeys {
			label := strings.TrimSpace(domain.NormalizeNFC(assignments[strconv.Itoa(i)]))
			if label == "" {
				label = "Khác"
			}
			cached[ck] = label
			newlyClassified[ck] = label
		}
	}
	if err = s.Store.PutTextCache(ctx, newlyClassified, usedModel); err != nil {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, err
	}

	// 4. Ghi cột phân loại mới vào Dataset và lập lại hồ sơ cột.
	header := make([]string, 0, len(dataset.Columns)+1)
	for _, c := range dataset.Columns {
		header = append(header, c.Name)
	}
	if targetIdx < 0 {
		header = append(header, targetColumn)
	}
	finalCatSet := map[string]bool{}
	for i := range dataset.Rows {
		label := ""
		if ck := rowCacheKeys[i]; ck != "" {
			label = cached[ck]
			if label != "" {
				finalCatSet[label] = true
			}
		}
		if targetIdx >= 0 {
			dataset.Rows[i].Cells[targetIdx] = label
		} else {
			dataset.Rows[i].Cells = append(dataset.Rows[i].Cells, label)
		}
	}
	finalCats := make([]string, 0, len(finalCatSet))
	for cat := range finalCatSet {
		finalCats = append(finalCats, cat)
	}
	sort.Strings(finalCats)

	cols, dupRows := ingest.ProfileRows(header, dataset.Rows)
	dataset.Columns = cols
	dataset.DuplicateRows = dupRows
	meta := domain.ColumnEnrichment{
		SourceColumn: sourceColumn,
		TargetColumn: targetColumn,
		Model:        usedModel,
		Categories:   finalCats,
		TotalRows:    len(dataset.Rows),
		Processed:    len(dataset.Rows) - skippedEmpty,
		SkippedEmpty: skippedEmpty,
		CacheHits:    cacheHits,
		CreatedAt:    domain.Now(),
	}
	updatedEnrichments := make([]domain.ColumnEnrichment, 0, len(dataset.Enrichments)+1)
	replaced := false
	for _, e := range dataset.Enrichments {
		if e.TargetColumn == targetColumn {
			updatedEnrichments = append(updatedEnrichments, meta)
			replaced = true
		} else {
			updatedEnrichments = append(updatedEnrichments, e)
		}
	}
	if !replaced {
		updatedEnrichments = append(updatedEnrichments, meta)
	}
	dataset.Enrichments = updatedEnrichments

	if err = s.Store.UpdateDataset(ctx, owner, dataset); err != nil {
		return domain.Dataset{}, domain.ColumnEnrichment{}, nil, err
	}

	// 5. Tự chạy phân tích Go theo cột phân loại AI mới tạo (đếm dòng nếu không có cột số, hoặc tổng cột số chính).
	query := domain.Query{
		Metric:        "count",
		GroupBy:       targetColumn,
		InvalidPolicy: "reject",
		Filters:       []domain.Filter{},
	}
	for _, q := range buildAutoQueries(dataset) {
		if q.Metric == "sum" && q.ValueColumn != "" {
			query.Metric = q.Metric
			query.ValueColumn = q.ValueColumn
			query.InvalidPolicy = q.InvalidPolicy
			break
		}
	}
	var enrichedAnalysis *domain.Analysis
	if a, _, aErr := s.Analyze(ctx, owner, dataset.ID, query); aErr == nil {
		enrichedAnalysis = &a
		if s.Worker != nil {
			_, _, _ = s.Worker.Start(ctx, owner, a.ID, domain.ID(), "cloudflare")
		}
	} else {
		// Fallback đếm số dòng nếu cột số có lỗi không chạy được.
		if a, _, cErr := s.Analyze(ctx, owner, dataset.ID, domain.Query{
			Metric:        "count",
			GroupBy:       targetColumn,
			InvalidPolicy: "reject",
			Filters:       []domain.Filter{},
		}); cErr == nil {
			enrichedAnalysis = &a
		} else {
			return dataset, meta, nil, fmt.Errorf("đã phân loại nhưng chưa chạy được thống kê: %w", cErr)
		}
	}
	return dataset, meta, enrichedAnalysis, nil
}
