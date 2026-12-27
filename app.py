from flask import Flask, request, jsonify, send_file
import pandas as pd
from config import Config
from models import db, Dataset
from services import (
    parse_file_to_df,
    calculate_statistics,
    clean_dataframe,
    generate_plot_image
)

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

ALLOWED_EXTENSIONS = {"csv", "xls", "xlsx"}


def is_allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_target_dataset(dataset_id=None) -> Dataset | None:
    """Возвращает датасет по ID или последний загруженный."""
    if dataset_id:
        return db.session.get(Dataset, dataset_id)
    return Dataset.query.order_by(Dataset.id.desc()).first()


@app.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return jsonify({"error": "Файл не передан в поле 'file'"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Имя файла пустое"}), 400

    if not is_allowed_file(file.filename):
        return jsonify({
            "error": "Неподдерживаемый формат файла. Разрешены только CSV, XLS, XLSX"
        }), 415

    try:
        df = parse_file_to_df(file)
        if df.empty:
            return jsonify({"error": "Загруженный файл не содержит данных"}), 400

        stats = calculate_statistics(df)
        # Конвертируем NaN в None для валидного JSON в PostgreSQL
        records = df.where(pd.notnull(df), None).to_dict(orient="records")

        dataset = Dataset(
            filename=file.filename,
            file_type=file.filename.rsplit(".", 1)[1].lower(),
            raw_data=records,
            stats_cache=stats
        )
        db.session.add(dataset)
        db.session.commit()

        return jsonify({
            "message": "Файл успешно загружен и проанализирован",
            "dataset_id": dataset.id,
            "filename": dataset.filename,
            "statistics": stats
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Ошибка обработки файла: {str(e)}"}), 400


@app.route("/data/stats", methods=["GET"])
def get_stats():
    dataset_id = request.args.get("id", type=int)
    use_cleaned = request.args.get("cleaned", default="false").lower() == "true"

    dataset = get_target_dataset(dataset_id)
    if not dataset:
        return jsonify({"error": "Набор данных не найден"}), 404

    if use_cleaned and dataset.cleaned_data:
        df = pd.DataFrame(dataset.cleaned_data)
        stats = calculate_statistics(df)
    else:
        stats = dataset.stats_cache

    return jsonify({
        "dataset_id": dataset.id,
        "filename": dataset.filename,
        "source": "cleaned" if (use_cleaned and dataset.cleaned_data) else "raw",
        "statistics": stats
    }), 200


@app.route("/data/clean", methods=["GET", "POST"])
def clean_data():
    dataset_id = request.args.get("id", type=int)
    strategy = request.args.get("strategy", default="mean", type=str)  # mean | median | zero

    dataset = get_target_dataset(dataset_id)
    if not dataset:
        return jsonify({"error": "Набор данных не найден"}), 404

    df = pd.DataFrame(dataset.raw_data)
    df_cleaned, report = clean_dataframe(df, strategy=strategy)

    cleaned_records = df_cleaned.where(pd.notnull(df_cleaned), None).to_dict(orient="records")
    dataset.cleaned_data = cleaned_records
    db.session.commit()

    return jsonify({
        "message": "Данные успешно очищены",
        "dataset_id": dataset.id,
        "cleaning_report": report,
        "preview": cleaned_records[:10]  # Возвращаем первые 10 строк для предпросмотра
    }), 200


@app.route("/data/plot", methods=["GET"])
def get_plot():
    dataset_id = request.args.get("id", type=int)
    plot_type = request.args.get("type", default="corr", type=str)  # corr | hist
    column = request.args.get("column", default=None, type=str)

    dataset = get_target_dataset(dataset_id)
    if not dataset:
        return jsonify({"error": "Набор данных не найден"}), 404

    source_data = dataset.cleaned_data if dataset.cleaned_data else dataset.raw_data
    df = pd.DataFrame(source_data)

    try:
        img_buffer = generate_plot_image(df, plot_type=plot_type, column=column)
        return send_file(img_buffer, mimetype="image/png")
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


# Дополнительный CRUD-эндпоинт для управления загруженными датасетами
@app.route("/datasets/<int:dataset_id>", methods=["DELETE"])
def delete_dataset(dataset_id):
    dataset = db.session.get(Dataset, dataset_id)
    if not dataset:
        return jsonify({"error": "Набор данных не найден"}), 404

    db.session.delete(dataset)
    db.session.commit()
    return jsonify({"message": f"Датасет {dataset_id} удален"}), 200


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)