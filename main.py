import sqlite3
from fastapi import FastAPI
from pydantic import BaseModel,Field
from typing import Optional
from datetime import date

app=FastAPI()

def get_connection():
    conn=sqlite3.connect("expenses.db")
    conn.row_factory=sqlite3.Row
    return conn


def init_db():
    conn=get_connection()
    cur=conn.cursor()
    cur.execute('''
            CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            expense_date TEXT NOT NULL)
        ''')    
    conn.commit()
    conn.close()
init_db()

class ExpenseCreate(BaseModel):
    title: str = Field(min_length=1,max_length=100)
    amount: float = Field(gt=0) #gt=greater than
    category: str = Field(min_length=1,max_length=50)
    expense_date: Optional[str] = None

@app.post("/expenses",status_code=201)








@app.get("/")
async def root():
    return {"message":"Hello World"}