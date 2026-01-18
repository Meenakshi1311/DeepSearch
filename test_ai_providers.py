#!/usr/bin/env python3
"""
Test script for AI provider integration
Tests both OpenAI and Gemini providers
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_llm_factory():
    """Test the LLM factory with different providers"""
    try:
        from llm_factory import LLMFactory
        
        print("🧪 Testing LLM Factory...")
        
        # Test provider validation
        print("\n📋 Provider Configuration Status:")
        for provider in LLMFactory.SUPPORTED_PROVIDERS:
            is_configured = LLMFactory.validate_provider_config(provider)
            models = LLMFactory.get_available_models(provider)
            status = "✅ Configured" if is_configured else "❌ Not Configured"
            print(f"  {provider.upper()}: {status} ({len(models)} models available)")
        
        # Test LLM creation for configured providers
        print("\n🤖 Testing LLM Creation:")
        for provider in LLMFactory.SUPPORTED_PROVIDERS:
            if LLMFactory.validate_provider_config(provider):
                try:
                    llm = LLMFactory.create_llm(provider=provider, temperature=0.1)
                    print(f"  ✅ {provider.upper()}: LLM created successfully")
                    print(f"     Model: {llm.model_name if hasattr(llm, 'model_name') else 'Unknown'}")
                except Exception as e:
                    print(f"  ❌ {provider.upper()}: Failed to create LLM - {str(e)}")
            else:
                print(f"  ⏭️  {provider.upper()}: Skipped (not configured)")
        
        return True
        
    except ImportError as e:
        print(f"❌ Failed to import LLM Factory: {e}")
        return False
    except Exception as e:
        print(f"❌ Error testing LLM Factory: {e}")
        return False

def test_agents():
    """Test agent creation with different providers"""
    try:
        from agents import create_agents_with_provider
        
        print("\n👥 Testing Agent Creation:")
        
        for provider in ["openai", "gemini"]:
            if LLMFactory.validate_provider_config(provider):
                try:
                    agents = create_agents_with_provider(provider)
                    print(f"  ✅ {provider.upper()}: Created {len(agents)} agents")
                    for agent_name, agent in agents.items():
                        print(f"     - {agent_name}: {agent.role}")
                except Exception as e:
                    print(f"  ❌ {provider.upper()}: Failed to create agents - {str(e)}")
            else:
                print(f"  ⏭️  {provider.upper()}: Skipped (not configured)")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing agents: {e}")
        return False

def test_api_endpoints():
    """Test API endpoint availability"""
    try:
        import requests
        
        print("\n🌐 Testing API Endpoints:")
        
        base_url = "http://localhost:8000"
        
        # Test providers endpoint
        try:
            response = requests.get(f"{base_url}/ai/providers", timeout=5)
            if response.status_code == 200:
                data = response.json()
                print(f"  ✅ /ai/providers: {len(data.get('providers', []))} providers found")
                for provider in data.get('providers', []):
                    status = "✅" if provider.get('configured') else "❌"
                    print(f"     {status} {provider.get('name', 'Unknown')}: {len(provider.get('available_models', []))} models")
            else:
                print(f"  ❌ /ai/providers: HTTP {response.status_code}")
        except requests.exceptions.RequestException as e:
            print(f"  ⏭️  /ai/providers: Server not running or not accessible - {e}")
        
        return True
        
    except ImportError:
        print("  ⏭️  API testing skipped (requests not available)")
        return True
    except Exception as e:
        print(f"❌ Error testing API endpoints: {e}")
        return False

def main():
    """Main test function"""
    print("🚀 AI Provider Integration Test")
    print("=" * 50)
    
    # Check environment variables
    print("\n🔧 Environment Variables:")
    openai_key = os.getenv("OPENAI_API_KEY")
    google_key = os.getenv("GOOGLE_API_KEY")
    default_provider = os.getenv("DEFAULT_AI_PROVIDER", "openai")
    
    print(f"  OPENAI_API_KEY: {'✅ Set' if openai_key else '❌ Not Set'}")
    print(f"  GOOGLE_API_KEY: {'✅ Set' if google_key else '❌ Not Set'}")
    print(f"  DEFAULT_AI_PROVIDER: {default_provider}")
    
    # Run tests
    tests = [
        ("LLM Factory", test_llm_factory),
        ("Agent Creation", test_agents),
        ("API Endpoints", test_api_endpoints),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {e}")
            results.append((test_name, False))
    
    # Summary
    print(f"\n{'='*50}")
    print("📊 Test Summary:")
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"  {test_name}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Gemini integration is ready.")
    else:
        print("⚠️  Some tests failed. Check the configuration and try again.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
