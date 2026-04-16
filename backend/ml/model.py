"""Crime risk prediction ML model using Random Forest Classifier."""

import os
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report
import joblib
from datetime import datetime

MODEL_PATH = os.path.join(os.path.dirname(__file__), "crime_model.pkl")
SCALER_PATH = os.path.join(os.path.dirname(__file__), "scaler.pkl")


class CrimeRiskPredictor:
    """ML model that predicts crime risk based on location and time features."""

    def __init__(self):
        self.model = None
        self.scaler = None
        self.is_trained = False
        self._load_model()

    def _load_model(self):
        """Load a previously trained model from disk."""
        if os.path.exists(MODEL_PATH) and os.path.exists(SCALER_PATH):
            try:
                self.model = joblib.load(MODEL_PATH)
                self.scaler = joblib.load(SCALER_PATH)
                self.is_trained = True
                print("[ML] Loaded trained crime risk model.")
            except Exception as e:
                print(f"[ML] Error loading model: {e}")
                self.is_trained = False

    def _extract_features(self, lat, lon, hour, day_of_week, month):
        """Extract feature vector from input parameters."""
        # Cyclical encoding for time features
        hour_sin = np.sin(2 * np.pi * hour / 24)
        hour_cos = np.cos(2 * np.pi * hour / 24)
        day_sin = np.sin(2 * np.pi * day_of_week / 7)
        day_cos = np.cos(2 * np.pi * day_of_week / 7)
        month_sin = np.sin(2 * np.pi * month / 12)
        month_cos = np.cos(2 * np.pi * month / 12)

        # Night indicator (higher risk at night)
        is_night = 1 if (hour >= 22 or hour <= 5) else 0
        is_weekend = 1 if day_of_week >= 5 else 0

        return [lat, lon, hour_sin, hour_cos, day_sin, day_cos,
                month_sin, month_cos, is_night, is_weekend]

    def train(self, crime_data: list):
        """
        Train the model on crime records.
        crime_data: list of dicts with keys: latitude, longitude, timestamp, severity
        """
        if len(crime_data) < 10:
            print("[ML] Not enough data to train. Need at least 10 records.")
            return False

        # Build training dataset
        features = []
        labels = []

        for crime in crime_data:
            ts = crime["timestamp"]
            if isinstance(ts, str):
                ts = datetime.fromisoformat(ts)

            feat = self._extract_features(
                crime["latitude"],
                crime["longitude"],
                ts.hour,
                ts.weekday(),
                ts.month
            )
            features.append(feat)

            # Classify severity into risk levels
            severity = crime.get("severity", 1)
            if severity <= 2:
                labels.append(0)  # low
            elif severity <= 3:
                labels.append(1)  # medium
            else:
                labels.append(2)  # high

        X = np.array(features)
        y = np.array(labels)

        # Add synthetic "safe" data points to balance the dataset
        # Areas with no crimes get low risk label
        n_safe = len(X) // 2
        lat_range = (X[:, 0].min() - 0.02, X[:, 0].max() + 0.02)
        lon_range = (X[:, 1].min() - 0.02, X[:, 1].max() + 0.02)

        safe_features = []
        for _ in range(n_safe):
            lat = np.random.uniform(*lat_range)
            lon = np.random.uniform(*lon_range)
            hour = np.random.randint(6, 20)  # daytime
            dow = np.random.randint(0, 5)  # weekdays
            month = np.random.randint(1, 13)
            safe_features.append(self._extract_features(lat, lon, hour, dow, month))

        X = np.vstack([X, np.array(safe_features)])
        y = np.concatenate([y, np.zeros(n_safe)])

        # Scale features
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)

        # Split and train
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42, stratify=y
        )

        self.model = GradientBoostingClassifier(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            random_state=42
        )
        self.model.fit(X_train, y_train)

        # Evaluate
        y_pred = self.model.predict(X_test)
        print("[ML] Model Training Report:")
        print(classification_report(y_test, y_pred, target_names=["low", "medium", "high"]))

        # Save model
        joblib.dump(self.model, MODEL_PATH)
        joblib.dump(self.scaler, SCALER_PATH)
        self.is_trained = True
        print("[ML] Model saved successfully.")
        return True

    def predict(self, latitude: float, longitude: float,
                hour: int = 12, day_of_week: int = 0, month: int = 1) -> dict:
        """
        Predict crime risk for a specific location and time.
        Returns: { risk_score: float (0-100), risk_level: str }
        """
        if not self.is_trained:
            # Return a heuristic-based score if model isn't trained
            return self._heuristic_predict(latitude, longitude, hour)

        features = self._extract_features(latitude, longitude, hour, day_of_week, month)
        X = np.array([features])
        X_scaled = self.scaler.transform(X)

        # Get probability scores
        proba = self.model.predict_proba(X_scaled)[0]

        # Risk score = weighted sum of probabilities (0-100 scale)
        # Weight: low=0, medium=50, high=100
        risk_score = float(proba[0] * 0 + proba[1] * 50 + proba[2] * 100)

        # Classify
        if risk_score < 33:
            risk_level = "low"
        elif risk_score < 66:
            risk_level = "medium"
        else:
            risk_level = "high"

        return {
            "risk_score": round(risk_score, 2),
            "risk_level": risk_level
        }

    def _heuristic_predict(self, lat, lon, hour):
        """Fallback heuristic prediction when model isn't trained."""
        base_risk = 30.0

        # Night time increases risk
        if hour >= 22 or hour <= 5:
            base_risk += 25.0
        elif hour >= 18:
            base_risk += 10.0

        # Add some spatial variance based on coordinates
        spatial_noise = abs(np.sin(lat * 100) * np.cos(lon * 100)) * 20
        risk_score = min(100, max(0, base_risk + spatial_noise))

        if risk_score < 33:
            risk_level = "low"
        elif risk_score < 66:
            risk_level = "medium"
        else:
            risk_level = "high"

        return {
            "risk_score": round(risk_score, 2),
            "risk_level": risk_level
        }

    def predict_grid(self, lat_min, lat_max, lon_min, lon_max,
                     grid_size=20, hour=12, day_of_week=0, month=1):
        """Predict risk scores for a grid of points (used for heatmaps)."""
        lats = np.linspace(lat_min, lat_max, grid_size)
        lons = np.linspace(lon_min, lon_max, grid_size)
        results = []

        for lat in lats:
            for lon in lons:
                pred = self.predict(lat, lon, hour, day_of_week, month)
                results.append({
                    "latitude": round(float(lat), 6),
                    "longitude": round(float(lon), 6),
                    "risk_score": pred["risk_score"],
                    "risk_level": pred["risk_level"]
                })

        return results


# Singleton instance
predictor = CrimeRiskPredictor()
