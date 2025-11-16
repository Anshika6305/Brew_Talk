# app.py
from flask import Flask, render_template, request, redirect, url_for, flash
import config         # Import our config
import database as db # Import our database functions

# Initialize Flask app
app = Flask(__name__)
app.secret_key = config.SECRET_KEY

# Initialize the database connection and create tables
# This will run when the application first starts
with app.app_context():
    db.init_db()

# A context processor to inject the watsonx widget into all templates
@app.context_processor
def inject_watsonx_widget():
    """Injects the WatsonX Chat Widget HTML into all templates."""
    return dict(watsonx_widget=config.WATSONX_CHAT_WIDGET)

# --- ROUTES ---

@app.route('/')
def index():
    """Home dashboard - shows pending order count."""
    pending_count = db.get_pending_orders_count()
    return render_template('index.html', pending_count=pending_count)

@app.route('/menu', methods=['GET', 'POST'])
def menu():
    """Menu management page - list items and add new ones."""
    if request.method == 'POST':
        name = request.form['name'].strip().title()
        try:
            price = float(request.form['price'])
        except ValueError:
            flash("Price must be a number.")
            return redirect(url_for('menu'))
        
        in_stock = 'in_stock' in request.form

        # Call the database function
        success, message = db.add_menu_item(name, price, in_stock)
        flash(message)
        
        return redirect(url_for('menu'))

    # GET request
    menu_items = db.get_menu_items()
    return render_template('menu.html', menu_items=menu_items)

@app.route('/order', methods=['GET', 'POST'])
def order():
    """Place order page."""
    if request.method == 'POST':
        # Pass the entire form to our database function to process
        total = db.process_new_order(request.form)

        if total is None:
            flash("Please select at least one item.")
            return redirect(url_for('order'))
        else:
            flash(f"Order placed successfully! Total: ₹{total:.2f}")
            return redirect(url_for('index'))

    # GET request
    menu_items = db.get_menu_items()
    return render_template('order.html', menu_items=menu_items)


@app.route('/manage-orders')
def manage_orders():
    """Show all pending orders."""
    pending_orders = db.get_pending_orders()
    return render_template('manage_orders.html', orders=pending_orders)


@app.route('/complete-order/<int:order_id>')
def complete_order(order_id):
    """Mark an order as complete."""
    db.mark_order_complete(order_id)
    flash(f"Order #{order_id} marked as completed!")
    return redirect(url_for('manage_orders'))

# ============================================================================
# RUN APPLICATION
# ============================================================================

if __name__ == '__main__':
    # This block is for local running only.
    # Gunicorn will run the 'app' variable directly on the cloud.
    print("=" * 70)
    print("CAFE MANAGEMENT - LOCAL DEVELOPMENT SERVER")
    print("=" * 70)
    print(f"Open your browser and go to: http://127.0.0.1:5000")
    print("=" * 70)
    app.run(host='0.0.0.0', port=5000, debug=True)