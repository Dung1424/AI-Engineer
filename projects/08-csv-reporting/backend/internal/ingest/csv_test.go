package ingest

import (
	"strings"
	"testing"
)

func TestBOMSemicolonQuotedNewlineAndSourceLine(t *testing.T) {
	d, err := Parse([]byte("\ufeffname;amount\r\n\"Hai\ndòng\";0.1\r\nB;0.2\r\n"), "Mẫu", "semicolon")
	if err != nil {
		t.Fatal(err)
	}
	if d.RowCount != 2 || d.Rows[0].Line != 2 || d.Rows[1].Line != 4 || d.Rows[0].Cells[0] != "Hai\ndòng" {
		t.Fatalf("Nguồn dòng sai: %+v", d.Rows)
	}
	if d.Columns[1].Kind != "number" {
		t.Fatal("Hồ sơ số sai")
	}
}
func TestMalformedCSVRejected(t *testing.T) {
	cases := map[string][]byte{"duplicate_header": []byte("name,NAME\nA,B\n"), "ragged": []byte("a,b\n1,2,3\n"), "empty": []byte("a,b\n"), "single_column": []byte("one\nhello\n"), "invalid_utf8": {0xff, 0xfe}, "nul": []byte("a,b\n1,\x00\n"), "large": []byte(strings.Repeat("x", MaxBytes+1)), "long_cell": []byte("a,b\n1," + strings.Repeat("x", 2001) + "\n"), "many_rows": []byte("a,b\n" + strings.Repeat("1,2\n", 5001))}
	for name, data := range cases {
		t.Run(name, func(t *testing.T) {
			if _, err := Parse(data, "Mẫu", "comma"); err == nil {
				t.Fatal("CSV lỗi được chấp nhận")
			}
		})
	}
}
func TestHashIncludesDelimiterAndTitleDoesNotChangeIdentity(t *testing.T) {
	data := []byte("a,b;c\n1,2;3\n")
	a, _ := Parse(data, "Một", "comma")
	b, _ := Parse(data, "Hai", "comma")
	c, err := Parse(data, "Ba", "semicolon")
	if err != nil {
		t.Fatal(err)
	}
	if a.Hash != b.Hash || a.Hash == c.Hash {
		t.Fatal("Dấu phân cách phải thuộc định danh nguồn")
	}
}
func TestDateKindDuplicatesOutliersAndSampleValues(t *testing.T) {
	csvText := "date,category,amount\n2026-10-01,Sách,100\n2026-10-01,Sách,100\n2026-10-05,Sách,110\n2026-11-02,Khóa học,120\n2026-11-08,Khóa học,105\n2026-11-12,Khóa học,9000\n"
	d, err := Parse([]byte(csvText), "Chất lượng", "comma")
	if err != nil {
		t.Fatal(err)
	}
	if d.DuplicateRows != 1 {
		t.Fatalf("Đếm sai dòng trùng: %d", d.DuplicateRows)
	}
	if d.Columns[0].Kind != "date" || d.Columns[0].Dates != 6 {
		t.Fatalf("Không nhận diện được cột ngày: %+v", d.Columns[0])
	}
	if d.Columns[2].Outliers != 1 {
		t.Fatalf("Không phát hiện outlier 9000: %+v", d.Columns[2])
	}
	if len(d.Columns[1].SampleValues) != 2 {
		t.Fatalf("Thiếu giá trị mẫu cột danh mục: %+v", d.Columns[1].SampleValues)
	}
}
func TestAutoDelimiterAndCombineUnionLeftJoinAndIndependent(t *testing.T) {
	// 1. Auto-detect dấu chấm phẩy
	semi, err := Parse([]byte("name;amount\nA;10\nB;20\n"), "Tự nhận diện", "auto")
	if err != nil || semi.Delimiter != "semicolon" || semi.RowCount != 2 {
		t.Fatalf("Auto-detect semicolon lỗi: %+v, err=%v", semi, err)
	}

	// 2. Union 2 file cùng cấu trúc
	merged, err := Combine([]RawFile{
		{Name: "t9.csv", Data: []byte("date,amount\n2026-09-01,100\n")},
		{Name: "t10.csv", Data: []byte("amount,date\n200,2026-10-01\n")},
	}, "", "auto")
	if err != nil || len(merged) != 1 || merged[0].Relation == nil || merged[0].Relation.Mode != "union" || merged[0].RowCount != 2 {
		t.Fatalf("Union 2 file lỗi: %+v, err=%v", merged, err)
	}

	// 3. Left Join 2 file có khóa chung customer_id
	joined, err := Combine([]RawFile{
		{Name: "orders.csv", Data: []byte("order_id,customer_id,amount\nO1,C1,100\nO2,C2,200\nO3,C9,50\n")},
		{Name: "customers.csv", Data: []byte("customer_id,segment\nC1,VIP\nC2,Thường\n")},
	}, "", "auto")
	if err != nil || len(joined) != 1 || joined[0].Relation == nil || joined[0].Relation.Mode != "left_join" {
		t.Fatalf("Left Join lỗi: %+v, err=%v", joined, err)
	}
	if joined[0].Relation.JoinKey != "customer_id" || joined[0].Relation.MatchedRows != 2 || joined[0].Relation.TotalRows != 3 {
		t.Fatalf("Thống kê khớp Join sai: %+v", joined[0].Relation)
	}

	// 4. 2 file không liên quan -> trả về 2 bảng độc lập
	separate, err := Combine([]RawFile{
		{Name: "orders.csv", Data: []byte("order_id,amount\nO1,100\n")},
		{Name: "expenses.csv", Data: []byte("expense_code,cost\nE1,50\n")},
	}, "", "auto")
	if err != nil || len(separate) != 2 {
		t.Fatalf("2 file không liên quan phải tách 2 bảng: %d, err=%v", len(separate), err)
	}
}
