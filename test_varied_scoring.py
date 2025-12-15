from app import OpenRouterAI
import os
from dotenv import load_dotenv

load_dotenv()

ai = OpenRouterAI()

# Test different resume types
resumes = {
    "Senior Developer": """
John Smith - Senior Software Engineer
Email: john@email.com | Phone: 555-123-4567 | LinkedIn: linkedin.com/in/johnsmith

Experience:
Senior Software Engineer at TechCorp (5 years)
- Led a team of 8 developers on microservices architecture
- Developed Python APIs serving 1M+ requests daily
- Implemented Docker containerization reducing deployment time by 60%
- Managed AWS infrastructure with Kubernetes orchestration
- Achieved 99.9% uptime and reduced costs by $200k annually

Skills: Python, JavaScript, React, Node.js, AWS, Docker, Kubernetes, PostgreSQL, MongoDB
Education: Masters in Computer Science
""",
    
    "Mid-level Developer": """
Sarah Johnson - Software Developer
sarah.johnson@email.com | 555-987-6543

Experience:
Software Developer at StartupXYZ (2 years)
- Developed React frontend applications
- Created REST APIs using Python and Flask
- Worked with SQL databases and Git version control
- Collaborated with team of 4 developers

Skills: Python, JavaScript, React, SQL, Git, HTML, CSS
Education: Bachelor's in Computer Science
""",
    
    "Entry Level": """
Mike Chen - Recent Graduate
mike.chen@email.com

Education: Bachelor's in Information Technology (2024)

Projects:
- Built a web application using HTML, CSS, JavaScript
- Created a simple database project with SQL
- Completed online courses in Python programming

Skills: HTML, CSS, JavaScript, Python, SQL
""",
    
    "Experienced Manager": """
Lisa Rodriguez - Engineering Manager
lisa.rodriguez@company.com | 555-444-3333 | GitHub: github.com/lisarodriguez

Experience:
Engineering Manager at BigTech (7 years)
- Managed 15+ engineers across 3 teams
- Led digital transformation initiative increasing efficiency by 45%
- Implemented CI/CD pipelines reducing deployment time from 2 hours to 15 minutes
- Delivered $5M revenue-generating features
- Optimized system performance improving response time by 80%

Technical Skills: Python, Java, AWS, Docker, Kubernetes, Machine Learning, TensorFlow
Leadership: Team Management, Agile, Scrum, Strategic Planning
Education: MBA, Bachelor's in Computer Engineering
"""
}

print("Testing Varied ATS Scoring System:")
print("=" * 50)

for name, resume in resumes.items():
    result = ai.analyze_resume(resume)
    print(f"\n{name}:")
    print(f"  ATS Score: {result['ats_score']}")
    print(f"  Experience Level: {result['experience_level']}")
    print(f"  Skills: {', '.join(result['skills'][:4])}")
    print(f"  Suggestions: {result['suggestions'][0] if result['suggestions'] else 'None'}")