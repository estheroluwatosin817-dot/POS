# Kit POS

A Python point-of-sale application with a graphical interface, inventory display, product images, cart checkout, sales reporting, and user management.

## Features

- Graphical POS interface in Tkinter
- Product catalogue with price, category, and stock
- Search by name or category
- Add items to cart and checkout with receipt generation
- Daily sales report with total revenue
- Low-stock alerts
- Persistent inventory and sales data in JSON files
- Product image display in the interface
- User authentication (login/register) with role-based access (admin/user)
- Admin panel to add, edit, and delete products
- Order history per user

## Getting Started

1. Install Python 3.8 or newer.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Open a terminal in this folder.
4. Run the basic version:
   ```bash
   python kit_pos.py
   ```
   Or run the full version with user management:
   ```bash
   python kit_pos_full.py
   ```

## Files

- `kit_pos.py`: Basic POS interface (no login required)
- `kit_pos_full.py`: Full POS with user authentication, admin panel, and receipt export
- `products.json`: Product inventory data
- `sales.json`: Sales history data
- `users.json`: User accounts (used by kit_pos_full.py)
- `requirements.txt`: Python dependencies (Pillow for enhanced image support)
- `generate_images.py`: Script to generate placeholder product images
- `images/`: Product image assets used by the GUI
- `receipts/`: Exported receipt files (used by kit_pos_full.py)

## Usage

**Basic version (kit_pos.py):** Start the app and use the search bar or category filter to find products. Add items to the cart, then checkout to record a sale. Use the daily sales report button to view today's revenue.

**Full version (kit_pos_full.py):** Log in or register an account. Browse products, click on any product for details, add to cart, and checkout with payment method selection. Admin users can manage products via the admin panel.
# POS
