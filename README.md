# AI-Based Recruitment Portal

An intelligent recruitment platform with AI-powered resume analysis and candidate matching.

## Features

### For Students:
- Resume upload with AI analysis
- ATS score calculation (0-100)
- Skill extraction and assessment
- Profile dashboard with recommendations
- Application status tracking

### For Recruiters:
- AI-recommended candidates (ATS 70+)
- Candidate dashboard with filtering
- Analytics and charts
- Recruitment history
- Bulk candidate management

## Tech Stack

- **Backend**: Flask, SQLAlchemy, SQLite
- **Frontend**: HTML, CSS, Bootstrap 5, Chart.js
- **AI**: OpenRouter API (Free models)
- **Authentication**: Flask-Login
- **File Processing**: PyPDF2

## Setup Instructions

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Environment Setup**:
   - Your OpenRouter API key is already configured in `.env`
   - Uses free model: `meta-llama/llama-3.2-3b-instruct:free`

3. **Run Application**:
   ```bash
   python app.py
   ```

4. **Access Application**:
   - Open browser to `http://localhost:5000`
   - Register as Student or Recruiter
   - Upload resume for AI analysis

## AI Features

- **ATS Scoring**: Analyzes resume against industry standards
- **Skill Extraction**: Identifies technical and soft skills
- **Smart Recommendations**: Suggests profile improvements
- **Candidate Matching**: AI-powered recruiter recommendations

## Database Schema

- **Users**: Authentication and role management
- **Students**: Profile data and resume information
- **Recruiters**: Company and position details
- **Applications**: Tracking application status

## Free AI Model

Uses OpenRouter's free tier with `meta-llama/llama-3.2-3b-instruct:free` model for:
- Resume text analysis
- Skill extraction
- ATS score calculation
- Improvement suggestions

## Next Steps

1. Test the basic functionality
2. Add more AI features (job matching, interview prep)
3. Implement advanced filtering
4. Add email notifications
5. Deploy to cloud platform