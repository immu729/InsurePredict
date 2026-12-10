"""Score synthetic profiles into a new, separate demo workspace."""
import argparse
import random
from pathlib import Path

from app.schemas.predictions import Customer
from app.services.model import ModelService
from app.services.predictions import make_predictions
from app.services.storage import Store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("var/demo.sqlite3"))
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    parser.add_argument("--rows", type=int, default=80, choices=range(1, 1001), metavar="1..1000")
    args = parser.parse_args()
    if args.db.exists():
        parser.error("Choose a new SQLite filename for the demo workspace.")
    model = ModelService(args.artifacts)
    store = Store(args.db)
    store.register(model.info)
    rng = random.Random(42)
    rows = []
    for index in range(args.rows):
        rows.append(Customer(
            Gender=rng.choice(["Female", "Male"]),
            Age=rng.randint(22, 75),
            Driving_License=1,
            Region_Code=rng.choice([8, 28, 46, 41]),
            Previously_Insured=int(index % 4 == 0),
            Vehicle_Age=rng.choice(["< 1 Year", "1-2 Year", "1-2 Year", "> 2 Years"]),
            Vehicle_Damage=rng.choice(["Yes", "Yes", "No"]),
            Annual_Premium=rng.choice([2630, rng.randint(24000, 80000)]),
            Policy_Sales_Channel=rng.choice([26, 124, 152, 160]),
            Vintage=rng.randint(10, 299),
        ))
    predictions = make_predictions(model, store, rows, "demo")
    print(f"Scored {len(predictions)} synthetic profiles using {model.info['version']}.")
    print(f"Start the demo with INSURE_DB={args.db}")


if __name__ == "__main__":
    main()
