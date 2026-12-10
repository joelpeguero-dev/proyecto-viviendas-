import logging
from src.config import ROOT
from src.extract import extract
from src.transform import transform
from src.load import load, query

def main():
    (ROOT / "logs").mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.FileHandler(ROOT / "logs" / "etl.log", encoding="utf-8"),
                                  logging.StreamHandler()])
    try:
        result = load(transform(extract()))
        print(result.to_string(index=False))
        print("\nConsulta SQLite por zona:")
        print(query().to_string(index=False))
    except Exception:
        logging.exception("Falló el pipeline ETL")
        raise

if __name__ == "__main__":
    main()
