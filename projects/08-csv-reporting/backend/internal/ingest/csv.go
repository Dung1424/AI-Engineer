// Package ingest đọc CSV và lập hồ sơ cột; không tính báo cáo hay sửa ô lỗi.
package ingest

import (
	"bytes"
	"crypto/sha256"
	"encoding/csv"
	"encoding/hex"
	"fmt"
	"io"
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
	separator, ok := map[string]rune{"comma": ',', "semicolon": ';', "tab": '\t'}[delimiter]
	if !ok {
		return d, domain.Fail("invalid_delimiter", "Chọn dấu phẩy, chấm phẩy hoặc tab.", 422)
	}
	title = strings.TrimSpace(title)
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
		name = strings.TrimSpace(name)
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
		for _, value := range cells {
			if len([]rune(value)) > 2000 {
				return d, domain.Fail("cell_limit", "Mỗi ô tối đa 2.000 ký tự.", 413)
			}
		}
		line, _ := reader.FieldPos(0)
		rows = append(rows, domain.Row{Record: len(rows) + 1, Line: line, Cells: cells})
	}
	if len(rows) == 0 {
		return d, domain.Fail("empty_dataset", "CSV cần có ít nhất một dòng dữ liệu.", 422)
	}
	columns := make([]domain.Column, len(header))
	for i, name := range header {
		c := domain.Column{Name: name, Kind: "text"}
		values := map[string]bool{}
		for _, row := range rows {
			text := strings.TrimSpace(row.Cells[i])
			if text == "" {
				c.Missing++
				continue
			}
			values[text] = true
			if _, ok := domain.Number(text); ok {
				c.Numbers++
			} else {
				c.NonNumeric++
			}
		}
		c.Distinct = len(values)
		if c.Numbers > 0 {
			if c.NonNumeric == 0 {
				c.Kind = "number"
			} else {
				c.Kind = "mixed"
			}
		}
		if c.Missing == len(rows) {
			c.Kind = "empty"
		}
		columns[i] = c
	}
	digest := sha256.Sum256(append([]byte(delimiter+":"), data...))
	return domain.Dataset{ID: domain.ID(), Title: title, Hash: hex.EncodeToString(digest[:]), Delimiter: delimiter, CreatedAt: domain.Now(), RowCount: len(rows), Columns: columns, Rows: rows}, nil
}
