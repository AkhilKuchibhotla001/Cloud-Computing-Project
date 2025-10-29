# 🌿 AI-Driven Renewable Energy–Aware Data Center Scheduling for Energy Optimization

## 📖 Overview
A smart, AI-driven workload scheduling engine designed to minimize the carbon footprint of distributed data centers. By intelligently predicting renewable energy availability (solar and wind) and comparing it against data center load profiles, the system dynamically shifts workloads to maximize green energy usage. 

This project explores the efficiency of an **NSGA-II inspired AI optimization algorithm** over traditional **Greedy scheduling**, visualized through a real-time Explainable AI dashboard.

## 🏗️ System Architecture

```mermaid
graph TD
    A[Simulated Environment Data] -->|Solar/Wind/Load| B(Data Preparation & Normalization)
    B --> C{AI Energy Predictor}
    C -->|LSTM Forecasts| D[Green Scheduler Engine]
    D -->|NSGA-II vs Greedy Logic| E[Flask Backend APIs]
    E -->|JSON Metrics| F[React Explainable AI Dashboard]
```

## ✨ Key Features
- **Real-Time Energy Forecasting**: Uses a trained LSTM (Long Short-Term Memory) neural network to accurately predict available solar and wind power.
- **Smart Workload Allocation**: Implements a Multi-Objective Optimization algorithm (NSGA-II) to balance data center load against renewable supply, significantly reducing grid power dependency.
- **Explainable AI Dashboard**: A highly responsive React interface that visualizes energy distribution decisions and directly compares the efficiency of the baseline Greedy algorithm against the AI scheduler.

## 📂 Project Phases

### Phase 1: Data Collection & Preparation
In the initial phase, the foundation of the project was established by generating and aggregating comprehensive simulated datasets. This involved creating realistic environmental profiles, including solar irradiance and wind speed variations, modeled across different times of the day and weather conditions. Additionally, data center load profiles and battery state-of-charge metrics were synthesized. This raw data was then rigorously cleaned, normalized, and preprocessed to ensure it was perfectly formatted for the subsequent machine learning models.

### Phase 2: AI Model Training (Energy Predictor)
The second phase focused on the development of predictive intelligence. Utilizing the preprocessed datasets from Phase 1, a robust Long Short-Term Memory (LSTM) neural network was designed and trained to forecast renewable energy availability with high precision. The model learned the temporal dependencies of weather patterns and energy generation. Once the model reached optimal accuracy, it was saved and wrapped in a dedicated Python Flask service, allowing it to serve real-time energy predictions via RESTful API endpoints.

### Phase 3: Green Scheduler & Dashboard
The final phase brought the entire system together into a functional, real-time application. At its core, this phase implements a sophisticated Green Scheduler engine that evaluates incoming workloads and the AI's energy forecasts. It utilizes a Multi-Objective Optimization algorithm inspired by NSGA-II to dynamically allocate tasks, maximizing renewable energy usage while minimizing reliance on the power grid. To visualize these complex decisions, a responsive React-based Explainable AI Dashboard was built, providing users with real-time insights, metrics, and a direct visual comparison between traditional Greedy scheduling and our AI-optimized approach.

## 📊 Visualizing Optimization

1. **Greedy Algorithm Baseline**:
   ![Greedy Dashboard](docs/images/greedy_algorithm_dashboard.png)

2. **NSGA-II AI Scheduling**:
   ![NSGA-II Scheduling](docs/images/nsga2_energy_scheduling.png)

3. **Performance Comparison**:
   ![Comparison](docs/images/greedy_vs_nsga2_comparison.png)

## 🛠️ Technology Stack
- **Backend & AI Engine**: Python, Flask, TensorFlow (Keras LSTM), Scikit-Learn
- **Frontend Dashboard**: React.js, Recharts, Bootstrap
- **Optimization Strategy**: Multi-Objective NSGA-II inspired heuristics
