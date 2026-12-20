
import json
import random
import joblib

from pathlib import Path
from collections import Counter
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix
)

# Reproductibilite
random.seed(42)

# Chemins compatibles Windows et Linux
MODEL_DIR = Path(__file__).resolve().parent
PROJECT_DIR = MODEL_DIR.parents[1]
DATA_DIR = PROJECT_DIR / "data"


# Conversion des notes en sentiments
def get_sentiment(label):
    if label in [0, 1]:
        return "negative"
    elif label == 2:
        return "neutral"
    elif label in [3, 4]:
        return "positive"
    raise ValueError(f"Label inconnu : {label}")


# Chargement des donnees
def load_data(filename):
    rows = []

    with open(DATA_DIR / filename, encoding="utf-8") as file:
        for line in file:
            item = json.loads(line)

            rows.append((
                item["text"],
                get_sentiment(item["label"])
            ))

    return rows


print("Chargement des donnees...")

train_data = load_data("train.jsonl")
test_data = load_data("test.jsonl")

print("Dataset train :", len(train_data))
print("Dataset test :", len(test_data))


# Equilibrage : 5000 avis par sentiment
balanced_train = []

for sentiment in ["negative", "neutral", "positive"]:

    samples = [
        row for row in train_data
        if row[1] == sentiment
    ]

    balanced_train.extend(
        random.sample(samples, 5000)
    )

random.shuffle(balanced_train)

X_train, y_train = zip(*balanced_train)
X_test, y_test = zip(*test_data)

print("Nombre d'avis utilises :", len(X_train))
print("Repartition :", Counter(y_train))


# Creation du pipeline Machine Learning
model = Pipeline([
    ("tfidf", TfidfVectorizer(
        max_features=30000,
        ngram_range=(1, 2),
        sublinear_tf=True
    )),
    ("classifier", LogisticRegression(
        max_iter=1000,
        random_state=42
    ))
])


# Entrainement
print("\nEntrainement du modele...")

model.fit(X_train, y_train)

print("Entrainement termine !")


# Evaluation
predictions = model.predict(X_test)

accuracy = accuracy_score(y_test, predictions)
f1 = f1_score(y_test, predictions, average="macro")

print("\n===== RESULTATS =====")
print(f"Accuracy : {accuracy:.2%}")
print(f"F1-score macro : {f1:.4f}")

print("\nRapport de classification :")
print(classification_report(y_test, predictions))

print("\nMatrice de confusion :")
print(confusion_matrix(
    y_test,
    predictions,
    labels=["negative", "neutral", "positive"]
))


# Sauvegarde du modele
model_path = MODEL_DIR / "model.joblib"

joblib.dump(model, model_path)

print("\nModele sauvegarde :", model_path)


# Tests sur de nouveaux avis
examples = [
    "Excellent produit, je recommande vivement !",
    "Le produit est correct, sans plus.",
    "Tres decu, mauvaise qualite, je ne recommande pas."
]

print("\n===== TESTS DU MODELE =====")

for text in examples:
    sentiment = model.predict([text])[0]
    confidence = max(model.predict_proba([text])[0])

    print("\nAvis :", text)
    print("Sentiment :", sentiment)
    print(f"Confiance : {confidence:.2%}")
