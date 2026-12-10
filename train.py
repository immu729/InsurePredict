"""Train and publish a versioned model with a reproducible data split."""
import argparse
import json
import logging
from pathlib import Path

from dotenv import load_dotenv

from src.pipeline.training import train


def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    sources = parser.add_mutually_exclusive_group(required=True)
    sources.add_argument("--csv", type=Path)
    sources.add_argument("--mongo-collection")
    parser.add_argument("--config", type=Path, default=Path("config/training.json"))
    parser.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    config = json.loads(args.config.read_text())
    report = train(args.csv, args.mongo_collection, config, args.artifacts)
    print(json.dumps({key: report["metrics"][key] for key in ("pr_auc", "roc_auc", "f1", "precision", "recall")}, indent=2))


if __name__ == "__main__":
    main()
