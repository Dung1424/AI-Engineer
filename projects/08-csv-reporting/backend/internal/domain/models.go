package domain

import (
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"math/big"
	"regexp"
	"strings"
	"time"
)

type Error struct {
	Code    string
	Message string
	Status  int
}

func (e *Error) Error() string                    { return e.Message }
func Fail(code, message string, status int) error { return &Error{code, message, status} }
func ID() string {
	var b [16]byte
	if _, err := rand.Read(b[:]); err != nil {
		panic(err)
	}
	return hex.EncodeToString(b[:])
}
func Now() string { return time.Now().UTC().Format(time.RFC3339Nano) }

type Row struct {
	Record int      `json:"record"`
	Line   int      `json:"line"`
	Cells  []string `json:"cells"`
}
type Column struct {
	Name       string `json:"name"`
	Kind       string `json:"kind"`
	Missing    int    `json:"missing"`
	Numbers    int    `json:"numbers"`
	NonNumeric int    `json:"non_numeric"`
	Distinct   int    `json:"distinct"`
}
type Dataset struct {
	ID        string   `json:"id"`
	Title     string   `json:"title"`
	Hash      string   `json:"hash"`
	Delimiter string   `json:"delimiter"`
	CreatedAt string   `json:"created_at"`
	RowCount  int      `json:"row_count"`
	Columns   []Column `json:"columns"`
	Rows      []Row    `json:"rows"`
}
type Filter struct {
	Column   string `json:"column"`
	Operator string `json:"operator"`
	Value    string `json:"value"`
}
type Query struct {
	Metric        string   `json:"metric"`
	ValueColumn   string   `json:"value_column"`
	GroupBy       string   `json:"group_by"`
	InvalidPolicy string   `json:"invalid_policy"`
	Filters       []Filter `json:"filters"`
}
type Value struct {
	Exact   string `json:"exact"`
	Display string `json:"display"`
	Rounded bool   `json:"rounded"`
}
type Group struct {
	ID      string `json:"id"`
	Key     string `json:"key"`
	Missing bool   `json:"missing"`
	Count   int    `json:"count"`
	Value   Value  `json:"value"`
	Records []int  `json:"records"`
}
type Excluded struct {
	Record int    `json:"record"`
	Reason string `json:"reason"`
}
type Fact struct {
	ID      string `json:"id"`
	Text    string `json:"text"`
	GroupID string `json:"group_id,omitempty"`
}
type Result struct {
	Engine       string     `json:"engine"`
	TotalRows    int        `json:"total_rows"`
	MatchedRows  int        `json:"matched_rows"`
	UsedRows     int        `json:"used_rows"`
	FilteredRows int        `json:"filtered_rows"`
	MissingRows  int        `json:"missing_rows"`
	InvalidRows  int        `json:"invalid_rows"`
	Overall      Value      `json:"overall"`
	Groups       []Group    `json:"groups"`
	Excluded     []Excluded `json:"excluded"`
	Facts        []Fact     `json:"facts"`
	Warnings     []string   `json:"warnings"`
}
type Analysis struct {
	ID          string `json:"id"`
	DatasetID   string `json:"dataset_id"`
	DatasetHash string `json:"dataset_hash"`
	CreatedAt   string `json:"created_at"`
	Query       Query  `json:"query"`
	Result      Result `json:"result"`
}
type Note struct {
	ID              string   `json:"id"`
	AnalysisID      string   `json:"analysis_id"`
	Provider        string   `json:"provider"`
	Status          string   `json:"status"`
	SelectedFactIDs []string `json:"selected_fact_ids"`
	Engine          string   `json:"engine"`
	Fingerprint     string   `json:"fingerprint"`
	Error           string   `json:"error"`
	Revision        int      `json:"revision"`
	ReviewStatus    string   `json:"review_status"`
	ReviewNote      string   `json:"review_note"`
	CreatedAt       string   `json:"created_at"`
}

// Không đoán dấu phân cách hàng nghìn, số mũ, NaN hoặc đơn vị tiền từ một chuỗi.
var decimal = regexp.MustCompile(`^[+-]?[0-9]{1,16}(\.[0-9]{1,6})?$`)

func Number(text string) (*big.Rat, bool) {
	text = strings.TrimSpace(text)
	if !decimal.MatchString(text) {
		return nil, false
	}
	value, ok := new(big.Rat).SetString(text)
	return value, ok
}
func Format(value *big.Rat) Value {
	display := value.FloatString(6)
	display = strings.TrimRight(strings.TrimRight(display, "0"), ".")
	if display == "-0" {
		display = "0"
	}
	round, _ := new(big.Rat).SetString(display)
	return Value{Exact: value.RatString(), Display: display, Rounded: round.Cmp(value) != 0}
}
func MetricLabel(metric string) string {
	return map[string]string{"count": "Số dòng", "sum": "Tổng", "mean": "Trung bình", "min": "Nhỏ nhất", "max": "Lớn nhất"}[metric]
}
func CheckSelection(ids []string, facts []Fact) error {
	if len(ids) < 1 || len(ids) > 4 {
		return Fail("invalid_selection", "Chỉ chọn từ 1 đến 4 kết quả có nguồn.", 422)
	}
	known := map[string]bool{}
	for _, f := range facts {
		known[f.ID] = true
	}
	seen := map[string]bool{}
	for _, id := range ids {
		if !known[id] || seen[id] {
			return Fail("invalid_selection", fmt.Sprintf("Mã kết quả không hợp lệ hoặc bị trùng: %s", id), 422)
		}
		seen[id] = true
	}
	return nil
}
