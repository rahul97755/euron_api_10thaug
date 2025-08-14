"""
A simple calculator implemented in Python, exposed via a FastAPI service.

Run locally:
    pip install fastapi uvicorn pydantic
    uvicorn calculator_fastapi:app --reload

Then open http://127.0.0.1:8000/docs for interactive Swagger UI.
"""
from __future__ import annotations

from typing import Literal, Optional
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, confloat
import math


class Calculator:
    """Pure functions for common arithmetic.

    Methods raise ValueError for invalid operations (e.g., divide by zero).
    """

    @staticmethod
    def add(a: float, b: float) -> float:
        return a + b

    @staticmethod
    def sub(a: float, b: float) -> float:
        return a - b

    @staticmethod
    def mul(a: float, b: float) -> float:
        return a * b

    @staticmethod
    def div(a: float, b: float) -> float:
        if b == 0:
            raise ValueError("Division by zero is not allowed")
        return a / b

    @staticmethod
    def pow(a: float, b: float) -> float:
        # Python handles many edge cases; still guard for NaNs from invalid roots
        try:
            result = a ** b
        except OverflowError as exc:
            raise ValueError("Result overflowed the numeric range") from exc
        if math.isnan(result):
            raise ValueError("Operation resulted in NaN")
        return result

    @staticmethod
    def sqrt(x: confloat(ge=0)) -> float:  # type: ignore[valid-type]
        # pydantic validation ensures x >= 0 for models; still guard for direct use
        if x < 0:
            raise ValueError("Square root of negative number is not allowed")
        return math.sqrt(x)


# ---------- FastAPI layer ----------
app = FastAPI(title="Calculator API", version="1.0.0", description="Basic arithmetic operations via REST endpoints.")


class BinaryOpRequest(BaseModel):
    op: Literal["add", "sub", "mul", "div", "pow"] = Field(..., description="Operation to perform")
    a: float = Field(..., description="First operand")
    b: float = Field(..., description="Second operand")


class UnaryOpRequest(BaseModel):
    op: Literal["sqrt"] = Field(..., description="Operation to perform")
    x: float = Field(..., description="Single operand (non-negative for sqrt)")


class Result(BaseModel):
    result: float


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/add", response_model=Result)
def add(a: float = Query(...), b: float = Query(...)):
    return Result(result=Calculator.add(a, b))


@app.get("/sub", response_model=Result)
def subtract(a: float = Query(...), b: float = Query(...)):
    return Result(result=Calculator.sub(a, b))


@app.get("/mul", response_model=Result)
def multiply(a: float = Query(...), b: float = Query(...)):
    return Result(result=Calculator.mul(a, b))


@app.get("/div", response_model=Result)
def divide(a: float = Query(...), b: float = Query(...)):
    try:
        return Result(result=Calculator.div(a, b))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/pow", response_model=Result)
def power(a: float = Query(...), b: float = Query(...)):
    try:
        return Result(result=Calculator.pow(a, b))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/sqrt", response_model=Result)
def sqrt(x: float = Query(..., ge=0)):
    try:
        return Result(result=Calculator.sqrt(x))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/calc", response_model=Result)
def calc(request: BinaryOpRequest | UnaryOpRequest):
    """Unified endpoint that accepts either a binary or unary operation model.

    Example payloads:
    - {"op": "add", "a": 2, "b": 3}
    - {"op": "sqrt", "x": 9}
    """
    try:
        if isinstance(request, BinaryOpRequest):
            if request.op == "add":
                return Result(result=Calculator.add(request.a, request.b))
            if request.op == "sub":
                return Result(result=Calculator.sub(request.a, request.b))
            if request.op == "mul":
                return Result(result=Calculator.mul(request.a, request.b))
            if request.op == "div":
                return Result(result=Calculator.div(request.a, request.b))
            if request.op == "pow":
                return Result(result=Calculator.pow(request.a, request.b))
        else:  # UnaryOpRequest
            if request.op == "sqrt":
                return Result(result=Calculator.sqrt(request.x))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Fallback—should be unreachable because of Literal typing
    raise HTTPException(status_code=400, detail="Unsupported operation or invalid payload")


if __name__ == "__main__":
    # Simple CLI fallback for quick checks
    import argparse

    parser = argparse.ArgumentParser(description="Calculator CLI")
    parser.add_argument("op", choices=["add", "sub", "mul", "div", "pow", "sqrt"], help="Operation")
    parser.add_argument("a", type=float, help="First operand or the value for sqrt")
    parser.add_argument("b", type=float, nargs="?", help="Second operand (not used for sqrt)")
    args = parser.parse_args()

    try:
        if args.op == "sqrt":
            print(Calculator.sqrt(args.a))
        else:
            if args.b is None:
                parser.error("Operation requires two operands")
            ops = {
                "add": Calculator.add,
                "sub": Calculator.sub,
                "mul": Calculator.mul,
                "div": Calculator.div,
                "pow": Calculator.pow,
            }
            print(ops[args.op](args.a, args.b))
    except ValueError as e:
        print(f"Error: {e}")
