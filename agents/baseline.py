import os
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score, StratifiedKFold, GridSearchCV
from sklearn.preprocessing import LabelEncoder
from .base import BaseAgent


class BaselineAgent(BaseAgent):
    def __init__(self):
        self.output_dir = "data/baseline"
        self.output_path = os.path.join(self.output_dir, "metrics.json")

    def run(self, context: dict) -> dict:
        try:
            os.makedirs(self.output_dir, exist_ok=True)
            data_path = context.get("data_path")
            print(f"  [Baseline] Читаю данные из: {data_path}")

            # 1. Чтение данных
            df = pd.read_csv(data_path, sep=",", encoding="utf-8")

            # 2. Признаки и целевая переменная для Iris
            selected_features = ['SepalLengthCm', 'SepalWidthCm', 'PetalLengthCm', 'PetalWidthCm']
            target_col = 'Species'
            context["decision_features"] = selected_features

            df = df[selected_features + [target_col]].copy()

            # 3. Кодирование меток классов (3 класса -> 0/1/2)
            le = LabelEncoder()
            df[target_col] = le.fit_transform(df[target_col])
            context["target_classes"] = list(le.classes_)

            X = df[selected_features]
            y = df[target_col]

            # 4. RandomForest + GridSearch внутри CV
            cv_strategy = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

            param_grid = {
                'n_estimators': [50, 100],
                'max_depth': [3, 5, 7],
                'min_samples_split': [2, 5]
            }

            base_model = RandomForestClassifier(random_state=42)
            grid_search = GridSearchCV(
                estimator=base_model,
                param_grid=param_grid,
                cv=cv_strategy,
                scoring='accuracy',
                n_jobs=-1
            )
            grid_search.fit(X, y)
            best_model = grid_search.best_estimator_

            # 5. График важности признаков
            importances = best_model.feature_importances_

            plt.figure(figsize=(8, 5))
            plt.barh(selected_features, importances, color='#3498db')
            plt.xlabel('Важность')
            plt.title('Важность признаков (RandomForest, Iris)')
            plt.tight_layout()

            img_path = "app/static/feature_importance.png"
            os.makedirs("app/static", exist_ok=True)
            plt.savefig(img_path, format='png', dpi=150, facecolor='white', bbox_inches='tight')
            plt.close()

            context["feature_importance_path"] = img_path

            # 6. Честная оценка через cross_val_score
            cv_scores = cross_val_score(best_model, X, y, cv=cv_strategy, scoring='accuracy')
            mean_accuracy = float(cv_scores.mean())
            std_accuracy = float(cv_scores.std())

            metrics = {
                "accuracy_mean": mean_accuracy,
                "accuracy_std": std_accuracy,
                "best_params": grid_search.best_params_,
                "cv_scores": cv_scores.tolist(),
                "classes": list(le.classes_),
                "n_classes": int(len(le.classes_))
            }

            with open(self.output_path, "w", encoding="utf-8") as f:
                json.dump(metrics, f, indent=2)

            print(f"  [Baseline] Средняя accuracy (5-fold): {mean_accuracy:.4f} ± {std_accuracy:.4f}")
            print(f"  [Baseline] Лучшие параметры: {grid_search.best_params_}")

            context["baseline_metrics"] = metrics

            return {
                "status": "success",
                "output_path": self.output_path,
                "metric_name": "accuracy_mean",
                "metric_value": mean_accuracy
            }
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e)
            }