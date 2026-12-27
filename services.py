import io
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Отключение GUI-бэкенда для генерации графиков на сервере
import matplotlib.pyplot as plt
import seaborn as sns


def parse_file_to_df(file_storage) -> pd.DataFrame:
    """Читает CSV или Excel файл в DataFrame."""
    filename = file_storage.filename.lower()
    if filename.endswith(".csv"):
        return pd.read_csv(file_storage)
    elif filename.endswith((".xls", ".xlsx")):
        return pd.read_excel(file_storage)
    raise ValueError("Unsupported file extension")


def calculate_statistics(df: pd.DataFrame) -> dict:
    """Вычисляет среднее, медиану и корреляцию для числовых колонок."""
    numeric_df = df.select_dtypes(include=["number"])

    if numeric_df.empty:
        return {
            "message": "Числовые колонки для расчета статистики не найдены",
            "mean": {},
            "median": {},
            "correlation": {}
        }

    # Заменяем NaN на None для корректной сериализации в JSON
    mean_vals = numeric_df.mean().where(pd.notnull(numeric_df.mean()), None).to_dict()
    median_vals = numeric_df.median().where(pd.notnull(numeric_df.median()), None).to_dict()
    corr_matrix = numeric_df.corr().where(pd.notnull(numeric_df.corr()), None).to_dict()

    return {
        "rows_count": len(df),
        "columns": list(df.columns),
        "mean": mean_vals,
        "median": median_vals,
        "correlation": corr_matrix
    }


def clean_dataframe(df: pd.DataFrame, strategy: str = "mean") -> tuple[pd.DataFrame, dict]:
    """Удаляет дубликаты и заполняет пропущенные значения."""
    initial_rows = len(df)
    missing_before = int(df.isna().sum().sum())

    # 1. Удаление полных дубликатов
    df_cleaned = df.drop_duplicates().copy()
    duplicates_removed = initial_rows - len(df_cleaned)

    # 2. Заполнение пропусков
    for col in df_cleaned.columns:
        if df_cleaned[col].isna().sum() == 0:
            continue

        if pd.api.types.is_numeric_dtype(df_cleaned[col]):
            if strategy == "median":
                fill_val = df_cleaned[col].median()
            elif strategy == "zero":
                fill_val = 0
            else:  # По умолчанию mean
                fill_val = df_cleaned[col].mean()
            df_cleaned[col] = df_cleaned[col].fillna(fill_val)
        else:
            # Для строковых/категориальных данных заполняем модой или заглушкой
            mode_series = df_cleaned[col].mode()
            fill_val = mode_series[0] if not mode_series.empty else "Unknown"
            df_cleaned[col] = df_cleaned[col].fillna(fill_val)

    report = {
        "initial_rows": initial_rows,
        "final_rows": len(df_cleaned),
        "duplicates_removed": duplicates_removed,
        "missing_values_filled": missing_before,
        "fill_strategy": strategy
    }
    return df_cleaned, report


def generate_plot_image(df: pd.DataFrame, plot_type: str = "corr", column: str = None) -> io.BytesIO:
    """Генерирует график в буфер памяти (PNG)."""
    numeric_df = df.select_dtypes(include=["number"])
    if numeric_df.empty:
        raise ValueError("Нет числовых данных для построения графика")

    plt.figure(figsize=(10, 6))

    if plot_type == "hist":
        target_col = column if (column and column in numeric_df.columns) else numeric_df.columns[0]
        sns.histplot(numeric_df[target_col].dropna(), kde=True, color="#2b5c8f")
        plt.title(f"Распределение значений: {target_col}")
        plt.xlabel(target_col)
        plt.ylabel("Частота")
    else:
        # По умолчанию тепловая карта корреляций
        sns.heatmap(numeric_df.corr(), annot=True, cmap="coolwarm", fmt=".2f")
        plt.title("Матрица корреляций признаков")

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=150)
    plt.close()
    buf.seek(0)
    return buf
