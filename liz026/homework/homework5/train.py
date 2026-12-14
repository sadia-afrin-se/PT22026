"""Train the sentiment analysis model and save it to model/sentiment_model.joblib.

Data:
  * data/uci/*_labelled.txt  - UCI "Sentiment Labelled Sentences" (3,000 sentences
    from Amazon, IMDb and Yelp reviews; Kotzias et al., KDD 2015; CC BY 4.0)
  * data/handwritten_reviews.csv - 200 extra reviews written for this homework

Pipeline: TF-IDF word 1-2 grams + TF-IDF character 2-5 grams -> Logistic Regression.
Usage:  python train.py
"""
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODEL_DIR = BASE_DIR / "model"
MODEL_PATH = MODEL_DIR / "sentiment_model.joblib"
METRICS_PATH = MODEL_DIR / "metrics.json"


def load_data() -> pd.DataFrame:
    frames = []
    for path in sorted((DATA_DIR / "uci").glob("*_labelled.txt")):
        rows = [
            line.rstrip("\n").rsplit("\t", 1)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        df = pd.DataFrame(rows, columns=["text", "score"])
        df["label"] = df["score"].map({"0": "negative", "1": "positive"})
        frames.append(df[["text", "label"]])
    frames.append(pd.read_csv(DATA_DIR / "handwritten_reviews.csv"))
    return pd.concat(frames, ignore_index=True).dropna()


def build_pipeline() -> Pipeline:
    features = FeatureUnion(
        [
            ("words", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("chars", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
        ]
    )
    return Pipeline([("features", features), ("clf", LogisticRegression(C=5.0, max_iter=3000))])


def main() -> None:
    df = load_data()
    print(f"Loaded {len(df)} labelled sentences: {df['label'].value_counts().to_dict()}")

    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
    )

    # 1) Evaluate on a held-out test split.
    model = build_pipeline()
    model.fit(X_train, y_train)
    y_pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)
    print(f"Test accuracy: {accuracy:.3f}")
    print(classification_report(y_test, y_pred))

    # 2) Retrain on all data for the final model that the app serves.
    final_model = build_pipeline()
    final_model.fit(df["text"], df["label"])

    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump(final_model, MODEL_PATH)
    METRICS_PATH.write_text(
        json.dumps(
            {
                "samples": int(len(df)),
                "test_size": int(len(X_test)),
                "test_accuracy": round(float(accuracy), 3),
                "model": "TF-IDF (words + characters) + LogisticRegression",
            },
            indent=2,
        )
        + "\n"
    )
    print(f"Saved model to {MODEL_PATH.relative_to(BASE_DIR)}")


if __name__ == "__main__":
    main()
