// Package analytics tính toán xác định bằng số hữu tỷ, độc lập HTTP/database/LLM.
package analytics

import (
	"fmt"
	"math"
	"math/big"
	"sort"
	"strings"
	"time"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

const Engine = "exact-rational-v1"

type accumulator struct {
	key           string
	missing       bool
	count         int
	sum, min, max *big.Rat
	records       []int
}

func (a *accumulator) add(number *big.Rat, record int) {
	if a.count == 0 {
		a.sum = new(big.Rat)
		a.min = new(big.Rat).Set(number)
		a.max = new(big.Rat).Set(number)
	}
	a.sum.Add(a.sum, number)
	if number.Cmp(a.min) < 0 {
		a.min.Set(number)
	}
	if number.Cmp(a.max) > 0 {
		a.max.Set(number)
	}
	a.count++
	a.records = append(a.records, record)
}
func (a *accumulator) value(metric string) *big.Rat {
	switch metric {
	case "count":
		return new(big.Rat).SetInt64(int64(a.count))
	case "sum":
		return a.sum
	case "mean":
		return new(big.Rat).Quo(a.sum, new(big.Rat).SetInt64(int64(a.count)))
	case "min":
		return a.min
	default:
		return a.max
	}
}
func Normalize(query domain.Query) domain.Query {
	if query.Filters == nil {
		query.Filters = []domain.Filter{}
	}
	return query
}
func Analyze(dataset domain.Dataset, query domain.Query) (domain.Result, error) {
	query = Normalize(query)
	result := domain.Result{Engine: Engine, TotalRows: dataset.RowCount, Groups: []domain.Group{}, Excluded: []domain.Excluded{}, Facts: []domain.Fact{}, Warnings: []string{}}
	fail := func(message string) (domain.Result, error) { return result, domain.Fail("invalid_query", message, 422) }
	indices := map[string]int{}
	for i, c := range dataset.Columns {
		indices[c.Name] = i
	}
	if domain.MetricLabel(query.Metric) == "" {
		return fail("Phép tính cần là count, sum, mean, min hoặc max.")
	}
	if query.InvalidPolicy != "reject" && query.InvalidPolicy != "exclude" {
		return fail("Chọn dừng khi ô lỗi hoặc loại ô lỗi có ghi nhận.")
	}
	valueIndex, ok := indices[query.ValueColumn]
	if query.Metric != "count" && !ok {
		return fail("Cần chọn cột giá trị có trong CSV.")
	}
	if query.Metric == "count" && query.ValueColumn != "" {
		return fail("Đếm dòng không cần cột giá trị.")
	}
	groupIndex := -1
	if query.GroupBy != "" {
		var exists bool
		groupIndex, exists = indices[query.GroupBy]
		if !exists {
			return fail("Cột nhóm không có trong CSV.")
		}
	}
	if query.GroupByPeriod != "" && query.GroupByPeriod != "month" {
		return fail("Chu kỳ nhóm chỉ hỗ trợ để trống hoặc month (theo tháng).")
	}
	if query.GroupByPeriod == "month" {
		if groupIndex < 0 {
			return fail("Cần chọn cột ngày trước khi nhóm theo tháng.")
		}
		if dataset.Columns[groupIndex].Kind != "date" && dataset.Columns[groupIndex].Dates == 0 {
			return fail(fmt.Sprintf("Cột %s không phải định dạng ngày để nhóm theo tháng.", query.GroupBy))
		}
	}
	if len(query.Filters) > 3 {
		return fail("Tối đa 3 điều kiện lọc, kết hợp AND.")
	}
	dateFilters := map[int]time.Time{}
	for idx, f := range query.Filters {
		index, exists := indices[f.Column]
		if !exists {
			return fail("Cột lọc không có trong CSV.")
		}
		switch f.Operator {
		case "eq", "contains":
		case "gte", "lte":
			col := dataset.Columns[index]
			if col.Kind == "date" {
				parsed, ok := domain.ParseDate(f.Value)
				if !ok {
					return fail("Giá trị lọc ngày cần đúng định dạng YYYY-MM-DD hoặc DD/MM/YYYY.")
				}
				for _, row := range dataset.Rows {
					if _, valid := domain.ParseDate(row.Cells[index]); !valid {
						return fail(fmt.Sprintf("Lọc ngày yêu cầu cột %s không có ô thiếu/sai ngày; gặp bản ghi %d.", f.Column, row.Record))
					}
				}
				dateFilters[idx] = parsed
			} else {
				if _, valid := domain.Number(f.Value); !valid {
					return fail("Giá trị lọc số cần số thập phân dùng dấu chấm.")
				}
				// Không để thứ tự các bộ lọc làm thay đổi việc phát hiện ô không phải số.
				for _, row := range dataset.Rows {
					if _, valid := domain.Number(row.Cells[index]); !valid {
						return fail(fmt.Sprintf("Lọc số yêu cầu cột %s không có ô thiếu/sai số; gặp bản ghi %d.", f.Column, row.Record))
					}
				}
			}
		default:
			return fail("Toán tử lọc không được hỗ trợ.")
		}
		if len([]rune(f.Value)) > 2000 {
			return fail("Giá trị lọc quá dài.")
		}
	}
	groups := map[string]*accumulator{}
	overall := &accumulator{}
	for _, row := range dataset.Rows {
		matches := true
		for idx, f := range query.Filters {
			cell := strings.TrimSpace(domain.NormalizeNFC(row.Cells[indices[f.Column]]))
			value := strings.TrimSpace(domain.NormalizeNFC(f.Value))
			switch f.Operator {
			case "eq":
				matches = cell == value
			case "contains":
				matches = strings.Contains(strings.ToLower(cell), strings.ToLower(value))
			default:
				if targetDate, isDate := dateFilters[idx]; isDate {
					cellDate, _ := domain.ParseDate(cell)
					if f.Operator == "gte" {
						matches = !cellDate.Before(targetDate)
					} else {
						matches = !cellDate.After(targetDate)
					}
				} else {
					a, _ := domain.Number(cell)
					b, _ := domain.Number(value)
					if f.Operator == "gte" {
						matches = a.Cmp(b) >= 0
					} else {
						matches = a.Cmp(b) <= 0
					}
				}
			}
			if !matches {
				break
			}
		}
		if !matches {
			result.FilteredRows++
			continue
		}
		result.MatchedRows++
		number := new(big.Rat)
		if query.Metric != "count" {
			text := strings.TrimSpace(row.Cells[valueIndex])
			var valid bool
			number, valid = domain.Number(text)
			if !valid {
				reason := "invalid_number"
				if text == "" {
					reason = "missing_value"
					result.MissingRows++
				} else {
					result.InvalidRows++
				}
				result.Excluded = append(result.Excluded, domain.Excluded{Record: row.Record, Reason: reason})
				continue
			}
		}
		key := ""
		isMissingGroup := false
		if groupIndex >= 0 {
			rawKey := strings.TrimSpace(row.Cells[groupIndex])
			if rawKey == "" {
				isMissingGroup = true
			} else if query.GroupByPeriod == "month" {
				if ym, ok := domain.YearMonth(rawKey); ok {
					key = ym
				} else {
					key = "(ngày không hợp lệ)"
				}
			} else {
				key = rawKey
			}
		}
		if groups[key] == nil {
			groups[key] = &accumulator{key: key, missing: isMissingGroup}
		}
		groups[key].add(number, row.Record)
		overall.add(number, row.Record)
		result.UsedRows++
	}
	if query.InvalidPolicy == "reject" && len(result.Excluded) > 0 {
		return result, domain.Fail("invalid_values", fmt.Sprintf("Có %d ô thiếu và %d ô sai số trong các dòng khớp lọc. Chọn loại ô lỗi có ghi nhận hoặc sửa CSV.", result.MissingRows, result.InvalidRows), 422)
	}
	if overall.count == 0 {
		return result, domain.Fail("no_usable_rows", "Không còn dòng hợp lệ sau khi lọc và xử lý ô lỗi.", 422)
	}
	if len(groups) > 50 {
		return result, domain.Fail("too_many_groups", "Kết quả vượt 50 nhóm; hãy chọn cột khác hoặc thu hẹp bộ lọc. Không tự cắt nhóm.", 422)
	}
	ordered := make([]*accumulator, 0, len(groups))
	for _, g := range groups {
		ordered = append(ordered, g)
	}
	sort.Slice(ordered, func(i, j int) bool {
		if query.GroupByPeriod == "month" {
			return ordered[i].key < ordered[j].key
		}
		compare := ordered[i].value(query.Metric).Cmp(ordered[j].value(query.Metric))
		if compare == 0 {
			return ordered[i].key < ordered[j].key
		}
		return compare > 0
	})
	overallVal := overall.value(query.Metric)
	result.Overall = domain.Format(overallVal)
	canShare := (query.Metric == "sum" || query.Metric == "count") && overallVal.Sign() > 0 && groupIndex >= 0
	var shares []float64
	if canShare {
		vals := make([]*big.Rat, len(ordered))
		for i, g := range ordered {
			vals[i] = g.value(query.Metric)
		}
		shares = roundSharesTo100(vals, overallVal)
	}
	for i, g := range ordered {
		gVal := g.value(query.Metric)
		var share *float64
		if canShare && i < len(shares) {
			v := shares[i]
			share = &v
		}
		result.Groups = append(result.Groups, domain.Group{ID: fmt.Sprintf("g%03d", i+1), Key: g.key, Missing: g.missing, Count: g.count, Value: domain.Format(gVal), SharePct: share, Records: g.records})
	}
	result.Facts = append(result.Facts, domain.Fact{ID: "coverage", Text: fmt.Sprintf("Phạm vi tính toán: %d/%d dòng dữ liệu (%d ngoài bộ lọc, %d ô thiếu, %d ô sai số).", result.UsedRows, result.TotalRows, result.FilteredRows, result.MissingRows, result.InvalidRows)})
	result.Facts = append(result.Facts, domain.Fact{ID: "overall", Text: fmt.Sprintf("%s trên toàn bộ dữ liệu đạt %s.", domain.MetricLabel(query.Metric), formatDisplayVN(result.Overall.Display))})
	for i, g := range result.Groups {
		if i >= 5 {
			break
		}
		label := g.Key
		if groupIndex < 0 {
			label = "Toàn bộ"
		} else if g.Missing {
			label = "(chưa phân loại)"
		}
		shareNote := ""
		if g.SharePct != nil {
			shareNote = fmt.Sprintf(" (chiếm %s%%)", strings.ReplaceAll(fmt.Sprintf("%.1f", *g.SharePct), ".", ","))
		}
		result.Facts = append(result.Facts, domain.Fact{ID: "group-" + g.ID, GroupID: g.ID, Text: fmt.Sprintf("Nhóm %q đạt %s%s với %d dòng dữ liệu.", label, formatDisplayVN(g.Value.Display), shareNote, g.Count)})
	}
	if len(result.Excluded) > 0 {
		result.Warnings = append(result.Warnings, "Có dòng bị loại do ô thiếu/sai số; đây không phải kết quả trên toàn bộ dữ liệu.")
	}
	if dataset.DuplicateRows > 0 {
		result.Warnings = append(result.Warnings, fmt.Sprintf("Bảng nguồn có %d dòng trùng lặp hoàn toàn; nên kiểm tra lại trước khi tổng hợp doanh thu.", dataset.DuplicateRows))
	}
	if query.Metric != "count" && valueIndex >= 0 && dataset.Columns[valueIndex].Outliers > 0 {
		result.Warnings = append(result.Warnings, fmt.Sprintf("Cột %s có %d giá trị ngoại lai (IQR outlier); nên mở dòng nguồn kiểm tra đơn bất thường.", query.ValueColumn, dataset.Columns[valueIndex].Outliers))
	}
	if result.Overall.Rounded {
		result.Warnings = append(result.Warnings, "Số hiển thị làm tròn 6 chữ số thập phân; phân số chính xác được giữ trong JSON.")
	}
	result.Warnings = append(result.Warnings, "Tổng hợp mô tả dữ liệu; không chứng minh nguyên nhân và không tự suy ra đơn vị tiền.")
	return result, nil
}

// roundSharesTo100 làm tròn tỷ trọng từng nhóm về 1 chữ số thập phân theo thuật toán phần dư lớn nhất
// (Largest Remainder) để tổng tỷ trọng luôn đúng 100,0% khi tất cả nhóm đều không âm.
func roundSharesTo100(values []*big.Rat, total *big.Rat) []float64 {
	n := len(values)
	out := make([]float64, n)
	if n == 0 || total == nil || total.Sign() <= 0 {
		return out
	}
	hasNegative := false
	for _, v := range values {
		if v.Sign() < 0 {
			hasNegative = true
			break
		}
	}
	if hasNegative {
		for i, v := range values {
			ratio := new(big.Rat).Quo(v, total)
			ratio.Mul(ratio, big.NewRat(100, 1))
			f, _ := ratio.Float64()
			out[i] = math.Round(f*10) / 10
		}
		return out
	}

	type item struct {
		idx       int
		floor     int64
		remainder *big.Rat
		val       *big.Rat
	}
	items := make([]item, n)
	var sumFloor int64
	thousand := big.NewRat(1000, 1)
	for i, v := range values {
		// rawTenths = v * 1000 / total (tính bằng số hữu tỷ chính xác tuyệt đối)
		rawTenths := new(big.Rat).Mul(v, thousand)
		rawTenths.Quo(rawTenths, total)
		q := new(big.Int).Quo(rawTenths.Num(), rawTenths.Denom())
		fl := q.Int64()
		rem := new(big.Rat).Sub(rawTenths, new(big.Rat).SetInt64(fl))
		items[i] = item{idx: i, floor: fl, remainder: rem, val: v}
		sumFloor += fl
	}
	diff := int(1000 - sumFloor)
	if diff > 0 {
		order := make([]int, n)
		for i := range order {
			order[i] = i
		}
		sort.Slice(order, func(a, b int) bool {
			ia, ib := items[order[a]], items[order[b]]
			if cmp := ia.remainder.Cmp(ib.remainder); cmp != 0 {
				return cmp > 0
			}
			if cmp := ia.val.Cmp(ib.val); cmp != 0 {
				return cmp > 0
			}
			return ia.idx < ib.idx
		})
		for k := 0; k < diff && k < n; k++ {
			items[order[k]].floor++
		}
	}
	for _, it := range items {
		out[it.idx] = float64(it.floor) / 10.0
	}
	return out
}

func formatDisplayVN(raw string) string {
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
