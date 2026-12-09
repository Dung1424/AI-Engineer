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
