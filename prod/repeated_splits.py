"""Устойчивость итоговой модели: та же конфигурация на других разбиениях (только для оценки разброса)."""
import sys

from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

from category_features import final_model
from train_model import REPORT_DIR, load_data, training_pairs

df = load_data()
path = REPORT_DIR / "repeated_splits.csv"
if not path.exists():
    path.write_text("seed,test_macro_f1\n")
for seed in map(int, sys.argv[1:] or ["1", "2", "3", "4", "5"]):
    train, test = train_test_split(df, test_size=0.2, random_state=seed, stratify=df["true_category"])
    model = final_model(3).fit(*training_pairs(train, augment=True))
    score = f1_score(test["true_category"], model.predict(list(test["translated_text"])), average="macro")
    print(seed, round(score, 4), flush=True)
    with path.open("a") as out:
        out.write(f"{seed},{score:.4f}\n")
