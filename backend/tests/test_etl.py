"""Data warehouse time keys. dim_time stores hours 0-23, so every time_id must use a 24-hour clock."""
import inspect
from datetime import datetime

from datawarehouse.etl_dw import DataWarehouseETL


def test_time_id_uses_24_hour_clock():
    etl = DataWarehouseETL(db=None)
    assert etl._generate_time_id(datetime(2026, 3, 7, 14)) == 2026030714
    assert etl._generate_time_id(datetime(2026, 3, 7, 0)) == 2026030700


def test_fact_queries_do_not_use_12_hour_format():
    # PostgreSQL 'HH' is a 12-hour clock: 14:00 -> '02', midnight -> '12'
    source = inspect.getsource(DataWarehouseETL)
    assert "'YYYYMMDDHH')" not in source
    assert source.count("'YYYYMMDDHH24')") >= 4
