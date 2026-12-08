"""Metric đa lớp với thứ tự nhãn khai báo rõ."""
import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

def classification_report(actual, probabilities):
    predicted = np.argmax(probabilities, axis=1)
    precision, recall, f1, support = precision_recall_fscore_support(actual, predicted, labels=list(range(10)), zero_division=0)
    return {"accuracy": float(accuracy_score(actual, predicted)), "macro_f1": float(np.mean(f1)),
            "confusion_matrix": confusion_matrix(actual, predicted, labels=list(range(10))).tolist(),
            "per_class": [{"label": str(index), "precision": float(precision[index]), "recall": float(recall[index]), "f1": float(f1[index]), "support": int(support[index])} for index in range(10)]}
