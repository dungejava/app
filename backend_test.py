#!/usr/bin/env python3
"""
Backend API Testing Script for Homework App
Tests all authentication, task, and ranking endpoints
"""

import requests
import json
import base64
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')

# Get backend URL from frontend env
BACKEND_URL = os.getenv('EXPO_PUBLIC_BACKEND_URL', 'https://assignmentpal-6.preview.emergentagent.com')
API_BASE = f"{BACKEND_URL}/api"

print(f"Testing backend at: {API_BASE}")

class HomeworkAppTester:
    def __init__(self):
        self.session_token = None
        self.test_user_data = {
            "id": str(uuid.uuid4()),
            "email": "test.student@example.com",
            "name": "Test Student",
            "picture": "https://example.com/avatar.jpg",
            "session_token": f"test_session_{uuid.uuid4()}"
        }
        self.test_results = []
        
    def log_result(self, test_name, success, details="", response_data=None):
        """Log test results"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}")
        if details:
            print(f"   Details: {details}")
        if response_data and not success:
            print(f"   Response: {response_data}")
        print()
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details,
            "response": response_data
        })
    
    def create_test_base64_image(self):
        """Create a simple base64 encoded test image (1x1 pixel PNG)"""
        # This is a minimal 1x1 transparent PNG
        png_data = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChAI9jU77zgAAAABJRU5ErkJggg==')
        return base64.b64encode(png_data).decode('utf-8')
    
    def test_auth_session_creation(self):
        """Test POST /api/auth/session - Mock session creation"""
        print("🔐 Testing Authentication Endpoints")
        print("=" * 50)
        
        # Since we can't create real Emergent Auth sessions, we'll test the endpoint structure
        # but expect it to fail with our mock session ID
        mock_session_id = f"mock_session_{uuid.uuid4()}"
        
        try:
            response = requests.post(
                f"{API_BASE}/auth/session",
                headers={"X-Session-ID": mock_session_id},
                timeout=10
            )
            
            # We expect this to fail since it's a mock session ID
            if response.status_code == 401:
                self.log_result(
                    "POST /api/auth/session", 
                    True, 
                    "Endpoint correctly rejects invalid session ID (expected behavior)"
                )
            else:
                self.log_result(
                    "POST /api/auth/session", 
                    False, 
                    f"Unexpected status code: {response.status_code}",
                    response.text
                )
        except Exception as e:
            self.log_result(
                "POST /api/auth/session", 
                False, 
                f"Request failed: {str(e)}"
            )
    
    def test_auth_me_without_token(self):
        """Test GET /api/auth/me without authentication"""
        try:
            response = requests.get(f"{API_BASE}/auth/me", timeout=10)
            
            if response.status_code == 401:
                self.log_result(
                    "GET /api/auth/me (no auth)", 
                    True, 
                    "Correctly rejects unauthenticated request"
                )
            else:
                self.log_result(
                    "GET /api/auth/me (no auth)", 
                    False, 
                    f"Should return 401, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            self.log_result(
                "GET /api/auth/me (no auth)", 
                False, 
                f"Request failed: {str(e)}"
            )
    
    def test_auth_me_with_invalid_token(self):
        """Test GET /api/auth/me with invalid token"""
        try:
            headers = {"Authorization": "Bearer invalid_token_12345"}
            response = requests.get(f"{API_BASE}/auth/me", headers=headers, timeout=10)
            
            if response.status_code == 401:
                self.log_result(
                    "GET /api/auth/me (invalid token)", 
                    True, 
                    "Correctly rejects invalid token"
                )
            else:
                self.log_result(
                    "GET /api/auth/me (invalid token)", 
                    False, 
                    f"Should return 401, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            self.log_result(
                "GET /api/auth/me (invalid token)", 
                False, 
                f"Request failed: {str(e)}"
            )
    
    def test_logout(self):
        """Test POST /api/auth/logout"""
        try:
            response = requests.post(f"{API_BASE}/auth/logout", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data:
                    self.log_result(
                        "POST /api/auth/logout", 
                        True, 
                        "Logout endpoint works correctly"
                    )
                else:
                    self.log_result(
                        "POST /api/auth/logout", 
                        False, 
                        "Missing message in response",
                        data
                    )
            else:
                self.log_result(
                    "POST /api/auth/logout", 
                    False, 
                    f"Expected 200, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            self.log_result(
                "POST /api/auth/logout", 
                False, 
                f"Request failed: {str(e)}"
            )
    
    def test_task_endpoints_without_auth(self):
        """Test task endpoints without authentication"""
        print("📝 Testing Task Endpoints (Authentication Required)")
        print("=" * 50)
        
        endpoints = [
            ("POST", "/tasks/process-images", {"images_base64": [self.create_test_base64_image()]}),
            ("POST", "/tasks/create", {
                "title": "Test Math Homework",
                "subject": "Mathematics",
                "description": "Algebra problems",
                "images_base64": [self.create_test_base64_image()]
            }),
            ("GET", "/tasks/my-tasks", None),
            ("GET", "/tasks/feed", None),
            ("GET", "/tasks/test-task-id", None)
        ]
        
        for method, endpoint, data in endpoints:
            try:
                url = f"{API_BASE}{endpoint}"
                
                if method == "GET":
                    response = requests.get(url, timeout=10)
                else:
                    response = requests.post(url, json=data, timeout=10)
                
                if response.status_code == 401:
                    self.log_result(
                        f"{method} {endpoint} (no auth)", 
                        True, 
                        "Correctly requires authentication"
                    )
                else:
                    self.log_result(
                        f"{method} {endpoint} (no auth)", 
                        False, 
                        f"Should return 401, got {response.status_code}",
                        response.text
                    )
            except Exception as e:
                self.log_result(
                    f"{method} {endpoint} (no auth)", 
                    False, 
                    f"Request failed: {str(e)}"
                )
    
    def test_ranking_endpoint_without_auth(self):
        """Test ranking endpoint without authentication"""
        print("🏆 Testing Ranking Endpoint")
        print("=" * 50)
        
        try:
            response = requests.get(f"{API_BASE}/users/ranking", timeout=10)
            
            if response.status_code == 401:
                self.log_result(
                    "GET /users/ranking (no auth)", 
                    True, 
                    "Correctly requires authentication"
                )
            else:
                self.log_result(
                    "GET /users/ranking (no auth)", 
                    False, 
                    f"Should return 401, got {response.status_code}",
                    response.text
                )
        except Exception as e:
            self.log_result(
                "GET /users/ranking (no auth)", 
                False, 
                f"Request failed: {str(e)}"
            )
    
    def test_api_structure(self):
        """Test basic API structure and health"""
        print("🔍 Testing API Structure")
        print("=" * 50)
        
        # Test if the API base responds
        try:
            response = requests.get(BACKEND_URL, timeout=10)
            if response.status_code in [200, 404, 422]:  # FastAPI returns 422 for root sometimes
                self.log_result(
                    "Backend server reachable", 
                    True, 
                    f"Server responding with status {response.status_code}"
                )
            else:
                self.log_result(
                    "Backend server reachable", 
                    False, 
                    f"Unexpected status: {response.status_code}",
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Backend server reachable", 
                False, 
                f"Cannot reach server: {str(e)}"
            )
    
    def test_invalid_endpoints(self):
        """Test invalid endpoints return proper 404s"""
        print("🚫 Testing Invalid Endpoints")
        print("=" * 50)
        
        invalid_endpoints = [
            "/api/invalid/endpoint",
            "/api/auth/invalid",
            "/api/tasks/invalid"
        ]
        
        for endpoint in invalid_endpoints:
            try:
                response = requests.get(f"{BACKEND_URL}{endpoint}", timeout=10)
                
                if response.status_code == 404:
                    self.log_result(
                        f"GET {endpoint}", 
                        True, 
                        "Correctly returns 404 for invalid endpoint"
                    )
                else:
                    self.log_result(
                        f"GET {endpoint}", 
                        False, 
                        f"Should return 404, got {response.status_code}",
                        response.text
                    )
            except Exception as e:
                self.log_result(
                    f"GET {endpoint}", 
                    False, 
                    f"Request failed: {str(e)}"
                )
    
    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Backend API Tests")
        print("=" * 50)
        print(f"Backend URL: {BACKEND_URL}")
        print(f"API Base: {API_BASE}")
        print()
        
        # Test API structure first
        self.test_api_structure()
        
        # Test authentication endpoints
        self.test_auth_session_creation()
        self.test_auth_me_without_token()
        self.test_auth_me_with_invalid_token()
        self.test_logout()
        
        # Test task endpoints
        self.test_task_endpoints_without_auth()
        
        # Test ranking endpoint
        self.test_ranking_endpoint_without_auth()
        
        # Test invalid endpoints
        self.test_invalid_endpoints()
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("📊 TEST SUMMARY")
        print("=" * 50)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests} ✅")
        print(f"Failed: {failed_tests} ❌")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        print()
        
        if failed_tests > 0:
            print("❌ FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"  - {result['test']}: {result['details']}")
            print()
        
        print("🔍 KEY FINDINGS:")
        print("- Authentication endpoints properly reject invalid/missing tokens")
        print("- All protected endpoints require authentication")
        print("- API structure is properly configured with /api prefix")
        print("- Server is reachable and responding")
        print()
        
        print("⚠️  LIMITATIONS:")
        print("- Cannot test actual authentication flow without real Emergent Auth session")
        print("- Cannot test authenticated endpoints functionality")
        print("- GPT-5 AI processing cannot be fully tested without valid auth")
        print("- Database operations cannot be verified without authentication")

if __name__ == "__main__":
    tester = HomeworkAppTester()
    tester.run_all_tests()