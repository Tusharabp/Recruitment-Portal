from app import OpenRouterAI
import os
from dotenv import load_dotenv

load_dotenv()

# Test the AI integration
ai = OpenRouterAI()

# Sample resume text
sample_resume = """
John Doe
Software Engineer

Experience:
- 3 years of Python development
- React and JavaScript frontend development
- Database management with SQL
- Team collaboration and project management

Skills:
- Python, JavaScript, React, SQL
- Git, Docker, AWS
- Problem solving and communication

Education:
Bachelor's in Computer Science
"""

print("Testing AI Analysis...")
result = ai.analyze_resume(sample_resume)
print(f"Result: {result}")

if result:
    print(f"ATS Score: {result.get('ats_score')}")
    print(f"Skills: {result.get('skills')}")
else:
    print("AI analysis failed")