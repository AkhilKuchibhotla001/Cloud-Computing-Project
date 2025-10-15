FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
# copy model and scaler from training step or build with them present
COPY energy_predictor.h5 scaler.save /app/
COPY predictor_service.py /app/
EXPOSE 5001
CMD ["python", "predictor_service.py"]
