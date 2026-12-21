package ingest

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"path/filepath"
	"strings"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

const MaxFilesPerBatch = 5

type RawFile struct {
	Name string
	Data []byte
}

type parsedFile struct {
	name    string
	dataset domain.Dataset
}

func baseTitle(name string) string {
	clean := strings.TrimSpace(filepath.Base(name))
	ext := filepath.Ext(clean)
	if ext != "" {
		clean = strings.TrimSuffix(clean, ext)
	}
	clean = strings.TrimSpace(clean)
	if clean == "" {
		return "Bảng CSV"
	}
	runes := []rune(clean)
	if len(runes) > 90 {
		return string(runes[:90])
	}
	return clean
}

// Combine đọc 1 hoặc nhiều file CSV cùng lúc và tự nhận diện quan hệ:
// 1) Cùng bộ cột -> Gộp dọc (Union / Append nhiều kỳ) kèm cột _source_file.
// 2) Có cột khóa chung với bảng phụ có khóa duy nhất -> Ghép bảng (Left Join) + báo tỷ lệ khớp.
// 3) Không liên quan nhau -> Trả về danh sách các bảng độc lập.
func Combine(files []RawFile, title, delimiter string) ([]domain.Dataset, error) {
	if len(files) == 0 || len(files) > MaxFilesPerBatch {
		return nil, domain.Fail("invalid_upload", fmt.Sprintf("Chọn từ 1 đến %d file CSV/Excel (.xlsx) mỗi lần tải.", MaxFilesPerBatch), 422)
	}
	parsed := make([]parsedFile, 0, len(files))
	for _, f := range files {
		fileTitle := strings.TrimSpace(title)
		if fileTitle == "" || len(files) > 1 {
			fileTitle = baseTitle(f.Name)
		}
		ds, err := ParseFile(f.Name, f.Data, fileTitle, delimiter)
		if err != nil {
			if app, ok := err.(*domain.Error); ok && len(files) > 1 {
				return nil, domain.Fail(app.Code, fmt.Sprintf("[%s] %s", f.Name, app.Message), app.Status)
			}
			return nil, err
		}
		parsed = append(parsed, parsedFile{name: f.Name, dataset: ds})
	}

	if len(parsed) == 1 {
		ds := parsed[0].dataset
		if t := strings.TrimSpace(title); t != "" {
			ds.Title = t
		}
		ds.Relation = &domain.SourceRelation{
			Mode:    "single",
			Files:   []string{parsed[0].name},
			Summary: fmt.Sprintf("1 file nguồn: %s (%d dòng).", parsed[0].name, ds.RowCount),
		}
		return []domain.Dataset{ds}, nil
	}

	// 1. Thử Gộp dọc (Union) nếu tất cả các file có cùng bộ tên cột.
	if allSameColumns(parsed) {
		merged, err := unionDatasets(parsed, title)
		if err != nil {
			return nil, err
		}
		return []domain.Dataset{merged}, nil
	}

	// 2. Thử Ghép bảng (Left Join) theo khóa chung có giá trị duy nhất ở bảng phụ.
	if joined, extras, ok, err := tryLeftJoin(parsed, title); err != nil {
		return nil, err
	} else if ok {
		out := make([]domain.Dataset, 0, 1+len(extras))
		out = append(out, joined)
		for _, ex := range extras {
			ds := ex.dataset
			ds.Relation = &domain.SourceRelation{
				Mode:    "single",
				Files:   []string{ex.name},
				Summary: fmt.Sprintf("Bảng độc lập (%s — không có cột khóa chung với nhóm bảng đã ghép).", ex.name),
			}
			out = append(out, ds)
		}
		return out, nil
	}

	// 3. Không có quan hệ chung -> giữ từng bảng độc lập.
	out := make([]domain.Dataset, 0, len(parsed))
	for _, pf := range parsed {
		ds := pf.dataset
		ds.Relation = &domain.SourceRelation{
			Mode:    "single",
			Files:   []string{pf.name},
			Summary: fmt.Sprintf("Bảng độc lập từ %s (không trùng cấu trúc hay khóa liên kết với file khác).", pf.name),
		}
		out = append(out, ds)
	}
	return out, nil
}

func colIndexMap(cols []domain.Column) map[string]int {
	m := make(map[string]int, len(cols))
	for i, c := range cols {
		m[strings.ToLower(strings.TrimSpace(c.Name))] = i
	}
	return m
}

func allSameColumns(parsed []parsedFile) bool {
	base := colIndexMap(parsed[0].dataset.Columns)
	for _, pf := range parsed[1:] {
		if len(pf.dataset.Columns) != len(base) {
			return false
		}
		for _, c := range pf.dataset.Columns {
			if _, ok := base[strings.ToLower(strings.TrimSpace(c.Name))]; !ok {
				return false
			}
		}
	}
	return true
}

func unionDatasets(parsed []parsedFile, title string) (domain.Dataset, error) {
	header := make([]string, 0, len(parsed[0].dataset.Columns)+1)
	for _, c := range parsed[0].dataset.Columns {
		header = append(header, c.Name)
	}
	hasSourceCol := false
	for _, h := range header {
		if strings.EqualFold(h, "_source_file") {
			hasSourceCol = true
			break
		}
	}
	if !hasSourceCol {
		header = append(header, "_source_file")
	}

	rows := []domain.Row{}
	fileNames := make([]string, 0, len(parsed))
	hasher := sha256.New()
	hasher.Write([]byte("union:"))
	for _, pf := range parsed {
		fileNames = append(fileNames, pf.name)
		hasher.Write([]byte(pf.dataset.Hash))
		idxMap := colIndexMap(pf.dataset.Columns)
		for _, r := range pf.dataset.Rows {
			if len(rows) >= 5000 {
				return domain.Dataset{}, domain.Fail("row_limit", "Tổng số dòng sau khi gộp vượt giới hạn 5.000 dòng của bản local.", 413)
			}
			cells := make([]string, len(header))
			for colPos, colName := range header {
				if !hasSourceCol && colPos == len(header)-1 {
					cells[colPos] = pf.name
					continue
				}
				srcIdx := idxMap[strings.ToLower(colName)]
				cells[colPos] = r.Cells[srcIdx]
			}
			rows = append(rows, domain.Row{Record: len(rows) + 1, Line: r.Line, Cells: cells})
		}
	}
	columns, duplicateRows := ProfileRows(header, rows)
	finalTitle := strings.TrimSpace(title)
	if finalTitle == "" {
		finalTitle = fmt.Sprintf("Gộp %d file (%s)", len(parsed), strings.Join(shortNames(fileNames), " + "))
	}
	if len([]rune(finalTitle)) > 100 {
		finalTitle = string([]rune(finalTitle)[:100])
	}
	return domain.Dataset{
		ID:            domain.ID(),
		Title:         finalTitle,
		Hash:          hex.EncodeToString(hasher.Sum(nil)),
		Delimiter:     parsed[0].dataset.Delimiter,
		CreatedAt:     domain.Now(),
		RowCount:      len(rows),
		DuplicateRows: duplicateRows,
		Relation: &domain.SourceRelation{
			Mode:        "union",
			Files:       fileNames,
			MatchedRows: len(rows),
			TotalRows:   len(rows),
			Summary:     fmt.Sprintf("Đã gộp %d file cùng cấu trúc (%s) thành %d dòng (có cột _source_file để truy vết).", len(parsed), strings.Join(fileNames, ", "), len(rows)),
		},
		Columns: columns,
		Rows:    rows,
	}, nil
}

func shortNames(names []string) []string {
	out := make([]string, 0, len(names))
	for _, n := range names {
		out = append(out, baseTitle(n))
	}
	return out
}

func pickFactTableIndex(parsed []parsedFile) int {
	bestIdx := 0
	bestScore := -1
	for i, pf := range parsed {
		score := pf.dataset.RowCount * 2
		for _, c := range pf.dataset.Columns {
			low := strings.ToLower(c.Name)
			if c.Kind == "number" && (strings.Contains(low, "amount") || strings.Contains(low, "revenue") || strings.Contains(low, "total") || strings.Contains(low, "price") || strings.Contains(low, "sales")) {
				score += 1000
			}
			if c.Kind == "date" {
				score += 300
			}
		}
		if score > bestScore {
			bestScore = score
			bestIdx = i
		}
	}
	return bestIdx
}

func findJoinKey(fact, dim domain.Dataset) (int, int, string, bool) {
	dimCols := colIndexMap(dim.Columns)
	type candidate struct {
		factIdx int
		dimIdx  int
		name    string
		score   int
	}
	var best *candidate
	for fi, fc := range fact.Columns {
		low := strings.ToLower(strings.TrimSpace(fc.Name))
		di, ok := dimCols[low]
		if !ok {
			continue
		}
		dc := dim.Columns[di]
		// Bảng phụ phải có cột khóa duy nhất (1-nhiều) và không trống.
		if dc.Missing > 0 || dc.Distinct != dim.RowCount || dim.RowCount == 0 {
			continue
		}
		// Kiểm tra có ít nhất 1 giá trị khóa trùng giữa 2 bảng.
		dimKeys := make(map[string]bool, dim.RowCount)
		for _, r := range dim.Rows {
			dimKeys[strings.TrimSpace(r.Cells[di])] = true
		}
		overlap := 0
		for _, r := range fact.Rows {
			if dimKeys[strings.TrimSpace(r.Cells[fi])] {
				overlap++
			}
		}
		if overlap == 0 {
			continue
		}
		score := overlap * 10
		if strings.HasSuffix(low, "_id") || low == "id" || strings.Contains(low, "code") || strings.Contains(low, "sku") || strings.Contains(low, "ma_") {
			score += 5000
		}
		if best == nil || score > best.score {
			best = &candidate{factIdx: fi, dimIdx: di, name: fc.Name, score: score}
		}
	}
	if best == nil {
		return -1, -1, "", false
	}
	return best.factIdx, best.dimIdx, best.name, true
}

func tryLeftJoin(parsed []parsedFile, title string) (domain.Dataset, []parsedFile, bool, error) {
	factIdx := pickFactTableIndex(parsed)
	fact := parsed[factIdx]

	header := make([]string, 0, len(fact.dataset.Columns))
	usedHeader := map[string]bool{}
	for _, c := range fact.dataset.Columns {
		header = append(header, c.Name)
		usedHeader[strings.ToLower(c.Name)] = true
	}
	rows := make([]domain.Row, len(fact.dataset.Rows))
	for i, r := range fact.dataset.Rows {
		copied := make([]string, len(r.Cells))
		copy(copied, r.Cells)
		rows[i] = domain.Row{Record: r.Record, Line: r.Line, Cells: copied}
	}

	joinedFiles := []string{fact.name}
	joinKeys := []string{}
	extras := []parsedFile{}
	minMatched := len(rows)
	hasher := sha256.New()
	hasher.Write([]byte("join:" + fact.dataset.Hash))

	for i, pf := range parsed {
		if i == factIdx {
			continue
		}
		// Tìm khóa nối giữa bảng đang hợp nhất (tạm tạo Columns từ fact) và bảng phụ.
		fKeyIdx, dKeyIdx, keyName, ok := findJoinKey(fact.dataset, pf.dataset)
		if !ok {
			extras = append(extras, pf)
			continue
		}
		// Xác định các cột mới từ bảng phụ (bỏ cột khóa trùng).
		dimPrefix := baseTitle(pf.name)
		addedIndices := []int{}
		for di, dc := range pf.dataset.Columns {
			if di == dKeyIdx {
				continue
			}
			colName := dc.Name
			if usedHeader[strings.ToLower(colName)] {
				colName = dimPrefix + "_" + dc.Name
			}
			if len(header) >= 30 {
				break
			}
			header = append(header, colName)
			usedHeader[strings.ToLower(colName)] = true
			addedIndices = append(addedIndices, di)
		}
		if len(addedIndices) == 0 {
			extras = append(extras, pf)
			continue
		}
		lookup := make(map[string][]string, pf.dataset.RowCount)
		for _, r := range pf.dataset.Rows {
			lookup[strings.TrimSpace(r.Cells[dKeyIdx])] = r.Cells
		}
		matched := 0
		for ri := range rows {
			keyVal := strings.TrimSpace(rows[ri].Cells[fKeyIdx])
			dimRow, found := lookup[keyVal]
			if found {
				matched++
				for _, di := range addedIndices {
					rows[ri].Cells = append(rows[ri].Cells, dimRow[di])
				}
			} else {
				for range addedIndices {
					rows[ri].Cells = append(rows[ri].Cells, "")
				}
			}
		}
		if matched < minMatched {
			minMatched = matched
		}
		joinedFiles = append(joinedFiles, pf.name)
		joinKeys = append(joinKeys, keyName)
		hasher.Write([]byte(":" + keyName + ":" + pf.dataset.Hash))
	}

	if len(joinedFiles) < 2 {
		return domain.Dataset{}, nil, false, nil
	}

	columns, duplicateRows := ProfileRows(header, rows)
	finalTitle := strings.TrimSpace(title)
	if finalTitle == "" {
		finalTitle = strings.Join(shortNames(joinedFiles), " + ")
	}
	if len([]rune(finalTitle)) > 100 {
		finalTitle = string([]rune(finalTitle)[:100])
	}
	pct := 0.0
	if len(rows) > 0 {
		pct = float64(minMatched) * 100.0 / float64(len(rows))
	}
	keyLabel := strings.Join(joinKeys, ", ")
	summary := fmt.Sprintf("Đã ghép %d bảng (%s) theo khóa %s · khớp %d/%d dòng (%.1f%%).", len(joinedFiles), strings.Join(joinedFiles, " ← "), keyLabel, minMatched, len(rows), pct)
	if minMatched < len(rows) {
		summary += fmt.Sprintf(" Có %d dòng không tìm thấy mã tương ứng ở bảng phụ (để trống, không tự bịa).", len(rows)-minMatched)
	}
	return domain.Dataset{
		ID:            domain.ID(),
		Title:         finalTitle,
		Hash:          hex.EncodeToString(hasher.Sum(nil)),
		Delimiter:     fact.dataset.Delimiter,
		CreatedAt:     domain.Now(),
		RowCount:      len(rows),
		DuplicateRows: duplicateRows,
		Relation: &domain.SourceRelation{
			Mode:        "left_join",
			Files:       joinedFiles,
			PrimaryFile: fact.name,
			JoinKey:     keyLabel,
			MatchedRows: minMatched,
			TotalRows:   len(rows),
			Summary:     summary,
		},
		Columns: columns,
		Rows:    rows,
	}, extras, true, nil
}
