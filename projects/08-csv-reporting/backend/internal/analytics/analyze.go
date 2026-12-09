// Package analytics tính toán xác định bằng số hữu tỷ, độc lập HTTP/database/LLM.
package analytics

import (
	"fmt"
	"math/big"
	"sort"
	"strings"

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
	if len(query.Filters) > 3 {
		return fail("Tối đa 3 điều kiện lọc, kết hợp AND.")
	}
	for _, f := range query.Filters {
		index, exists := indices[f.Column]
		if !exists {
			return fail("Cột lọc không có trong CSV.")
		}
		switch f.Operator {
		case "eq", "contains":
		case "gte", "lte":
			if _, valid := domain.Number(f.Value); !valid {
				return fail("Giá trị lọc số cần số thập phân dùng dấu chấm.")
			}
			// Không để thứ tự các bộ lọc làm thay đổi việc phát hiện ô không phải số.
			for _, row := range dataset.Rows {
				if _, valid := domain.Number(row.Cells[index]); !valid {
					return fail(fmt.Sprintf("Lọc số yêu cầu cột %s không có ô thiếu/sai số; gặp bản ghi %d.", f.Column, row.Record))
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
		for _, f := range query.Filters {
			cell := strings.TrimSpace(row.Cells[indices[f.Column]])
			value := strings.TrimSpace(f.Value)
			switch f.Operator {
			case "eq":
				matches = cell == value
			case "contains":
				matches = strings.Contains(strings.ToLower(cell), strings.ToLower(value))
			default:
				a, _ := domain.Number(cell)
				b, _ := domain.Number(value)
				if f.Operator == "gte" {
					matches = a.Cmp(b) >= 0
				} else {
					matches = a.Cmp(b) <= 0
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
		if groupIndex >= 0 {
			key = strings.TrimSpace(row.Cells[groupIndex])
		}
		if groups[key] == nil {
			groups[key] = &accumulator{key: key, missing: groupIndex >= 0 && key == ""}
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
		compare := ordered[i].value(query.Metric).Cmp(ordered[j].value(query.Metric))
		if compare == 0 {
			return ordered[i].key < ordered[j].key
		}
		return compare > 0
	})
	result.Overall = domain.Format(overall.value(query.Metric))
	for i, g := range ordered {
		result.Groups = append(result.Groups, domain.Group{ID: fmt.Sprintf("g%03d", i+1), Key: g.key, Missing: g.missing, Count: g.count, Value: domain.Format(g.value(query.Metric)), Records: g.records})
	}
	result.Facts = append(result.Facts, domain.Fact{ID: "coverage", Text: fmt.Sprintf("Dùng %d/%d dòng nguồn; %d dòng ngoài bộ lọc, %d ô thiếu và %d ô sai số bị loại.", result.UsedRows, result.TotalRows, result.FilteredRows, result.MissingRows, result.InvalidRows)})
	result.Facts = append(result.Facts, domain.Fact{ID: "overall", Text: fmt.Sprintf("%s trên toàn bộ dòng được dùng: %s.", domain.MetricLabel(query.Metric), result.Overall.Display)})
	for i, g := range result.Groups {
		if i >= 5 {
			break
		}
		label := g.Key
		if groupIndex < 0 {
			label = "Toàn bộ"
		} else if g.Missing {
			label = "(nhóm trống)"
		}
		result.Facts = append(result.Facts, domain.Fact{ID: "group-" + g.ID, GroupID: g.ID, Text: fmt.Sprintf("Nhóm %q có %s = %s, từ %d dòng nguồn.", label, strings.ToLower(domain.MetricLabel(query.Metric)), g.Value.Display, g.Count)})
	}
	if len(result.Excluded) > 0 {
		result.Warnings = append(result.Warnings, "Có dòng bị loại do ô thiếu/sai số; đây không phải kết quả trên toàn bộ dữ liệu.")
	}
	if result.Overall.Rounded {
		result.Warnings = append(result.Warnings, "Số hiển thị làm tròn 6 chữ số thập phân; phân số chính xác được giữ trong JSON.")
	}
	result.Warnings = append(result.Warnings, "Tổng hợp mô tả dữ liệu; không chứng minh nguyên nhân và không tự suy ra đơn vị tiền.")
	return result, nil
}
