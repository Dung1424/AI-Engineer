package ingest

import (
	"archive/zip"
	"bytes"
	"fmt"
	"strings"
	"testing"

	"github.com/ai-engineer/csv-reporting/internal/domain"
)

func buildTestXLSX(t *testing.T, sharedStrings []string, sheetXML string) []byte {
	t.Helper()
	var buf bytes.Buffer
	zw := zip.NewWriter(&buf)
	writeEntry := func(name, content string) {
		fw, err := zw.Create(name)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = fw.Write([]byte(content)); err != nil {
			t.Fatal(err)
		}
	}
	writeEntry("[Content_Types].xml", `<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
</Types>`)
	writeEntry("xl/workbook.xml", `<?xml version="1.0" encoding="UTF-8"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets><sheet name="Orders" sheetId="1" r:id="rId1"/></sheets>
</workbook>`)
	writeEntry("xl/_rels/workbook.xml.rels", `<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
</Relationships>`)
	writeEntry("xl/styles.xml", `<?xml version="1.0" encoding="UTF-8"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <cellXfs count="2">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
    <xf numFmtId="14" fontId="0" fillId="0" borderId="0" applyNumberFormat="1"/>
  </cellXfs>
</styleSheet>`)
	var sst strings.Builder
	sst.WriteString(`<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">`)
	for _, s := range sharedStrings {
		sst.WriteString(fmt.Sprintf(`<si><t>%s</t></si>`, s))
	}
	sst.WriteString(`</sst>`)
	writeEntry("xl/sharedStrings.xml", sst.String())
	writeEntry("xl/worksheets/sheet1.xml", sheetXML)
	if err := zw.Close(); err != nil {
		t.Fatal(err)
	}
	return buf.Bytes()
}

func TestParseXLSXWithDatesNFCAndMixedCSVJoin(t *testing.T) {
	// "Hòa" ở dạng NFD (macOS): H + o + \u0300 + a
	nfdHoa := "Ho\u0300a"
	nfcHoa := "Hòa"
	if domain.NormalizeNFC(nfdHoa) != nfcHoa {
		t.Fatalf("NormalizeNFC sai: %q != %q", domain.NormalizeNFC(nfdHoa), nfcHoa)
	}

	// Serial 46296 tương ứng 2026-10-01 (từ 1899-12-30)
	xlsxBytes := buildTestXLSX(t,
		[]string{"order_id", "customer_id", "date", "city", "amount"},
		`<?xml version="1.0" encoding="UTF-8"?>
<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <sheetData>
    <row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c><c r="C1" t="s"><v>2</v></c><c r="D1" t="s"><v>3</v></c><c r="E1" t="s"><v>4</v></c></row>
    <row r="2"><c r="A2" t="inlineStr"><is><t>ORD-1</t></is></c><c r="B2" t="inlineStr"><is><t>C1</t></is></c><c r="C2" s="1"><v>46296</v></c><c r="D2" t="inlineStr"><is><t>`+nfdHoa+`</t></is></c><c r="E2"><v>150000</v></c></row>
    <row r="3"><c r="A3" t="inlineStr"><is><t>ORD-2</t></is></c><c r="B3" t="inlineStr"><is><t>C2</t></is></c><c r="C3" s="1"><v>46297</v></c><c r="D3" t="inlineStr"><is><t>`+nfcHoa+`</t></is></c><c r="E3"><v>250000</v></c></row>
  </sheetData>
</worksheet>`,
	)

	ds, err := ParseXLSX(xlsxBytes, "Đơn Excel")
	if err != nil {
		t.Fatalf("ParseXLSX lỗi: %v", err)
	}
	if ds.RowCount != 2 || ds.Delimiter != "xlsx" {
		t.Fatalf("Kết quả ParseXLSX sai: %+v", ds)
	}
	if ds.Rows[0].Cells[2] != "2026-10-01" {
		t.Fatalf("Không chuyển đổi đúng Excel serial date: %q", ds.Rows[0].Cells[2])
	}
	if ds.Rows[0].Cells[3] != nfcHoa || ds.Rows[1].Cells[3] != nfcHoa {
		t.Fatalf("Không chuẩn hóa NFC tiếng Việt: %q vs %q", ds.Rows[0].Cells[3], ds.Rows[1].Cells[3])
	}
	if ds.Columns[3].Distinct != 1 {
		t.Fatalf("Chuỗi NFD và NFC phải gộp về 1 giá trị duy nhất, nhận %d", ds.Columns[3].Distinct)
	}

	// Ghép lẫn 1 file Excel .xlsx + 1 file CSV!
	csvCustomers := []byte("customer_id,segment\nC1,VIP\nC2,Thường\n")
	combined, err := Combine([]RawFile{
		{Name: "orders.xlsx", Data: xlsxBytes},
		{Name: "customers.csv", Data: csvCustomers},
	}, "", "auto")
	if err != nil {
		t.Fatalf("Combine XLSX + CSV lỗi: %v", err)
	}
	if len(combined) != 1 || combined[0].Relation == nil || combined[0].Relation.Mode != "left_join" {
		t.Fatalf("Không tự Left Join giữa XLSX và CSV: %+v", combined)
	}
	if combined[0].Relation.MatchedRows != 2 {
		t.Fatalf("Khớp dòng sai: %+v", combined[0].Relation)
	}
}
