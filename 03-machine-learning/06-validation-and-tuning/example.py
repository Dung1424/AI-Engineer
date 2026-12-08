"""Grid search trên train và khảo sát feature trên validation."""
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.inspection import permutation_importance
from ticket_ml.config import FEATURES, TARGET
from ticket_ml.learning import ticket_splits
from ticket_ml.preprocessing import build_pipeline

def main():
    splits = ticket_splits()
    search = GridSearchCV(build_pipeline(LogisticRegression(max_iter=1000)),
                          {"classifier__C": [.1, 1., 10.]}, scoring="average_precision",
                          cv=StratifiedKFold(4, shuffle=True, random_state=42), n_jobs=1)
    search.fit(splits.train[FEATURES], splits.train[TARGET])
    print("Tham số được chọn:", search.best_params_, "; mean CV AP:", round(search.best_score_, 4))
    for parameters, mean, std in zip(search.cv_results_["params"], search.cv_results_["mean_test_score"], search.cv_results_["std_test_score"]):
        print(parameters, "; mean:", round(mean, 4), "; std:", round(std, 4))
    importance = permutation_importance(search.best_estimator_, splits.validation[FEATURES], splits.validation[TARGET],
                                       scoring="average_precision", n_repeats=3, random_state=42, n_jobs=1)
    print("Mức giảm AP validation khi trộn từng cột:", dict(zip(FEATURES, importance.importances_mean.round(4))))
    print("Đây là công cụ khảo sát prediction, không chứng minh nhân quả; test chưa được dùng.")

if __name__ == "__main__":
    main()
