-- database/02_seed_data.sql
USE pharmacy_db;

-- 1. Add a Supplier
INSERT INTO suppliers (company_name, contact_person, phone_number) 
VALUES ('GSK Pakistan', 'Ali Raza', '0300-1234567');

-- 2. Add Dummy Inventory (One healthy, one low stock, one expiring soon)
INSERT INTO products (name, formula, purchase_price, selling_price, stock_quantity, min_stock_level, expiry_date, supplier_id) 
VALUES 
('Panadol 500mg', 'Paracetamol', 15.00, 20.00, 500, 50, '2028-12-31', 1),
('Augmentin 625mg', 'Amoxicillin', 120.00, 150.00, 8, 20, '2027-05-15', 1),  -- Will trigger Low Stock alert
('Brufen 400mg', 'Ibuprofen', 25.00, 35.00, 100, 10, '2026-06-01', 1);     -- Will trigger Expiry alert

-- 3. Add a Dummy Khata Customer
INSERT INTO customers (full_name, phone_number, address, credit_limit) 
VALUES ('Ahmed (Neighborhood Store)', '0333-9876543', 'House 42, Street 7', 5000.00);