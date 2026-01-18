#!/usr/bin/env python3
"""
Test script for Gemini integration
"""

import requests
import os
import json

def test_gemini_analysis():
    """Test the Gemini provider with a simple analysis request"""
    
    # Check if we have a test file
    test_file = "data/TSLA-Q2-2025-Update.pdf"
    if not os.path.exists(test_file):
        print(f"Test file {test_file} not found")
        return False
    
    # Prepare the request
    url = "http://localhost:8000/ai/analyze"
    
    with open(test_file, 'rb') as f:
        files = {'file': f}
        data = {
            'query': 'Analyze this financial document for investment insights',
            'analysis_type': 'comprehensive',
            'provider': 'gemini',
            'model': 'gemini-1.5-pro'
        }
        
        print("Sending request to Gemini provider...")
        try:
            response = requests.post(url, files=files, data=data, timeout=60)
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Gemini analysis successful!")
                print(f"Analysis ID: {result.get('analysis_id')}")
                print(f"Provider: {result.get('provider')}")
                print(f"Model: {result.get('model')}")
                print(f"Result preview: {str(result.get('result', ''))[:200]}...")
                return True
            else:
                print(f"❌ Request failed with status {response.status_code}")
                print(f"Response: {response.text}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
            return False
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            return False

if __name__ == "__main__":
    print("Testing Gemini integration...")
    success = test_gemini_analysis()
    if success:
        print("\n🎉 Gemini integration test passed!")
    else:
        print("\n💥 Gemini integration test failed!")
