"""Tách điểm xác suất, ngưỡng và metric trên validation."""
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from ticket_ml.config import FEATURES, TARGET
from ticket_ml.learning import ticket_splits
from ticket_ml.preprocessing import build_pipeline
from ticket_ml.evaluation import classification_metrics, positive_probabilities

def main():
    splits = ticket_splits()
    for name, estimator in [("Baseline phổ biến", DummyClassifier(strategy="most_frequent")),
                            ("Logistic regression", LogisticRegression(max_iter=1000))]:
        model = build_pipeline(estimator).fit(splits.train[FEATURES], splits.train[TARGET])
        scores = positive_probabilities(model, splits.validation[FEATURES])
        for threshold in [.3, .5, .7]:
            result = classification_metrics(splits.validation[TARGET], scores, threshold)
            print(name, "; ngưỡng:", threshold, "; precision/recall/F1:",
                  [round(result[key], 4) for key in ["precision", "recall", "f1"]],
                  "; matrix:", result["confusion_matrix"])
    print("Đây là so trên validation; không chọn ngưỡng bằng test.")

if __name__ == "__main__":
    main()
