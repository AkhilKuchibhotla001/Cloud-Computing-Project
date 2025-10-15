"""
Train LSTM model from your Kaggle CSV.
Place CSV file in ../data/your_kaggle_file.csv
Saves:
 - energy_predictor.h5
 - scaler.save (joblib)
"""
import os
import pandas as pd
import numpy as np
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping
import joblib

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "E:\SEM-5\cloud\cloudproject\cloud_phase_1\data\solar_weather.csv")
SEQ_LEN = 24   # use last 24 timesteps to predict next
EPOCHS = 8     # quick: 5-10 recommended for demo
BATCH = 32

if not os.path.exists(DATA_PATH):
    raise FileNotFoundError(f"Put your dataset at {DATA_PATH}")

print("Loading", DATA_PATH)
df = pd.read_csv(DATA_PATH)
# remove NaNs
df = df.dropna().reset_index(drop=True)

# choose numeric columns
num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
if len(num_cols) == 0:
    raise ValueError("No numeric columns found in the CSV. Check file.")

print("Numeric columns detected:", num_cols)

# Choose target (first numeric column)
target = num_cols[0]
print("Using target column:", target)

values = df[target].values.reshape(-1, 1)
scaler = MinMaxScaler()
scaled = scaler.fit_transform(values)

def create_sequences(series, seq_len=SEQ_LEN):
    X, y = [], []
    for i in range(len(series)-seq_len):
        X.append(series[i:i+seq_len])
        y.append(series[i+seq_len])
    return np.array(X), np.array(y)

X, y = create_sequences(scaled, SEQ_LEN)
print("X shape:", X.shape, "y shape:", y.shape)

split_idx = int(len(X)*0.8)
X_train, X_val = X[:split_idx], X[split_idx:]
y_train, y_val = y[:split_idx], y[split_idx:]

# Model (simple)
model = Sequential([
    LSTM(64, return_sequences=True, input_shape=(SEQ_LEN, 1)),
    Dropout(0.2),
    LSTM(32),
    Dropout(0.2),
    Dense(16, activation="relu"),
    Dense(1)
])
from tensorflow.keras.losses import MeanSquaredError
model.compile(optimizer="adam", loss=MeanSquaredError())

print("Training...")
es = EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True, verbose=1)
history = model.fit(X_train, y_train, validation_data=(X_val, y_val), epochs=EPOCHS,
                    batch_size=BATCH, callbacks=[es], verbose=1)

out_dir = os.path.join(os.path.dirname(__file__), "..", "predictor")
os.makedirs(out_dir, exist_ok=True)
model_path = os.path.join(out_dir, "energy_predictor.h5")
scaler_path = os.path.join(out_dir, "scaler.save")

model.save(model_path)
joblib.dump(scaler, scaler_path)
print("Saved model to", model_path)
print("Saved scaler to", scaler_path)
