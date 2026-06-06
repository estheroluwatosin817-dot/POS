import json
import os
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

DATA_FOLDER = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(DATA_FOLDER, "products.json")
SALES_FILE = os.path.join(DATA_FOLDER, "sales.json")
IMAGES_FOLDER = os.path.join(DATA_FOLDER, "images")

class Product:
    def __init__(self, product_id, name, category, price, quantity, image="placeholder.ppm", restock_threshold=5):
        self.id = product_id
        self.name = name
        self.category = category
        self.price = price
        self.quantity = quantity
        self.image = image
        self.restock_threshold = restock_threshold

    def to_dict(self):
        return {
            "product_id": self.id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "quantity": self.quantity,
            "image": self.image,
            "restock_threshold": self.restock_threshold,
        }

    def is_low_stock(self):
        return self.quantity <= self.restock_threshold

    def available_text(self):
        return "In stock" if self.quantity > 0 else "Out of stock"

class KitPOS:
    def __init__(self):
        self.products = self.load_products()
        self.sales = self.load_sales()
        self.cart = []
        self.product_images = {}
        self.root = tk.Tk()
        self.root.title("Kit POS - Retail Point of Sale")
        self.root.geometry("1080x700")
        self.root.configure(bg="#1b2431")
        self.root.option_add("*Font", ("Segoe UI", 10))

        self.search_var = tk.StringVar()
        self.category_var = tk.StringVar(value="All")
        self.status_var = tk.StringVar(value="Ready")

        self.build_interface()
        self.load_all_images()
        self.refresh_product_cards()
        self.update_cart_view()

    def load_products(self):
        if not os.path.exists(PRODUCTS_FILE):
            return {}
        with open(PRODUCTS_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        return {item["product_id"]: Product(**item) for item in data}

    def save_products(self):
        with open(PRODUCTS_FILE, "w", encoding="utf-8") as file:
            json.dump([product.to_dict() for product in self.products.values()], file, indent=4)

    def load_sales(self):
        if not os.path.exists(SALES_FILE):
            return []
        with open(SALES_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    def save_sales(self):
        with open(SALES_FILE, "w", encoding="utf-8") as file:
            json.dump(self.sales, file, indent=4)

    def load_image(self, file_name):
        if file_name in self.product_images:
            return self.product_images[file_name]

        image_path = os.path.join(IMAGES_FOLDER, file_name)
        if not os.path.exists(image_path):
            image = tk.PhotoImage(width=80, height=80)
        else:
            try:
                image = tk.PhotoImage(file=image_path)
            except tk.TclError:
                image = tk.PhotoImage(width=80, height=80)

        self.product_images[file_name] = image
        return image

    def load_all_images(self):
        for product in self.products.values():
            self.load_image(product.image)

    def build_interface(self):
        header_frame = tk.Frame(self.root, bg="#101820")
        header_frame.pack(fill="x", padx=12, pady=8)

        title = tk.Label(header_frame, text="Kit POS", fg="#f5f5f5", bg="#101820", font=("Segoe UI", 22, "bold"))
        title.pack(side="left")
        subtitle = tk.Label(header_frame, text="Point of Sale", fg="#9aa2b8", bg="#101820")
        subtitle.pack(side="left", padx=12)

        search_frame = tk.Frame(self.root, bg="#1b2431")
        search_frame.pack(fill="x", padx=12, pady=(0, 12))

        tk.Label(search_frame, text="Search:", fg="#d1d5db", bg="#1b2431").pack(side="left", padx=(0, 6))
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=28)
        search_entry.pack(side="left")
        search_entry.bind("<KeyRelease>", lambda event: self.refresh_product_cards())

        tk.Label(search_frame, text="Category:", fg="#d1d5db", bg="#1b2431").pack(side="left", padx=(16, 6))
        categories = ["All"] + sorted({product.category for product in self.products.values()})
        category_menu = ttk.Combobox(search_frame, values=categories, textvariable=self.category_var, state="readonly", width=16)
        category_menu.pack(side="left")
        category_menu.bind("<<ComboboxSelected>>", lambda event: self.refresh_product_cards())

        clear_button = tk.Button(search_frame, text="Clear", command=self.clear_filters, bg="#3b4252", fg="#f8fafc", activebackground="#5b6b89")
        clear_button.pack(side="left", padx=(12, 0))

        main_frame = tk.Frame(self.root, bg="#1b2431")
        main_frame.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.product_canvas = tk.Canvas(main_frame, bg="#1b2431", highlightthickness=0)
        self.product_scroll = tk.Scrollbar(main_frame, orient="vertical", command=self.product_canvas.yview)
        self.product_container = tk.Frame(self.product_canvas, bg="#1b2431")

        self.product_container.bind(
            "<Configure>",
            lambda e: self.product_canvas.configure(scrollregion=self.product_canvas.bbox("all"))
        )

        self.product_canvas.create_window((0, 0), window=self.product_container, anchor="nw")
        self.product_canvas.configure(yscrollcommand=self.product_scroll.set)

        self.product_canvas.pack(side="left", fill="both", expand=True)
        self.product_scroll.pack(side="left", fill="y")

        cart_frame = tk.Frame(main_frame, bg="#131a26", bd=1, relief="solid")
        cart_frame.pack(side="right", fill="y", padx=(12, 0), pady=0)

        cart_title = tk.Label(cart_frame, text="Cart & Checkout", fg="#e2e8f0", bg="#131a26", font=("Segoe UI", 14, "bold"))
        cart_title.pack(fill="x", pady=(12, 8))

        columns = ("item", "qty", "unit", "total")
        self.cart_tree = ttk.Treeview(cart_frame, columns=columns, show="headings", height=14)
        self.cart_tree.heading("item", text="Item")
        self.cart_tree.heading("qty", text="Qty")
        self.cart_tree.heading("unit", text="Unit")
        self.cart_tree.heading("total", text="Total")
        self.cart_tree.column("item", width=150)
        self.cart_tree.column("qty", width=40, anchor="center")
        self.cart_tree.column("unit", width=70, anchor="e")
        self.cart_tree.column("total", width=70, anchor="e")
        self.cart_tree.pack(fill="x", padx=12, pady=(0, 12))

        self.total_label = tk.Label(cart_frame, text="Total: $0.00", fg="#f8fafc", bg="#131a26", font=("Segoe UI", 12, "bold"))
        self.total_label.pack(fill="x", padx=12)

        button_frame = tk.Frame(cart_frame, bg="#131a26")
        button_frame.pack(fill="x", padx=12, pady=12)

        checkout_button = tk.Button(button_frame, text="Checkout", command=self.checkout, bg="#2563eb", fg="#ffffff", activebackground="#3b82f6")
        checkout_button.pack(fill="x", pady=(0, 8))

        clear_cart_button = tk.Button(button_frame, text="Clear Cart", command=self.clear_cart, bg="#475569", fg="#f8fafc", activebackground="#64748b")
        clear_cart_button.pack(fill="x")

        report_button = tk.Button(cart_frame, text="Daily Sales Report", command=self.daily_sales_report, bg="#0f766e", fg="#f8fafc", activebackground="#14b8a6")
        report_button.pack(fill="x", padx=12, pady=(12, 8))

        self.status_bar = tk.Label(self.root, textvariable=self.status_var, fg="#cbd5e1", bg="#101820", anchor="w", padx=12)
        self.status_bar.pack(fill="x", side="bottom")

    def clear_filters(self):
        self.search_var.set("")
        self.category_var.set("All")
        self.refresh_product_cards()

    def refresh_product_cards(self):
        for widget in self.product_container.winfo_children():
            widget.destroy()

        query = self.search_var.get().strip().lower()
        category_filter = self.category_var.get()
        products = list(self.products.values())

        filtered = [product for product in products if (query in product.name.lower() or query in product.category.lower()) and (category_filter == "All" or product.category == category_filter)]

        if not filtered:
            empty_label = tk.Label(self.product_container, text="No products found.", fg="#cbd5e1", bg="#1b2431")
            empty_label.pack(padx=16, pady=20)
            return

        for index, product in enumerate(filtered):
            self.create_product_card(product, index)

    def create_product_card(self, product, index):
        card = tk.Frame(self.product_container, bg="#192634", bd=1, relief="groove")
        card.grid(row=index // 2, column=index % 2, padx=10, pady=10, sticky="n")

        image = self.load_image(product.image)
        image_label = tk.Label(card, image=image, bg="#192634")
        image_label.image = image
        image_label.pack(padx=12, pady=12)

        tk.Label(card, text=product.name, fg="#f8fafc", bg="#192634", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12)
        tk.Label(card, text=product.category, fg="#94a3b8", bg="#192634").pack(anchor="w", padx=12, pady=(0, 4))
        tk.Label(card, text=f"${product.price:.2f}", fg="#10b981", bg="#192634", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12)
        tk.Label(card, text=f"Stock: {product.quantity}", fg="#cbd5e1" if product.quantity > 0 else "#f43f5e", bg="#192634").pack(anchor="w", padx=12, pady=(4, 0))

        if product.is_low_stock():
            tk.Label(card, text="Low stock", fg="#fbbf24", bg="#192634").pack(anchor="w", padx=12)

        qty_frame = tk.Frame(card, bg="#192634")
        qty_frame.pack(fill="x", padx=12, pady=(10, 12))

        tk.Label(qty_frame, text="Qty", fg="#cbd5e1", bg="#192634").pack(side="left")
        qty_var = tk.IntVar(value=1)
        qty_spin = ttk.Spinbox(qty_frame, from_=1, to=max(1, product.quantity), textvariable=qty_var, width=5)
        qty_spin.pack(side="left", padx=(8, 0))

        add_button = tk.Button(card, text="Add to Cart", command=lambda p=product, q=qty_var: self.add_to_cart(p.id, q.get()), bg="#2563eb", fg="#ffffff", activebackground="#3b82f6")
        add_button.pack(fill="x", padx=12, pady=(0, 12))

        if product.quantity == 0:
            add_button.config(state="disabled")

    def add_to_cart(self, product_id, quantity):
        product = self.products.get(product_id)
        if not product:
            messagebox.showwarning("Product not found", "The selected product is not available.")
            return
        if quantity <= 0:
            messagebox.showwarning("Invalid quantity", "Quantity must be at least 1.")
            return
        if quantity > product.quantity:
            messagebox.showwarning("Not enough stock", f"Only {product.quantity} items are available.")
            return

        for item in self.cart:
            if item["id"] == product_id:
                item["quantity"] += quantity
                item["subtotal"] = item["quantity"] * item["price"]
                break
        else:
            self.cart.append({
                "id": product.id,
                "name": product.name,
                "price": product.price,
                "quantity": quantity,
                "subtotal": quantity * product.price,
            })

        product.quantity -= quantity
        self.save_products()
        self.refresh_product_cards()
        self.update_cart_view()
        self.status_var.set(f"Added {quantity} x {product.name} to cart.")

    def update_cart_view(self):
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)

        total = 0.0
        for item in self.cart:
            total += item["subtotal"]
            self.cart_tree.insert("", "end", values=(item["name"], item["quantity"], f"${item['price']:.2f}", f"${item['subtotal']:.2f}"))

        self.total_label.config(text=f"Total: ${total:.2f}")

    def clear_cart(self):
        if not self.cart:
            self.status_var.set("Cart is already empty.")
            return
        if messagebox.askyesno("Clear cart", "Remove all items from the cart?"):
            for item in self.cart:
                product = self.products.get(item["id"])
                if product:
                    product.quantity += item["quantity"]
            self.cart = []
            self.update_cart_view()
            self.save_products()
            self.refresh_product_cards()
            self.status_var.set("Cart cleared.")

    def checkout(self):
        if not self.cart:
            messagebox.showinfo("Empty cart", "Add items to the cart before checkout.")
            return

        total = sum(item["subtotal"] for item in self.cart)
        sale_record = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "time": datetime.now().strftime("%H:%M:%S"),
            "items": self.cart.copy(),
            "total": total,
        }
        self.sales.append(sale_record)
        self.save_sales()
        self.save_products()

        self.show_receipt(sale_record)
        self.cart = []
        self.update_cart_view()
        self.refresh_product_cards()
        self.status_var.set("Checkout complete. Receipt created.")

    def show_receipt(self, sale_record):
        receipt_window = tk.Toplevel(self.root)
        receipt_window.title("Receipt")
        receipt_window.geometry("400x380")
        receipt_window.configure(bg="#121a27")

        header = tk.Label(receipt_window, text="Kit POS Receipt", fg="#f8fafc", bg="#121a27", font=("Segoe UI", 14, "bold"))
        header.pack(pady=(12, 6))

        info = tk.Label(receipt_window, text=f"{sale_record['date']}  {sale_record['time']}", fg="#cbd5e1", bg="#121a27")
        info.pack()

        frame = tk.Frame(receipt_window, bg="#121a27")
        frame.pack(fill="both", expand=True, padx=12, pady=12)

        receipt_text = tk.Text(frame, bg="#0f172a", fg="#f8fafc", bd=0, wrap="word")
        receipt_text.pack(fill="both", expand=True)
        receipt_text.insert("end", "Receipt Summary\n")
        receipt_text.insert("end", "-----------------------------\n")
        for item in sale_record["items"]:
            receipt_text.insert("end", f"{item['quantity']} x {item['name']} @ ${item['price']:.2f} = ${item['subtotal']:.2f}\n")
        receipt_text.insert("end", "\n")
        receipt_text.insert("end", f"Total: ${sale_record['total']:.2f}\n")
        receipt_text.insert("end", "\nThank you for shopping with Kit POS!\n")
        receipt_text.config(state="disabled")

        close_button = tk.Button(receipt_window, text="Close", command=receipt_window.destroy, bg="#2563eb", fg="#ffffff")
        close_button.pack(pady=(0, 12))

    def daily_sales_report(self):
        today = datetime.now().strftime("%Y-%m-%d")
        today_sales = [sale for sale in self.sales if sale["date"] == today]
        if not today_sales:
            messagebox.showinfo("No sales", "No sales have been recorded today.")
            return

        revenue = sum(sale["total"] for sale in today_sales)
        transactions = len(today_sales)

        report_window = tk.Toplevel(self.root)
        report_window.title("Daily Sales Report")
        report_window.geometry("400x360")
        report_window.configure(bg="#121a27")

        tk.Label(report_window, text=f"Sales Report - {today}", fg="#f8fafc", bg="#121a27", font=("Segoe UI", 14, "bold")).pack(pady=(12, 8))
        tk.Label(report_window, text=f"Transactions: {transactions}", fg="#cbd5e1", bg="#121a27").pack()
        tk.Label(report_window, text=f"Total Revenue: ${revenue:.2f}", fg="#34d399", bg="#121a27").pack(pady=(0, 12))

        report_text = tk.Text(report_window, bg="#0f172a", fg="#f8fafc", bd=0, wrap="word")
        report_text.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        for sale in today_sales:
            report_text.insert("end", f"{sale['time']} - ${sale['total']:.2f} ({len(sale['items'])} items)\n")
        report_text.config(state="disabled")

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = KitPOS()
    app.run()
