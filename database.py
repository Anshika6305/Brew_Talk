# database.py
import ibm_db
import config
import json
from typing import List, Tuple, Any, Dict, Optional

# Global connection object
db_conn = None

def get_db_connection():
    """Establishes or reuses a persistent database connection."""
    global db_conn
    if db_conn is None:
        if config.DB_CONN_STRING is None:
            print("CRITICAL: DB_CONN_STRING is not set. Check environment variables.")
            return None
        try:
            # Connect to the database
            db_conn = ibm_db.connect(config.DB_CONN_STRING, "", "")
            print("Database connection successful!")
        except Exception as e:
            print(f"CRITICAL: Error connecting to database: {e}")
            return None
    return db_conn

def init_db() -> None:
    """Create database tables if they don't exist."""
    conn = get_db_connection()
    if conn is None:
        print("CRITICAL: No database connection for init_db. Tables NOT created.")
        return

    # Db2 uses 'GENERATED ALWAYS AS IDENTITY' instead of 'AUTOINCREMENT'
    # 'UNIQUE' constraint handles duplicate item names
    create_items_table = '''
        CREATE TABLE IF NOT EXISTS initial_items (
            id INTEGER GENERATED ALWAYS AS IDENTITY (START WITH 1, INCREMENT BY 1) PRIMARY KEY,
            name VARCHAR(100) NOT NULL UNIQUE,
            price REAL NOT NULL,
            in_stock BOOLEAN NOT NULL DEFAULT TRUE,
            image VARCHAR(100)
        )'''
    
    create_orders_table = '''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER GENERATED ALWAYS AS IDENTITY (START WITH 1, INCREMENT BY 1) PRIMARY KEY,
            items VARCHAR(1000) NOT NULL,
            total_price REAL NOT NULL,
            status VARCHAR(50) NOT NULL DEFAULT 'Pending'
        )'''
    
    try:
        ibm_db.exec_immediate(conn, create_items_table)
        print("Table 'initial_items' checked/created.")
    except Exception as e:
        if 'SQLSTATE=42710' not in str(e): # '42710' is 'table already exists'
            print(f"Error creating 'initial_items' table: {e}")

    try:
        ibm_db.exec_immediate(conn, create_orders_table)
        print("Table 'orders' checked/created.")
    except Exception as e:
        if 'SQLSTATE=42710' not in str(e):
            print(f"Error creating 'orders' table: {e}")

    # ----- SEED INITIAL MENU ITEMS -----
    try:
        count_stmt = ibm_db.exec_immediate(conn, 'SELECT COUNT(*) FROM initial_items')
        count = ibm_db.fetch_tuple(count_stmt)[0]

        if count == 0:
            print("Seeding initial menu items...")
            initial_items = [
                ('Cappuccino', 150.0, True, 'cappuccino.jpg'),
                ('Latte', 160.0, True, 'latte.jpg'),
                ('Americano', 140.0, True, 'americano.jpg'),
                ('Mocha', 180.0, True, 'mocha.jpg'),
                ('Frappe', 200.0, True, 'frappe.jpg'),
                ('Cheesecake', 250.0, True, 'cheesecake.jpg'),
                ('Pastry', 120.0, True, 'pastry.jpg'),
                ('Brownie', 100.0, True, 'brownie.jpg'),
                ('Vegetable Sandwich', 180.0, True, 'veg_sandwich.jpg'),
                ('Grilled Cheese Sandwich', 200.0, True, 'grilled_cheese.jpg'),
                ('Croissant', 80.0, True, 'croissant.jpg'),
                ('Cookies', 60.0, True, 'cookies.jpg')
            ]
            
            insert_sql = "INSERT INTO initial_items (name, price, in_stock, image) VALUES (?, ?, ?, ?)"
            stmt = ibm_db.prepare(conn, insert_sql)
            
            for item in initial_items:
                ibm_db.execute(stmt, item)
            print("Database seeded with initial items.")
    except Exception as e:
        print(f"Error seeding database: {e}")

def _dict_fetch_all(stmt) -> List[Dict]:
    """Helper to convert ibm_db result to a list of dicts."""
    results = []
    row = ibm_db.fetch_assoc(stmt)
    while row:
        # Convert keys to lowercase for consistency, as Db2 returns uppercase
        results.append({k.lower(): v for k, v in row.items()})
        row = ibm_db.fetch_assoc(stmt)
    return results

def get_menu_items() -> List[Dict]:
    """Fetch all menu items from database."""
    conn = get_db_connection()
    if conn is None: return []
    
    try:
        stmt = ibm_db.exec_immediate(conn, 'SELECT * FROM initial_items ORDER BY name')
        return _dict_fetch_all(stmt)
    except Exception as e:
        print(f"Error in get_menu_items: {e}")
        return []

def get_pending_orders_count() -> int:
    """Count how many orders are still 'Pending'."""
    conn = get_db_connection()
    if conn is None: return 0
    
    try:
        stmt = ibm_db.exec_immediate(conn, "SELECT COUNT(*) FROM orders WHERE status = 'Pending'")
        return ibm_db.fetch_tuple(stmt)[0]
    except Exception as e:
        print(f"Error in get_pending_orders_count: {e}")
        return 0

def add_menu_item(name: str, price: float, in_stock: bool) -> Tuple[bool, str]:
    """Adds a new item to the menu. Returns (success, message)."""
    conn = get_db_connection()
    if conn is None: return (False, "Database connection error")

    sql = 'INSERT INTO initial_items (name, price, in_stock) VALUES (?, ?, ?)'
    try:
        stmt = ibm_db.prepare(conn, sql)
        ibm_db.execute(stmt, (name, price, in_stock))
        return (True, f"Added {name} to menu!")
    except Exception as e:
        # 'SQLSTATE=23505' is the code for a UNIQUE constraint violation
        if 'SQLSTATE=23505' in str(e):
            return (False, f"Item '{name}' already exists!")
        else:
            print(f"Error in add_menu_item: {e}")
            return (False, f"An error occurred: {e}")

def process_new_order(form_data: Dict) -> Optional[float]:
    """Processes form data to create an order. Returns total price or None."""
    conn = get_db_connection()
    if conn is None: return None
    
    items = []
    total = 0.0
    
    # Get menu items. Our helper ensures keys are lowercase.
    menu = {item['id']: item for item in get_menu_items()}
    
    for item_id, item_details in menu.items():
        check_name = f"item_{item_id}"
        qty_name = f"qty_{item_id}"

        if check_name in form_data:
            try:
                qty = int(form_data.get(qty_name, 1))
                if qty > 0:
                    items.append({"name": item_details["name"], "qty": qty})
                    total += item_details["price"] * qty
            except ValueError:
                continue # Ignore invalid quantity

    if not items:
        return None  # No valid items selected

    sql = 'INSERT INTO orders (items, total_price, status) VALUES (?, ?, ?)'
    try:
        stmt = ibm_db.prepare(conn, sql)
        ibm_db.execute(stmt, (json.dumps(items), total, 'Pending'))
        return total
    except Exception as e:
        print(f"Error in process_new_order: {e}")
        return None

def get_pending_orders() -> List[Dict]:
    """Fetches all pending orders."""
    conn = get_db_connection()
    if conn is None: return []
    
    try:
        stmt = ibm_db.exec_immediate(conn, "SELECT * FROM orders WHERE status = 'Pending' ORDER BY id")
        return _dict_fetch_all(stmt)
    except Exception as e:
        print(f"Error in get_pending_orders: {e}")
        return []

def mark_order_complete(order_id: int) -> None:
    """Updates an order status to 'Completed'."""
    conn = get_db_connection()
    if conn is None: return
    
    sql = "UPDATE orders SET status='Completed' WHERE id=?"
    try:
        stmt = ibm_db.prepare(conn, sql)
        ibm_db.execute(stmt, (order_id,))
    except Exception as e:
        print(f"Error in mark_order_complete: {e}")