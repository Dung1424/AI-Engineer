package httpapi

import (
	"archive/zip"
	"bytes"
	"encoding/xml"
	"fmt"
	"sort"
	"strings"
	"time"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

func xmlEscape(s string) string {
	var buf bytes.Buffer
	_ = xml.EscapeText(&buf, []byte(s))
	return buf.String()
}

// formatVNNumber định dạng số hiển thị theo kiểu Việt Nam (dấu chấm hàng nghìn, phẩy thập phân) bằng chuỗi.
func formatVNNumber(raw string) string {
	s := strings.TrimSpace(raw)
	if s == "" {
		return "0"
	}
	neg := false
	if strings.HasPrefix(s, "-") {
		neg = true
		s = s[1:]
	}
	parts := strings.SplitN(s, ".", 2)
	whole := parts[0]
	var out strings.Builder
	for i, r := range whole {
		if i > 0 && (len(whole)-i)%3 == 0 {
			out.WriteByte('.')
		}
		out.WriteRune(r)
	}
	res := out.String()
	if len(parts) == 2 && parts[1] != "" {
		res += "," + parts[1]
	}
	if neg {
		return "-" + res
	}
	return res
}

// friendlyColumnName chuyển các tên cột phổ biến sang nhãn tiếng Việt trang trọng cho tiêu đề báo cáo.
func friendlyColumnName(col string) string {
	raw := strings.TrimSpace(col)
	low := strings.ToLower(raw)
	if strings.HasSuffix(low, "_ai_group") {
		base := strings.TrimSuffix(raw, "_ai_group")
		return "Nhóm phân loại AI (" + friendlyColumnName(base) + ")"
	}
	labels := map[string]string{
		"amount":        "Giá trị",
		"revenue":       "Doanh thu",
		"total":         "Tổng tiền",
		"sales":         "Doanh số",
		"price":         "Đơn giá",
		"cost":          "Chi phí",
		"profit":        "Lợi nhuận",
		"category":      "Danh mục",
		"segment":       "Phân khúc khách hàng",
		"region":        "Khu vực",
		"city":          "Tỉnh / Thành phố",
		"channel":       "Kênh bán hàng",
		"product":       "Sản phẩm",
		"status":        "Trạng thái",
		"date":          "Thời gian",
		"order_date":    "Ngày đơn hàng",
		"customer_note": "Phản hồi khách hàng",
		"note":          "Ghi chú",
		"_source_file":  "Tệp nguồn",
	}
	if label, ok := labels[low]; ok {
		return label
	}
	return raw
}

func romanNumeral(n int) string {
	list := []string{"", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"}
	if n > 0 && n < len(list) {
		return list[n]
	}
	return fmt.Sprintf("%d", n)
}

func docxRun(text string, bold, italic bool, sizeHalfPt int, colorHex string) string {
	var rPr strings.Builder
	rPr.WriteString(`<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>`)
	if bold {
		rPr.WriteString(`<w:b/><w:bCs/>`)
	}
	if italic {
		rPr.WriteString(`<w:i/><w:iCs/>`)
	}
	if sizeHalfPt > 0 {
		rPr.WriteString(fmt.Sprintf(`<w:sz w:val="%d"/><w:szCs w:val="%d"/>`, sizeHalfPt, sizeHalfPt))
	}
	if colorHex != "" {
		rPr.WriteString(fmt.Sprintf(`<w:color w:val="%s"/>`, colorHex))
	}
	rPr.WriteString(`</w:rPr>`)
	return fmt.Sprintf(`<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>`, rPr.String(), xmlEscape(text))
}

func docxP(runs string, align string, spaceBefore, spaceAfter int, keepNext bool) string {
	var pPr strings.Builder
	pPr.WriteString(`<w:pPr>`)
	if keepNext {
		pPr.WriteString(`<w:keepNext/>`)
	}
	if align != "" {
		pPr.WriteString(fmt.Sprintf(`<w:jc w:val="%s"/>`, align))
	}
	pPr.WriteString(fmt.Sprintf(`<w:spacing w:before="%d" w:after="%d" w:line="276" w:lineRule="auto"/>`, spaceBefore, spaceAfter))
	pPr.WriteString(`</w:pPr>`)
	return `<w:p>` + pPr.String() + runs + `</w:p>`
}

func docxSectionHeading(title string) string {
	pPr := `<w:pPr><w:keepNext/><w:spacing w:before="220" w:after="100" w:line="260" w:lineRule="auto"/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="1B4332"/></w:pBdr></w:pPr>`
	return `<w:p>` + pPr + docxRun(title, true, false, 26, "1B4332") + `</w:p>`
}

// docxBorderlessTwoCol tạo bảng 2 cột không viền rộng toàn khổ A4 (9638 dxa) dùng cho khối ký tên cuối trang.
func docxBorderlessTwoCol(leftContent, rightContent string) string {
	return `<w:tbl>` +
		`<w:tblPr><w:tblW w:w="9638" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:jc w:val="center"/>` +
		`<w:tblBorders><w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/><w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/></w:tblBorders>` +
		`<w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar>` +
		`</w:tblPr><w:tblGrid><w:gridCol w:w="5638"/><w:gridCol w:w="4000"/></w:tblGrid>` +
		`<w:tr><w:trPr><w:cantSplit/></w:trPr>` +
		`<w:tc><w:tcPr><w:tcW w:w="5638" w:type="dxa"/><w:vAlign w:val="top"/></w:tcPr>` + leftContent + `</w:tc>` +
		`<w:tc><w:tcPr><w:tcW w:w="4000" w:type="dxa"/><w:vAlign w:val="top"/></w:tcPr>` + rightContent + `</w:tc>` +
		`</w:tr></w:tbl>`
}

// docxKPIGrid tạo bảng 4 ô KPI tổng quan trải kín 100% chiều ngang trang A4 (9638 dxa).
func docxKPIGrid(cards [][3]string) string {
	widths := []int{2500, 2380, 2380, 2378}
	var b strings.Builder
	b.WriteString(`<w:tbl><w:tblPr><w:tblW w:w="9638" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:jc w:val="center"/><w:tblBorders>`)
	for _, side := range []string{"top", "left", "bottom", "right", "insideH", "insideV"} {
		b.WriteString(fmt.Sprintf(`<w:%s w:val="single" w:sz="4" w:space="0" w:color="D5E3D8"/>`, side))
	}
	b.WriteString(`</w:tblBorders><w:tblCellMar><w:top w:w="110" w:type="dxa"/><w:left w:w="130" w:type="dxa"/><w:bottom w:w="110" w:type="dxa"/><w:right w:w="130" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>`)
	for i := range cards {
		b.WriteString(fmt.Sprintf(`<w:gridCol w:w="%d"/>`, widths[i]))
	}
	b.WriteString(`</w:tblGrid><w:tr><w:trPr><w:cantSplit/></w:trPr>`)
	for i, card := range cards {
		fill := "F7FAF7"
		valColor := "1B4332"
		if i == 0 {
			fill = "EBF4EC"
			valColor = "14532D"
		}
		cellBody := docxP(docxRun(strings.ToUpper(card[0]), true, false, 16, "52796F"), "left", 0, 40, false) +
			docxP(docxRun(card[1], true, false, 26, valColor), "left", 0, 30, false) +
			docxP(docxRun(card[2], false, false, 17, "64748B"), "left", 0, 0, false)
		b.WriteString(fmt.Sprintf(
			`<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="%s"/><w:vAlign w:val="center"/></w:tcPr>%s</w:tc>`,
			widths[i], fill, cellBody,
		))
	}
	b.WriteString(`</w:tr></w:tbl>`)
	b.WriteString(docxP("", "left", 0, 80, false))
	return b.String()
}

// docxCalloutBox tạo khung tóm tắt nổi bật có viền trái màu xanh đậm rộng toàn khổ A4 (9638 dxa).
func docxCalloutBox(contentXML string) string {
	return `<w:tbl><w:tblPr><w:tblW w:w="9638" w:type="dxa"/><w:tblLayout w:type="fixed"/>` +
		`<w:tblBorders>` +
		`<w:top w:val="single" w:sz="4" w:space="0" w:color="DCE8DE"/>` +
		`<w:right w:val="single" w:sz="4" w:space="0" w:color="DCE8DE"/>` +
		`<w:bottom w:val="single" w:sz="4" w:space="0" w:color="DCE8DE"/>` +
		`<w:left w:val="single" w:sz="24" w:space="0" w:color="1B4332"/>` +
		`</w:tblBorders></w:tblPr><w:tblGrid><w:gridCol w:w="9638"/></w:tblGrid>` +
		`<w:tr><w:trPr><w:cantSplit/></w:trPr>` +
		`<w:tc><w:tcPr><w:tcW w:w="9638" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="F6FAF6"/>` +
		`<w:tcMar><w:top w:w="130" w:type="dxa"/><w:bottom w:w="130" w:type="dxa"/><w:left w:w="180" w:type="dxa"/><w:right w:w="160" w:type="dxa"/></w:tcMar>` +
		`</w:tcPr>` + contentXML + `</w:tc></w:tr></w:tbl>` +
		docxP("", "left", 0, 70, false)
}

// docxDataTable tạo bảng số liệu chuẩn 100% chiều rộng trang A4 (9638 dxa).
func docxDataTable(headers []string, _ []int, dxaWidths []int, aligns []string, rows [][]string, footerRow []string) string {
	var b strings.Builder
	b.WriteString(`<w:tbl><w:tblPr><w:tblW w:w="9638" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:jc w:val="center"/><w:tblBorders>`)
	b.WriteString(`<w:top w:val="single" w:sz="8" w:space="0" w:color="1B4332"/>`)
	b.WriteString(`<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1B4332"/>`)
	b.WriteString(`<w:left w:val="none"/>`)
	b.WriteString(`<w:right w:val="none"/>`)
	b.WriteString(`<w:insideH w:val="single" w:sz="4" w:space="0" w:color="DCE4DC"/>`)
	b.WriteString(`<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E5ECE5"/>`)
	b.WriteString(`</w:tblBorders><w:tblCellMar><w:top w:w="90" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:bottom w:w="90" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>`)
	for _, w := range dxaWidths {
		b.WriteString(fmt.Sprintf(`<w:gridCol w:w="%d"/>`, w))
	}
	b.WriteString(`</w:tblGrid>`)

	writeRow := func(cells []string, isHeader, isFooter, striped bool) {
		trPr := `<w:trPr><w:cantSplit/></w:trPr>`
		if isHeader {
			trPr = `<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>`
		}
		b.WriteString(`<w:tr>` + trPr)
		for i, cell := range cells {
			fill := ""
			textColor := "1E293B"
			if isHeader {
				fill = `<w:shd w:val="clear" w:color="auto" w:fill="1B4332"/>`
				textColor = "FFFFFF"
			} else if isFooter {
				fill = `<w:shd w:val="clear" w:color="auto" w:fill="E8F3EA"/>`
				textColor = "1B4332"
			} else if striped {
				fill = `<w:shd w:val="clear" w:color="auto" w:fill="F8FAF8"/>`
			}
			al := "left"
			if i < len(aligns) {
				al = aligns[i]
			}
			cellP := docxP(docxRun(cell, isHeader || isFooter, false, 22, textColor), al, 0, 0, false)
			b.WriteString(fmt.Sprintf(
				`<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>%s<w:vAlign w:val="center"/><w:tcMar><w:top w:w="95" w:type="dxa"/><w:bottom w:w="95" w:type="dxa"/><w:left w:w="120" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tcMar></w:tcPr>%s</w:tc>`,
				dxaWidths[i], fill, cellP,
			))
		}
		b.WriteString(`</w:tr>`)
	}

	writeRow(headers, true, false, false)
	for idx, row := range rows {
		writeRow(row, false, false, idx%2 == 1)
	}
	if len(footerRow) > 0 {
		writeRow(footerRow, false, true, false)
	}
	b.WriteString(`</w:tbl>`)
	b.WriteString(docxP("", "left", 0, 90, false))
	return b.String()
}

// renderDocxReport tạo tệp Microsoft Word (.docx) chuẩn báo cáo quản trị Việt Nam (Times New Roman, full-width A4, 4 thẻ KPI, không lộ mã kỹ thuật).
func renderDocxReport(d domain.Dataset, a domain.Analysis, notes []domain.Note, extraViews []domain.Analysis) ([]byte, error) {
	var body strings.Builder

	// 1. Đầu trang chuẩn báo cáo doanh nghiệp (sạch, không bị dính cột trên mọi trình xem)
	reportDate := time.Now().Format("02/01/2006")
	headerRuns := docxRun("MÂY REPORTS", true, false, 22, "1B4332") +
		docxRun("   ·   Báo cáo Phân tích Dữ liệu Có dẫn nguồn   ·   Ngày lập: "+reportDate+"   ·   Mã #"+strings.ToUpper(a.ID[:8]), false, false, 18, "64748B")
	body.WriteString(docxP(headerRuns, "center", 0, 60, false))

	// Đường kẻ ngang đầu trang
	body.WriteString(`<w:p><w:pPr><w:spacing w:before="20" w:after="140"/><w:pBdr><w:bottom w:val="single" w:sz="12" w:space="4" w:color="1B4332"/></w:pBdr></w:pPr></w:p>`)

	// 2. Tiêu đề chính căn giữa trang trọng
	body.WriteString(docxP(docxRun("BÁO CÁO PHÂN TÍCH DỮ LIỆU", true, false, 34, "1B4332"), "center", 40, 60, true))
	body.WriteString(docxP(docxRun(d.Title, true, false, 26, "1E293B"), "center", 0, 60, true))

	subtitle := fmt.Sprintf("Chỉ tiêu chính: %s %s", domain.MetricLabel(a.Query.Metric), friendlyColumnName(a.Query.ValueColumn))
	if a.Query.ValueColumn == "" {
		subtitle = "Chỉ tiêu chính: " + domain.MetricLabel(a.Query.Metric)
	}
	if d.Relation != nil && d.Relation.Summary != "" {
		subtitle += " · " + d.Relation.Summary
	}
	body.WriteString(docxP(docxRun(strings.TrimSpace(subtitle), false, true, 20, "475569"), "center", 0, 160, false))

	// 3. Bảng 4 thẻ KPI tổng quan
	missingTotal, outlierTotal := 0, 0
	for _, c := range d.Columns {
		missingTotal += c.Missing
		outlierTotal += c.Outliers
	}
	topGroupLabel := "—"
	topGroupSub := "Toàn bộ dữ liệu"
	if len(a.Result.Groups) > 0 && a.Query.GroupBy != "" {
		top := a.Result.Groups[0]
		// Nếu là view theo tháng (đã sắp theo thời gian), tìm nhóm có giá trị lớn nhất để hiện trên thẻ KPI.
		if a.Query.GroupByPeriod == "month" {
			bestVal := -1.0
			for _, g := range a.Result.Groups {
				if g.SharePct != nil && *g.SharePct > bestVal {
					bestVal = *g.SharePct
					top = g
				}
			}
		}
		topGroupLabel = top.Key
		if top.Missing {
			topGroupLabel = "(chưa phân loại)"
		}
		if top.SharePct != nil {
			topGroupSub = fmt.Sprintf("%s · %s%%", formatVNNumber(top.Value.Display), strings.ReplaceAll(fmt.Sprintf("%.1f", *top.SharePct), ".", ","))
		} else {
			topGroupSub = formatVNNumber(top.Value.Display)
		}
	}
	qualityMain := "Đạt chuẩn"
	qualitySub := fmt.Sprintf("%d cột · 0 lỗi số liệu", len(d.Columns))
	issues := d.DuplicateRows + outlierTotal + a.Result.MissingRows + a.Result.InvalidRows
	if issues > 0 {
		qualityMain = fmt.Sprintf("%d lưu ý", issues)
		qualitySub = fmt.Sprintf("%d trùng · %d ngoại lai · %d ô trống", d.DuplicateRows, outlierTotal, missingTotal)
	}
	scopePct := "100%"
	if a.Result.TotalRows > 0 {
		scopePct = strings.ReplaceAll(fmt.Sprintf("%.1f%%", float64(a.Result.UsedRows)*100.0/float64(a.Result.TotalRows)), ".", ",")
	}
	body.WriteString(docxKPIGrid([][3]string{
		{domain.MetricLabel(a.Query.Metric) + " toàn bộ", formatVNNumber(a.Result.Overall.Display), friendlyColumnName(a.Query.ValueColumn)},
		{"Phạm vi dữ liệu", fmt.Sprintf("%d / %d dòng", a.Result.UsedRows, a.Result.TotalRows), "Tỷ lệ đưa vào tính: " + scopePct},
		{"Nhóm dẫn đầu", topGroupLabel, topGroupSub},
		{"Chất lượng dữ liệu", qualityMain, qualitySub},
	}))

	// 4. Mục I: Tóm tắt điều hành (có Callout Box đẹp, bỏ sạch tag kỹ thuật [group-g001])
	sectionIdx := 1
	var readyNote *domain.Note
	for i := range notes {
		if notes[i].Status == "ready" && notes[i].Brief != nil {
			readyNote = &notes[i]
			break
		}
	}
	if readyNote != nil && readyNote.Brief != nil {
		body.WriteString(docxSectionHeading(fmt.Sprintf("%s. TÓM TẮT ĐIỀU HÀNH & NHẬN ĐỊNH CHÍNH", romanNumeral(sectionIdx))))
		sectionIdx++

		body.WriteString(docxCalloutBox(
			docxP(docxRun(readyNote.Brief.Summary, false, false, 23, "1E293B"), "both", 0, 0, false),
		))

		if len(readyNote.Brief.Highlights) > 0 {
			body.WriteString(docxP(docxRun("Các điểm nổi bật trọng tâm:", true, false, 22, "1B4332"), "left", 40, 70, true))
			for idx, h := range readyNote.Brief.Highlights {
				runs := docxRun(fmt.Sprintf("%d. ", idx+1), true, false, 22, "1B4332") +
					docxRun(h.Text, false, false, 22, "1E293B")
				body.WriteString(docxP(runs, "both", 0, 65, false))
			}
		}
		if readyNote.ReviewNote != "" {
			statusLabel := "Đã đối chiếu"
			if readyNote.ReviewStatus == "needs_changes" {
				statusLabel = "Cần rà soát lại"
			}
			runs := docxRun(fmt.Sprintf("Xác nhận kiểm duyệt (%s): ", statusLabel), true, true, 20, "334155") +
				docxRun(readyNote.ReviewNote, false, true, 20, "334155")
			body.WriteString(docxP(runs, "left", 40, 90, false))
		}
	}

	// 5. Các bảng số liệu phân bổ chuẩn 6 cột (STT | Hạng mục | Số dòng | Giá trị | Tỷ trọng | Ghi chú) — full-width 9638 dxa
	pctWidths := []int{420, 1400, 560, 1000, 620, 1000}   // tổng = 5000
	dxaWidths := []int{820, 2680, 1080, 1940, 1198, 1920} // tổng = 9638 dxa (A4 full width)
	colAligns := []string{"center", "left", "right", "right", "right", "left"}

	writeSectionTable := func(title string, target domain.Analysis) {
		body.WriteString(docxSectionHeading(title))
		groups := append([]domain.Group{}, target.Result.Groups...)
		if target.Query.GroupByPeriod == "month" {
			sort.Slice(groups, func(i, j int) bool { return groups[i].Key < groups[j].Key })
		}
		// Xác định nhóm có tỷ trọng / giá trị lớn nhất để ghi chú tự động.
		bestIdx := -1
		bestShare := -1.0
		for i, g := range groups {
			if g.SharePct != nil && *g.SharePct > bestShare {
				bestShare = *g.SharePct
				bestIdx = i
			}
		}
		rows := make([][]string, 0, len(groups))
		for idx, g := range groups {
			label := g.Key
			if target.Query.GroupBy == "" {
				label = "Toàn bộ dữ liệu"
			} else if g.Missing {
				label = "(chưa phân loại)"
			}
			share := "—"
			if g.SharePct != nil {
				share = strings.ReplaceAll(fmt.Sprintf("%.1f%%", *g.SharePct), ".", ",")
			}
			note := ""
			if g.Missing {
				note = "Thiếu giá trị phân nhóm"
			} else if idx == bestIdx && len(groups) > 1 {
				if target.Query.GroupByPeriod == "month" {
					note = "Tháng cao nhất"
				} else {
					note = "Nhóm dẫn đầu"
				}
			}
			rows = append(rows, []string{
				fmt.Sprintf("%d", idx+1),
				label,
				formatVNNumber(fmt.Sprintf("%d", g.Count)),
				formatVNNumber(g.Value.Display),
				share,
				note,
			})
		}
		var footer []string
		if target.Query.GroupBy != "" && len(groups) > 1 {
			totalShare := "—"
			if groups[0].SharePct != nil {
				totalShare = "100,0%"
			}
			footer = []string{
				"",
				"Tổng cộng",
				formatVNNumber(fmt.Sprintf("%d", target.Result.UsedRows)),
				formatVNNumber(target.Result.Overall.Display),
				totalShare,
				fmt.Sprintf("Đủ %d nhóm", len(groups)),
			}
		}
		valHeader := domain.MetricLabel(target.Query.Metric)
		if target.Query.ValueColumn != "" {
			valHeader = friendlyColumnName(target.Query.ValueColumn)
		}
		groupHeader := "Hạng mục / Nhóm"
		if target.Query.GroupBy != "" {
			groupHeader = friendlyColumnName(target.Query.GroupBy)
			if target.Query.GroupByPeriod == "month" {
				groupHeader = "Tháng"
			}
		}
		body.WriteString(docxDataTable(
			[]string{"STT", groupHeader, "Số dòng", valHeader, "Tỷ trọng", "Ghi chú"},
			pctWidths, dxaWidths, colAligns, rows, footer,
		))
	}

	primaryTitle := fmt.Sprintf("%s. BẢNG TỔNG HỢP SỐ LIỆU", romanNumeral(sectionIdx))
	if a.Query.GroupBy != "" {
		primaryTitle = fmt.Sprintf("%s. PHÂN BỔ THEO %s", romanNumeral(sectionIdx), strings.ToUpper(friendlyColumnName(a.Query.GroupBy)))
		if a.Query.GroupByPeriod == "month" {
			primaryTitle = fmt.Sprintf("%s. DIỄN BIẾN THEO THÁNG", romanNumeral(sectionIdx))
		}
	}
	writeSectionTable(primaryTitle, a)
	sectionIdx++

	for _, other := range extraViews {
		if other.ID == a.ID || other.Query.GroupBy == "" {
			continue
		}
		h := fmt.Sprintf("%s. PHÂN BỔ THEO %s", romanNumeral(sectionIdx), strings.ToUpper(friendlyColumnName(other.Query.GroupBy)))
		if other.Query.GroupByPeriod == "month" {
			h = fmt.Sprintf("%s. DIỄN BIẾN THEO THÁNG", romanNumeral(sectionIdx))
		}
		writeSectionTable(h, other)
		sectionIdx++
	}

	// 6. Mục cuối: Lưu ý chất lượng & phạm vi (gộp duy nhất 1 lần, không lặp lại!)
	cautionItems := []string{}
	seenCaution := map[string]bool{}
	addCaution := func(txt string) {
		clean := strings.TrimSpace(txt)
		if clean == "" || seenCaution[clean] {
			return
		}
		seenCaution[clean] = true
		cautionItems = append(cautionItems, clean)
	}
	if readyNote != nil && readyNote.Brief != nil {
		for _, c := range readyNote.Brief.Cautions {
			addCaution(c)
		}
	}
	if len(cautionItems) == 0 {
		for _, w := range a.Result.Warnings {
			addCaution(w)
		}
	}
	if len(cautionItems) > 0 {
		body.WriteString(docxSectionHeading(fmt.Sprintf("%s. LƯU Ý CHẤT LƯỢNG DỮ LIỆU & PHẠM VI", romanNumeral(sectionIdx))))
		for _, c := range cautionItems {
			body.WriteString(docxP(docxRun("•  ", true, false, 21, "92400E")+docxRun(c, false, false, 21, "475569"), "both", 0, 55, false))
		}
	}

	// 7. Chân trang xác nhận & chữ ký chuẩn văn bản báo cáo
	body.WriteString(docxP("", "left", 100, 60, false))
	leftFoot := docxP(docxRun("Thông tin truy vết dữ liệu:", true, false, 19, "334155"), "left", 0, 30, false) +
		docxP(docxRun(fmt.Sprintf("• Mã kiểm chứng nguồn (SHA-256): %s…", a.DatasetHash[:16]), false, false, 18, "64748B"), "left", 0, 20, false) +
		docxP(docxRun("• Toàn bộ số liệu tính chính xác bằng số hữu tỷ (Go big.Rat).", false, false, 18, "64748B"), "left", 0, 0, false)
	rightFoot := docxP(docxRun("Ngày "+reportDate, false, true, 20, "334155"), "center", 0, 30, false) +
		docxP(docxRun("NGƯỜI LẬP BÁO CÁO", true, false, 21, "1E293B"), "center", 0, 25, false) +
		docxP(docxRun("(Ký, ghi rõ họ tên)", false, true, 18, "64748B"), "center", 0, 0, false)
	body.WriteString(docxBorderlessTwoCol(leftFoot, rightFoot))

	docXML := `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>` +
		`<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>` +
		body.String() +
		`<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1020" w:right="1134" w:bottom="1020" w:left="1134"/></w:sectPr>` +
		`</w:body></w:document>`

	stylesXML := `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>` +
		`<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">` +
		`<w:docDefaults><w:rPrDefault><w:rPr>` +
		`<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>` +
		`<w:sz w:val="22"/><w:szCs w:val="22"/><w:color w:val="1E293B"/>` +
		`</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>` +
		`<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>` +
		`</w:styles>`

	contentTypes := `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>` +
		`<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">` +
		`<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>` +
		`<Default Extension="xml" ContentType="application/xml"/>` +
		`<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>` +
		`<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>` +
		`</Types>`

	rootRels := `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>` +
		`<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">` +
		`<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>` +
		`</Relationships>`

	docRels := `<?xml version="1.0" encoding="UTF-8" standalone="yes"?>` +
		`<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">` +
		`<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>` +
		`</Relationships>`

	var buf bytes.Buffer
	zw := zip.NewWriter(&buf)
	files := map[string]string{
		"[Content_Types].xml":          contentTypes,
		"_rels/.rels":                  rootRels,
		"word/_rels/document.xml.rels": docRels,
		"word/styles.xml":              stylesXML,
		"word/document.xml":            docXML,
	}
	for name, content := range files {
		fw, err := zw.Create(name)
		if err != nil {
			return nil, err
		}
		if _, err = fw.Write([]byte(content)); err != nil {
			return nil, err
		}
	}
	if err := zw.Close(); err != nil {
		return nil, err
	}
	return buf.Bytes(), nil
}
