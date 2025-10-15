from flask import Flask, request, jsonify
import os
import numpy as np
from tensorflow.keras.models import load_model
import joblib

app = Flask(__name__)
BASE = os.path.dirname(__file__)
MODEL_PATH = os.path.join(BASE, "energy_predictor.h5")
SCALER_PATH = os.path.join(BASE, "scaler.save")

model = None
scaler = None
try:
    model = load_model(MODEL_PATH)
    print("Loaded model", MODEL_PATH)
except Exception as e:
    print("Failed to load model:", e)

try:
    scaler = joblib.load(SCALER_PATH)
    print("Loaded scaler", SCALER_PATH)
except Exception as e:
    print("Failed to load scaler:", e)

@app.route("/")
def home():
    return jsonify({"message":"Predictor running", "predict_endpoint": "/predict"})

@app.route("/predict", methods=["POST"])
def predict():
    """
    Expect JSON:
    { "history": [[solar, wind],[solar,wind], ...] }  # length should be SEQ_LEN (24)
    or { "history_target": [val1, val2, ...] } single-feature history
    """
    try:
        data = request.get_json(force=True)
        if "history" in data:
            arr = np.array(data["history"])  # shape (seq_len, features)
            # we take only first feature as model trained on single target
            hist = arr[:,0].reshape(-1,1)
        elif "history_target" in data:
            hist = np.array(data["history_target"]).reshape(-1,1)
        else:
            return jsonify({"error":"Provide 'history' or 'history_target'"}), 400

        # scale using scaler: expects 2D
        scaled = scaler.transform(hist)
        # reshape for model: (1, seq_len, 1)
        x = scaled.reshape(1, scaled.shape[0], 1)
        pred_scaled = model.predict(x, verbose=0)[0,0]
        # inverse transform
        pred = scaler.inverse_transform(np.array([[pred_scaled]]))[0,0]
        return jsonify({"predicted": float(pred)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
