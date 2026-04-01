import pytest

from app.nlp2sql import Nl2SqlError, nl_to_sql
from app.safety import validate_select_only


def test_nl2sql_generates_select_count():
    sql = nl_to_sql("How many students enrolled in Python courses in 2024?")
    validate_select_only(sql)
    assert "COUNT" in sql.upper()
    assert "JOIN" in sql.upper()


def test_nl2sql_list_students():
    sql = nl_to_sql("List students enrolled in SQL in 2024")
    validate_select_only(sql)
    assert "SELECT" in sql.upper()
    assert "FROM students" in sql


def test_nl2sql_rejects_unknown_question():
    with pytest.raises(Nl2SqlError):
        nl_to_sql("What's the weather today?")

