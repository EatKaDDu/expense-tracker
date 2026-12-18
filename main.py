import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from datetime import date
from fastapi.responses import FileResponse

# Create the FastAPI application instance
app = FastAPI()


def get_connection():
    # Open (or create) the local SQLite database file
    conn = sqlite3.connect("expenses.db")
    # Return rows as dict-like objects (accessible by column name, e.g. row["amount"])
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    # Create the expenses table once on startup if it doesn't exist yet
    cur.execute('''
            CREATE TABLE IF NOT EXISTS expenses(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            expense_date TEXT NOT NULL)
        ''')
    conn.commit()  # Save changes to the database file
    conn.close()


# Run table initialization when the server starts
init_db()


# Pydantic model: automatically validates incoming JSON for POST /expenses
class ExpenseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=100)     # Rejects empty titles
    amount: float = Field(gt=0)                          # gt=0 rejects 0 or negative amounts
    category: str = Field(min_length=1, max_length=50)
    expense_date: Optional[str] = None                   # Optional; defaults to today if omitted


# 201 = HTTP status code for "Created"
@app.post("/expenses", status_code=201)
def Expenses_fxn(expenses: ExpenseCreate):
    # Use the provided date, or fall back to today's date in YYYY-MM-DD format
    expense_date = expenses.expense_date or date.today().isoformat()

    conn = get_connection()
    cur = conn.cursor()
    # Use '?' placeholders instead of f-strings to prevent SQL injection
    cur.execute(
        "INSERT INTO expenses (title, amount, category, expense_date) VALUES (?, ?, ?, ?)",
        (expenses.title, expenses.amount, expenses.category, expense_date),
    )
    conn.commit()
    new_id = cur.lastrowid  # Auto-generated ID of the row we just inserted
    conn.close()

    return {"id": new_id, "message": "Expense added"}

# GET endpoint to fetch all saved expenses and calculate the total spent
@app.get("/expenses")
def list_expenses(category:Optional[str]=None):
    conn = get_connection()
    cur = conn.cursor()
    if category:
        cur.execute("SELECT * FROM expenses WHERE LOWER(category)=LOWER(?) ORDER BY expense_date DESC, id DESC",(category,))
    # Fetch all rows, showing the newest date (and newest ID) first
    else :
        cur.execute("SELECT * FROM expenses ORDER BY expense_date DESC, id DESC")
    rows = cur.fetchall()  # Grab all matching rows from the query
    conn.close()           # No commit() needed because SELECT only reads data

    # Convert each sqlite3.Row into a normal Python dict so FastAPI can return JSON
    expenses = [dict(row) for row in rows]
    # Add up the "amount" from every expense dictionary (returns 0 if list is empty)
    total = sum(item["amount"] for item in expenses)

    return {"total_spent": total, "count": len(expenses), "expenses": expenses}

# DELETE endpoint to remove a single expense by its ID from the URL
@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int):
    conn = get_connection()
    cur = conn.cursor()
    # Delete the matching row; (expense_id,) needs a trailing comma to be a 1-item tuple
    cur.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    conn.commit()  # Save the deletion to expenses.db

    # rowcount tells us how many rows were deleted (0 means that ID didn't exist)
    if cur.rowcount == 0:
        conn.close()
        # Return a 404 Not Found error instead of pretending it succeeded
        raise HTTPException(status_code=404, detail="Expense not found")
    else:
        conn.close()
        return {"message": f"Expense {expense_id} deleted"}

@app.get("/summary")
def get_summary():
    conn=get_connection()
    cur=conn.cursor()
    cur.execute("SELECT  category,SUM(amount) AS total,COUNT(*) AS count FROM expenses GROUP BY category ORDER BY total DESC ")
    rows=cur.fetchall()
    conn.close()
    breakdown=[dict(row) for row in rows]
    grand_total=sum(item["total"] for item in breakdown)
    return {"grand_total": grand_total, "by_category": breakdown}



@app.get("/")
async def root():
    return FileResponse("static/index.html")