// Package ingest đọc CSV và lập hồ sơ cột; không tính báo cáo hay sửa ô lỗi.
package ingest

import (
	"bytes"
	"crypto/sha256"
	"encoding/csv"
	"encoding/hex"
	"fmt"
	"io"
	"sort"
	"strings"
	"unicode/utf8"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

const MaxBytes = 2 * 1024 * 1024

func Parse(data []byte, title, delimiter string) (domain.Dataset, error) {
	d := domain.Dataset{}
	if len(data) == 0 || len(data) > MaxBytes {
		return d, domain.Fail("file_limit", "CSV phải có dữ liệu và không vượt 2 MiB.", 413)
	}
	if !utf8.Valid(data) || bytes.ContainsRune(data, 0) {
		return d, domain.Fail("invalid_encoding", "Chỉ nhận CSV UTF-8, không có byte NUL.", 422)
	}
	if delimiter == "" || delimiter == "auto" {
		delimiter = DetectDelimiter(data)
	}
	separator, ok := map[string]rune{"comma": ',', "semicolon": ';', "tab": '\t'}[delimiter]
	if !ok {
		return d, domain.Fail("invalid_delimiter", "Chọn dấu phẩy, chấm phẩy, tab hoặc tự động nhận diện.", 422)
	}
	title = strings.TrimSpace(domain.NormalizeNFC(title))
	if len([]rune(title)) < 1 || len([]rune(title)) > 100 {
		return d, domain.Fail("invalid_title", "Tiêu đề cần từ 1 đến 100 ký tự.", 422)
	}
	reader := csv.NewReader(bytes.NewReader(bytes.TrimPrefix(data, []byte{0xef, 0xbb, 0xbf})))
	reader.Comma = separator
	header, err := reader.Read()
	if err != nil || len(header) < 2 || len(header) > 30 {
		return d, domain.Fail("invalid_header", "CSV cần header từ 2 đến 30 cột. Kiểm tra dấu phân cách.", 422)
	}
	seen := map[string]bool{}
	for i, name := range header {
		name = strings.TrimSpace(domain.NormalizeNFC(name))
		lower := strings.ToLower(name)
		if name == "" || len([]rune(name)) > 80 || seen[lower] {
			return d, domain.Fail("invalid_header", "Tên cột cần có nội dung, tối đa 80 ký tự và không trùng nhau.", 422)
		}
		seen[lower] = true
		header[i] = name
	}
	rows := []domain.Row{}
	for {
		cells, readErr := reader.Read()
		if readErr == io.EOF {
			break
		}
		if readErr != nil {
			return d, domain.Fail("invalid_csv", fmt.Sprintf("CSV sai cấu trúc gần bản ghi %d: cần đúng số cột và dấu ngoặc kép.", len(rows)+2), 422)
		}
		if len(rows) >= 5000 {
			return d, domain.Fail("row_limit", "Bản local nhận tối đa 5.000 dòng dữ liệu; không tự cắt phần dư.", 413)
		}
		for idx, value := range cells {
			value = domain.NormalizeNFC(value)
			if len([]rune(value)) > 2000 {
				return d, domain.Fail("cell_limit", "Mỗi ô tối đa 2.000 ký tự.", 413)
			}
			cells[idx] = value
		}
		line, _ := reader.FieldPos(0)
		rows = append(rows, domain.Row{Record: len(rows) + 1, Line: line, Cells: cells})
	}
	if len(rows) == 0 {
		return d, domain.Fail("empty_dataset", "CSV cần có ít nhất một dòng dữ liệu.", 422)
	}
	columns, duplicateRows := ProfileRows(header, rows)
	digest := sha256.Sum256(append([]byte(delimiter+":"), data...))
	return domain.Dataset{ID: domain.ID(), Title: title, Hash: hex.EncodeToString(digest[:]), Delimiter: delimiter, CreatedAt: domain.Now(), RowCount: len(rows), DuplicateRows: duplicateRows, Columns: columns, Rows: rows}, nil
}

// DetectDelimiter tự nhận diện dấu phân cách giữa dấu phẩy, chấm phẩy và tab từ dòng đầu tiên.
func DetectDelimiter(data []byte) string {
	trimmed := bytes.TrimPrefix(data, []byte{0xef, 0xbb, 0xbf})
	firstLine := string(trimmed)
	if idx := strings.IndexAny(firstLine, "\r\n"); idx >= 0 {
		firstLine = firstLine[:idx]
	}
	bestName := "comma"
	bestCount := 0
	for _, cand := range []struct {
		name string
		ch   string
	}{
		{"comma", ","},
		{"semicolon", ";"},
		{"tab", "\t"},
	} {
		count := strings.Count(firstLine, cand.ch)
		if count > bestCount {
			bestCount = count
			bestName = cand.name
		}
	}
	return bestName
}

// ProfileRows lập hồ sơ chất lượng từng cột (số, ngày, ngoại lai, cột văn bản tự do) và đếm dòng trùng lặp.
func ProfileRows(header []string, rows []domain.Row) ([]domain.Column, int) {
	seenRows := map[string]bool{}
	duplicateRows := 0
	for _, row := range rows {
		parts := make([]string, len(row.Cells))
		for i, cell := range row.Cells {
			parts[i] = strings.TrimSpace(cell)
		}
		key := strings.Join(parts, "\x1f")
		if seenRows[key] {
			duplicateRows++
		} else {
			seenRows[key] = true
		}
	}
	columns := make([]domain.Column, len(header))
	for i, name := range header {
		c := domain.Column{Name: name, Kind: "text"}
		values := map[string]bool{}
		numericVals := make([]float64, 0, len(rows))
		totalRunes := 0
		maxRunes := 0
		for _, row := range rows {
			text := strings.TrimSpace(row.Cells[i])
			if text == "" {
				c.Missing++
				continue
			}
			rl := len([]rune(text))
			totalRunes += rl
			if rl > maxRunes {
				maxRunes = rl
			}
			values[text] = true
			if num, ok := domain.Number(text); ok {
				c.Numbers++
				if f, _ := num.Float64(); true {
					numericVals = append(numericVals, f)
				}
			} else {
				c.NonNumeric++
			}
			if _, ok := domain.ParseDate(text); ok {
				c.Dates++
			}
		}
		c.Distinct = len(values)
		nonEmpty := len(rows) - c.Missing
		if len(values) > 0 {
			samples := make([]string, 0, len(values))
			for v := range values {
				samples = append(samples, v)
			}
			sort.Strings(samples)
			if len(samples) > 6 {
				samples = samples[:6]
			}
			for idx, s := range samples {
				runes := []rune(s)
				if len(runes) > 40 {
					samples[idx] = string(runes[:40]) + "…"
				}
			}
			c.SampleValues = samples
		}
		if c.Missing == len(rows) {
			c.Kind = "empty"
		} else if c.Numbers > 0 {
			if c.NonNumeric == 0 {
				c.Kind = "number"
			} else {
				c.Kind = "mixed"
			}
		} else if c.Dates > 0 && c.Dates == nonEmpty {
			c.Kind = "date"
		}
		if c.Kind == "text" && nonEmpty >= 4 {
			avgRunes := float64(totalRunes) / float64(nonEmpty)
			distinctRatio := float64(c.Distinct) / float64(nonEmpty)
			low := strings.ToLower(name)
			excludedName := strings.HasSuffix(low, "_id") || low == "id" ||
				strings.HasSuffix(low, "_ai_group") || low == "_source_file" ||
				strings.Contains(low, "email") || strings.Contains(low, "phone") ||
				strings.Contains(low, "url")
			if !excludedName && (avgRunes >= 18 || (maxRunes >= 28 && c.Distinct >= 4 && distinctRatio >= 0.45)) {
				c.FreeText = true
			}
		}
		if len(numericVals) >= 4 {
			c.Outliers = countIQROutliers(numericVals)
		}
		columns[i] = c
	}
	return columns, duplicateRows
}

// countIQROutliers đếm giá trị ngoại lai theo quy tắc 1.5*IQR để cảnh báo chất lượng dữ liệu.
func countIQROutliers(values []float64) int {
	sorted := make([]float64, len(values))
	copy(sorted, values)
	sort.Float64s(sorted)
	q1 := percentile(sorted, 0.25)
	q3 := percentile(sorted, 0.75)
	iqr := q3 - q1
	if iqr <= 0 {
		return 0
	}
	low := q1 - 1.5*iqr
	high := q3 + 1.5*iqr
	count := 0
	for _, v := range sorted {
		if v < low || v > high {
			count++
		}
	}
	return count
}

func percentile(sorted []float64, p float64) float64 {
	if len(sorted) == 0 {
		return 0
	}
	pos := p * float64(len(sorted)-1)
	lo := int(pos)
	hi := lo + 1
	if hi >= len(sorted) {
		return sorted[len(sorted)-1]
	}
	frac := pos - float64(lo)
	return sorted[lo]*(1-frac) + sorted[hi]*frac
}
