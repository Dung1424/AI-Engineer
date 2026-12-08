"""So vài họ model trên validation và một ví dụ Naive Bayes đếm từ riêng."""
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.naive_bayes import MultinomialNB
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.pipeline import make_pipeline
from sklearn.metrics import average_precision_score
from ticket_ml.config import FEATURES, TARGET
from ticket_ml.learning import ticket_splits
from ticket_ml.preprocessing import build_pipeline
from ticket_ml.evaluation import positive_probabilities

def main():
    splits = ticket_splits()
    candidates = [("Cây", DecisionTreeClassifier(max_depth=4, random_state=42)),
                  ("Forest", RandomForestClassifier(n_estimators=60, max_depth=5, random_state=42, n_jobs=1)),
                  ("Boosting", HistGradientBoostingClassifier(max_iter=40, random_state=42)),
                  ("KNN", KNeighborsClassifier(n_neighbors=15)),
                  ("SVM", SVC(C=1.))]
    for name, estimator in candidates:
        model = build_pipeline(estimator).fit(splits.train[FEATURES], splits.train[TARGET])
        scores = model.decision_function(splits.validation[FEATURES]) if name == "SVM" else positive_probabilities(model, splits.validation[FEATURES])
        print(name, "; AP validation:", round(average_precision_score(splits.validation[TARGET], scores), 4))
    text_model = make_pipeline(CountVectorizer(), MultinomialNB())
    text_model.fit(["free offer", "free prize", "meeting agenda", "project meeting"], [1, 1, 0, 0])
    print("Naive Bayes trên đếm từ riêng, nhãn cho 'free offer':", text_model.predict(["free offer"]).tolist())
    print("SVM ở đây trả decision score cho ranking, không gọi đó là xác suất.")

if __name__ == "__main__":
    main()
