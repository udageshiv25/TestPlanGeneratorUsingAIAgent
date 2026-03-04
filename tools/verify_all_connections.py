#!/usr/bin/env python3
"""
All-in-One Connection Test Runner
Purpose: Test all external service connections (JIRA, Azure OpenAI)
Layer: Tools (Layer 3)
"""

import sys
from test_jira_connection import test_jira_connection
from test_azure_connection import test_azure_connection
# Future providers (commented for now):
# from test_groq_connection import test_groq_connection
# from test_ollama_connection import test_ollama_connection


def main():
    """Run all connection tests and report results."""
    print("\n" + "=" * 60)
    print("PHASE 2: LINK - Connection Verification")
    print("=" * 60 + "\n")
    
    results = {}
    
    # Test 1: JIRA
    print("1️⃣  Testing JIRA API Connection...")
    print("-" * 60)
    jira_result = test_jira_connection()
    results['jira'] = jira_result
    
    if jira_result['success']:
        print(f"✅ JIRA: {jira_result['details']['display_name']}")
    else:
        print(f"❌ JIRA: {jira_result['error']}")
    
    print()Azure OpenAI (Primary LLM)
    print("2️⃣  Testing Azure OpenAI API Connection...")
    print("-" * 60)
    azure_result = test_azure_connection()
    results['azure_openai'] = azure_result
    
    if azure_result['success']:
        print(f"✅ Azure OpenAI: {azure_result['details']['deployment']}")
    else:
        print(f"❌ Azure OpenAI: {azure_result['error']}")
    
    print()
    
    # Future providers (commented for now):
    # # Test 3: Groq
    # print("3️⃣  Testing Groq API Connection...")
    # print("-" * 60)
    # groq_result = test_groq_connection()
    # results['groq'] = groq_result
    # 
    # if groq_result['success']:
    #     print(f"✅ Groq: {groq_result['details']['model']}")
    # else:
    #     print(f"❌ Groq: {groq_result['error']}")
    # 
    # print()
    # 
    # # Test 4: Ollama
    # print("4️⃣  Testing Ollama API Connection...")
    # print("-" * 60)
    # ollama_result = test_ollama_connection()
    # results['ollama'] = ollama_result
    # 
    # if ollama_result['success']:
    #     print(f"✅ Ollama: {ollama_result['details']['active_model']}")
    # else:
    #     print(f"❌ Ollama: {ollama_result['error']}")
    # 
    #     print(f"❌ Ollama: {ollama_result['error']}")
    
    print()
    
    # Summary
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for razure_openai']['success']:
            print("  - Configure Azure OpenAI credentials in .env")
            print("  - Verify AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY")
            print("  - Confirm deployment name matches Azure portal")
        # Future providers:
        # if not results.get('groq', {}).get('success', True):
        #     print("  - Add GROQ_API_KEY to .env")
        # if not results.get('ollama', {}).get('success', True):
        #nt(f"\nPassed: {passed}/{total}")
    print(f"Failed: {total - passed}/{total}")
    
    if passed == total:
        print("\n🎉 All connections verified! Ready for Phase 3: Architect")
        return 0
    else:
        print("\n⚠️  Some connections failed. Fix errors before proceeding.")
        print("\nNext steps:")
        if not results['jira']['success']:
            print("  - Configure JIRA credentials in .env")
        if not results['groq']['success']:
            print("  - Add GROQ_API_KEY to .env")
        if not results['ollama']['success']:
            print("  - Install Ollama and pull required model")
        return 1


if __name__ == '__main__':
    sys.exit(main())
