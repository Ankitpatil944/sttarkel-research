"""Test script to verify Gemini API is working"""
import asyncio
import sys
import os

# Add the backend directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.gemini_service import get_gemini_service

async def test_gemini():
    """Test Gemini API connection"""
    try:
        print("Testing Gemini API connection...")
        print("-" * 50)
        
        # Initialize service
        service = get_gemini_service()
        print("[OK] Gemini service initialized")
        
        # Test simple text generation
        print("\nTesting text generation...")
        response = await service.generate_text("Say 'Hello' in one word only.")
        print(f"[OK] Gemini Response: {response}")
        
        # Test summarization
        print("\nTesting document summarization...")
        test_content = """
        Machine learning is a subset of artificial intelligence that enables computers 
        to learn and make decisions from data without being explicitly programmed. 
        It uses algorithms to identify patterns in data and make predictions or decisions.
        """
        summary = await service.summarize_document(test_content, max_length=50)
        print(f"[OK] Summary Generated: {summary}")
        
        print("\n" + "=" * 50)
        print("[SUCCESS] All Gemini API tests passed!")
        print("=" * 50)
        return True
        
    except ValueError as e:
        print(f"\n[ERROR] Configuration Error: {e}")
        print("[TIP] Make sure GEMINI_API_KEY is set in your .env file")
        return False
    except Exception as e:
        print(f"\n[ERROR] Gemini API Error: {e}")
        print("[TIP] Check your API key and internet connection")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_gemini())
    sys.exit(0 if result else 1)

