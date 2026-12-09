package service

import (
	"context"

	"github.com/ai-engineer/csv-reporting/internal/analytics"
	"github.com/ai-engineer/csv-reporting/internal/domain"
	"github.com/ai-engineer/csv-reporting/internal/ingest"
	"github.com/ai-engineer/csv-reporting/internal/repository"
)

type Workspace struct {
	Store  *repository.Store
	Worker *Worker
}

func (s *Workspace) Import(ctx context.Context, owner, title, delimiter string, data []byte) (domain.Dataset, bool, error) {
	dataset, err := ingest.Parse(data, title, delimiter)
	if err != nil {
		return dataset, false, err
	}
	return s.Store.PutDataset(ctx, owner, dataset)
}
func (s *Workspace) Analyze(ctx context.Context, owner, id string, query domain.Query) (domain.Analysis, bool, error) {
	dataset, err := s.Store.Dataset(ctx, owner, id)
	if err != nil {
		return domain.Analysis{}, false, err
	}
	query = analytics.Normalize(query)
	result, err := analytics.Analyze(dataset, query)
	if err != nil {
		return domain.Analysis{}, false, err
	}
	analysis := domain.Analysis{ID: domain.ID(), DatasetID: id, DatasetHash: dataset.Hash, CreatedAt: domain.Now(), Query: query, Result: result}
	return s.Store.PutAnalysis(ctx, owner, analysis)
}
