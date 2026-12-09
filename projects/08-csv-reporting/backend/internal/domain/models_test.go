package domain

import "testing"

func TestNumberGrammarAndExactDisplay(t *testing.T) {
	for _, value := range []string{"1,200", "NaN", "1e3", "0x10", "1/3", "₫100", "1.1234567", "12345678901234567"} {
		if _, ok := Number(value); ok {
			t.Fatalf("Không được đoán số: %s", value)
		}
	}
	value, ok := Number(" -0.125 ")
	if !ok || Format(value).Exact != "-1/8" || Format(value).Display != "-0.125" {
		t.Fatal("Đọc số âm sai")
	}
}
func TestSelectionRejectsUnknownAndDuplicateIDs(t *testing.T) {
	facts := []Fact{{ID: "coverage", Text: "Kết quả đã tính"}}
	for _, ids := range [][]string{{}, {"fake"}, {"coverage", "coverage"}} {
		if CheckSelection(ids, facts) == nil {
			t.Fatal("Chấp nhận ID sai")
		}
	}
	if CheckSelection([]string{"coverage"}, facts) != nil {
		t.Fatal("Không nhận ID đã kiểm")
	}
}
