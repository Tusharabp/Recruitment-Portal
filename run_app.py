from app import app

if __name__ == '__main__':
    print("Starting AI Recruitment Portal...")
    print("Visit: http://localhost:5000")
    print("Features:")
    print("- Student registration with resume upload")
    print("- AI-powered ATS scoring (with smart fallback)")
    print("- Recruiter dashboard with candidate analytics")
    print("- Real-time skill extraction")
    
    app.run(debug=True, host='0.0.0.0', port=5000)