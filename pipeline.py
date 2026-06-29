"""
pipeline.py – Orchestrates the full Extract → Transform → Load pipeline.

Usage:
    python pipeline.py
    python pipeline.py --data-dir data/ --log-level DEBUG
"""

import argparse
import logging
import os
import sys
from dotenv import load_dotenv

from etl.extract import extract_all_csvs
from etl.transform import transform
from etl.load import RetailLoader


# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------

def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("pipeline.log", mode="a"),
        ],
    )


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(description="Retail ETL Pipeline")
    parser.add_argument(
        "--data-dir",
        default="data/",
        help="Directory containing input CSV files (default: data/)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging verbosity (default: INFO)",
    )
    return parser.parse_args()


# ---------------------------------------------------------------------------
# Pipeline entry point
# ---------------------------------------------------------------------------

def run_pipeline(data_dir: str) -> None:
    logger = logging.getLogger("pipeline")
    load_dotenv()

    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise EnvironmentError(
            "DATABASE_URL environment variable not set. "
            "Copy .env.example to .env and fill in your credentials."
        )

    logger.info("=" * 60)
    logger.info("Starting Retail ETL Pipeline")
    logger.info("=" * 60)

    # EXTRACT
    logger.info(f"[1/3] Extracting CSV files from: {data_dir}")
    raw_df = extract_all_csvs(data_dir)
    logger.info(f"      Rows extracted: {len(raw_df)}")

    # TRANSFORM
    logger.info("[2/3] Transforming data ...")
    clean_df = transform(raw_df)
    logger.info(f"      Rows after cleaning: {len(clean_df)}")

    # LOAD
    logger.info("[3/3] Loading data into PostgreSQL ...")
    loader = RetailLoader(db_url)
    loader.create_schema()
    loader.load(clean_df)
    loader.close()

    logger.info("=" * 60)
    logger.info("Pipeline completed successfully.")
    logger.info("=" * 60)


if __name__ == "__main__":
    args = parse_args()
    setup_logging(args.log_level)
    run_pipeline(args.data_dir)
