import requests
import sys
import json
from datetime import datetime
import time

class RaythonAPITester:
    def __init__(self, base_url="https://python-ide-clone.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.created_file_ids = []

    def run_test(self, name, method, endpoint, expected_status, data=None, timeout=30):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}" if endpoint else f"{self.api_url}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=timeout)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=timeout)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API Endpoint", "GET", "", 200)

    def test_languages_endpoint(self):
        """Test languages endpoint"""
        success, response = self.run_test("Languages Endpoint", "GET", "languages", 200)
        if success:
            # Verify expected languages are present
            human_langs = response.get('human_languages', [])
            prog_langs = response.get('programming_languages', [])
            
            if 'ar' in human_langs and 'python' in prog_langs:
                print("   ✅ Arabic and Python languages found")
            else:
                print("   ⚠️ Missing expected languages")
                
        return success

    def test_file_crud_operations(self):
        """Test complete file CRUD operations"""
        print("\n📁 Testing File CRUD Operations...")
        
        # 1. Create a file
        file_data = {
            "name": f"test_file_{int(time.time())}.py",
            "content": "print('Hello from Raython+')",
            "language": "python"
        }
        
        success, response = self.run_test("Create File", "POST", "files", 201, file_data)
        if not success:
            return False
            
        file_id = response.get('id')
        if file_id:
            self.created_file_ids.append(file_id)
            print(f"   Created file with ID: {file_id}")
        
        # 2. Get all files
        success, files_response = self.run_test("Get All Files", "GET", "files", 200)
        if not success:
            return False
            
        # 3. Get specific file
        if file_id:
            success, file_response = self.run_test("Get Specific File", "GET", f"files/{file_id}", 200)
            if not success:
                return False
        
        # 4. Update file
        if file_id:
            update_data = {
                "content": "print('Updated content from Raython+')"
            }
            success, update_response = self.run_test("Update File", "PUT", f"files/{file_id}", 200, update_data)
            if not success:
                return False
        
        return True

    def test_translation_endpoint(self):
        """Test translation functionality"""
        print("\n🔄 Testing Translation Endpoint...")
        
        # Test human to code translation
        translation_data = {
            "text": "اكتب برنامج يطبع مرحبا بالعالم",
            "source_language": "human",
            "target_language": "python",
            "human_language": "ar"
        }
        
        success, response = self.run_test("Human to Code Translation", "POST", "translate", 200, translation_data, timeout=60)
        if success and response.get('translated_text'):
            print("   ✅ Translation successful")
            generated_code = response['translated_text']
            
            # Test code to human translation
            reverse_translation_data = {
                "text": generated_code,
                "source_language": "python",
                "target_language": "human",
                "human_language": "ar"
            }
            
            success2, response2 = self.run_test("Code to Human Translation", "POST", "translate", 200, reverse_translation_data, timeout=60)
            return success and success2
        
        return success

    def test_code_execution(self):
        """Test code execution endpoint"""
        print("\n▶️ Testing Code Execution...")
        
        # Test valid Python code
        execution_data = {
            "code": "print('Hello from Raython+ execution!')\nresult = 2 + 2\nprint(f'2 + 2 = {result}')",
            "language": "python"
        }
        
        success, response = self.run_test("Execute Valid Code", "POST", "execute", 200, execution_data, timeout=15)
        if success:
            if response.get('success'):
                print("   ✅ Code executed successfully")
                print(f"   Output: {response.get('output', 'No output')}")
            else:
                print(f"   ⚠️ Code execution failed: {response.get('error', 'Unknown error')}")
        
        # Test dangerous code (should be blocked)
        dangerous_code = {
            "code": "import os\nos.system('ls')",
            "language": "python"
        }
        
        success2, response2 = self.run_test("Execute Dangerous Code", "POST", "execute", 200, dangerous_code)
        if success2 and not response2.get('success'):
            print("   ✅ Dangerous code properly blocked")
        
        return success

    def test_syntax_validation(self):
        """Test syntax validation endpoint"""
        print("\n✅ Testing Syntax Validation...")
        
        # Test valid syntax
        valid_code = {
            "code": "print('Hello World')",
            "language": "python"
        }
        
        success, response = self.run_test("Validate Valid Syntax", "POST", "validate", 200, valid_code)
        if success and response.get('valid'):
            print("   ✅ Valid syntax correctly identified")
        
        # Test invalid syntax
        invalid_code = {
            "code": "print('Hello World'",  # Missing closing quote
            "language": "python"
        }
        
        success2, response2 = self.run_test("Validate Invalid Syntax", "POST", "validate", 200, invalid_code)
        if success2 and not response2.get('valid'):
            print("   ✅ Invalid syntax correctly identified")
        
        return success and success2

    def test_file_merge(self):
        """Test file merge functionality"""
        print("\n🔗 Testing File Merge...")
        
        if len(self.created_file_ids) < 1:
            # Create test files for merging
            for i in range(2):
                file_data = {
                    "name": f"merge_test_{i}_{int(time.time())}.py",
                    "content": f"# File {i+1}\nprint('Content from file {i+1}')",
                    "language": "python"
                }
                success, response = self.run_test(f"Create Merge Test File {i+1}", "POST", "files", 201, file_data)
                if success and response.get('id'):
                    self.created_file_ids.append(response['id'])
        
        if len(self.created_file_ids) >= 2:
            merge_data = {
                "file_ids": self.created_file_ids[:2],
                "output_filename": f"merged_file_{int(time.time())}.py"
            }
            
            success, response = self.run_test("Merge Files", "POST", "files/merge", 200, merge_data)
            if success and response.get('id'):
                self.created_file_ids.append(response['id'])
                print("   ✅ Files merged successfully")
            return success
        else:
            print("   ⚠️ Not enough files to test merge functionality")
            return False

    def test_settings_endpoint(self):
        """Test settings endpoint"""
        success, response = self.run_test("Settings Endpoint", "GET", "settings", 200)
        if success:
            # Check for expected settings structure
            if 'supported_languages' in response and 'team_info' in response:
                print("   ✅ Settings structure is correct")
                team_info = response.get('team_info', {})
                instagram_link = team_info.get('instagram')
                if instagram_link == "https://www.instagram.com/thunderclaw40?igsh=NDV5cWoybWdtOWY5":
                    print("   ✅ Instagram team link is correct")
                else:
                    print(f"   ⚠️ Instagram link mismatch: {instagram_link}")
            else:
                print("   ⚠️ Settings structure incomplete")
        return success

    def cleanup_test_files(self):
        """Clean up created test files"""
        print("\n🧹 Cleaning up test files...")
        for file_id in self.created_file_ids:
            try:
                success, _ = self.run_test(f"Delete File {file_id}", "DELETE", f"files/{file_id}", 200)
                if success:
                    print(f"   ✅ Deleted file {file_id}")
            except Exception as e:
                print(f"   ⚠️ Failed to delete file {file_id}: {e}")

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting Raython+ API Tests...")
        print(f"Testing against: {self.base_url}")
        
        # Run all tests
        tests = [
            self.test_root_endpoint,
            self.test_languages_endpoint,
            self.test_file_crud_operations,
            self.test_translation_endpoint,
            self.test_code_execution,
            self.test_syntax_validation,
            self.test_file_merge,
            self.test_settings_endpoint
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                print(f"❌ Test failed with exception: {e}")
        
        # Cleanup
        self.cleanup_test_files()
        
        # Print results
        print(f"\n📊 Test Results:")
        print(f"   Tests run: {self.tests_run}")
        print(f"   Tests passed: {self.tests_passed}")
        print(f"   Success rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        return self.tests_passed == self.tests_run

def main():
    tester = RaythonAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())