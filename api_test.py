from fastapi  import FastAPI # pyright: ignore[reportMissingImports]

app= FastAPI()

@app.get("/")
def add(a:int, b:int):
    return a+b

print(add(5,5))
