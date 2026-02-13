import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime
import uuid
from typing import Dict, List, Optional, Any
import json

# ============ Currency Formatting ============
def format_zar(amount):
    """Format currency as South African Rand"""
    if amount is None:
        amount = 0.0
    try:
        return f"R{amount:,.2f}"
    except:
        return f"R{float(amount):,.2f}"

def parse_zar(zar_string):
    """Parse ZAR string back to float"""
    if isinstance(zar_string, (int, float)):
        return float(zar_string)
    if not zar_string:
        return 0.0
    # Remove R symbol, commas, and spaces
    cleaned = zar_string.replace('R', '').replace(',', '').replace(' ', '')
    try:
        return float(cleaned)
    except:
        return 0.0

# ============ Data Models ============
class Status(Enum):
    RECEIVED = "Received"
    STORED = "Stored"
    PICKING = "Picking"
    PACKED = "Packed"
    SHIPPED = "Shipped"

    @classmethod
    def list_values(cls):
        return [status.value for status in cls]

@dataclass
class Product:
    sku: str
    name: str
    category: str
    dimensions: str  # Store as string for easy editing
    weight: float
    cost_price: float
    selling_price: float
    created_date: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M"))
    
    def to_dict(self):
        return {
            'sku': self.sku,
            'name': self.name,
            'category': self.category,
            'dimensions': self.dimensions,
            'weight': self.weight,
            'cost_price': self.cost_price,
            'selling_price': self.selling_price,
            'created_date': self.created_date
        }
    
    @classmethod
    def from_dict(cls, data):
        return cls(**data)

@dataclass
class InventoryItem:
    product_sku: str
    location: str
    quantity: int
    status: Status
    rfid: str
    received_date: str
    batch: str
    unit_cost: float
    item_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    
    def to_dict(self):
        return {
            'product_sku': self.product_sku,
            'location': self.location,
            'quantity': self.quantity,
            'status': self.status.value if isinstance(self.status, Status) else self.status,
            'rfid': self.rfid,
            'received_date': self.received_date,
            'batch': self.batch,
            'unit_cost': self.unit_cost,
            'item_id': self.item_id
        }
    
    @classmethod
    def from_dict(cls, data):
        data['status'] = Status(data['status']) if isinstance(data['status'], str) else data['status']
        return cls(**data)

@dataclass
class Order:
    order_id: str
    customer: str
    items: Dict[str, int]  # sku: quantity
    status: Status
    created_date: str
    shipped_date: Optional[str] = None
    total_value: float = 0.0
    shipping_cost: float = 0.0
    shipping_address: str = ""
    
    def to_dict(self):
        return {
            'order_id': self.order_id,
            'customer': self.customer,
            'items': self.items,
            'status': self.status.value if isinstance(self.status, Status) else self.status,
            'created_date': self.created_date,
            'shipped_date': self.shipped_date,
            'total_value': self.total_value,
            'shipping_cost': self.shipping_cost,
            'shipping_address': self.shipping_address
        }
    
    @classmethod
    def from_dict(cls, data):
        data['status'] = Status(data['status']) if isinstance(data['status'], str) else data['status']
        return cls(**data)

@dataclass
class Location:
    location_id: str
    aisle: str
    row: int
    shelf: int
    capacity: int
    occupied_by: Optional[str] = None
    current_quantity: int = 0
    
    def to_dict(self):
        return {
            'location_id': self.location_id,
            'aisle': self.aisle,
            'row': self.row,
            'shelf': self.shelf,
            'capacity': self.capacity,
            'occupied_by': self.occupied_by,
            'current_quantity': self.current_quantity
        }
    
    @classmethod
    def from_dict(cls, data):
        return cls(**data)

# ============ WMS Core System with Full CRUD ============
class WarehouseManagementSystem:
    def __init__(self):
        # Main data stores
        self.products: Dict[str, Product] = {}
        self.inventory: Dict[str, List[InventoryItem]] = {}  # sku: list of inventory items
        self.orders: Dict[str, Order] = {}
        self.locations: Dict[str, Location] = {}
        
        # Workflow queues
        self.receiving_queue = []
        self.picking_queue = []
        self.packing_queue = []
        self.shipping_queue = []
        
        # Financial metrics
        self.total_inventory_value = 0.0
        self.monthly_revenue = 0.0
        self.monthly_costs = 0.0
        
        # Initialize with sample data
        self._initialize_sample_data()
    
    def _initialize_sample_data(self):
        # Create sample products
        products = [
            Product("ELEC-001", "Smartphone", "Electronics", "15x7x0.8", 0.2, 4500.00, 6999.00),
            Product("ELEC-002", "Laptop", "Electronics", "30x20x2", 2.5, 8500.00, 12499.00),
            Product("HOME-001", "Coffee Maker", "Home Goods", "25x20x30", 3.0, 650.00, 1299.00),
            Product("CLTH-001", "T-Shirt", "Clothing", "25x30x1", 0.2, 120.00, 299.00),
            Product("TOOL-001", "Power Drill", "Tools", "30x25x10", 2.0, 850.00, 1699.00),
            Product("FOOD-001", "Coffee Beans 1kg", "Groceries", "15x10x10", 1.0, 180.00, 349.00),
        ]
        for p in products:
            self.products[p.sku] = p
        
        # Create sample locations
        aisles = ['A', 'B', 'C', 'D']
        loc_counter = 1
        for aisle in aisles:
            for row in range(1, 4):
                for shelf in range(1, 5):
                    loc_id = f"{aisle}-{row:02d}-{shelf:02d}"
                    self.locations[loc_id] = Location(
                        location_id=loc_id,
                        aisle=aisle,
                        row=row,
                        shelf=shelf,
                        capacity=100
                    )
                    loc_counter += 1
        
        # Sample inventory items
        inv_items = [
            InventoryItem("ELEC-001", "A-01-01", 50, Status.STORED, f"RFID{uuid.uuid4().hex[:8].upper()}", 
                         "2024-01-15 09:30", "BATCH001", 4500.00),
            InventoryItem("ELEC-002", "A-01-02", 30, Status.STORED, f"RFID{uuid.uuid4().hex[:8].upper()}", 
                         "2024-01-16 10:15", "BATCH001", 8500.00),
            InventoryItem("HOME-001", "B-01-01", 20, Status.STORED, f"RFID{uuid.uuid4().hex[:8].upper()}", 
                         "2024-01-17 11:00", "BATCH002", 650.00),
            InventoryItem("CLTH-001", "C-01-01", 100, Status.STORED, f"RFID{uuid.uuid4().hex[:8].upper()}", 
                         "2024-01-18 14:20", "BATCH003", 120.00),
            InventoryItem("TOOL-001", "D-01-01", 15, Status.STORED, f"RFID{uuid.uuid4().hex[:8].upper()}", 
                         "2024-01-19 15:45", "BATCH004", 850.00),
        ]
        for item in inv_items:
            if item.product_sku not in self.inventory:
                self.inventory[item.product_sku] = []
            self.inventory[item.product_sku].append(item)
            if item.location in self.locations:
                self.locations[item.location].occupied_by = item.product_sku
                self.locations[item.location].current_quantity = item.quantity
        
        # Sample orders
        orders = [
            Order("ORD-001", "ABC Retail", {"ELEC-001": 2, "CLTH-001": 3}, Status.SHIPPED, 
                 "2024-01-20", "2024-01-22", 14994.00, 150.00, "123 Main St, Johannesburg"),
            Order("ORD-002", "XYZ Corp", {"HOME-001": 1, "FOOD-001": 2}, Status.PACKED, 
                 "2024-01-21", None, 1997.00, 85.00, "456 Oak Ave, Cape Town"),
            Order("ORD-003", "Tech Solutions", {"ELEC-002": 1}, Status.PICKING, 
                 "2024-01-22", None, 12499.00, 200.00, "789 Pine Rd, Durban"),
            Order("ORD-004", "Home Store", {"TOOL-001": 2, "ELEC-001": 1}, Status.RECEIVED, 
                 "2024-01-23", None, 10397.00, 175.00, "321 Elm St, Pretoria"),
        ]
        for order in orders:
            self.orders[order.order_id] = order
        
        # Initialize workflow queues
        self.update_queues()
        self.calculate_financials()
    
    # ============ CRUD Operations ============
    
    # ----- Product CRUD -----
    def create_product(self, product: Product) -> bool:
        if product.sku in self.products:
            return False
        self.products[product.sku] = product
        return True
    
    def update_product(self, sku: str, updated_data: dict) -> bool:
        if sku not in self.products:
            return False
        product = self.products[sku]
        for key, value in updated_data.items():
            if hasattr(product, key):
                setattr(product, key, value)
        return True
    
    def delete_product(self, sku: str) -> bool:
        if sku not in self.products:
            return False
        # Check if product has inventory
        if sku in self.inventory and self.inventory[sku]:
            return False
        del self.products[sku]
        return True
    
    # ----- Inventory CRUD -----
    def create_inventory_item(self, item: InventoryItem) -> bool:
        if item.product_sku not in self.products:
            return False
        if item.product_sku not in self.inventory:
            self.inventory[item.product_sku] = []
        self.inventory[item.product_sku].append(item)
        
        # Update location
        if item.location in self.locations:
            self.locations[item.location].occupied_by = item.product_sku
            self.locations[item.location].current_quantity = item.quantity
        
        self.update_queues()
        self.calculate_financials()
        return True
    
    def update_inventory_item(self, item_id: str, updated_data: dict) -> bool:
        for sku, items in self.inventory.items():
            for i, item in enumerate(items):
                if item.item_id == item_id:
                    # Update old location if changed
                    if 'location' in updated_data and updated_data['location'] != item.location:
                        if item.location in self.locations:
                            self.locations[item.location].occupied_by = None
                            self.locations[item.location].current_quantity = 0
                    
                    # Apply updates
                    for key, value in updated_data.items():
                        if hasattr(item, key):
                            if key == 'status' and isinstance(value, str):
                                value = Status(value)
                            setattr(item, key, value)
                    
                    # Update new location
                    if item.location in self.locations:
                        self.locations[item.location].occupied_by = item.product_sku
                        self.locations[item.location].current_quantity = item.quantity
                    
                    self.update_queues()
                    self.calculate_financials()
                    return True
        return False
    
    def delete_inventory_item(self, item_id: str) -> bool:
        for sku, items in self.inventory.items():
            for i, item in enumerate(items):
                if item.item_id == item_id:
                    # Clear location
                    if item.location in self.locations:
                        self.locations[item.location].occupied_by = None
                        self.locations[item.location].current_quantity = 0
                    
                    # Remove item
                    del self.inventory[sku][i]
                    if not self.inventory[sku]:
                        del self.inventory[sku]
                    
                    self.update_queues()
                    self.calculate_financials()
                    return True
        return False
    
    # ----- Order CRUD -----
    def create_order(self, order: Order) -> bool:
        if order.order_id in self.orders:
            return False
        self.orders[order.order_id] = order
        self.update_queues()
        self.calculate_financials()
        return True
    
    def update_order(self, order_id: str, updated_data: dict) -> bool:
        if order_id not in self.orders:
            return False
        order = self.orders[order_id]
        for key, value in updated_data.items():
            if hasattr(order, key):
                if key == 'status' and isinstance(value, str):
                    value = Status(value)
                setattr(order, key, value)
        self.update_queues()
        self.calculate_financials()
        return True
    
    def delete_order(self, order_id: str) -> bool:
        if order_id not in self.orders:
            return False
        del self.orders[order_id]
        self.update_queues()
        self.calculate_financials()
        return True
    
    # ----- Location CRUD -----
    def create_location(self, location: Location) -> bool:
        if location.location_id in self.locations:
            return False
        self.locations[location.location_id] = location
        return True
    
    def update_location(self, location_id: str, updated_data: dict) -> bool:
        if location_id not in self.locations:
            return False
        location = self.locations[location_id]
        for key, value in updated_data.items():
            if hasattr(location, key):
                setattr(location, key, value)
        return True
    
    def delete_location(self, location_id: str) -> bool:
        if location_id not in self.locations:
            return False
        # Check if location has inventory
        if self.locations[location_id].occupied_by:
            return False
        del self.locations[location_id]
        return True
    
    # ============ Queue Management ============
    def update_queues(self):
        """Update workflow queues based on current state"""
        self.receiving_queue = []
        self.picking_queue = []
        self.packing_queue = []
        self.shipping_queue = []
        
        # Update picking queue from orders
        for order in self.orders.values():
            if order.status == Status.PICKING:
                self.picking_queue.append(order.order_id)
            elif order.status == Status.PACKED:
                self.packing_queue.append(order.order_id)
            elif order.status == Status.SHIPPED:
                self.shipping_queue.append(order.order_id)
    
    def calculate_financials(self):
        """Calculate inventory value and revenue"""
        self.total_inventory_value = 0.0
        for sku, items in self.inventory.items():
            for item in items:
                self.total_inventory_value += item.quantity * item.unit_cost
        
        self.monthly_revenue = sum(order.total_value for order in self.orders.values() 
                                  if order.status == Status.SHIPPED)
        self.monthly_costs = self.monthly_revenue * 0.6
    
    def get_all_categories(self):
        """Get unique product categories"""
        categories = set()
        for product in self.products.values():
            categories.add(product.category)
        return sorted(list(categories))

# ============ Modern UI Components ============
class ModernButton(tk.Button):
    def __init__(self, master=None, **kwargs):
        super().__init__(master, **kwargs)
        self.configure(
            bg="#2c3e50",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=20,
            pady=10,
            cursor="hand2"
        )
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
    
    def on_enter(self, e):
        self.configure(bg="#34495e")
    
    def on_leave(self, e):
        self.configure(bg="#2c3e50")

class ModernEntry(tk.Frame):
    def __init__(self, master, label="", default="", **kwargs):
        super().__init__(master, bg="#ecf0f1")
        self.label = tk.Label(self, text=label, bg="#ecf0f1", fg="#2c3e50", 
                             font=("Segoe UI", 9), anchor="w")
        self.label.pack(fill="x", padx=5, pady=(5,0))
        
        self.entry = tk.Entry(self, font=("Segoe UI", 10), relief=tk.FLAT, 
                             bg="white", fg="#2c3e50", **kwargs)
        self.entry.insert(0, default)
        self.entry.pack(fill="x", padx=5, pady=(0,5))
    
    def get(self):
        return self.entry.get()
    
    def set(self, value):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, value)

# ============ Edit Dialogs ============
class ProductEditDialog(tk.Toplevel):
    def __init__(self, parent, wms, product=None):
        super().__init__(parent)
        self.wms = wms
        self.product = product
        self.result = None
        
        self.title("Edit Product" if product else "Add New Product")
        self.geometry("500x600")
        self.configure(bg="#ecf0f1")
        self.grab_set()
        
        self.create_widgets()
        if product:
            self.load_product_data()
    
    def create_widgets(self):
        # Title
        title = tk.Label(self, text="Product Details", bg="#ecf0f1", fg="#2c3e50",
                        font=("Segoe UI", 14, "bold"))
        title.pack(pady=20)
        
        # Form frame
        form = tk.Frame(self, bg="white", relief=tk.RAISED, bd=1)
        form.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Form fields
        self.fields = {}
        field_configs = [
            ("SKU:", "sku", ""),
            ("Product Name:", "name", ""),
            ("Category:", "category", ""),
            ("Dimensions (LxWxH):", "dimensions", ""),
            ("Weight (kg):", "weight", "0"),
            ("Cost Price (R):", "cost_price", "0"),
            ("Selling Price (R):", "selling_price", "0"),
        ]
        
        for i, (label, key, default) in enumerate(field_configs):
            frame = tk.Frame(form, bg="white")
            frame.pack(fill="x", padx=20, pady=10)
            
            lbl = tk.Label(frame, text=label, bg="white", fg="#2c3e50",
                          font=("Segoe UI", 10), width=15, anchor="w")
            lbl.pack(side="left")
            
            entry = tk.Entry(frame, font=("Segoe UI", 10), width=30)
            entry.pack(side="right", expand=True, fill="x")
            entry.insert(0, default)
            self.fields[key] = entry
        
        # Buttons
        btn_frame = tk.Frame(self, bg="#ecf0f1")
        btn_frame.pack(pady=20)
        
        save_btn = ModernButton(btn_frame, text="Save", command=self.save)
        save_btn.pack(side="left", padx=5)
        
        cancel_btn = ModernButton(btn_frame, text="Cancel", command=self.destroy)
        cancel_btn.pack(side="left", padx=5)
    
    def load_product_data(self):
        self.fields['sku'].insert(0, self.product.sku)
        self.fields['sku'].config(state='readonly')
        self.fields['name'].insert(0, self.product.name)
        self.fields['category'].insert(0, self.product.category)
        self.fields['dimensions'].insert(0, self.product.dimensions)
        self.fields['weight'].insert(0, str(self.product.weight))
        self.fields['cost_price'].insert(0, str(self.product.cost_price))
        self.fields['selling_price'].insert(0, str(self.product.selling_price))
    
    def save(self):
        try:
            data = {
                'sku': self.fields['sku'].get().strip(),
                'name': self.fields['name'].get().strip(),
                'category': self.fields['category'].get().strip(),
                'dimensions': self.fields['dimensions'].get().strip(),
                'weight': float(self.fields['weight'].get()),
                'cost_price': float(self.fields['cost_price'].get()),
                'selling_price': float(self.fields['selling_price'].get())
            }
            
            if not all(data.values()):
                messagebox.showwarning("Validation", "All fields are required!")
                return
            
            self.result = data
            self.destroy()
            
        except ValueError:
            messagebox.showerror("Error", "Invalid numeric value!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

class InventoryEditDialog(tk.Toplevel):
    def __init__(self, parent, wms, item=None):
        super().__init__(parent)
        self.wms = wms
        self.item = item
        self.result = None
        
        self.title("Edit Inventory Item" if item else "Add Inventory Item")
        self.geometry("500x650")
        self.configure(bg="#ecf0f1")
        self.grab_set()
        
        self.create_widgets()
        if item:
            self.load_item_data()
    
    def create_widgets(self):
        title = tk.Label(self, text="Inventory Details", bg="#ecf0f1", fg="#2c3e50",
                        font=("Segoe UI", 14, "bold"))
        title.pack(pady=20)
        
        form = tk.Frame(self, bg="white", relief=tk.RAISED, bd=1)
        form.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.fields = {}
        
        # Product SKU
        frame1 = tk.Frame(form, bg="white")
        frame1.pack(fill="x", padx=20, pady=10)
        tk.Label(frame1, text="Product SKU:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.sku_combo = ttk.Combobox(frame1, values=list(self.wms.products.keys()),
                                     font=("Segoe UI", 10), state="readonly")
        self.sku_combo.pack(side="right", expand=True, fill="x")
        self.fields['product_sku'] = self.sku_combo
        
        # Location
        frame2 = tk.Frame(form, bg="white")
        frame2.pack(fill="x", padx=20, pady=10)
        tk.Label(frame2, text="Location:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.loc_combo = ttk.Combobox(frame2, 
                                     values=[loc for loc in self.wms.locations 
                                            if not self.wms.locations[loc].occupied_by or 
                                            (self.item and loc == self.item.location)],
                                     font=("Segoe UI", 10), state="readonly")
        self.loc_combo.pack(side="right", expand=True, fill="x")
        self.fields['location'] = self.loc_combo
        
        # Quantity
        frame3 = tk.Frame(form, bg="white")
        frame3.pack(fill="x", padx=20, pady=10)
        tk.Label(frame3, text="Quantity:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.qty_entry = tk.Entry(frame3, font=("Segoe UI", 10))
        self.qty_entry.pack(side="right", expand=True, fill="x")
        self.fields['quantity'] = self.qty_entry
        
        # Unit Cost
        frame4 = tk.Frame(form, bg="white")
        frame4.pack(fill="x", padx=20, pady=10)
        tk.Label(frame4, text="Unit Cost (R):", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.cost_entry = tk.Entry(frame4, font=("Segoe UI", 10))
        self.cost_entry.pack(side="right", expand=True, fill="x")
        self.fields['unit_cost'] = self.cost_entry
        
        # Status
        frame5 = tk.Frame(form, bg="white")
        frame5.pack(fill="x", padx=20, pady=10)
        tk.Label(frame5, text="Status:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.status_combo = ttk.Combobox(frame5, values=Status.list_values(),
                                        font=("Segoe UI", 10), state="readonly")
        self.status_combo.pack(side="right", expand=True, fill="x")
        self.fields['status'] = self.status_combo
        
        # Batch
        frame6 = tk.Frame(form, bg="white")
        frame6.pack(fill="x", padx=20, pady=10)
        tk.Label(frame6, text="Batch:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.batch_entry = tk.Entry(frame6, font=("Segoe UI", 10))
        self.batch_entry.pack(side="right", expand=True, fill="x")
        self.fields['batch'] = self.batch_entry
        
        # RFID (readonly)
        frame7 = tk.Frame(form, bg="white")
        frame7.pack(fill="x", padx=20, pady=10)
        tk.Label(frame7, text="RFID:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.rfid_entry = tk.Entry(frame7, font=("Segoe UI", 10), state='readonly')
        self.rfid_entry.pack(side="right", expand=True, fill="x")
        self.fields['rfid'] = self.rfid_entry
        
        # Buttons
        btn_frame = tk.Frame(self, bg="#ecf0f1")
        btn_frame.pack(pady=20)
        
        save_btn = ModernButton(btn_frame, text="Save", command=self.save)
        save_btn.pack(side="left", padx=5)
        
        cancel_btn = ModernButton(btn_frame, text="Cancel", command=self.destroy)
        cancel_btn.pack(side="left", padx=5)
    
    def load_item_data(self):
        self.sku_combo.set(self.item.product_sku)
        self.loc_combo.set(self.item.location)
        self.qty_entry.insert(0, str(self.item.quantity))
        self.cost_entry.insert(0, str(self.item.unit_cost))
        self.status_combo.set(self.item.status.value)
        self.batch_entry.insert(0, self.item.batch)
        self.rfid_entry.config(state='normal')
        self.rfid_entry.insert(0, self.item.rfid)
        self.rfid_entry.config(state='readonly')
    
    def save(self):
        try:
            data = {
                'product_sku': self.sku_combo.get(),
                'location': self.loc_combo.get(),
                'quantity': int(self.qty_entry.get()),
                'unit_cost': float(self.cost_entry.get()),
                'status': self.status_combo.get(),
                'batch': self.batch_entry.get().strip()
            }
            
            if not all([data['product_sku'], data['location'], data['batch']]):
                messagebox.showwarning("Validation", "Required fields missing!")
                return
            
            if data['quantity'] <= 0 or data['unit_cost'] <= 0:
                messagebox.showwarning("Validation", "Quantity and cost must be positive!")
                return
            
            self.result = data
            self.destroy()
            
        except ValueError:
            messagebox.showerror("Error", "Invalid numeric value!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

class OrderEditDialog(tk.Toplevel):
    def __init__(self, parent, wms, order=None):
        super().__init__(parent)
        self.wms = wms
        self.order = order
        self.result = None
        self.items_list = []
        
        self.title("Edit Order" if order else "Create New Order")
        self.geometry("600x700")
        self.configure(bg="#ecf0f1")
        self.grab_set()
        
        self.create_widgets()
        if order:
            self.load_order_data()
    
    def create_widgets(self):
        title = tk.Label(self, text="Order Details", bg="#ecf0f1", fg="#2c3e50",
                        font=("Segoe UI", 14, "bold"))
        title.pack(pady=20)
        
        form = tk.Frame(self, bg="white", relief=tk.RAISED, bd=1)
        form.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.fields = {}
        
        # Order ID
        frame1 = tk.Frame(form, bg="white")
        frame1.pack(fill="x", padx=20, pady=10)
        tk.Label(frame1, text="Order ID:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.order_id_entry = tk.Entry(frame1, font=("Segoe UI", 10))
        self.order_id_entry.pack(side="right", expand=True, fill="x")
        self.fields['order_id'] = self.order_id_entry
        
        # Customer
        frame2 = tk.Frame(form, bg="white")
        frame2.pack(fill="x", padx=20, pady=10)
        tk.Label(frame2, text="Customer:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.customer_entry = tk.Entry(frame2, font=("Segoe UI", 10))
        self.customer_entry.pack(side="right", expand=True, fill="x")
        self.fields['customer'] = self.customer_entry
        
        # Status
        frame3 = tk.Frame(form, bg="white")
        frame3.pack(fill="x", padx=20, pady=10)
        tk.Label(frame3, text="Status:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.status_combo = ttk.Combobox(frame3, values=Status.list_values(),
                                        font=("Segoe UI", 10), state="readonly")
        self.status_combo.pack(side="right", expand=True, fill="x")
        self.fields['status'] = self.status_combo
        
        # Shipping Cost
        frame4 = tk.Frame(form, bg="white")
        frame4.pack(fill="x", padx=20, pady=10)
        tk.Label(frame4, text="Shipping Cost (R):", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.shipping_entry = tk.Entry(frame4, font=("Segoe UI", 10))
        self.shipping_entry.pack(side="right", expand=True, fill="x")
        self.fields['shipping_cost'] = self.shipping_entry
        
        # Shipping Address
        frame5 = tk.Frame(form, bg="white")
        frame5.pack(fill="x", padx=20, pady=10)
        tk.Label(frame5, text="Shipping Address:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10), width=15, anchor="w").pack(side="left")
        self.address_entry = tk.Entry(frame5, font=("Segoe UI", 10))
        self.address_entry.pack(side="right", expand=True, fill="x")
        self.fields['shipping_address'] = self.address_entry
        
        # Order Items Section
        items_label = tk.Label(form, text="Order Items", bg="white", fg="#2c3e50",
                              font=("Segoe UI", 12, "bold"))
        items_label.pack(anchor="w", padx=20, pady=(20,10))
        
        # Items frame
        self.items_frame = tk.Frame(form, bg="white")
        self.items_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Add item controls
        add_frame = tk.Frame(self.items_frame, bg="white")
        add_frame.pack(fill="x", pady=5)
        
        self.item_sku_combo = ttk.Combobox(add_frame, values=list(self.wms.products.keys()),
                                          font=("Segoe UI", 10), width=15)
        self.item_sku_combo.pack(side="left", padx=5)
        
        self.item_qty_entry = tk.Entry(add_frame, font=("Segoe UI", 10), width=10)
        self.item_qty_entry.insert(0, "1")
        self.item_qty_entry.pack(side="left", padx=5)
        
        add_btn = tk.Button(add_frame, text="Add Item", bg="#27ae60", fg="white",
                           font=("Segoe UI", 9), command=self.add_item)
        add_btn.pack(side="left", padx=5)
        
        # Items listbox
        self.items_listbox = tk.Listbox(self.items_frame, font=("Segoe UI", 10),
                                        height=6, relief=tk.SUNKEN, bd=1)
        self.items_listbox.pack(fill="both", expand=True, pady=5)
        
        remove_btn = tk.Button(self.items_frame, text="Remove Selected", 
                              bg="#e74c3c", fg="white",
                              font=("Segoe UI", 9), command=self.remove_item)
        remove_btn.pack(pady=5)
        
        # Total value display
        total_frame = tk.Frame(form, bg="white")
        total_frame.pack(fill="x", padx=20, pady=10)
        tk.Label(total_frame, text="Total Value:", bg="white", fg="#2c3e50",
                font=("Segoe UI", 10, "bold"), width=15, anchor="w").pack(side="left")
        self.total_label = tk.Label(total_frame, text="R0.00", bg="white", fg="#27ae60",
                                   font=("Segoe UI", 12, "bold"))
        self.total_label.pack(side="right")
        
        # Buttons
        btn_frame = tk.Frame(self, bg="#ecf0f1")
        btn_frame.pack(pady=20)
        
        save_btn = ModernButton(btn_frame, text="Save Order", command=self.save)
        save_btn.pack(side="left", padx=5)
        
        cancel_btn = ModernButton(btn_frame, text="Cancel", command=self.destroy)
        cancel_btn.pack(side="left", padx=5)
    
    def load_order_data(self):
        self.order_id_entry.insert(0, self.order.order_id)
        self.order_id_entry.config(state='readonly')
        self.customer_entry.insert(0, self.order.customer)
        self.status_combo.set(self.order.status.value)
        self.shipping_entry.insert(0, str(self.order.shipping_cost))
        self.address_entry.insert(0, self.order.shipping_address)
        
        # Load items
        for sku, qty in self.order.items.items():
            self.items_list.append((sku, qty))
            product = self.wms.products.get(sku, Product(sku, sku, "", "", 0, 0, 0))
            display = f"{sku}: {product.name} x{qty} - {format_zar(product.selling_price * qty)}"
            self.items_listbox.insert(tk.END, display)
        
        self.update_total()
    
    def add_item(self):
        sku = self.item_sku_combo.get()
        try:
            qty = int(self.item_qty_entry.get())
            if qty <= 0:
                raise ValueError
        except:
            messagebox.showwarning("Error", "Invalid quantity!")
            return
        
        if not sku:
            messagebox.showwarning("Error", "Select a product!")
            return
        
        if sku not in self.wms.products:
            messagebox.showwarning("Error", "Product not found!")
            return
        
        # Check if already exists
        for i, (existing_sku, _) in enumerate(self.items_list):
            if existing_sku == sku:
                # Update quantity
                self.items_list[i] = (sku, self.items_list[i][1] + qty)
                # Update listbox
                self.refresh_items_list()
                self.update_total()
                return
        
        # Add new item
        self.items_list.append((sku, qty))
        product = self.wms.products[sku]
        display = f"{sku}: {product.name} x{qty} - {format_zar(product.selling_price * qty)}"
        self.items_listbox.insert(tk.END, display)
        self.update_total()
        
        # Clear selection
        self.item_sku_combo.set('')
        self.item_qty_entry.delete(0, tk.END)
        self.item_qty_entry.insert(0, "1")
    
    def remove_item(self):
        selection = self.items_listbox.curselection()
        if selection:
            index = selection[0]
            self.items_listbox.delete(index)
            del self.items_list[index]
            self.update_total()
    
    def refresh_items_list(self):
        self.items_listbox.delete(0, tk.END)
        for sku, qty in self.items_list:
            product = self.wms.products.get(sku, Product(sku, sku, "", "", 0, 0, 0))
            display = f"{sku}: {product.name} x{qty} - {format_zar(product.selling_price * qty)}"
            self.items_listbox.insert(tk.END, display)
    
    def update_total(self):
        total = 0
        for sku, qty in self.items_list:
            if sku in self.wms.products:
                total += self.wms.products[sku].selling_price * qty
        self.total_label.config(text=format_zar(total))
    
    def save(self):
        try:
            if not self.items_list:
                messagebox.showwarning("Validation", "Order must have at least one item!")
                return
            
            order_id = self.order_id_entry.get().strip()
            if not order_id:
                messagebox.showwarning("Validation", "Order ID is required!")
                return
            
            data = {
                'order_id': order_id,
                'customer': self.customer_entry.get().strip(),
                'status': self.status_combo.get(),
                'shipping_cost': float(self.shipping_entry.get() or 0),
                'shipping_address': self.address_entry.get().strip(),
                'items': dict(self.items_list),
                'total_value': sum(self.wms.products[sku].selling_price * qty 
                                 for sku, qty in self.items_list if sku in self.wms.products)
            }
            
            self.result = data
            self.destroy()
            
        except ValueError:
            messagebox.showerror("Error", "Invalid shipping cost!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

# ============ Main Application ============
class WMSApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Warehouse Management System - Full Edit Mode")
        self.root.geometry("1600x900")
        self.root.configure(bg="#ecf0f1")
        
        self.wms = WarehouseManagementSystem()
        
        # Style configuration
        self.setup_styles()
        
        # Create UI
        self.create_header()
        self.create_navigation()
        self.create_main_content()
        self.create_status_bar()
        
        # Load initial view
        self.current_view = None
        self.show_dashboard()
    
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        
        style.configure("Treeview", 
                       background="white",
                       foreground="#2c3e50",
                       rowheight=30,
                       fieldbackground="white",
                       font=("Segoe UI", 9))
        
        style.configure("Treeview.Heading",
                       background="#34495e",
                       foreground="white",
                       relief=tk.FLAT,
                       font=("Segoe UI", 10, "bold"))
        
        style.map("Treeview.Heading",
                 background=[("active", "#2c3e50")])
    
    def create_header(self):
        header = tk.Frame(self.root, bg="#34495e", height=80)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        title = tk.Label(header, text="📦 WAREHOUSE FLOW OPTIMIZER", 
                        bg="#34495e", fg="white", 
                        font=("Segoe UI", 18, "bold"))
        title.pack(side="left", padx=30, pady=20)
        
        # Edit mode indicator
        edit_mode = tk.Label(header, text="WMS WareHouseManagement System", 
                           bg="#ff0000", fg="white", 
                           font=("Segoe UI", 10, "bold"),
                           padx=15, pady=5)
        edit_mode.pack(side="right", padx=30)
    
    def create_navigation(self):
        nav_frame = tk.Frame(self.root, bg="#ecf0f1")
        nav_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        actions = [
            ("📊 Dashboard", self.show_dashboard),
            ("📦 Products", self.show_products),
            ("📋 Inventory", self.show_inventory),
            ("🛒 Orders", self.show_orders),
            ("📍 Locations", self.show_locations),
            ("💰 Financials", self.show_financials),
            ("📥 Receiving", self.show_receiving),
            ("📍 Picking", self.show_picking),
        ]
        
        for text, command in actions:
            btn = ModernButton(nav_frame, text=text, command=command)
            btn.pack(side="left", padx=3)
    
    def create_main_content(self):
        self.main_container = tk.Frame(self.root, bg="#ecf0f1")
        self.main_container.pack(fill="both", expand=True, padx=20, pady=(0, 20))
    
    def create_status_bar(self):
        status_bar = tk.Frame(self.root, bg="#34495e", height=30)
        status_bar.pack(fill="x", side="bottom")
        status_bar.pack_propagate(False)
        
        self.status_var = tk.StringVar()
        self.status_var.set(f"Products: {len(self.wms.products)} | Inventory Items: {sum(len(i) for i in self.wms.inventory.values())} | Orders: {len(self.wms.orders)} | Locations: {len([l for l in self.wms.locations.values() if l.occupied_by])}/{len(self.wms.locations)} | Inv Value: {format_zar(self.wms.total_inventory_value)}")
        
        status_label = tk.Label(status_bar, textvariable=self.status_var, bg="#34495e", 
                               fg="#ecf0f1", font=("Segoe UI", 9))
        status_label.pack(side="left", padx=20)
    
    def update_status_bar(self):
        self.status_var.set(f"Products: {len(self.wms.products)} | Inventory Items: {sum(len(i) for i in self.wms.inventory.values())} | Orders: {len(self.wms.orders)} | Locations: {len([l for l in self.wms.locations.values() if l.occupied_by])}/{len(self.wms.locations)} | Inv Value: {format_zar(self.wms.total_inventory_value)}")
    
    # ============ View Handlers ============
    def clear_main_content(self):
        for widget in self.main_container.winfo_children():
            widget.destroy()
    
    def show_dashboard(self):
        self.clear_main_content()
        self.current_view = "dashboard"
        
        # Welcome message
        welcome = tk.Label(self.main_container, text="📊 Warehouse Dashboard", 
                          bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 20, "bold"))
        welcome.pack(pady=(0, 20))
        
        # Metrics cards
        metrics_frame = tk.Frame(self.main_container, bg="#ecf0f1")
        metrics_frame.pack(fill="x", pady=(0, 20))
        
        total_inventory_value = self.wms.total_inventory_value
        total_orders = len(self.wms.orders)
        pending_orders = len([o for o in self.wms.orders.values() if o.status != Status.SHIPPED])
        total_products = len(self.wms.products)
        
        metrics = [
            ("📦 Total Products", str(total_products), "#3498db"),
            ("📋 Inventory Items", str(sum(len(i) for i in self.wms.inventory.values())), "#2ecc71"),
            ("💰 Inventory Value", format_zar(total_inventory_value), "#f39c12"),
            ("🛒 Total Orders", str(total_orders), "#e67e22"),
            ("⏳ Pending Orders", str(pending_orders), "#e74c3c"),
            ("📍 Active Locations", str(len([l for l in self.wms.locations.values() if l.occupied_by])), "#9b59b6"),
        ]
        
        for i in range(0, len(metrics), 3):
            row_frame = tk.Frame(metrics_frame, bg="#ecf0f1")
            row_frame.pack(fill="x", pady=5)
            
            for j in range(3):
                if i + j < len(metrics):
                    metric = metrics[i + j]
                    card = tk.Frame(row_frame, bg="white", relief=tk.RAISED, bd=1)
                    card.pack(side="left", fill="both", expand=True, padx=10)
                    
                    title = tk.Label(card, text=metric[0], bg="white", 
                                   fg="#7f8c8d", font=("Segoe UI", 11))
                    title.pack(anchor="w", padx=20, pady=(15, 5))
                    
                    value = tk.Label(card, text=metric[1], bg="white", 
                                   fg=metric[2], font=("Segoe UI", 20, "bold"))
                    value.pack(anchor="w", padx=20, pady=(0, 15))
        
        # Recent activity
        activity_frame = tk.Frame(self.main_container, bg="white", relief=tk.RAISED, bd=1)
        activity_frame.pack(fill="both", expand=True)
        
        title = tk.Label(activity_frame, text="📋 Recent Orders", bg="white", 
                        fg="#2c3e50", font=("Segoe UI", 14, "bold"))
        title.pack(anchor="w", padx=20, pady=15)
        
        columns = ("Order ID", "Customer", "Items", "Total", "Status", "Date")
        tree = ttk.Treeview(activity_frame, columns=columns, show="headings", height=8)
        
        col_widths = [120, 150, 200, 120, 120, 120]
        for col, width in zip(columns, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width)
        
        tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # Show last 5 orders
        for order in list(self.wms.orders.values())[-5:]:
            items_str = ", ".join([f"{sku}:{qty}" for sku, qty in list(order.items.items())[:2]])
            if len(order.items) > 2:
                items_str += "..."
            tree.insert("", "end", values=(
                order.order_id,
                order.customer,
                items_str,
                format_zar(order.total_value),
                order.status.value,
                order.created_date[:10]
            ))
    
    def show_products(self):
        self.clear_main_content()
        self.current_view = "products"
        
        # Header with add button
        header_frame = tk.Frame(self.main_container, bg="#ecf0f1")
        header_frame.pack(fill="x", pady=(0, 20))
        
        label = tk.Label(header_frame, text="📦 Product Catalog", 
                        bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 16, "bold"))
        label.pack(side="left")
        
        add_btn = ModernButton(header_frame, text="+ Add Product", 
                              command=self.add_product)
        add_btn.pack(side="right")
        
        # Products table
        table_frame = tk.Frame(self.main_container, bg="white", relief=tk.RAISED, bd=1)
        table_frame.pack(fill="both", expand=True)
        
        columns = ("SKU", "Name", "Category", "Dimensions", "Weight", "Cost", "Price", "Margin", "Stock", "Actions")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        
        col_widths = [100, 150, 100, 120, 70, 100, 100, 80, 80, 150]
        for col, width in zip(columns, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width)
        
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Add action buttons
        def edit_product():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Select", "Please select a product to edit")
                return
            item = tree.item(selected[0])
            sku = item['values'][0]
            if sku in self.wms.products:
                dialog = ProductEditDialog(self.root, self.wms, self.wms.products[sku])
                self.root.wait_window(dialog)
                if dialog.result:
                    self.wms.update_product(sku, dialog.result)
                    self.update_status_bar()
                    self.show_products()
        
        def delete_product():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Select", "Please select a product to delete")
                return
            item = tree.item(selected[0])
            sku = item['values'][0]
            
            # Check if product has inventory
            if sku in self.wms.inventory and self.wms.inventory[sku]:
                messagebox.showerror("Cannot Delete", f"Product {sku} has inventory items. Remove inventory first.")
                return
            
            if messagebox.askyesno("Confirm", f"Delete product {sku}?"):
                if self.wms.delete_product(sku):
                    self.update_status_bar()
                    self.show_products()
        
        # Populate data
        for sku, product in self.wms.products.items():
            stock = sum(item.quantity for item in self.wms.inventory.get(sku, []))
            margin = ((product.selling_price - product.cost_price) / product.selling_price * 100) if product.selling_price > 0 else 0
            
            tree.insert("", "end", values=(
                product.sku,
                product.name,
                product.category,
                product.dimensions,
                f"{product.weight}kg",
                format_zar(product.cost_price),
                format_zar(product.selling_price),
                f"{margin:.1f}%",
                stock,
                "✏️ Edit  🗑️ Delete"
            ))
        
        # Bind double-click to edit
        tree.bind("<Double-1>", lambda e: edit_product())
        
        # Buttons
        btn_frame = tk.Frame(table_frame, bg="white")
        btn_frame.pack(pady=(0, 20))
        
        edit_btn = ModernButton(btn_frame, text="✏️ Edit Selected", command=edit_product)
        edit_btn.pack(side="left", padx=5)
        
        delete_btn = ModernButton(btn_frame, text="🗑️ Delete Selected", command=delete_product)
        delete_btn.pack(side="left", padx=5)
    
    def add_product(self):
        dialog = ProductEditDialog(self.root, self.wms)
        self.root.wait_window(dialog)
        if dialog.result:
            product = Product(**dialog.result)
            if self.wms.create_product(product):
                self.update_status_bar()
                self.show_products()
            else:
                messagebox.showerror("Error", f"Product with SKU {product.sku} already exists!")
    
    def show_inventory(self):
        self.clear_main_content()
        self.current_view = "inventory"
        
        header_frame = tk.Frame(self.main_container, bg="#ecf0f1")
        header_frame.pack(fill="x", pady=(0, 20))
        
        label = tk.Label(header_frame, text="📋 Inventory Management", 
                        bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 16, "bold"))
        label.pack(side="left")
        
        add_btn = ModernButton(header_frame, text="+ Receive Inventory", 
                              command=self.add_inventory)
        add_btn.pack(side="right")
        
        # Inventory table
        table_frame = tk.Frame(self.main_container, bg="white", relief=tk.RAISED, bd=1)
        table_frame.pack(fill="both", expand=True)
        
        columns = ("Item ID", "SKU", "Product", "Location", "Qty", "Unit Cost", "Total Cost", "Batch", "Status", "Received", "Actions")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        
        col_widths = [100, 100, 120, 100, 70, 100, 120, 100, 100, 100, 150]
        for col, width in zip(columns, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width)
        
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        def edit_inventory():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Select", "Please select an inventory item")
                return
            item = tree.item(selected[0])
            item_id = item['values'][0]
            
            # Find the inventory item
            for sku, items in self.wms.inventory.items():
                for inv_item in items:
                    if inv_item.item_id == item_id:
                        dialog = InventoryEditDialog(self.root, self.wms, inv_item)
                        self.root.wait_window(dialog)
                        if dialog.result:
                            self.wms.update_inventory_item(item_id, dialog.result)
                            self.update_status_bar()
                            self.show_inventory()
                        return
        
        def delete_inventory():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Select", "Please select an inventory item")
                return
            item = tree.item(selected[0])
            item_id = item['values'][0]
            
            if messagebox.askyesno("Confirm", f"Delete inventory item {item_id}?"):
                if self.wms.delete_inventory_item(item_id):
                    self.update_status_bar()
                    self.show_inventory()
        
        # Populate data
        for sku, items in self.wms.inventory.items():
            for item in items:
                product = self.wms.products.get(sku, Product(sku, sku, "", "", 0, 0, 0))
                tree.insert("", "end", values=(
                    item.item_id,
                    item.product_sku,
                    product.name,
                    item.location,
                    item.quantity,
                    format_zar(item.unit_cost),
                    format_zar(item.quantity * item.unit_cost),
                    item.batch,
                    item.status.value,
                    item.received_date[:10],
                    "✏️ Edit  🗑️ Delete"
                ))
        
        tree.bind("<Double-1>", lambda e: edit_inventory())
        
        btn_frame = tk.Frame(table_frame, bg="white")
        btn_frame.pack(pady=(0, 20))
        
        edit_btn = ModernButton(btn_frame, text="✏️ Edit Selected", command=edit_inventory)
        edit_btn.pack(side="left", padx=5)
        
        delete_btn = ModernButton(btn_frame, text="🗑️ Delete Selected", command=delete_inventory)
        delete_btn.pack(side="left", padx=5)
    
    def add_inventory(self):
        dialog = InventoryEditDialog(self.root, self.wms)
        self.root.wait_window(dialog)
        if dialog.result:
            # Generate RFID
            rfid = f"RFID{uuid.uuid4().hex[:8].upper()}"
            received_date = datetime.now().strftime("%Y-%m-%d %H:%M")
            
            item = InventoryItem(
                product_sku=dialog.result['product_sku'],
                location=dialog.result['location'],
                quantity=dialog.result['quantity'],
                status=Status(dialog.result['status']),
                rfid=rfid,
                received_date=received_date,
                batch=dialog.result['batch'],
                unit_cost=dialog.result['unit_cost']
            )
            
            if self.wms.create_inventory_item(item):
                self.update_status_bar()
                self.show_inventory()
    
    def show_orders(self):
        self.clear_main_content()
        self.current_view = "orders"
        
        header_frame = tk.Frame(self.main_container, bg="#ecf0f1")
        header_frame.pack(fill="x", pady=(0, 20))
        
        label = tk.Label(header_frame, text="🛒 Order Management", 
                        bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 16, "bold"))
        label.pack(side="left")
        
        add_btn = ModernButton(header_frame, text="+ New Order", 
                              command=self.add_order)
        add_btn.pack(side="right")
        
        # Orders table
        table_frame = tk.Frame(self.main_container, bg="white", relief=tk.RAISED, bd=1)
        table_frame.pack(fill="both", expand=True)
        
        columns = ("Order ID", "Customer", "Items", "Total Value", "Shipping", "Status", "Date", "Actions")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        
        col_widths = [120, 150, 200, 120, 100, 120, 100, 150]
        for col, width in zip(columns, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width)
        
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        def edit_order():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Select", "Please select an order")
                return
            item = tree.item(selected[0])
            order_id = item['values'][0]
            
            if order_id in self.wms.orders:
                dialog = OrderEditDialog(self.root, self.wms, self.wms.orders[order_id])
                self.root.wait_window(dialog)
                if dialog.result:
                    self.wms.update_order(order_id, dialog.result)
                    self.update_status_bar()
                    self.show_orders()
        
        def delete_order():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("Select", "Please select an order")
                return
            item = tree.item(selected[0])
            order_id = item['values'][0]
            
            if messagebox.askyesno("Confirm", f"Delete order {order_id}?"):
                if self.wms.delete_order(order_id):
                    self.update_status_bar()
                    self.show_orders()
        
        # Populate data
        for order in self.wms.orders.values():
            items_str = ", ".join([f"{sku}:{qty}" for sku, qty in list(order.items.items())[:2]])
            if len(order.items) > 2:
                items_str += "..."
            
            tree.insert("", "end", values=(
                order.order_id,
                order.customer,
                items_str,
                format_zar(order.total_value),
                format_zar(order.shipping_cost),
                order.status.value,
                order.created_date[:10],
                "✏️ Edit  🗑️ Delete"
            ))
        
        tree.bind("<Double-1>", lambda e: edit_order())
        
        btn_frame = tk.Frame(table_frame, bg="white")
        btn_frame.pack(pady=(0, 20))
        
        edit_btn = ModernButton(btn_frame, text="✏️ Edit Selected", command=edit_order)
        edit_btn.pack(side="left", padx=5)
        
        delete_btn = ModernButton(btn_frame, text="🗑️ Delete Selected", command=delete_order)
        delete_btn.pack(side="left", padx=5)
    
    def add_order(self):
        dialog = OrderEditDialog(self.root, self.wms)
        self.root.wait_window(dialog)
        if dialog.result:
            order = Order(
                order_id=dialog.result['order_id'],
                customer=dialog.result['customer'],
                items=dialog.result['items'],
                status=Status(dialog.result['status']),
                created_date=datetime.now().strftime("%Y-%m-%d %H:%M"),
                shipped_date=None,
                total_value=dialog.result['total_value'],
                shipping_cost=dialog.result['shipping_cost'],
                shipping_address=dialog.result['shipping_address']
            )
            
            if self.wms.create_order(order):
                self.update_status_bar()
                self.show_orders()
            else:
                messagebox.showerror("Error", f"Order ID {order.order_id} already exists!")
    
    def show_locations(self):
        self.clear_main_content()
        self.current_view = "locations"
        
        header_frame = tk.Frame(self.main_container, bg="#ecf0f1")
        header_frame.pack(fill="x", pady=(0, 20))
        
        label = tk.Label(header_frame, text="📍 Storage Locations", 
                        bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 16, "bold"))
        label.pack(side="left")
        
        # Locations table
        table_frame = tk.Frame(self.main_container, bg="white", relief=tk.RAISED, bd=1)
        table_frame.pack(fill="both", expand=True)
        
        columns = ("Location", "Aisle", "Row", "Shelf", "Capacity", "Occupied By", "Current Qty", "Status")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        
        col_widths = [100, 80, 70, 70, 80, 150, 100, 100]
        for col, width in zip(columns, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width)
        
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Populate data
        for loc_id, location in self.wms.locations.items():
            occupied = location.occupied_by if location.occupied_by else "Empty"
            product_name = ""
            if location.occupied_by and location.occupied_by in self.wms.products:
                product_name = self.wms.products[location.occupied_by].name
            
            status = "🟢 Active" if location.occupied_by else "⚪ Available"
            
            tree.insert("", "end", values=(
                location.location_id,
                location.aisle,
                location.row,
                location.shelf,
                location.capacity,
                f"{location.occupied_by} {product_name}" if location.occupied_by else "Empty",
                location.current_quantity,
                status
            ))
    
    def show_financials(self):
        self.clear_main_content()
        self.current_view = "financials"
        
        self.wms.calculate_financials()
        
        label = tk.Label(self.main_container, text="💰 Financial Dashboard - ZAR", 
                        bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 16, "bold"))
        label.pack(pady=(0, 20))
        
        # Financial metrics
        metrics_frame = tk.Frame(self.main_container, bg="#ecf0f1")
        metrics_frame.pack(fill="x", pady=(0, 20))
        
        cost_of_goods = self.wms.monthly_revenue * 0.6
        gross_profit = self.wms.monthly_revenue - cost_of_goods
        inventory_turnover = self.wms.monthly_revenue / max(self.wms.total_inventory_value, 1)
        
        financials = [
            ("📈 Monthly Revenue", format_zar(self.wms.monthly_revenue), "#27ae60"),
            ("📉 Cost of Goods", format_zar(cost_of_goods), "#e74c3c"),
            ("💵 Gross Profit", format_zar(gross_profit), "#2980b9"),
            ("🏦 Inventory Value", format_zar(self.wms.total_inventory_value), "#f39c12"),
            ("🔄 Inventory Turnover", f"{inventory_turnover:.2f}x", "#8e44ad"),
            ("📊 Avg Order Value", format_zar(self.wms.monthly_revenue / max(len(self.wms.orders), 1)), "#16a085"),
        ]
        
        for i in range(0, len(financials), 3):
            row_frame = tk.Frame(metrics_frame, bg="#ecf0f1")
            row_frame.pack(fill="x", pady=5)
            
            for j in range(3):
                if i + j < len(financials):
                    metric = financials[i + j]
                    card = tk.Frame(row_frame, bg="white", relief=tk.RAISED, bd=1)
                    card.pack(side="left", fill="both", expand=True, padx=10)
                    
                    title = tk.Label(card, text=metric[0], bg="white", 
                                   fg="#7f8c8d", font=("Segoe UI", 11))
                    title.pack(anchor="w", padx=20, pady=(15, 5))
                    
                    value = tk.Label(card, text=metric[1], bg="white", 
                                   fg=metric[2], font=("Segoe UI", 18, "bold"))
                    value.pack(anchor="w", padx=20, pady=(0, 15))
        
        # Product profitability
        profit_frame = tk.Frame(self.main_container, bg="white", relief=tk.RAISED, bd=1)
        profit_frame.pack(fill="both", expand=True)
        
        title = tk.Label(profit_frame, text="📋 Product Profitability Analysis", 
                        bg="white", fg="#2c3e50", font=("Segoe UI", 14, "bold"))
        title.pack(anchor="w", padx=20, pady=15)
        
        columns = ("SKU", "Product", "Cost Price", "Selling Price", "Margin", "Stock", "Stock Value")
        tree = ttk.Treeview(profit_frame, columns=columns, show="headings", height=12)
        
        col_widths = [100, 150, 120, 120, 100, 80, 150]
        for col, width in zip(columns, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width)
        
        tree.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        for sku, product in self.wms.products.items():
            stock = sum(item.quantity for item in self.wms.inventory.get(sku, []))
            margin = ((product.selling_price - product.cost_price) / product.selling_price * 100) if product.selling_price > 0 else 0
            stock_value = stock * product.cost_price
            
            tree.insert("", "end", values=(
                sku,
                product.name,
                format_zar(product.cost_price),
                format_zar(product.selling_price),
                f"{margin:.1f}%",
                stock,
                format_zar(stock_value)
            ))
    
    def show_receiving(self):
        self.clear_main_content()
        self.current_view = "receiving"
        
        label = tk.Label(self.main_container, text="📥 Receiving Queue", 
                        bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 16, "bold"))
        label.pack(pady=(0, 20))
        
        # Quick receive button
        quick_btn = ModernButton(self.main_container, text="+ Quick Receive", 
                                command=self.add_inventory)
        quick_btn.pack(pady=(0, 20))
        
        # Receiving queue table
        table_frame = tk.Frame(self.main_container, bg="white", relief=tk.RAISED, bd=1)
        table_frame.pack(fill="both", expand=True)
        
        columns = ("Date", "SKU", "Product", "Qty", "Location", "Batch", "Status", "Actions")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        col_widths = [120, 100, 150, 80, 100, 100, 100, 150]
        for col, width in zip(columns, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width)
        
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Show recent inventory receipts
        for sku, items in self.wms.inventory.items():
            for item in items[:5]:  # Show last 5 per SKU
                product = self.wms.products.get(sku, Product(sku, sku, "", "", 0, 0, 0))
                tree.insert("", "end", values=(
                    item.received_date[:10],
                    item.product_sku,
                    product.name,
                    item.quantity,
                    item.location,
                    item.batch,
                    item.status.value,
                    "✅ Store  ✏️ Edit"
                ))
    
    def show_picking(self):
        self.clear_main_content()
        self.current_view = "picking"
        
        label = tk.Label(self.main_container, text="📍 Picking Operations", 
                        bg="#ecf0f1", fg="#2c3e50", font=("Segoe UI", 16, "bold"))
        label.pack(pady=(0, 20))
        
        # Picking queue
        table_frame = tk.Frame(self.main_container, bg="white", relief=tk.RAISED, bd=1)
        table_frame.pack(fill="both", expand=True)
        
        columns = ("Order ID", "Customer", "Items", "Location", "Qty", "Status", "Actions")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        col_widths = [120, 150, 200, 100, 80, 120, 150]
        for col, width in zip(columns, col_widths):
            tree.heading(col, text=col)
            tree.column(col, width=width)
        
        tree.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Show orders that need picking
        for order in self.wms.orders.values():
            if order.status in [Status.RECEIVED, Status.PICKING]:
                items_str = ", ".join([f"{sku}:{qty}" for sku, qty in list(order.items.items())[:2]])
                if len(order.items) > 2:
                    items_str += "..."
                
                # Find locations for items
                locations = []
                for sku in order.items.keys():
                    if sku in self.wms.inventory and self.wms.inventory[sku]:
                        locations.append(self.wms.inventory[sku][0].location)
                
                location_str = ", ".join(locations[:2])
                
                tree.insert("", "end", values=(
                    order.order_id,
                    order.customer,
                    items_str,
                    location_str,
                    sum(order.items.values()),
                    order.status.value,
                    "📍 Pick  ✏️ Edit"
                ))

# ============ Main Entry Point ============
if __name__ == "__main__":
    root = tk.Tk()
    app = WMSApp(root)
    root.mainloop()

    