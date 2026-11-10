
import pandas as pd
import joblib

from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

# 1. Membaca dataset
df = pd.read_csv("traffic_training_dataset.csv")

# 2. Mengurutkan data berdasarkan waktu
df = df.sort_values("prediction_timestamp").reset_index(drop=True)

# 3. Menyiapkan fitur dan target
features = [
    "location",
    "hour",
    "day_of_week",
    "current_speed",
    "free_flow_speed",
    "speed_ratio",
    "current_travel_time",
    "confidence",
    "road_closure"
]

target = "target_speed_ratio"

# Mengubah fitur kategorikal menjadi angka
X = pd.get_dummies(
    df[features],
    columns=["location"],
    dtype=int
)

y = df[target]

print("\n=== DISTRIBUSI TARGET ===")
print(df[target].describe())

print("\nJumlah nilai target yang berbeda:")
print(df[target].round(4).value_counts().sort_index())

print("\n=== RENTANG WAKTU DATA ===")
print("Data paling awal:", df["prediction_timestamp"].min())
print("Data paling akhir:", df["prediction_timestamp"].max())

# 4. Membagi data berdasarkan waktu
split_index = int(len(df) * 0.8)

X_train = X.iloc[:split_index]
X_test = X.iloc[split_index:]

y_train = y.iloc[:split_index]
y_test = y.iloc[split_index:]

# 5. Melatih Decision Tree Regressor
model = DecisionTreeRegressor(
    max_depth=3,
    min_samples_leaf=3,
    random_state=42
)

model.fit(X_train, y_train)

# 6. Menguji model
predictions = model.predict(X_test)

print("\n=== PERBANDINGAN PREDIKSI ===")

hasil = pd.DataFrame({
    "Aktual": y_test.values,
    "Prediksi": predictions
})

print(hasil.to_string(index=False))

mae = mean_absolute_error(y_test, predictions)
rmse = mean_squared_error(y_test, predictions) ** 0.5
r2 = r2_score(y_test, predictions)

print("=== HASIL TRAINING AI TRAXI ===")
print(f"Data training : {len(X_train)}")
print(f"Data testing  : {len(X_test)}")
print(f"MAE           : {mae:.4f}")
print(f"RMSE          : {rmse:.4f}")
print(f"R2 Score      : {r2:.4f}")

# 7. Menyimpan model dan daftar fitur
joblib.dump(
    {
        "model": model,
        "features": X.columns.tolist()
    },
    "tr axi_model.pkl".replace(" ", "")
)

print("\nModel berhasil disimpan: traxi_model.pkl")
