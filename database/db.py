"""PostgreSQL queries. The frontend and API never open a database connection."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.rows import dict_row

load_dotenv(Path(__file__).with_name(".env"))

# Only these columns may be written. The generated id is never supplied by the client.
COLUMNS = (
    "brand_name", "model", "price", "rating", "has_5g", "has_nfc",
    "has_ir_blaster", "processor_brand", "num_cores", "processor_speed",
    "battery_capacity", "fast_charging_available", "fast_charging", "ram_capacity",
    "internal_memory", "screen_size", "refresh_rate", "num_rear_cameras",
    "num_front_cameras", "os", "primary_camera_rear", "primary_camera_front",
    "extended_memory_available", "extended_upto", "resolution_width", "resolution_height",
)


class DatabaseConfigurationError(Exception):
    pass


def connect():
    user = os.getenv("DB_USER")
    name = os.getenv("DB_NAME")
    if not user or not name:
        raise DatabaseConfigurationError("Set DB_USER and DB_NAME in database/.env.")
    return psycopg.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=name,
        user=user,
        password=os.getenv("DB_PASSWORD", ""),
        connect_timeout=5,
        row_factory=dict_row,
    )


def list_smartphones(limit: int, offset: int):
    with connect() as connection:
        return connection.execute(
            "SELECT * FROM public.smartphones ORDER BY id LIMIT %s OFFSET %s",
            (limit, offset),
        ).fetchall()


def get_smartphone(phone_id: int):
    with connect() as connection:
        return connection.execute(
            "SELECT * FROM public.smartphones WHERE id = %s", (phone_id,)
        ).fetchone()


def checked_columns(data: dict):
    if set(data) - set(COLUMNS):
        raise ValueError("Unexpected column name")
    return list(data)


def create_smartphone(data: dict):
    columns = checked_columns(data)
    if columns:
        query = sql.SQL("INSERT INTO public.smartphones ({}) VALUES ({}) RETURNING *").format(
            sql.SQL(", ").join(map(sql.Identifier, columns)),
            sql.SQL(", ").join(sql.Placeholder() for _ in columns),
        )
        values = [data[column] for column in columns]
    else:
        query = sql.SQL("INSERT INTO public.smartphones DEFAULT VALUES RETURNING *")
        values = []
    with connect() as connection:
        return connection.execute(query, values).fetchone()


def update_smartphone(phone_id: int, data: dict):
    columns = checked_columns(data)
    if not columns:
        raise ValueError("No columns supplied")
    assignments = sql.SQL(", ").join(
        sql.SQL("{} = %s").format(sql.Identifier(column)) for column in columns
    )
    query = sql.SQL("UPDATE public.smartphones SET {} WHERE id = %s RETURNING *").format(assignments)
    values = [data[column] for column in columns] + [phone_id]
    with connect() as connection:
        return connection.execute(query, values).fetchone()


def delete_smartphone(phone_id: int):
    with connect() as connection:
        return connection.execute(
            "DELETE FROM public.smartphones WHERE id = %s RETURNING id", (phone_id,)
        ).fetchone()
