import json
import os
import hashlib
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

DATA_FOLDER = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(DATA_FOLDER, "products.json")
SALES_FILE = os.path.join(DATA_FOLDER, "sales.json")
USERS_FILE = os.path.join(DATA_FOLDER, "users.json")
IMAGES_FOLDER = os.path.join(DATA_FOLDER, "images")
RECEIPTS_FOLDER = os.path.join(DATA_FOLDER, "receipts")

os.makedirs(IMAGES_FOLDER, exist_ok=True)
os.makedirs(RECEIPTS_FOLDER, exist_ok=True)

# ---- Utilities ----

def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# ---- User management ----
class UserManager:
    def __init__(self, users_file=USERS_FILE):
        self.users_file = users_file
        self.users = self.load_users()

    def load_users(self):
        if not os.path.exists(self.users_file):
            # create default admin
            admin = {"username": "admin", "password": sha256_hex("admin"), "role": "admin", "created": datetime.now().isoformat()}
            users = [admin]
            with open(self.users_file, "w", encoding="utf-8") as f:
                json.dump(users, f, indent=4)
            return {u["username"]: u for u in users}
        with open(self.users_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {u["username"]: u for u in data}

    def save(self):
        with open(self.users_file, "w", encoding="utf-8") as f:
            json.dump(list(self.users.values()), f, indent=4)

    def create_user(self, username, password, role="user"):
        if username in self.users:
            raise ValueError("Username already exists")
        self.users[username] = {"username": username, "password": sha256_hex(password), "role": role, "created": datetime.now().isoformat()}
        self.save()

    def authenticate(self, username, password):
        u = self.users.get(username)
        if not u:
            return False
        return u["password"] == sha256_hex(password)

    def get_role(self, username):
        u = self.users.get(username)
        return u.get("role") if u else None


# ---- Product model ----
class Product:
    def __init__(self, product_id, name, category, price, quantity, image="placeholder.ppm", description="", restock_threshold=5):
        self.id = product_id
        self.name = name
        self.category = category
        self.price = price
        self.quantity = quantity
        self.image = image
        self.description = description
        self.restock_threshold = restock_threshold

    def to_dict(self):
        return {
            "product_id": self.id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "quantity": self.quantity,
            "image": self.image,
            "description": self.description,
            "restock_threshold": self.restock_threshold,
        }

    def is_low_stock(self):
        return self.quantity <= self.restock_threshold


# ---- POS App ----
class KitPOSFull:
    def __init__(self):
        self.user_manager = UserManager()
        self.current_user = None  # username

        self.products = self.load_products()
        self.sales = self.load_sales()
        self.cart = []
        self.product_images = {}

        self.root = tk.Tk()
        self.root.title("Kit POS - Full")
        self.root.geometry("1100x720")
        self.root.configure(bg="#16202b")
        self.root.option_add("*Font", ("Segoe UI", 10))

        self.search_var = tk.StringVar()
        self.category_var = tk.StringVar(value="All")
        self.status_var = tk.StringVar(value="Please login")

        # Start with login
        self.show_login()

    # ----- Data I/O -----
    def load_products(self):
        if not os.path.exists(PRODUCTS_FILE):
            return {}
        with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        products = {}
        for item in data:
            # fill missing keys for compatibility
            item.setdefault("image", "placeholder.ppm")
            item.setdefault("description", "")
            item.setdefault("restock_threshold", 5)
            products[item["product_id"]] = Product(**item)
        return products

    def save_products(self):
        with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
            json.dump([p.to_dict() for p in self.products.values()], f, indent=4)

    def load_sales(self):
        if not os.path.exists(SALES_FILE):
            return []
        with open(SALES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_sales(self):
        with open(SALES_FILE, "w", encoding="utf-8") as f:
            json.dump(self.sales, f, indent=4)

    # ----- Images -----
    def load_image(self, file_name, size=(120, 90)):
        key = (file_name, size)
        if key in self.product_images:
            return self.product_images[key]
        path = os.path.join(IMAGES_FOLDER, file_name)
        if PIL_AVAILABLE and os.path.exists(path):
            try:
                img = Image.open(path)
                img.thumbnail(size)
                photo = ImageTk.PhotoImage(img)
            except Exception:
                photo = tk.PhotoImage(width=size[0], height=size[1])
        else:
            if os.path.exists(path):
                try:
                    photo = tk.PhotoImage(file=path)
                except Exception:
                    photo = tk.PhotoImage(width=size[0], height=size[1])
            else:
                photo = tk.PhotoImage(width=size[0], height=size[1])
        self.product_images[key] = photo
        return photo

    # ----- UI: Login / Register -----
    def show_login(self):
        self.login_window = tk.Toplevel(self.root)
        self.login_window.title("Kit POS - Login / Register")
        self.login_window.geometry("420x260")
        self.login_window.transient(self.root)
        self.login_window.grab_set()

        tk.Label(self.login_window, text="Kit POS Login", font=("Segoe UI", 14, "bold")).pack(pady=(12, 6))

        frame = tk.Frame(self.login_window)
        frame.pack(padx=12, pady=6)

        tk.Label(frame, text="Username:").grid(row=0, column=0, sticky="e")
        username_var = tk.StringVar()
        tk.Entry(frame, textvariable=username_var).grid(row=0, column=1, pady=6)

        tk.Label(frame, text="Password:").grid(row=1, column=0, sticky="e")
        password_var = tk.StringVar()
        tk.Entry(frame, textvariable=password_var, show="*").grid(row=1, column=1, pady=6)

        def do_login():
            u = username_var.get().strip()
            p = password_var.get().strip()
            if not u or not p:
                messagebox.showwarning("Missing", "Enter username and password")
                return
            if self.user_manager.authenticate(u, p):
                self.current_user = u
                self.status_var.set(f"Logged in as {u} ({self.user_manager.get_role(u)})")
                self.login_window.destroy()
                self.build_main_ui()
            else:
                messagebox.showerror("Invalid", "Invalid username or password")

        def do_register():
            u = username_var.get().strip()
            p = password_var.get().strip()
            if not u or not p:
                messagebox.showwarning("Missing", "Enter username and password to register")
                return
            try:
                # default role is 'user'
                self.user_manager.create_user(u, p, role="user")
                messagebox.showinfo("Registered", "Account created. You can now login.")
            except ValueError:
                messagebox.showerror("Exists", "Username already exists")

        btn_frame = tk.Frame(self.login_window)
        btn_frame.pack(pady=(6, 12))
        tk.Button(btn_frame, text="Login", width=10, command=do_login).pack(side="left", padx=8)
        tk.Button(btn_frame, text="Register", width=10, command=do_register).pack(side="left")

        # keep mainloop paused until login closed
        self.root.wait_window(self.login_window)

    # ----- Main UI -----
    def build_main_ui(self):
        # clear root children
        for w in self.root.winfo_children():
            w.destroy()

        header = tk.Frame(self.root, bg="#0b1520")
        header.pack(fill="x")
        tk.Label(header, text="Kit POS", fg="#fff", bg="#0b1520", font=("Segoe UI", 20, "bold")).pack(side="left", padx=12, pady=8)
        tk.Label(header, textvariable=self.status_var, fg="#cbd5e1", bg="#0b1520").pack(side="right", padx=12)

        search_frame = tk.Frame(self.root, bg="#16202b")
        search_frame.pack(fill="x", padx=12, pady=8)
        tk.Label(search_frame, text="Search:", bg="#16202b", fg="#d1d5db").pack(side="left")
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=36)
        search_entry.pack(side="left", padx=(6, 12))
        search_entry.bind("<KeyRelease>", lambda e: self.refresh_products())

        tk.Label(search_frame, text="Category:", bg="#16202b", fg="#d1d5db").pack(side="left")
        categories = ["All"] + sorted({p.category for p in self.products.values()})
        cat_combo = ttk.Combobox(search_frame, values=categories, textvariable=self.category_var, state="readonly", width=18)
        cat_combo.pack(side="left", padx=(6, 12))
        cat_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_products())

        # Admin button
        role = self.user_manager.get_role(self.current_user)
        if role == "admin":
            admin_btn = tk.Button(search_frame, text="Admin Panel", command=self.open_admin_panel, bg="#1f6feb", fg="#fff")
            admin_btn.pack(side="right")

        main = tk.Frame(self.root, bg="#16202b")
        main.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        # Product list (scrollable)
        left = tk.Frame(main, bg="#16202b")
        left.pack(side="left", fill="both", expand=True)

        self.canvas = tk.Canvas(left, bg="#16202b", highlightthickness=0)
        scrollbar = tk.Scrollbar(left, orient="vertical", command=self.canvas.yview)
        self.products_frame = tk.Frame(self.canvas, bg="#16202b")
        self.products_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.products_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="left", fill="y")

        # Cart
        right = tk.Frame(main, bg="#0c1720", width=320)
        right.pack(side="right", fill="y")
        tk.Label(right, text="Cart", bg="#0c1720", fg="#fff", font=("Segoe UI", 12, "bold")).pack(pady=(12, 6))

        cols = ("item", "qty", "unit", "total")
        self.cart_tree = ttk.Treeview(right, columns=cols, show="headings", height=12)
        for c in cols:
            self.cart_tree.heading(c, text=c.title())
        self.cart_tree.column("item", width=140)
        self.cart_tree.column("qty", width=40, anchor="center")
        self.cart_tree.column("unit", width=60, anchor="e")
        self.cart_tree.column("total", width=60, anchor="e")
        self.cart_tree.pack(padx=8)

        self.total_lbl = tk.Label(right, text="Total: $0.00", bg="#0c1720", fg="#fff", font=("Segoe UI", 11, "bold"))
        self.total_lbl.pack(pady=(8, 12))

        tk.Button(right, text="Checkout", command=self.start_payment, bg="#1f6feb", fg="#fff").pack(fill="x", padx=12)
        tk.Button(right, text="Clear Cart", command=self.clear_cart, bg="#3b4b55", fg="#fff").pack(fill="x", padx=12, pady=(8, 12))
        tk.Button(right, text="My Orders", command=self.show_user_orders if role != "admin" else self.show_sales, bg="#0ea5a4", fg="#fff").pack(fill="x", padx=12)

        self.status_var.set(f"Logged in as {self.current_user} ({role})")

        self.refresh_products()
        self.root.deiconify()
        self.root.mainloop()

    def refresh_products(self):
        for w in self.products_frame.winfo_children():
            w.destroy()
        q = self.search_var.get().strip().lower()
        cat = self.category_var.get()
        products = [p for p in self.products.values() if (q in p.name.lower() or q in p.category.lower() or q in p.description.lower()) and (cat == "All" or p.category == cat)]
        if not products:
            tk.Label(self.products_frame, text="No products found", bg="#16202b", fg="#cbd5e1").pack(pady=20)
            return
        for i, p in enumerate(products):
            self.create_product_card(p, i)

    def create_product_card(self, product, index):
        frame = tk.Frame(self.products_frame, bg="#0f1a23", bd=1, relief="groove")
        frame.grid(row=index // 2, column=index % 2, padx=8, pady=8, sticky="n")
        img = self.load_image(product.image, size=(160, 120))
        lbl = tk.Label(frame, image=img, bg="#0f1a23")
        lbl.image = img
        lbl.pack(padx=8, pady=8)
        lbl.bind("<Button-1>", lambda e, p=product: self.show_product_detail(p))

        name_lbl = tk.Label(frame, text=product.name, bg="#0f1a23", fg="#fff", font=("Segoe UI", 10, "bold"))
        name_lbl.pack(anchor="w", padx=8)
        name_lbl.bind("<Button-1>", lambda e, p=product: self.show_product_detail(p))

        tk.Label(frame, text=f"${product.price:.2f}", bg="#0f1a23", fg="#34d399", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=8)
        tk.Label(frame, text=f"Stock: {product.quantity}", bg="#0f1a23", fg="#cbd5e1").pack(anchor="w", padx=8)

        qty_frame = tk.Frame(frame, bg="#0f1a23")
        qty_frame.pack(fill="x", padx=8, pady=(6, 8))
        tk.Label(qty_frame, text="Qty:", bg="#0f1a23", fg="#cbd5e1").pack(side="left")
        qty_var = tk.IntVar(value=1)
        spin = ttk.Spinbox(qty_frame, from_=1, to=max(1, product.quantity), textvariable=qty_var, width=5)
        spin.pack(side="left", padx=(6, 12))
        tk.Button(frame, text="Add to Cart", bg="#1f6feb", fg="#fff", command=lambda p=product, q=qty_var: self.add_to_cart(p.id, q.get())).pack(fill="x", padx=8, pady=(0, 8))

    # ----- Product detail -----
    def show_product_detail(self, product: Product):
        w = tk.Toplevel(self.root)
        w.title(product.name)
        w.geometry("480x420")
        img = self.load_image(product.image, size=(360, 240))
        tk.Label(w, image=img).pack(pady=12)
        tk.Label(w, text=product.name, font=("Segoe UI", 14, "bold")).pack()
        tk.Label(w, text=f"Category: {product.category}    Price: ${product.price:.2f}").pack(pady=(6, 0))
        tk.Label(w, text=f"Stock: {product.quantity}").pack()
        txt = tk.Text(w, height=8, wrap="word")
        txt.pack(fill="both", expand=True, padx=12, pady=12)
        txt.insert("end", product.description or "No description available.")
        txt.config(state="disabled")

        def buy_now():
            qty = simpledialog.askinteger("Quantity", "Enter quantity:", minvalue=1, maxvalue=product.quantity, parent=w)
            if qty:
                self.add_to_cart(product.id, qty)
                w.destroy()

        tk.Button(w, text="Buy Now", command=buy_now, bg="#10b981", fg="#fff").pack(pady=(0, 12))

    # ----- Cart management -----
    def add_to_cart(self, product_id, quantity):
        p = self.products.get(product_id)
        if not p:
            messagebox.showwarning("Not found", "Product not found")
            return
        if quantity > p.quantity:
            messagebox.showwarning("Stock", f"Only {p.quantity} available")
            return
        for item in self.cart:
            if item["id"] == product_id:
                item["quantity"] += quantity
                item["subtotal"] = item["quantity"] * item["price"]
                break
        else:
            self.cart.append({"id": p.id, "name": p.name, "price": p.price, "quantity": quantity, "subtotal": quantity * p.price})
        p.quantity -= quantity
        self.save_products()
        self.update_cart_view()
        self.refresh_products()
        self.status_var.set(f"Added {quantity}x {p.name}")

    def update_cart_view(self):
        for i in self.cart_tree.get_children():
            self.cart_tree.delete(i)
        total = 0.0
        for it in self.cart:
            total += it["subtotal"]
            self.cart_tree.insert("", "end", values=(it["name"], it["quantity"], f"${it['price']:.2f}", f"${it['subtotal']:.2f}"))
        self.total_lbl.config(text=f"Total: ${total:.2f}")

    def clear_cart(self):
        if not self.cart:
            self.status_var.set("Cart already empty")
            return
        if messagebox.askyesno("Clear", "Remove all items from cart?"):
            # return quantities back to stock
            for it in self.cart:
                p = self.products.get(it["id"])
                if p:
                    p.quantity += it["quantity"]
            self.cart = []
            self.update_cart_view()
            self.save_products()
            self.refresh_products()

    # ----- Payment / Receipt -----
    def start_payment(self):
        if not self.cart:
            messagebox.showinfo("Empty", "Add items before checkout")
            return
        total = sum(it["subtotal"] for it in self.cart)
        w = tk.Toplevel(self.root)
        w.title("Payment")
        w.geometry("360x220")
        tk.Label(w, text=f"Amount due: ${total:.2f}", font=("Segoe UI", 12, "bold")).pack(pady=12)
        tk.Label(w, text="Payment method:").pack()
        pay_var = tk.StringVar(value="Cash")
        tk.OptionMenu(w, pay_var, "Cash", "Card", "Mobile").pack()

        def do_pay():
            method = pay_var.get()
            # simulate payment
            receipt = {
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M:%S"),
                "user": self.current_user,
                "method": method,
                "items": self.cart.copy(),
                "total": total,
            }
            self.sales.append(receipt)
            self.save_sales()
            self.save_products()
            self.export_receipt(receipt)
            self.cart = []
            self.update_cart_view()
            self.refresh_products()
            self.status_var.set("Payment complete. Receipt saved.")
            w.destroy()

        tk.Button(w, text="Pay", command=do_pay, bg="#10b981", fg="#fff").pack(pady=12)

    def export_receipt(self, receipt):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"receipt_{receipt['user']}_{timestamp}.txt"
        path = os.path.join(RECEIPTS_FOLDER, filename)
        lines = ["Kit POS Receipt", f"Date: {receipt['date']} {receipt['time']}", f"Customer: {receipt['user']}", f"Payment: {receipt['method']}", "", "Items:"]
        for it in receipt['items']:
            lines.append(f" - {it['quantity']} x {it['name']} @ ${it['price']:.2f} = ${it['subtotal']:.2f}")
        lines.append("")
        lines.append(f"Total: ${receipt['total']:.2f}")
        lines.append("")
        lines.append("Thank you for shopping at Kit POS!")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        # open folder to show file (Windows)
        try:
            os.startfile(RECEIPTS_FOLDER)
        except Exception:
            pass

    # ----- Orders / Sales view -----
    def show_user_orders(self):
        w = tk.Toplevel(self.root)
        w.title("My Orders")
        w.geometry("480x420")
        txt = tk.Text(w)
        txt.pack(fill="both", expand=True)
        for s in self.sales:
            if s.get('user') == self.current_user:
                txt.insert('end', f"{s['date']} {s['time']} - ${s['total']:.2f} ({len(s['items'])} items)\n")
                for it in s['items']:
                    txt.insert('end', f"   {it['quantity']} x {it['name']}\n")
                txt.insert('end', "\n")
        txt.config(state='disabled')

    def show_sales(self):
        w = tk.Toplevel(self.root)
        w.title("All Sales")
        w.geometry("520x420")
        txt = tk.Text(w)
        txt.pack(fill="both", expand=True)
        for s in self.sales:
            txt.insert('end', f"{s['date']} {s['time']} - {s.get('user','-')} - ${s['total']:.2f}\n")
            for it in s['items']:
                txt.insert('end', f"   {it['quantity']} x {it['name']}\n")
            txt.insert('end', "\n")
        txt.config(state='disabled')

    # ----- Admin panel -----
    def open_admin_panel(self):
        w = tk.Toplevel(self.root)
        w.title("Admin - Manage Products")
        w.geometry("720x480")

        tree = ttk.Treeview(w, columns=("id","name","cat","price","qty"), show='headings')
        for c, h in [("id","ID"),("name","Name"),("cat","Category"),("price","Price"),("qty","Qty")]:
            tree.heading(c, text=h)
        tree.pack(fill='both', expand=True, padx=12, pady=12)

        def refresh_tree():
            for i in tree.get_children():
                tree.delete(i)
            for p in self.products.values():
                tree.insert('', 'end', values=(p.id, p.name, p.category, f"${p.price:.2f}", p.quantity))
        refresh_tree()

        btn_frame = tk.Frame(w)
        btn_frame.pack(fill='x', padx=12, pady=(0,12))

        def add_product():
            dlg = ProductDialog(w)
            self.root.wait_window(dlg.top)
            if dlg.result:
                p = dlg.result
                if p['product_id'] in self.products:
                    messagebox.showerror('Exists', 'Product ID exists')
                    return
                prod = Product(**p)
                self.products[prod.id] = prod
                self.save_products()
                refresh_tree()

        def edit_product():
            sel = tree.selection()
            if not sel:
                return
            vals = tree.item(sel[0])['values']
            pid = vals[0]
            p = self.products.get(pid)
            if not p:
                return
            dlg = ProductDialog(w, p.to_dict())
            self.root.wait_window(dlg.top)
            if dlg.result:
                for k,v in dlg.result.items():
                    setattr(p, k if k!='product_id' else 'id', v)
                self.save_products()
                refresh_tree()

        def delete_product():
            sel = tree.selection()
            if not sel:
                return
            vals = tree.item(sel[0])['values']
            pid = vals[0]
            if messagebox.askyesno('Delete','Delete this product?'):
                self.products.pop(pid, None)
                self.save_products()
                refresh_tree()

        tk.Button(btn_frame, text='Add', command=add_product, bg='#10b981', fg='#fff').pack(side='left', padx=6)
        tk.Button(btn_frame, text='Edit', command=edit_product, bg='#1f6feb', fg='#fff').pack(side='left')
        tk.Button(btn_frame, text='Delete', command=delete_product, bg='#ef4444', fg='#fff').pack(side='left', padx=6)

    # ----- Run -----


class ProductDialog:
    def __init__(self, parent, data=None):
        self.top = tk.Toplevel(parent)
        self.top.transient(parent)
        self.top.grab_set()
        self.result = None
        self.data = data or {}
        self.build()

    def build(self):
        tk.Label(self.top, text='Product').pack(pady=6)
        frame = tk.Frame(self.top)
        frame.pack(padx=12, pady=6)
        tk.Label(frame, text='ID:').grid(row=0,column=0,sticky='e')
        self.id_var = tk.StringVar(value=self.data.get('product_id',''))
        tk.Entry(frame,textvariable=self.id_var).grid(row=0,column=1)
        tk.Label(frame, text='Name:').grid(row=1,column=0,sticky='e')
        self.name_var = tk.StringVar(value=self.data.get('name',''))
        tk.Entry(frame,textvariable=self.name_var).grid(row=1,column=1)
        tk.Label(frame, text='Category:').grid(row=2,column=0,sticky='e')
        self.cat_var = tk.StringVar(value=self.data.get('category',''))
        tk.Entry(frame,textvariable=self.cat_var).grid(row=2,column=1)
        tk.Label(frame, text='Price:').grid(row=3,column=0,sticky='e')
        self.price_var = tk.DoubleVar(value=self.data.get('price',0.0))
        tk.Entry(frame,textvariable=self.price_var).grid(row=3,column=1)
        tk.Label(frame, text='Qty:').grid(row=4,column=0,sticky='e')
        self.qty_var = tk.IntVar(value=self.data.get('quantity',0))
        tk.Entry(frame,textvariable=self.qty_var).grid(row=4,column=1)
        tk.Label(frame, text='Image filename:').grid(row=5,column=0,sticky='e')
        self.img_var = tk.StringVar(value=self.data.get('image',''))
        tk.Entry(frame,textvariable=self.img_var).grid(row=5,column=1)
        tk.Label(frame, text='Description:').grid(row=6,column=0,sticky='ne')
        self.desc = tk.Text(frame, height=4, width=24)
        self.desc.grid(row=6,column=1)
        self.desc.insert('end', self.data.get('description',''))

        btn_frame = tk.Frame(self.top)
        btn_frame.pack(pady=6)
        tk.Button(btn_frame, text='Save', command=self.save).pack(side='left', padx=6)
        tk.Button(btn_frame, text='Cancel', command=self.top.destroy).pack(side='left')

    def save(self):
        pid = self.id_var.get().strip()
        if not pid:
            messagebox.showerror('Missing','ID required')
            return
        try:
            price = float(self.price_var.get())
        except Exception:
            messagebox.showerror('Invalid','Price must be numeric')
            return
        data = {
            'product_id': pid,
            'name': self.name_var.get().strip(),
            'category': self.cat_var.get().strip(),
            'price': price,
            'quantity': int(self.qty_var.get()),
            'image': self.img_var.get().strip() or 'placeholder.ppm',
            'description': self.desc.get('1.0','end').strip(),
            'restock_threshold': 5,
        }
        self.result = data
        self.top.destroy()


if __name__ == '__main__':
    app = KitPOSFull()
    # mainloop started inside build_main_ui after login
