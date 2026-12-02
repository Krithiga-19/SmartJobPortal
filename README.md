# Smart Job Portal with Skill Gap Analysis

## Project status
Core web application implemented. Intelligent features enhanced for the academic prototype:
- Candidate/recruiter/admin authentication and role-based access
- Resume upload for PDF/DOCX
- Resume text extraction
- More tolerant NLP-style skill extraction using aliases
- Candidate skill profile
- Job skill requirements
- Skill-gap analysis
- Match score and ranked job recommendations
- Learning recommendations from missing skills
- Recruiter job management
- Candidate applications and recruiter status updates
- Admin dashboard
- Improved resume filename handling
- `/health` endpoint for basic deployment/database testing

## Technology
- Python 3.10+
- Flask
- MySQL
- mysql-connector-python
- pypdf
- python-docx
- HTML/CSS/JavaScript

## Windows setup

Open Command Prompt in the project folder:

```cmd
cd SmartJobPortal
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Database

1. Start the MySQL80 service.
2. Open MySQL Workbench.
3. Open `database.sql`.
4. Execute the complete script.
5. Check `config.py` and set the MySQL username/password for your computer.

## Run

```cmd
venv\Scripts\activate
python app.py
```

Open:

http://127.0.0.1:5000

## Important demo flow

Candidate:
Registration → Login → Profile → Upload Resume → Resume Analysis →
Recommended Jobs → Job Details → Skill Gap → Learning Recommendations →
Apply → Application Tracking

Recruiter:
Registration → Login → Profile → Post Job → Manage Jobs →
View Applications → Update Application Status

Admin:
Login → Dashboard → Users / Jobs

## Notes
- Register a new account for testing so the password is generated securely by Flask/Werkzeug.
- The database seed data is for academic demonstration.
- Final testing and deployment should be completed after local validation.
