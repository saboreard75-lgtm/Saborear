#!/usr/bin/env python3
"""
Backend API Testing for SABOREAR Digital Menu
Tests all endpoints of the FastAPI backend
"""

import requests
import json
from datetime import datetime

# Backend URL from the review request
BASE_URL = "https://saborear-coruripe.preview.emergentagent.com/api"

class SaborearAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
        self.test_results = {
            'passed': 0,
            'failed': 0,
            'errors': []
        }
        
    def log_result(self, test_name, success, message):
        """Log test results"""
        if success:
            print(f"✅ {test_name}: {message}")
            self.test_results['passed'] += 1
        else:
            print(f"❌ {test_name}: {message}")
            self.test_results['failed'] += 1
            self.test_results['errors'].append(f"{test_name}: {message}")
    
    def test_root_endpoint(self):
        """Test the root API endpoint"""
        try:
            response = self.session.get(f"{self.base_url}/")
            if response.status_code == 200:
                data = response.json()
                if "SABOREAR API" in data.get("message", ""):
                    self.log_result("Root Endpoint", True, "API is online")
                    return True
                else:
                    self.log_result("Root Endpoint", False, f"Unexpected message: {data}")
            else:
                self.log_result("Root Endpoint", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Root Endpoint", False, f"Connection error: {str(e)}")
        return False
    
    def test_get_all_products(self):
        """Test GET /api/products - should return 61 initial products"""
        try:
            response = self.session.get(f"{self.base_url}/products")
            if response.status_code == 200:
                products = response.json()
                if isinstance(products, list):
                    product_count = len(products)
                    if product_count == 61:
                        self.log_result("Get All Products", True, f"Retrieved {product_count} products (expected 61)")
                        
                        # Verify product structure
                        if products:
                            sample_product = products[0]
                            required_fields = ['id', 'name', 'description', 'price', 'category', 'image', 'available']
                            has_all_fields = all(field in sample_product for field in required_fields)
                            if has_all_fields:
                                self.log_result("Product Structure", True, "Products have all required fields")
                            else:
                                missing = [field for field in required_fields if field not in sample_product]
                                self.log_result("Product Structure", False, f"Missing fields: {missing}")
                        return True
                    else:
                        self.log_result("Get All Products", False, f"Expected 61 products, got {product_count}")
                else:
                    self.log_result("Get All Products", False, "Response is not a list")
            else:
                self.log_result("Get All Products", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Get All Products", False, f"Error: {str(e)}")
        return False
    
    def test_filter_products_by_category(self):
        """Test GET /api/products?category=Hambúrguer"""
        try:
            response = self.session.get(f"{self.base_url}/products", params={'category': 'Hambúrguer'})
            if response.status_code == 200:
                products = response.json()
                if isinstance(products, list) and products:
                    # Check if all products are hamburgers
                    hamburger_products = [p for p in products if p.get('category') == 'Hambúrguer']
                    if len(hamburger_products) == len(products):
                        self.log_result("Filter by Category", True, f"Found {len(products)} hamburger products")
                        return True
                    else:
                        self.log_result("Filter by Category", False, "Not all products are hamburgers")
                else:
                    self.log_result("Filter by Category", False, "No hamburger products found")
            else:
                self.log_result("Filter by Category", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Filter by Category", False, f"Error: {str(e)}")
        return False
    
    def test_get_delivery_zones(self):
        """Test GET /api/delivery-zones - should return 6 zones"""
        try:
            response = self.session.get(f"{self.base_url}/delivery-zones")
            if response.status_code == 200:
                zones = response.json()
                if isinstance(zones, list):
                    zone_count = len(zones)
                    if zone_count == 6:
                        self.log_result("Get Delivery Zones", True, f"Retrieved {zone_count} delivery zones (expected 6)")
                        
                        # Verify zone structure
                        if zones:
                            sample_zone = zones[0]
                            required_fields = ['id', 'zone_name', 'fee']
                            has_all_fields = all(field in sample_zone for field in required_fields)
                            if has_all_fields:
                                self.log_result("Delivery Zone Structure", True, "Zones have all required fields")
                            else:
                                missing = [field for field in required_fields if field not in sample_zone]
                                self.log_result("Delivery Zone Structure", False, f"Missing fields: {missing}")
                        return True
                    else:
                        self.log_result("Get Delivery Zones", False, f"Expected 6 zones, got {zone_count}")
                else:
                    self.log_result("Get Delivery Zones", False, "Response is not a list")
            else:
                self.log_result("Get Delivery Zones", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Get Delivery Zones", False, f"Error: {str(e)}")
        return False
    
    def test_get_operating_hours(self):
        """Test GET /api/operating-hours"""
        try:
            response = self.session.get(f"{self.base_url}/operating-hours")
            if response.status_code == 200:
                hours = response.json()
                if isinstance(hours, list) and len(hours) == 7:
                    # Verify operating hours structure
                    sample_hour = hours[0]
                    required_fields = ['day', 'hours']
                    has_all_fields = all(field in sample_hour for field in required_fields)
                    if has_all_fields:
                        self.log_result("Get Operating Hours", True, f"Retrieved operating hours for {len(hours)} days")
                        return True
                    else:
                        missing = [field for field in required_fields if field not in sample_hour]
                        self.log_result("Get Operating Hours", False, f"Missing fields: {missing}")
                else:
                    self.log_result("Get Operating Hours", False, f"Expected 7 days, got {len(hours) if isinstance(hours, list) else 'not a list'}")
            else:
                self.log_result("Get Operating Hours", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Get Operating Hours", False, f"Error: {str(e)}")
        return False
    
    def test_admin_login(self):
        """Test POST /api/admin/login with correct and incorrect passwords"""
        # Test correct password
        try:
            login_data = {"password": "saborear2025"}
            response = self.session.post(f"{self.base_url}/admin/login", json=login_data)
            if response.status_code == 200:
                data = response.json()
                if data.get("success") == True:
                    self.log_result("Admin Login (Correct)", True, "Login successful with correct password")
                else:
                    self.log_result("Admin Login (Correct)", False, f"Unexpected response: {data}")
            else:
                self.log_result("Admin Login (Correct)", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Admin Login (Correct)", False, f"Error: {str(e)}")
        
        # Test incorrect password
        try:
            login_data = {"password": "wrongpassword"}
            response = self.session.post(f"{self.base_url}/admin/login", json=login_data)
            if response.status_code == 401:
                self.log_result("Admin Login (Wrong Password)", True, "Correctly rejected wrong password")
                return True
            else:
                self.log_result("Admin Login (Wrong Password)", False, f"Expected 401, got {response.status_code}")
        except Exception as e:
            self.log_result("Admin Login (Wrong Password)", False, f"Error: {str(e)}")
        return False
    
    def test_product_crud_operations(self):
        """Test complete CRUD operations for products"""
        created_product_id = None
        
        # CREATE - Test POST /api/products
        try:
            new_product = {
                "name": "Teste Burguer TESTING",
                "description": "Produto teste para validação da API",
                "price": 25.99,
                "category": "Hambúrguer",
                "image": "https://example.com/test-image.jpg",
                "available": True,
                "additions": []
            }
            
            response = self.session.post(f"{self.base_url}/products", json=new_product)
            if response.status_code == 200:
                created_product = response.json()
                created_product_id = created_product.get("id")
                if created_product_id:
                    self.log_result("Create Product", True, f"Created product with ID: {created_product_id}")
                else:
                    self.log_result("Create Product", False, "No ID returned for created product")
                    return False
            else:
                self.log_result("Create Product", False, f"Status code: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            self.log_result("Create Product", False, f"Error: {str(e)}")
            return False
        
        # READ - Test GET /api/products/{id}
        try:
            response = self.session.get(f"{self.base_url}/products/{created_product_id}")
            if response.status_code == 200:
                product = response.json()
                if product.get("name") == "Teste Burguer TESTING":
                    self.log_result("Read Product", True, f"Retrieved product: {product['name']}")
                else:
                    self.log_result("Read Product", False, f"Product name mismatch: {product.get('name')}")
            else:
                self.log_result("Read Product", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Read Product", False, f"Error: {str(e)}")
        
        # UPDATE - Test PUT /api/products/{id}
        try:
            update_data = {
                "name": "Teste Burguer UPDATED",
                "price": 29.99
            }
            
            response = self.session.put(f"{self.base_url}/products/{created_product_id}", json=update_data)
            if response.status_code == 200:
                updated_product = response.json()
                if updated_product.get("name") == "Teste Burguer UPDATED" and updated_product.get("price") == 29.99:
                    self.log_result("Update Product", True, "Product updated successfully")
                else:
                    self.log_result("Update Product", False, f"Update failed: {updated_product}")
            else:
                self.log_result("Update Product", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Update Product", False, f"Error: {str(e)}")
        
        # DELETE - Test DELETE /api/products/{id}
        try:
            response = self.session.delete(f"{self.base_url}/products/{created_product_id}")
            if response.status_code == 200:
                result = response.json()
                if "deleted successfully" in result.get("message", ""):
                    self.log_result("Delete Product", True, "Product deleted successfully")
                    
                    # Verify deletion by trying to get the product again
                    verify_response = self.session.get(f"{self.base_url}/products/{created_product_id}")
                    if verify_response.status_code == 404:
                        self.log_result("Verify Product Deletion", True, "Product confirmed deleted")
                        return True
                    else:
                        self.log_result("Verify Product Deletion", False, f"Product still exists: {verify_response.status_code}")
                else:
                    self.log_result("Delete Product", False, f"Unexpected response: {result}")
            else:
                self.log_result("Delete Product", False, f"Status code: {response.status_code}")
        except Exception as e:
            self.log_result("Delete Product", False, f"Error: {str(e)}")
        
        return False
    
    def test_create_order(self):
        """Test POST /api/orders - create and verify order persistence"""
        try:
            # Create a realistic order
            order_data = {
                "customer_name": "João Silva Teste",
                "phone": "(82) 9 9999-8888",
                "address": "Rua das Flores, 123, Centro",
                "zone": "Parte baixa",
                "delivery_fee": 5.00,
                "items": [
                    {
                        "id": "test-id",
                        "name": "X-Clássico",
                        "quantity": 2,
                        "price": 21.00,
                        "total": 42.00
                    },
                    {
                        "id": "test-id-2", 
                        "name": "Coca-Cola 2L",
                        "quantity": 1,
                        "price": 18.00,
                        "total": 18.00
                    }
                ],
                "subtotal": 60.00,
                "total": 65.00,
                "payment_method": "Dinheiro",
                "notes": "Sem cebola no hambúrguer",
                "is_pickup": False
            }
            
            response = self.session.post(f"{self.base_url}/orders", json=order_data)
            if response.status_code == 200:
                result = response.json()
                order_id = result.get("id")
                if order_id:
                    self.log_result("Create Order", True, f"Order created with ID: {order_id}")
                    
                    # Try to retrieve all orders to verify persistence
                    try:
                        orders_response = self.session.get(f"{self.base_url}/orders")
                        if orders_response.status_code == 200:
                            orders = orders_response.json()
                            created_order = next((order for order in orders if order.get("id") == order_id), None)
                            if created_order:
                                self.log_result("Verify Order Persistence", True, f"Order persisted in database")
                                return True
                            else:
                                self.log_result("Verify Order Persistence", False, "Order not found in database")
                        else:
                            self.log_result("Verify Order Persistence", False, f"Failed to retrieve orders: {orders_response.status_code}")
                    except Exception as e:
                        self.log_result("Verify Order Persistence", False, f"Error retrieving orders: {str(e)}")
                else:
                    self.log_result("Create Order", False, "No order ID returned")
            else:
                self.log_result("Create Order", False, f"Status code: {response.status_code} - {response.text}")
        except Exception as e:
            self.log_result("Create Order", False, f"Error: {str(e)}")
        
        return False
    
    def run_all_tests(self):
        """Run all API tests"""
        print(f"\n🚀 Starting SABOREAR API Tests")
        print(f"Backend URL: {self.base_url}")
        print("=" * 60)
        
        # Test connectivity first
        if not self.test_root_endpoint():
            print("\n❌ API is not accessible. Stopping tests.")
            return
        
        # Test all endpoints
        self.test_get_all_products()
        self.test_filter_products_by_category()
        self.test_get_delivery_zones()
        self.test_get_operating_hours()
        self.test_admin_login()
        self.test_product_crud_operations()
        self.test_create_order()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary:")
        print(f"✅ Passed: {self.test_results['passed']}")
        print(f"❌ Failed: {self.test_results['failed']}")
        
        if self.test_results['errors']:
            print(f"\n🔍 Errors Details:")
            for error in self.test_results['errors']:
                print(f"  - {error}")
        
        success_rate = (self.test_results['passed'] / (self.test_results['passed'] + self.test_results['failed'])) * 100 if (self.test_results['passed'] + self.test_results['failed']) > 0 else 0
        print(f"\n📈 Success Rate: {success_rate:.1f}%")
        
        return self.test_results

if __name__ == "__main__":
    tester = SaborearAPITester()
    results = tester.run_all_tests()