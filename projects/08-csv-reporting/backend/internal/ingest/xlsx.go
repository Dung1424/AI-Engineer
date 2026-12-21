package ingest

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/xml"
	"fmt"
	"io"
	"math"
	"path"
	"strconv"
	"strings"
	"time"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

const maxXLSXEntryBytes = 20 * 1024 * 1024

// IsXLSX kiểm tra file có phải định dạng Excel .xlsx (dựa trên đuôi tên file hoặc chữ ký ZIP PK\x03\x04).
func IsXLSX(name string, data []byte) bool {
	if strings.HasSuffix(strings.ToLower(strings.TrimSpace(name)), ".xlsx") {
		return true
	}
	return len(data) >= 4 && data[0] == 'P' && data[1] == 'K' && data[2] == 0x03 && data[3] == 0x04
}

// ParseFile tự nhận diện CSV/TSV hoặc Excel .xlsx và trả về Dataset đã chuẩn hóa Unicode NFC.
func ParseFile(name string, data []byte, title, delimiter string) (domain.Dataset, error) {
	if IsXLSX(name, data) {
		return ParseXLSX(data, title)
	}
	return Parse(data, title, delimiter)
}

// ParseXLSX đọc sheet đầu tiên có dữ liệu trong file Excel .xlsx hoàn toàn bằng Go stdlib.
func ParseXLSX(data []byte, title string) (domain.Dataset, error) {
	d := domain.Dataset{}
	if len(data) == 0 || len(data) > MaxBytes {
		return d, domain.Fail("file_limit", "File Excel phải có dữ liệu và không vượt 2 MiB.", 413)
	}
	title = strings.TrimSpace(domain.NormalizeNFC(title))
	if len([]rune(title)) < 1 || len([]rune(title)) > 100 {
		return d, domain.Fail("invalid_title", "Tiêu đề cần từ 1 đến 100 ký tự.", 422)
	}

	zr, err := zip.NewReader(bytes.NewReader(data), int64(len(data)))
	if err != nil {
		return d, domain.Fail("invalid_xlsx", "File Excel .xlsx không hợp lệ hoặc bị hỏng cấu trúc ZIP.", 422)
	}
	entries := make(map[string]*zip.File, len(zr.File))
	for _, f := range zr.File {
		entries[strings.TrimPrefix(path.Clean(f.Name), "/")] = f
	}

	sharedStrings, err := readXLSXSharedStrings(entries)
	if err != nil {
		return d, domain.Fail("invalid_xlsx", "Không đọc được bảng chuỗi sharedStrings trong file Excel.", 422)
	}
	dateStyles := readXLSXDateStyles(entries)
	sheetPaths := findXLSXSheetPaths(entries)
	if len(sheetPaths) == 0 {
		return d, domain.Fail("invalid_xlsx", "Không tìm thấy trang tính (worksheet) nào trong file Excel.", 422)
	}

	var rawRows [][]string
	var lineNums []int
	for _, sp := range sheetPaths {
		zf, ok := entries[sp]
		if !ok {
			continue
		}
		rows, lines, readErr := readXLSXWorksheet(zf, sharedStrings, dateStyles)
		if readErr != nil {
			return d, domain.Fail("invalid_xlsx", "Không đọc được nội dung worksheet Excel.", 422)
		}
		if len(rows) >= 2 {
			rawRows = rows
			lineNums = lines
			break
		}
	}
	if len(rawRows) < 2 {
		return d, domain.Fail("empty_dataset", "File Excel cần có dòng tiêu đề và ít nhất 1 dòng dữ liệu.", 422)
	}

	// Cắt cột trống ở cuối header.
	headerRaw := rawRows[0]
	colCount := len(headerRaw)
	for colCount > 0 && strings.TrimSpace(headerRaw[colCount-1]) == "" {
		colCount--
	}
	if colCount < 2 || colCount > 30 {
		return d, domain.Fail("invalid_header", "Excel cần dòng tiêu đề từ 2 đến 30 cột.", 422)
	}

	header := make([]string, colCount)
	seen := map[string]bool{}
	for i := 0; i < colCount; i++ {
		name := strings.TrimSpace(domain.NormalizeNFC(headerRaw[i]))
		lower := strings.ToLower(name)
		if name == "" || len([]rune(name)) > 80 || seen[lower] {
			return d, domain.Fail("invalid_header", "Tên cột Excel cần có nội dung, tối đa 80 ký tự và không trùng nhau.", 422)
		}
		seen[lower] = true
		header[i] = name
	}

	rows := make([]domain.Row, 0, len(rawRows)-1)
	for idx := 1; idx < len(rawRows); idx++ {
		raw := rawRows[idx]
		cells := make([]string, colCount)
		allEmpty := true
		for c := 0; c < colCount; c++ {
			val := ""
			if c < len(raw) {
				val = domain.NormalizeNFC(raw[c])
			}
			if len([]rune(val)) > 2000 {
				return d, domain.Fail("cell_limit", "Mỗi ô tối đa 2.000 ký tự.", 413)
			}
			if strings.TrimSpace(val) != "" {
				allEmpty = false
			}
			cells[c] = val
		}
		if allEmpty {
			continue
		}
		if len(rows) >= 5000 {
			return d, domain.Fail("row_limit", "Bản local nhận tối đa 5.000 dòng dữ liệu; không tự cắt phần dư.", 413)
		}
		line := idx + 1
		if idx < len(lineNums) && lineNums[idx] > 0 {
			line = lineNums[idx]
		}
		rows = append(rows, domain.Row{Record: len(rows) + 1, Line: line, Cells: cells})
	}
	if len(rows) == 0 {
		return d, domain.Fail("empty_dataset", "File Excel không có dòng dữ liệu hợp lệ.", 422)
	}

	columns, duplicateRows := ProfileRows(header, rows)
	digest := sha256.Sum256(append([]byte("xlsx:"), data...))
	return domain.Dataset{
		ID:            domain.ID(),
		Title:         title,
		Hash:          hex.EncodeToString(digest[:]),
		Delimiter:     "xlsx",
		CreatedAt:     domain.Now(),
		RowCount:      len(rows),
		DuplicateRows: duplicateRows,
		Columns:       columns,
		Rows:          rows,
	}, nil
}

func readZipEntry(zf *zip.File) ([]byte, error) {
	rc, err := zf.Open()
	if err != nil {
		return nil, err
	}
	defer rc.Close()
	data, err := io.ReadAll(io.LimitReader(rc, maxXLSXEntryBytes+1))
	if err != nil {
		return nil, err
	}
	if len(data) > maxXLSXEntryBytes {
		return nil, fmt.Errorf("entry too large")
	}
	return data, nil
}

func readXLSXSharedStrings(entries map[string]*zip.File) ([]string, error) {
	zf, ok := entries["xl/sharedStrings.xml"]
	if !ok {
		return nil, nil
	}
	raw, err := readZipEntry(zf)
	if err != nil {
		return nil, err
	}
	type run struct {
		T string `xml:"t"`
	}
	type si struct {
		T string `xml:"t"`
		R []run  `xml:"r"`
	}
	var sst struct {
		Items []si `xml:"si"`
	}
	if err = xml.Unmarshal(raw, &sst); err != nil {
		return nil, err
	}
	out := make([]string, len(sst.Items))
	for i, item := range sst.Items {
		if len(item.R) > 0 {
			var b strings.Builder
			for _, r := range item.R {
				b.WriteString(r.T)
			}
			out[i] = b.String()
		} else {
			out[i] = item.T
		}
	}
	return out, nil
}

func readXLSXDateStyles(entries map[string]*zip.File) map[int]bool {
	dateStyles := map[int]bool{}
	zf, ok := entries["xl/styles.xml"]
	if !ok {
		return dateStyles
	}
	raw, err := readZipEntry(zf)
	if err != nil {
		return dateStyles
	}
	var styles struct {
		NumFmts struct {
			List []struct {
				ID   int    `xml:"numFmtId,attr"`
				Code string `xml:"formatCode,attr"`
			} `xml:"numFmt"`
		} `xml:"numFmts"`
		CellXfs struct {
			List []struct {
				NumFmtID int `xml:"numFmtId,attr"`
			} `xml:"xf"`
		} `xml:"cellXfs"`
	}
	if xml.Unmarshal(raw, &styles) != nil {
		return dateStyles
	}
	customDateFmt := map[int]bool{}
	for _, nf := range styles.NumFmts.List {
		code := strings.ToLower(nf.Code)
		if (strings.Contains(code, "yy") || strings.Contains(code, "dd")) && strings.Contains(code, "mm") {
			customDateFmt[nf.ID] = true
		}
	}
	isDateNumFmt := func(id int) bool {
		if (id >= 14 && id <= 22) || (id >= 27 && id <= 36) || (id >= 45 && id <= 47) || (id >= 50 && id <= 58) {
			return true
		}
		return customDateFmt[id]
	}
	for idx, xf := range styles.CellXfs.List {
		if isDateNumFmt(xf.NumFmtID) {
			dateStyles[idx] = true
		}
	}
	return dateStyles
}

func findXLSXSheetPaths(entries map[string]*zip.File) []string {
	rels := map[string]string{}
	if rf, ok := entries["xl/_rels/workbook.xml.rels"]; ok {
		if raw, err := readZipEntry(rf); err == nil {
			var doc struct {
				Items []struct {
					ID     string `xml:"Id,attr"`
					Target string `xml:"Target,attr"`
				} `xml:"Relationship"`
			}
			if xml.Unmarshal(raw, &doc) == nil {
				for _, item := range doc.Items {
					target := strings.TrimPrefix(item.Target, "/")
					if !strings.HasPrefix(target, "xl/") {
						target = path.Clean("xl/" + target)
					}
					rels[item.ID] = target
				}
			}
		}
	}
	var paths []string
	if wf, ok := entries["xl/workbook.xml"]; ok {
		if raw, err := readZipEntry(wf); err == nil {
			var wb struct {
				Sheets []struct {
					RID string `xml:"http://schemas.openxmlformats.org/officeDocument/2006/relationships id,attr"`
				} `xml:"sheets>sheet"`
			}
			if xml.Unmarshal(raw, &wb) == nil {
				for _, sh := range wb.Sheets {
					if target, ok := rels[sh.RID]; ok {
						paths = append(paths, target)
					}
				}
			}
		}
	}
	if len(paths) == 0 {
		if _, ok := entries["xl/worksheets/sheet1.xml"]; ok {
			paths = append(paths, "xl/worksheets/sheet1.xml")
		}
	}
	return paths
}

func xlsxColIndex(cellRef string) int {
	col := 0
	for _, r := range cellRef {
		if r >= 'A' && r <= 'Z' {
			col = col*26 + int(r-'A'+1)
		} else if r >= 'a' && r <= 'z' {
			col = col*26 + int(r-'a'+1)
		} else {
			break
		}
	}
	if col <= 0 {
		return -1
	}
	return col - 1
}

func formatExcelSerialDate(serial float64) string {
	base := time.Date(1899, 12, 30, 0, 0, 0, 0, time.UTC)
	days := int(math.Floor(serial + 1e-9))
	return base.AddDate(0, 0, days).Format("2006-01-02")
}

func readXLSXWorksheet(zf *zip.File, sharedStrings []string, dateStyles map[int]bool) ([][]string, []int, error) {
	raw, err := readZipEntry(zf)
	if err != nil {
		return nil, nil, err
	}
	type inlineRun struct {
		T string `xml:"t"`
	}
	type inlineStr struct {
		T string      `xml:"t"`
		R []inlineRun `xml:"r"`
	}
	type cell struct {
		Ref   string    `xml:"r,attr"`
		Type  string    `xml:"t,attr"`
		Style int       `xml:"s,attr"`
		Val   string    `xml:"v"`
		IS    inlineStr `xml:"is"`
	}
	type row struct {
		R     int    `xml:"r,attr"`
		Cells []cell `xml:"c"`
	}
	var sheet struct {
		Rows []row `xml:"sheetData>row"`
	}
	if err = xml.Unmarshal(raw, &sheet); err != nil {
		return nil, nil, err
	}
	outRows := make([][]string, 0, len(sheet.Rows))
	outLines := make([]int, 0, len(sheet.Rows))
	for rowIdx, r := range sheet.Rows {
		maxCol := 0
		for i, c := range r.Cells {
			colIdx := xlsxColIndex(c.Ref)
			if colIdx < 0 {
				colIdx = i
			}
			if colIdx+1 > maxCol {
				maxCol = colIdx + 1
			}
		}
		if maxCol == 0 {
			continue
		}
		values := make([]string, maxCol)
		for i, c := range r.Cells {
			colIdx := xlsxColIndex(c.Ref)
			if colIdx < 0 {
				colIdx = i
			}
			var val string
			switch c.Type {
			case "s":
				if idx, convErr := strconv.Atoi(strings.TrimSpace(c.Val)); convErr == nil && idx >= 0 && idx < len(sharedStrings) {
					val = sharedStrings[idx]
				}
			case "inlineStr":
				if len(c.IS.R) > 0 {
					var b strings.Builder
					for _, run := range c.IS.R {
						b.WriteString(run.T)
					}
					val = b.String()
				} else {
					val = c.IS.T
				}
			case "b":
				if strings.TrimSpace(c.Val) == "1" {
					val = "true"
				} else {
					val = "false"
				}
			case "str", "e":
				val = c.Val
			default:
				val = strings.TrimSpace(c.Val)
				if val != "" && dateStyles[c.Style] {
					if f, parseErr := strconv.ParseFloat(val, 64); parseErr == nil && f > 20000 && f < 100000 {
						val = formatExcelSerialDate(f)
					}
				} else if val != "" && strings.ContainsAny(val, "eE") {
					// Excel đôi khi lưu số nguyên lớn hoặc số thập phân ở dạng khoa học (vd 1.5E+6).
					if f, parseErr := strconv.ParseFloat(val, 64); parseErr == nil && !math.IsNaN(f) && !math.IsInf(f, 0) {
						val = strconv.FormatFloat(f, 'f', -1, 64)
					}
				}
			}
			values[colIdx] = val
		}
		outRows = append(outRows, values)
		line := r.R
		if line <= 0 {
			line = rowIdx + 1
		}
		outLines = append(outLines, line)
	}
	return outRows, outLines, nil
}
