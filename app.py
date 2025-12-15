from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import requests
import json
from datetime import datetime
import PyPDF2
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Create upload directory
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'student' or 'recruiter'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    resume_path = db.Column(db.String(200))
    ats_score = db.Column(db.Float, default=0.0)
    skills = db.Column(db.Text)  # JSON string of skills
    user = db.relationship('User', backref=db.backref('student', uselist=False))

class Recruiter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    company_name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.String(100), nullable=False)
    required_skills = db.Column(db.Text)  # JSON string of required skills
    user = db.relationship('User', backref=db.backref('recruiter', uselist=False))

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, shortlisted, rejected
    applied_at = db.Column(db.DateTime, default=datetime.utcnow)
    student = db.relationship('Student', backref='applications')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# OpenRouter AI Integration
class OpenRouterAI:
    def __init__(self):
        self.api_key = os.getenv('OPENROUTER_API_KEY')
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = "meta-llama/llama-3.2-3b-instruct:free"  # Free model
    
    def analyze_resume(self, resume_text):
        # Improved prompt for accurate ATS scoring
        prompt = f"""Analyze this resume for ATS compatibility and professional quality. Consider:
- Technical skills relevance and depth
- Years of experience and seniority level
- Quantified achievements and impact
- Education and certifications
- Leadership and management experience

Resume: {resume_text[:1500]}

Provide scoring:
- Entry level (0-2 years): 45-70 points
- Mid level (2-5 years): 65-85 points  
- Senior level (5+ years): 80-95 points

Respond with:
ATS Score: [number between 45-95]
Skills: [skill1, skill2, skill3, skill4]"""
        
        try:
            print(f"Calling OpenRouter API with model: {self.model}")
            response = requests.post(
                self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost:5000",
                    "X-Title": "AI Recruitment Portal"
                },
                json={
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": 300,
                    "temperature": 0.3
                },
                timeout=30
            )
            
            print(f"API Response Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                content = result['choices'][0]['message']['content']
                print(f"AI Response: {content}")
                
                # Parse the AI response
                ats_score = 75  # Default
                skills = ["Communication", "Problem Solving"]  # Default
                
                lines = content.split('\n')
                for line in lines:
                    if 'ATS Score:' in line or 'Score:' in line:
                        try:
                            score_text = line.split(':')[1].strip()
                            ats_score = float(''.join(filter(str.isdigit, score_text)))
                            if ats_score > 100:
                                ats_score = 85
                        except:
                            pass
                    elif 'Skills:' in line:
                        try:
                            skills_text = line.split(':')[1].strip()
                            skills = [s.strip() for s in skills_text.split(',')][:6]
                        except:
                            pass
                
                # Determine experience level based on score
                if ats_score >= 85:
                    exp_level = "Senior"
                elif ats_score >= 70:
                    exp_level = "Mid"
                else:
                    exp_level = "Entry"
                
                # Generate suggestions based on score
                suggestions = []
                if ats_score < 70:
                    suggestions = ["Add more technical skills", "Include quantified achievements"]
                elif ats_score < 85:
                    suggestions = ["Enhance leadership experience", "Add more project details"]
                else:
                    suggestions = ["Excellent resume!", "Consider adding recent certifications"]
                
                return {
                    "ats_score": ats_score,
                    "skills": skills,
                    "experience_level": exp_level,
                    "suggestions": suggestions
                }
            else:
                print(f"API Error: {response.text}")
                # Return smart fallback based on resume content
                return self._analyze_resume_fallback(resume_text)
        except Exception as e:
            print(f"AI Analysis Error: {e}")
            # Return smart fallback based on resume content
            return self._analyze_resume_fallback(resume_text)
    
    def _analyze_resume_fallback(self, resume_text):
        """Fallback analysis when AI API is unavailable"""
        text_lower = resume_text.lower()
        words = text_lower.split()
        
        # Base score varies by resume length and structure
        base_score = 45 + min(len(words) // 20, 15)  # 45-60 based on length
        
        # Technical skills with different weights
        tech_skills = {
            'python': 8, 'javascript': 7, 'java': 7, 'react': 6, 'angular': 6,
            'sql': 5, 'aws': 8, 'docker': 6, 'kubernetes': 7, 'git': 4,
            'node': 6, 'mongodb': 5, 'postgresql': 5, 'html': 3, 'css': 3,
            'machine learning': 9, 'ai': 8, 'data science': 8, 'tensorflow': 7
        }
        
        found_skills = []
        tech_score = 0
        for skill, weight in tech_skills.items():
            if skill in text_lower:
                found_skills.append(skill.title().replace(' ', ' '))
                tech_score += weight
        
        # Experience analysis with more granular scoring
        exp_score = 0
        year_matches = []
        import re
        
        # Find years of experience
        year_patterns = [r'(\d+)\+?\s*years?', r'(\d+)\+?\s*yrs?']
        for pattern in year_patterns:
            matches = re.findall(pattern, text_lower)
            year_matches.extend([int(m) for m in matches])
        
        if year_matches:
            max_years = max(year_matches)
            exp_score = min(max_years * 3, 20)  # Max 20 points for experience
        elif any(word in text_lower for word in ['experience', 'worked', 'employed']):
            exp_score = 8
        
        # Education scoring
        edu_score = 0
        education_terms = {
            'phd': 15, 'doctorate': 15, 'masters': 12, 'mba': 12,
            'bachelor': 8, 'degree': 6, 'diploma': 4, 'certificate': 3
        }
        for term, points in education_terms.items():
            if term in text_lower:
                edu_score = max(edu_score, points)
                break
        
        # Professional achievements
        achievement_terms = {
            'managed': 3, 'led': 4, 'developed': 2, 'implemented': 2,
            'designed': 3, 'created': 2, 'optimized': 4, 'improved': 3,
            'increased': 4, 'reduced': 4, 'achieved': 3, 'delivered': 2
        }
        
        achievement_score = 0
        found_achievements = []
        for term, points in achievement_terms.items():
            if term in text_lower:
                achievement_score += points
                found_achievements.append(term)
        achievement_score = min(achievement_score, 15)
        
        # Quantified results (numbers/percentages)
        numbers = re.findall(r'\d+%|\$\d+|\d+k|\d+m', text_lower)
        quantified_score = min(len(numbers) * 2, 8)
        
        # Contact info completeness
        contact_score = 0
        if '@' in text_lower: contact_score += 2  # Email
        if re.search(r'\d{3}[-.]?\d{3}[-.]?\d{4}', resume_text): contact_score += 2  # Phone
        if 'linkedin' in text_lower: contact_score += 2
        if 'github' in text_lower: contact_score += 2
        
        # Calculate final score
        final_score = base_score + tech_score + exp_score + edu_score + achievement_score + quantified_score + contact_score
        final_score = min(final_score, 98)  # Cap at 98
        final_score = max(final_score, 35)  # Minimum 35
        
        # Determine experience level
        if final_score >= 85:
            exp_level = "Senior"
        elif final_score >= 70:
            exp_level = "Mid"
        else:
            exp_level = "Entry"
        
        # Build skills list
        skills = ['Communication']
        if found_skills:
            skills.extend(found_skills[:4])
        else:
            skills.extend(['Problem Solving', 'Teamwork'])
        
        # Add soft skills based on achievements
        if 'led' in found_achievements or 'managed' in found_achievements:
            skills.append('Leadership')
        if len(found_achievements) > 3:
            skills.append('Project Management')
        
        return {
            "ats_score": round(final_score, 1),
            "skills": skills[:6],
            "experience_level": exp_level,
            "suggestions": self._get_suggestions(final_score, found_skills, quantified_score)
        }
    
    def _get_suggestions(self, score, tech_skills, quantified_score):
        suggestions = []
        
        if score < 60:
            suggestions.extend(["Add more technical skills", "Include work experience details"])
        if len(tech_skills) < 3:
            suggestions.append("List more relevant technical skills")
        if quantified_score < 4:
            suggestions.append("Add quantified achievements (numbers, percentages)")
        if score < 80:
            suggestions.append("Include more professional accomplishments")
        
        return suggestions[:3] if suggestions else ["Great resume! Consider adding recent projects"]

ai_analyzer = OpenRouterAI()

# Custom template filter for JSON
@app.template_filter('from_json')
def from_json_filter(value):
    try:
        return json.loads(value) if value else []
    except:
        return []

def extract_text_from_pdf(file_path):
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text()
            return text
    except Exception as e:
        print(f"PDF extraction error: {e}")
        return ""

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.form
        role = data.get('role')
        
        # Check if user exists
        if User.query.filter_by(email=data['email']).first():
            flash('Email already registered')
            return redirect(url_for('register'))
        
        # Create user
        user = User(
            email=data['email'],
            password_hash=generate_password_hash(data['password']),
            role=role
        )
        db.session.add(user)
        db.session.commit()
        
        if role == 'student':
            return redirect(url_for('student_profile', user_id=user.id))
        else:
            return redirect(url_for('recruiter_profile', user_id=user.id))
    
    return render_template('register.html')

@app.route('/student_profile/<int:user_id>', methods=['GET', 'POST'])
def student_profile(user_id):
    if request.method == 'POST':
        data = request.form
        file = request.files.get('resume')
        
        resume_path = None
        if file and file.filename:
            filename = secure_filename(file.filename)
            resume_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(resume_path)
        
        student = Student(
            user_id=user_id,
            name=data['name'],
            phone=data['phone'],
            address=data['address'],
            resume_path=resume_path
        )
        
        # AI Analysis
        if resume_path:
            resume_text = extract_text_from_pdf(resume_path)
            print(f"Extracted resume text length: {len(resume_text)}")
            if resume_text.strip():
                ai_result = ai_analyzer.analyze_resume(resume_text)
                print(f"AI Result: {ai_result}")
                if ai_result:
                    student.ats_score = ai_result.get('ats_score', 75)
                    student.skills = json.dumps(ai_result.get('skills', []))
                else:
                    # Fallback if AI fails
                    student.ats_score = 70
                    student.skills = json.dumps(["Communication", "Problem Solving"])
            else:
                print("No text extracted from PDF")
                student.ats_score = 65
                student.skills = json.dumps(["Basic Skills"])
        else:
            # No resume uploaded
            student.ats_score = 50
            student.skills = json.dumps(["No Resume"])
        
        db.session.add(student)
        db.session.commit()
        
        # Auto login
        user = User.query.get(user_id)
        login_user(user)
        
        return redirect(url_for('student_dashboard'))
    
    return render_template('student_profile.html')

@app.route('/recruiter_profile/<int:user_id>', methods=['GET', 'POST'])
def recruiter_profile(user_id):
    if request.method == 'POST':
        data = request.form
        skills_input = data.get('skills', 'Python, JavaScript, React, SQL, Communication')
        skills_list = [skill.strip() for skill in skills_input.split(',') if skill.strip()]
        
        recruiter = Recruiter(
            user_id=user_id,
            company_name=data['company_name'],
            position=data['position'],
            required_skills=json.dumps(skills_list)
        )
        db.session.add(recruiter)
        db.session.commit()
        
        # Auto login
        user = User.query.get(user_id)
        login_user(user)
        
        return redirect(url_for('recruiter_dashboard'))
    
    return render_template('recruiter_profile.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            if user.role == 'student':
                return redirect(url_for('student_dashboard'))
            else:
                return redirect(url_for('recruiter_dashboard'))
        else:
            flash('Invalid credentials')
    
    return render_template('login.html')

@app.route('/student_dashboard')
@login_required
def student_dashboard():
    if current_user.role != 'student':
        return redirect(url_for('index'))
    
    student = Student.query.filter_by(user_id=current_user.id).first()
    return render_template('student_dashboard.html', student=student)

@app.route('/recruiter_dashboard')
@login_required
def recruiter_dashboard():
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))
    
    # Ensure recruiter has required_skills field
    recruiter = Recruiter.query.filter_by(user_id=current_user.id).first()
    if recruiter and not recruiter.required_skills:
        recruiter.required_skills = json.dumps(["Python", "JavaScript", "React", "SQL", "Communication"])
        db.session.commit()
    
    students = Student.query.all()
    return render_template('recruiter_dashboard.html', students=students)

@app.route('/reupload_resume', methods=['POST'])
@login_required
def reupload_resume():
    if current_user.role != 'student':
        return redirect(url_for('index'))
    
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash('Student profile not found')
        return redirect(url_for('student_dashboard'))
    
    file = request.files.get('resume')
    if file and file.filename:
        filename = secure_filename(file.filename)
        resume_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(resume_path)
        
        # Update resume path
        student.resume_path = resume_path
        
        # Re-analyze with AI
        resume_text = extract_text_from_pdf(resume_path)
        if resume_text.strip():
            ai_result = ai_analyzer.analyze_resume(resume_text)
            if ai_result:
                student.ats_score = ai_result.get('ats_score', 75)
                student.skills = json.dumps(ai_result.get('skills', []))
            else:
                student.ats_score = 70
                student.skills = json.dumps(["Communication", "Problem Solving"])
        
        db.session.commit()
        flash('Resume updated and re-analyzed successfully!')
    else:
        flash('Please select a valid PDF file')
    
    return redirect(url_for('student_dashboard'))

@app.route('/update_required_skills', methods=['POST'])
@login_required
def update_required_skills():
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))
    
    recruiter = Recruiter.query.filter_by(user_id=current_user.id).first()
    if not recruiter:
        flash('Recruiter profile not found')
        return redirect(url_for('recruiter_dashboard'))
    
    skills_input = request.form.get('required_skills', 'Python, JavaScript, React, SQL, Communication')
    skills_list = [skill.strip() for skill in skills_input.split(',') if skill.strip()]
    recruiter.required_skills = json.dumps(skills_list)
    
    db.session.commit()
    flash('Required skills updated successfully!')
    return redirect(url_for('recruiter_dashboard'))

@app.route('/shortlist_candidate', methods=['POST'])
@login_required
def shortlist_candidate():
    if current_user.role != 'recruiter':
        return jsonify({'success': False, 'message': 'Unauthorized'})
    
    data = request.get_json()
    student_id = data.get('student_id')
    
    # Check if application already exists
    existing = Application.query.filter_by(student_id=student_id).first()
    if existing:
        existing.status = 'shortlisted'
    else:
        application = Application(student_id=student_id, status='shortlisted')
        db.session.add(application)
    
    db.session.commit()
    return jsonify({'success': True, 'message': 'Candidate shortlisted'})

@app.route('/reject_candidate', methods=['POST'])
@login_required
def reject_candidate():
    if current_user.role != 'recruiter':
        return jsonify({'success': False, 'message': 'Unauthorized'})
    
    data = request.get_json()
    student_id = data.get('student_id')
    
    # Check if application already exists
    existing = Application.query.filter_by(student_id=student_id).first()
    if existing:
        existing.status = 'rejected'
    else:
        application = Application(student_id=student_id, status='rejected')
        db.session.add(application)
    
    db.session.commit()
    return jsonify({'success': True, 'message': 'Candidate rejected'})

@app.route('/view_student/<int:student_id>')
@login_required
def view_student(student_id):
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))
    
    student = Student.query.get_or_404(student_id)
    return render_template('view_student.html', student=student)

@app.route('/get_resume_content/<int:student_id>')
@login_required
def get_resume_content(student_id):
    if current_user.role != 'recruiter':
        return jsonify({'success': False, 'message': 'Unauthorized'})
    
    student = Student.query.get_or_404(student_id)
    if not student.resume_path or not os.path.exists(student.resume_path):
        return jsonify({'success': False, 'message': 'Resume file not found'})
    
    try:
        # Extract text from PDF
        resume_text = extract_text_from_pdf(student.resume_path)
        if resume_text.strip():
            return jsonify({
                'success': True, 
                'content': resume_text,
                'content_type': 'text'
            })
        else:
            return jsonify({
                'success': True,
                'content': 'PDF content could not be extracted for preview.',
                'content_type': 'pdf'
            })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error reading resume: {str(e)}'})

@app.route('/download_resume/<int:student_id>')
@login_required
def download_resume(student_id):
    if current_user.role != 'recruiter':
        return redirect(url_for('index'))
    
    student = Student.query.get_or_404(student_id)
    if not student.resume_path or not os.path.exists(student.resume_path):
        flash('Resume file not found')
        return redirect(url_for('view_student', student_id=student_id))
    
    from flask import send_file
    filename = f"{student.name.replace(' ', '_')}_Resume.pdf"
    return send_file(student.resume_path, as_attachment=True, download_name=filename)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)