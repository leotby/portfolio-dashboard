# Pydantic models: defines and validates all API request and response schemas

from __future__ import annotations

import re

from pydantic import BaseModel, field_validator, model_validator

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class RefreshRequest(BaseModel):
    tickers: list[str]
    start_date: str
    end_date: str

    @field_validator("tickers")
    @classmethod
    def tickers_non_empty(cls, v: list[str]) -> list[str]:
        if len(v) < 1:
            raise ValueError("tickers must contain at least one item.")
        return v

    @field_validator("start_date", "end_date")
    @classmethod
    def date_format(cls, v: str) -> str:
        if not _DATE_RE.match(v):
            raise ValueError(f"Date must match YYYY-MM-DD format. Got: {v!r}")
        return v

    @model_validator(mode="after")
    def start_before_end(self) -> RefreshRequest:
        if self.start_date >= self.end_date:
            raise ValueError("start_date must be strictly before end_date.")
        return self


class AnalyzeRequest(BaseModel):
    weights: dict[str, float]

    @field_validator("weights")
    @classmethod
    def weights_non_empty(cls, v: dict[str, float]) -> dict[str, float]:
        if len(v) < 1:
            raise ValueError("weights must contain at least one item.")
        return v


class BenchmarkRequest(BaseModel):
    ticker: str

    @field_validator("ticker")
    @classmethod
    def ticker_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("ticker must be a non-empty string.")
        return v.strip()
