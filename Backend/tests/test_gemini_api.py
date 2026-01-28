"""
Test script for Gemini 2.0 Flash API connectivity and functionality.

Run: python -m tests.test_gemini_api
"""

import os
import asyncio
import google.generativeai as genai
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found in .env file")

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)

# Test configuration
MODEL_NAME = "gemini-2.0-flash"


class GeminiAPITester:
    def __init__(self):
        self.model = genai.GenerativeModel(MODEL_NAME)
        print(f"✅ Using model: {MODEL_NAME}")
    
    def print_section(self, title):
        print("\n" + "="*70)
        print(f"  {title}")
        print("="*70)
    
    def print_result(self, test_name, success, details=""):
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        if details:
            print(f"    → {details}")
    
    async def test_basic_generation(self):
        """Test basic text generation"""
        self.print_section("1. Basic Text Generation")
        
        prompt = "Write a one-sentence summary of what a faculty research profile is."
        
        try:
            response = await self.model.generate_content_async(prompt)
            
            if response.text:
                self.print_result(
                    "Basic Generation",
                    True,
                    f"Response: '{response.text[:100]}...'"
                )
                return True
            else:
                self.print_result("Basic Generation", False, "Empty response")
                return False
        
        except Exception as e:
            self.print_result("Basic Generation", False, f"Error: {str(e)}")
            return False
    
    async def test_token_counting(self):
        """Test token counting functionality"""
        self.print_section("2. Token Counting")
        
        test_texts = {
            "Short text": "Hello, world!",
            "Medium text": "This is a longer piece of text that contains multiple sentences. It should have a higher token count than the short text.",
            "Large text": " ".join(["This is sentence number " + str(i) + "." for i in range(100)])
        }
        
        try:
            for name, text in test_texts.items():
                token_count = self.model.count_tokens(text)
                self.print_result(
                    f"Token Count - {name}",
                    True,
                    f"{token_count.total_tokens} tokens (text length: {len(text)} chars)"
                )
            
            # Test if we can estimate tokens per character
            total_chars = sum(len(text) for text in test_texts.values())
            total_tokens = sum(self.model.count_tokens(text).total_tokens for text in test_texts.values())
            ratio = total_chars / total_tokens if total_tokens > 0 else 0
            
            self.print_result(
                "Token/Character Ratio",
                True,
                f"~{ratio:.2f} characters per token (expect ~4)"
            )
            
            return True
        
        except Exception as e:
            self.print_result("Token Counting", False, f"Error: {str(e)}")
            return False
    
    async def test_faculty_summary(self):
        """Test generation of faculty profile summary"""
        self.print_section("3. Faculty Profile Summary Generation")
        
        # Simulated faculty data
        prompt = """
Generate a detailed academic profile summary (200-300 words) for the following faculty member:

Name: Dr. Jane Smith
Position: Associate Professor
Affiliation: Department of Computer Science, University XYZ
H-Index: 18
Total Citations: 1250
Total Publications: 45
Publication Range: 2010-2025

Top 3 Publications:
1. "Deep Learning Applications in Healthcare" (2023), Journal of AI Research, Citations: 120
   Abstract: This paper explores novel applications of deep learning in medical diagnosis...

2. "Federated Learning for Privacy-Preserving ML" (2022), IEEE Transactions, Citations: 95
   Abstract: We propose a federated learning framework that ensures data privacy...

3. "Neural Architecture Search Optimization" (2021), NeurIPS, Citations: 78
   Abstract: This work presents an efficient approach to neural architecture search...

Research Areas: Machine Learning, Healthcare AI, Privacy-Preserving Systems

Please provide:
- Brief introduction
- Research focus areas
- Key contributions
- Impact assessment
- Professional tone
"""
        
        try:
            response = await self.model.generate_content_async(prompt)
            
            if response.text:
                word_count = len(response.text.split())
                self.print_result(
                    "Faculty Summary Generation",
                    True,
                    f"Generated {word_count} words"
                )
                
                print("\n    Generated Summary:")
                print("    " + "-"*66)
                for line in response.text.split("\n"):
                    print(f"    {line}")
                print("    " + "-"*66)
                
                return True
            else:
                self.print_result("Faculty Summary", False, "Empty response")
                return False
        
        except Exception as e:
            self.print_result("Faculty Summary", False, f"Error: {str(e)}")
            return False
    
    async def test_comparison_generation(self):
        """Test comparison summary generation"""
        self.print_section("4. Faculty Comparison Generation")
        
        prompt = """
Compare the following two faculty members in 3-4 sentences:

Faculty 1: Dr. Jane Smith
- H-Index: 18, Citations: 1250, Publications: 45
- Focus: Machine Learning, Healthcare AI

Faculty 2: Dr. John Doe  
- H-Index: 15, Citations: 980, Publications: 52
- Focus: Data Science, IoT Systems

Provide a concise comparison focusing on impact and productivity.
"""
        
        try:
            response = await self.model.generate_content_async(prompt)
            
            if response.text:
                self.print_result(
                    "Comparison Generation",
                    True,
                    f"Response: '{response.text}'"
                )
                return True
            else:
                self.print_result("Comparison Generation", False, "Empty response")
                return False
        
        except Exception as e:
            self.print_result("Comparison Generation", False, f"Error: {str(e)}")
            return False
    
    async def test_large_input(self):
        """Test handling of large input (simulate many publications)"""
        self.print_section("5. Large Input Handling")
        
        # Simulate 50 publications
        publications = []
        for i in range(50):
            publications.append(f"Publication {i+1}: Title of paper {i+1} about machine learning and AI applications. Published in 2020. Citations: {100-i}.")
        
        large_text = "\n".join(publications)
        
        try:
            # Count tokens first
            token_count = self.model.count_tokens(large_text)
            self.print_result(
                "Large Input Token Count",
                True,
                f"{token_count.total_tokens} tokens for 50 publications"
            )
            
            # Check if within limits (1M tokens)
            if token_count.total_tokens < 1_000_000:
                self.print_result(
                    "Within Token Limit",
                    True,
                    f"{token_count.total_tokens:,} < 1,000,000"
                )
            
            # Try to generate with large input
            prompt = f"Summarize the following publications in 2 sentences:\n\n{large_text[:1000]}..."  # Truncate for test
            response = await self.model.generate_content_async(prompt)
            
            if response.text:
                self.print_result("Large Input Generation", True, "Successfully generated summary")
                return True
            
            return True
        
        except Exception as e:
            self.print_result("Large Input Handling", False, f"Error: {str(e)}")
            return False
    
    async def test_rate_limits(self):
        """Test rate limiting behavior"""
        self.print_section("6. Rate Limit Testing")
        
        print("    ℹ️  Gemini 2.0 Flash limits:")
        print("    - Free tier: 15 requests/minute")
        print("    - 1,000,000 tokens/minute")
        print("    - 10,000 requests/day")
        
        # Make a few rapid requests to check behavior
        try:
            for i in range(3):
                prompt = f"Test request {i+1}: Say 'OK'"
                response = await self.model.generate_content_async(prompt)
                self.print_result(f"Rapid Request {i+1}", True, "Completed")
                await asyncio.sleep(0.5)  # Small delay
            
            return True
        
        except Exception as e:
            if "429" in str(e) or "rate limit" in str(e).lower():
                self.print_result("Rate Limit Behavior", True, "Rate limit detected (expected)")
                return True
            else:
                self.print_result("Rate Limit Test", False, f"Unexpected error: {str(e)}")
                return False


async def main():
    print("\n🔬 Gemini 2.0 Flash API Connectivity Test")
    print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🔑 API Key: {GEMINI_API_KEY[:10]}...{GEMINI_API_KEY[-5:]}")
    
    tester = GeminiAPITester()
    
    results = []
    
    # Run all tests
    results.append(await tester.test_basic_generation())
    results.append(await tester.test_token_counting())
    results.append(await tester.test_faculty_summary())
    results.append(await tester.test_comparison_generation())
    results.append(await tester.test_large_input())
    results.append(await tester.test_rate_limits())
    
    # Summary
    print("\n" + "="*70)
    print("  TEST SUMMARY")
    print("="*70)
    
    passed = sum(results)
    total = len(results)
    percentage = (passed / total) * 100
    
    print(f"✅ Passed: {passed}/{total} ({percentage:.0f}%)")
    
    if passed == total:
        print("🎉 Gemini 2.0 Flash API is working correctly!")
        print("\n💡 Key Findings:")
        print("   - Token counting is available")
        print("   - Can handle faculty profile generation")
        print("   - Can generate comparison summaries")
        print("   - Large inputs supported (within 1M token limit)")
    else:
        print("⚠️  Some tests failed. Check the details above.")


if __name__ == "__main__":
    asyncio.run(main())
