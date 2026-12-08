"""So baseline với hồi quy trên cùng validation; chưa chấm test trong lab."""
import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from ticket_ml.learning import meal_splits

def main():
    train, validation, test = meal_splits()
    names = ["reservations", "delivery_orders"]
    print("Train/validation/test:", len(train), len(validation), len(test))
    models = [("Baseline mean", DummyRegressor(strategy="mean"), names),
              ("Một đặc trưng", LinearRegression(), ["reservations"]),
              ("Hai đặc trưng", LinearRegression(), names),
              ("Ridge", make_pipeline(StandardScaler(), Ridge(alpha=1.)), names)]
    for label, model, columns in models:
        model.fit(train[columns], train["meal_count"])
        predicted = model.predict(validation[columns])
        print(label, "; MAE=", round(mean_absolute_error(validation["meal_count"], predicted), 4),
              "; RMSE=", round(np.sqrt(mean_squared_error(validation["meal_count"], predicted)), 4),
              "; R²=", round(r2_score(validation["meal_count"], predicted), 4))
    print("Test chưa được chấm trong phép so lựa chọn này.")

if __name__ == "__main__":
    main()
