import sqlite3
from fastapi import FastAPI, Depends, HTTPException, Path
from models import User, Todo

app_db = FastAPI(title="DB CRUD (8.1-8.2)")

def get_db():
    conn = sqlite3.connect("users.db", check_same_thread=False)
    try:
        yield conn
    finally:
        conn.close()

#8.1
def init_db():
    with sqlite3.connect("users.db") as conn:
        # users (8.1)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)
        # todos (8.2)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed BOOLEAN DEFAULT FALSE
            )
        """)
        conn.commit()

init_db()

# 8.1
@app_db.post("/register")
def register_db(user: User, db=Depends(get_db)):
    try:
        db.execute(
            "INSERT INTO users (username, password) VALUES (?, ?)",
            (user.username, user.password)
        )
        db.commit()
        return {"message": "User registered successfully"}
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="User already exists")

# 8.2

#CREATE
@app_db.post("/todos", status_code=201)
def create_todo(todo: Todo, db=Depends(get_db)):
    cur = db.execute(
        "INSERT INTO todos (title, description, completed) VALUES (?, ?, ?)",
        (todo.title, todo.description, todo.completed)
    )
    todo.id = cur.lastrowid
    db.commit()
    return todo

# READ
@app_db.get("/todos/{todo_id}")
def read_todo(todo_id: int = Path(..., gt=0), db=Depends(get_db)):
    row = db.execute(
        "SELECT id, title, description, completed FROM todos WHERE id = ?",
        (todo_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return {"id": row[0], "title": row[1], "description": row[2], "completed": bool(row[3])}

#UPDATE
@app_db.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo: Todo, db=Depends(get_db)):
    db.execute(
        "UPDATE todos SET title=?, description=?, completed=? WHERE id=?",
        (todo.title, todo.description, todo.completed, todo_id)
    )
    db.commit()
    if db.rowcount == 0:
        raise HTTPException(status_code=404, detail="Todo not found")
    return {"id": todo_id, **todo.model_dump()}

#DELETE
@app_db.delete("/todos/{todo_id}")
def delete_todo(todo_id: int, db=Depends(get_db)):
    db.execute("DELETE FROM todos WHERE id=?", (todo_id,))
    db.commit()
    if db.rowcount == 0:
        raise HTTPException(status_code=404, detail="Todo not found")
    return {"message": "Todo deleted successfully"}