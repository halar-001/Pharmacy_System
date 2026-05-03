# app/modules/pos/services.py
from app.core.database import get_db_connection

def process_checkout(user_id, cart_items, payment_type, total_amount, customer_id=None, account_id=None, transaction_reference=None):
    """
    Handles the complete checkout process using a strict SQL transaction.
    """
    connection = get_db_connection()
    try:
        with connection.cursor() as cursor:
            # 1. Create the main Sale record
            sale_query = """
                INSERT INTO sales (user_id, customer_id, total_amount, payment_type, account_id, transaction_reference) 
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sale_query, (user_id, customer_id, total_amount, payment_type, account_id, transaction_reference))
            sale_id = cursor.lastrowid

            # 2. Process each item in the cart
            for item in cart_items:
                product_id = item['id'] 
                
                # Check current stock
                cursor.execute("SELECT stock_quantity FROM products WHERE id = %s", (product_id,))
                current_stock = cursor.fetchone()['stock_quantity']

                if current_stock < item['quantity']:
                    raise ValueError(f"Insufficient stock for product ID {product_id}")

                # Insert the item into sale_items
                item_query = """
                    INSERT INTO sale_items (sale_id, product_id, quantity, price_at_sale) 
                    VALUES (%s, %s, %s, %s)
                """
                cursor.execute(item_query, (sale_id, product_id, item['quantity'], item['price']))

                # Deduct from main inventory
                update_stock_query = "UPDATE products SET stock_quantity = stock_quantity - %s WHERE id = %s"
                cursor.execute(update_stock_query, (item['quantity'], product_id))

            # 3. If it's a Khata transaction, update the customer's ledger
            if payment_type == 'Monthly Khata' and customer_id:
                ledger_query = """
                    INSERT INTO credit_ledgers (customer_id, transaction_type, amount, related_sale_id) 
                    VALUES (%s, 'Credit Purchase', %s, %s)
                """
                cursor.execute(ledger_query, (customer_id, total_amount, sale_id))

        connection.commit()
        return sale_id

    except Exception as e:
        connection.rollback()
        raise e
    finally:
        connection.close()