from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Dataset(db.Model):
    __tablename__ = "datasets"

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    file_type = db.Column(db.String(10), nullable=False)
    raw_data = db.Column(db.JSON, nullable=False)        # Исходные данные в формате records
    cleaned_data = db.Column(db.JSON, nullable=True)     # Очищенные данные
    stats_cache = db.Column(db.JSON, nullable=True)      # Кэш статистики (среднее, медиана, корреляция)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
