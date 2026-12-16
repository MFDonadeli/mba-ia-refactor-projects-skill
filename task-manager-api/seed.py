"""Recria os dados iniciais: `python seed.py` (apaga os dados existentes)."""
from src.app import create_app
from src.seed import seed_data

if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        seed_data(reset=True)
