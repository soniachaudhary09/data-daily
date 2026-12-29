"""Runs practice SQL safely, on a tiny shop that lives only in memory."""
import re
import sqlite3

import pandas as pd

TABLE_NAMES = ["customers", "orders", "employees"]
TABLES = """
CREATE TABLE customers (id INTEGER, name TEXT, city TEXT);
CREATE TABLE orders (id INTEGER, customer_id INTEGER, product TEXT, amount INTEGER, status TEXT, order_date TEXT);
CREATE TABLE employees (id INTEGER, name TEXT, department TEXT, salary INTEGER, manager_id INTEGER);
"""
SHOP = TABLES + """
INSERT INTO customers VALUES (1,'Asha','Delhi'),(2,'Ravi','Mumbai'),(3,'Meena','Delhi'),(4,'Kabir','Pune'),(5,'Zoya','Mumbai'),(6,'Dev','Delhi');
INSERT INTO orders VALUES
(101,1,'Shoes',2500,'Paid','2026-09-05'),(102,2,'Watch',4000,'Paid','2026-09-12'),(103,1,'Bag',1500,'Refunded','2026-09-20'),
(104,3,'Phone',15000,'Paid','2026-10-03'),(105,2,'Shirt',900,'Pending','2026-10-11'),(106,5,'Laptop',52000,'Paid','2026-10-19'),
(107,3,'Cover',300,'Paid','2026-10-27'),(108,1,'Watch',4200,'Paid','2026-11-02'),(109,3,'Shoes',2600,'Paid','2026-11-09'),
(110,2,'Phone',14500,'Paid','2026-11-16'),(111,5,'Bag',1800,'Refunded','2026-11-23');
INSERT INTO employees VALUES (1,'Nisha','Finance',90000,NULL),(2,'Arjun','Finance',60000,1),(3,'Pooja','Finance',60000,1),
(4,'Vikram','IT',85000,1),(5,'Sara','IT',95000,4),(6,'Imran','IT',70000,4),(7,'Divya','Sales',50000,1),(8,'Rohan','Sales',42000,7);
"""
# A second shop with different data. Your query must work on both,
# so a query that is right only by luck is caught.
SECOND_SHOP = TABLES + """
INSERT INTO customers VALUES (1,'Tara','Jaipur'),(2,'Anil','Jaipur'),(3,'Farah','Noida'),(4,'Mohan','Delhi'),(5,'Aarti','Noida'),(6,'Leela','Noida');
INSERT INTO orders VALUES
(207,2,'Laptop',60000,'Paid','2026-10-01'),(201,1,'Laptop',60000,'Paid','2026-11-30'),(205,2,'Shoes',1000,'Paid','2026-11-05'),
(202,3,'Shoes',5000,'Pending','2026-10-31'),(206,3,'Bag',7000,'Paid','2026-08-15'),(204,1,'Shirt',800,'Refunded','2026-09-09'),
(203,6,'Shirt',650,'Paid','2026-10-10'),(208,6,'Shirt',700,'Paid','2026-11-01'),(209,3,'Phone',5400,'Refunded','2026-09-25');
INSERT INTO employees VALUES (3,'Gita','HR',70000,NULL),(1,'Omar','HR',75000,3),(5,'Neel','HR',75000,3),(2,'Lata','IT',99000,3),
(4,'Yash','IT',40000,2),(6,'Ira','Sales',52000,3),(8,'Sam','Sales',52000,6),(9,'Zara','Sales',45000,8),(7,'Kiran','Sales',45000,8);
"""


def run_sql(query, shop=SHOP):
    db = sqlite3.connect(":memory:")
    db.executescript(shop)
    db.execute("PRAGMA query_only = ON")  # looking is allowed, changing is not
    steps = iter(range(200))
    db.set_progress_handler(lambda: next(steps, None) is None, 10_000)  # stop a query that never ends
    try:
        cursor = db.execute(query)
        if cursor.description is None:
            raise sqlite3.Error("Please write a SELECT query.")
        names = []
        for column in cursor.description:  # two columns can have the same name, so add a number
            names.append(f"{column[0]} ({len(names) + 1})" if column[0] in names else column[0])
        return pd.DataFrame(cursor.fetchmany(500), columns=names, dtype=object)
    finally:
        db.close()


def tidy(table):
    """Make rows easy to compare: 5 and 5.0 are the same, and so are empty values."""
    def cell(value):
        if pd.isna(value):
            return None
        return round(float(value), 2) if isinstance(value, (int, float)) else value
    return [tuple(cell(v) for v in row) for row in table.itertuples(index=False, name=None)]


def same_result(mine, correct, order_matters):
    a, b = tidy(mine), tidy(correct)
    return a == b if order_matters else sorted(a, key=repr) == sorted(b, key=repr)


def check_sql(mine, correct):
    """Return 'right', 'wrong', or 'lucky' (right here, but not with other data)."""
    order_matters = re.search(r"ORDER BY[^)]*$", correct) is not None  # only a sort at the very end
    if not same_result(run_sql(mine), run_sql(correct), order_matters):
        return "wrong"
    if not same_result(run_sql(mine, SECOND_SHOP), run_sql(correct, SECOND_SHOP), order_matters):
        return "lucky"
    return "right"


def tables_needed(query):
    return [t for t in TABLE_NAMES if re.search(rf"\b{t}\b", query)]
