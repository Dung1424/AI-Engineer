package analytics

import (
	"github.com/ai-engineer/csv-reporting/internal/domain"
	"github.com/ai-engineer/csv-reporting/internal/ingest"
	"testing"
)

func source(t *testing.T, text string) domain.Dataset {
	t.Helper()
	d, err := ingest.Parse([]byte(text), "Kiểm thử", "comma")
	if err != nil {
		t.Fatal(err)
	}
	return d
}
func query(metric string) domain.Query {
	return domain.Query{Metric: metric, ValueColumn: "amount", GroupBy: "category", InvalidPolicy: "reject"}
}
func TestExactDecimalsAndWeightedMean(t *testing.T) {
	d := source(t, "category,amount\nA,0.1\nA,0.2\nB,0.9\n")
	result, err := Analyze(d, query("sum"))
	if err != nil {
		t.Fatal(err)
	}
	if result.Overall.Exact != "6/5" || result.Groups[1].Value.Display != "0.3" {
		t.Fatalf("Tính sai số thập phân: %+v", result)
	}
	result, err = Analyze(d, query("mean"))
	if err != nil {
		t.Fatal(err)
	}
	// 0.4 là trung bình của ba dòng, không lấy trung bình hai trung bình nhóm (0.525).
	if result.Overall.Display != "0.4" || result.Groups[1].Value.Display != "0.15" {
		t.Fatalf("Trung bình sai trọng số: %+v", result)
	}
}
func TestRoundingKeepsExactFraction(t *testing.T) {
	result, err := Analyze(source(t, "category,amount\nA,0\nA,0\nA,1\n"), query("mean"))
	if err != nil {
		t.Fatal(err)
	}
	if result.Overall.Exact != "1/3" || result.Overall.Display != "0.333333" || !result.Overall.Rounded {
		t.Fatalf("Mất phân số gốc: %+v", result.Overall)
	}
}
func TestMissingInvalidAndNegativeValues(t *testing.T) {
	d := source(t, "category,amount\nA,2.5\nA,\nB,NaN\nB,-1.25\nB,\"1,200\"\n")
	q := query("sum")
	if _, err := Analyze(d, q); err == nil {
		t.Fatal("Không được tự bỏ ô lỗi")
	}
	q.InvalidPolicy = "exclude"
	result, err := Analyze(d, q)
	if err != nil {
		t.Fatal(err)
	}
	if result.UsedRows != 2 || result.MissingRows != 1 || result.InvalidRows != 2 || result.Overall.Exact != "5/4" {
		t.Fatalf("Loại dòng sai: %+v", result)
	}
	if result.TotalRows != result.UsedRows+result.FilteredRows+result.MissingRows+result.InvalidRows {
		t.Fatal("Số dòng không đối soát được")
	}
	if result.Groups[1].Value.Display != "-1.25" {
		t.Fatal("Số âm bị đổi")
	}
	if result.Groups[0].Records[0] != 1 || result.Groups[1].Records[0] != 4 {
		t.Fatal("Dẫn dòng nguồn sai")
	}
}
func TestFiltersAndCountRowsWithEmptyCells(t *testing.T) {
	d := source(t, "category,amount\nA,1\nA,\nB,3\n")
	q := domain.Query{Metric: "count", GroupBy: "category", InvalidPolicy: "reject", Filters: []domain.Filter{{Column: "category", Operator: "eq", Value: "A"}}}
	result, err := Analyze(d, q)
	if err != nil {
		t.Fatal(err)
	}
	if result.UsedRows != 2 || result.FilteredRows != 1 || result.Overall.Display != "2" {
		t.Fatalf("Đếm sai dòng: %+v", result)
	}
	q.Filters = []domain.Filter{{Column: "amount", Operator: "gte", Value: "1"}}
	if _, err := Analyze(d, q); err == nil {
		t.Fatal("Lọc số không được âm thầm bỏ ô trống")
	}
}
func TestGroupLimitAndStableTieOrdering(t *testing.T) {
	d := source(t, "category,amount\nB,1\nA,1\n,2\n")
	result, err := Analyze(d, query("sum"))
	if err != nil {
		t.Fatal(err)
	}
	if !result.Groups[0].Missing || result.Groups[1].Key != "A" || result.Groups[2].Key != "B" {
		t.Fatal("Thứ tự nhóm không ổn định")
	}
	d.Rows = []domain.Row{}
	for i := 0; i < 51; i++ {
		d.Rows = append(d.Rows, domain.Row{Record: i + 1, Cells: []string{domain.ID(), "1"}})
	}
	d.RowCount = 51
	if _, err := Analyze(d, query("sum")); err == nil {
		t.Fatal("Không được cắt mất nhóm thứ 51")
	}
}
func TestUnknownColumnsOperatorsAndNoRows(t *testing.T) {
	d := source(t, "category,amount\nA,1\n")
	cases := []domain.Query{query("median"), {Metric: "sum", ValueColumn: "missing", InvalidPolicy: "reject"}, {Metric: "sum", ValueColumn: "amount", InvalidPolicy: "guess"}, {Metric: "count", InvalidPolicy: "reject", Filters: []domain.Filter{{Column: "category", Operator: "sql", Value: "A"}}}, {Metric: "count", InvalidPolicy: "reject", Filters: []domain.Filter{{Column: "category", Operator: "eq", Value: "B"}}}}
	for _, q := range cases {
		if _, err := Analyze(d, q); err == nil {
			t.Fatalf("Chấp nhận query sai: %+v", q)
		}
	}
}
func TestMonthlyGroupingDateFilterAndSharePct(t *testing.T) {
	d := source(t, "date,category,amount\n2026-10-05,Sách,300\n2026-10-20,Khóa học,700\n2026-11-03,Sách,500\n2026-12-01,Khóa học,500\n")
	q := domain.Query{
		Metric:        "sum",
		ValueColumn:   "amount",
		GroupBy:       "date",
		GroupByPeriod: "month",
		InvalidPolicy: "reject",
		Filters:       []domain.Filter{{Column: "date", Operator: "gte", Value: "2026-10-01"}, {Column: "date", Operator: "lte", Value: "2026-11-30"}},
	}
	result, err := Analyze(d, q)
	if err != nil {
		t.Fatal(err)
	}
	if result.Overall.Display != "1500" || len(result.Groups) != 2 {
		t.Fatalf("Nhóm theo tháng/lọc ngày sai: %+v", result)
	}
	if result.Groups[0].Key != "2026-10" || result.Groups[0].SharePct == nil || *result.Groups[0].SharePct != 66.7 {
		t.Fatalf("Tỷ trọng tháng 10 sai: %+v", result.Groups[0])
	}
	if result.Groups[1].Key != "2026-11" || result.Groups[1].SharePct == nil || *result.Groups[1].SharePct != 33.3 {
		t.Fatalf("Tỷ trọng tháng 11 sai: %+v", result.Groups[1])
	}
}

func TestLargestRemainderSharesAlwaysSumTo100(t *testing.T) {
	// 3 nhóm bằng nhau (1/3 mỗi nhóm): làm tròn độc lập ra 33.3 * 3 = 99.9%,
	// Largest Remainder phải bù phần dư để tổng luôn đúng 100.0%.
	ds := domain.Dataset{
		RowCount: 3,
		Columns: []domain.Column{
			{Name: "region", Kind: "text"},
			{Name: "amount", Kind: "number", Numbers: 3},
		},
		Rows: []domain.Row{
			{Record: 1, Line: 2, Cells: []string{"Bắc", "10"}},
			{Record: 2, Line: 3, Cells: []string{"Trung", "10"}},
			{Record: 3, Line: 4, Cells: []string{"Nam", "10"}},
		},
	}
	res, err := Analyze(ds, domain.Query{Metric: "sum", ValueColumn: "amount", GroupBy: "region", InvalidPolicy: "reject"})
	if err != nil {
		t.Fatalf("Analyze lỗi: %v", err)
	}
	sumTenths := 0
	for _, g := range res.Groups {
		if g.SharePct == nil {
			t.Fatal("Thiếu share_pct")
		}
		sumTenths += int(*g.SharePct*10 + 0.5)
	}
	if sumTenths != 1000 {
		t.Fatalf("Tổng tỷ trọng phải đúng 100.0%% (1000 tenths), nhận %d", sumTenths)
	}
}
