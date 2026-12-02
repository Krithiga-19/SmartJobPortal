
-- =====================================================
-- SMART JOB PORTAL
-- Database sample data and table definitions
-- Demo data for academic project
-- =====================================================

CREATE TABLE applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    candidate_id INT NOT NULL,
    job_id INT NOT NULL,
    status ENUM(
        'Applied',
        'Under Review',
        'Shortlisted',
        'Rejected',
        'Selected'
    ) DEFAULT 'Applied',
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_application (candidate_id, job_id),
    FOREIGN KEY (candidate_id)
        REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (job_id)
        REFERENCES jobs(id) ON DELETE CASCADE
);

CREATE TABLE learning_resources (
    id INT AUTO_INCREMENT PRIMARY KEY,
    skill_name VARCHAR(100) NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    resource_url VARCHAR(500)
);

-- =====================================================
-- DEMO USERS
-- Passwords are demonstration-only credentials.
-- Hashes use Werkzeug-compatible PBKDF2-SHA256 format.
-- =====================================================

INSERT INTO users (name, email, password, role) VALUES
(
    'Demo Candidate',
    'candidate@example.com',
    'pbkdf2:sha256:600000$demoCandidate2026$029a998fb06196ca3879fc3d5245f2701328aac76912ca991ac593dad4f674aa',
    'candidate'
),
(
    'Demo Recruiter',
    'recruiter@example.com',
    'pbkdf2:sha256:600000$demoRecruiter2026$b96c5c56cae0c82c28340f26e95e7a7a93bab63cdf4bb54c963653debb70f964',
    'recruiter'
),
(
    'System Administrator',
    'admin@example.com',
    'pbkdf2:sha256:600000$demoAdmin2026$61ad92baf7dff356e4cb5d1833389fab3eb83cbabb460a22ae568384d5f0ba5a',
    'admin'
);

-- Demo account passwords:
-- Candidate: DemoCandidate123!
-- Recruiter: DemoRecruiter123!
-- Admin: DemoAdmin123!

-- =====================================================
-- DEMO PROFILES
-- =====================================================

INSERT INTO candidate_profiles (user_id)
VALUES (1);

INSERT INTO recruiter_profiles
(user_id, company_name, phone, company_description, website)
VALUES
(
    2,
    'TechNova Solutions',
    '0000000000',
    'Fictional software company for academic demonstration.',
    'https://example.com'
);

-- =====================================================
-- SKILLS
-- =====================================================

INSERT INTO skills (name) VALUES
('Python'),
('Java'),
('C'),
('C++'),
('JavaScript'),
('HTML'),
('CSS'),
('Flask'),
('Django'),
('React'),
('Node.js'),
('MySQL'),
('SQL'),
('MongoDB'),
('Git'),
('GitHub'),
('Linux'),
('AWS'),
('Docker'),
('Machine Learning'),
('Deep Learning'),
('Data Science'),
('Pandas'),
('NumPy'),
('TensorFlow'),
('Communication'),
('Problem Solving'),
('Leadership'),
('Excel'),
('Power BI');

-- =====================================================
-- LEARNING RESOURCES
-- =====================================================

INSERT INTO learning_resources
(skill_name, title, description, resource_url) VALUES

('Docker', 'Docker Fundamentals',
 'Containers, images, Dockerfiles and basic workflows.',
 'https://docs.docker.com/get-started/'),

('AWS', 'AWS Cloud Basics',
 'Core cloud concepts and introductory AWS services.',
 'https://aws.amazon.com/getting-started/'),

('Git', 'Git and GitHub Basics',
 'Version control, branching, commits and collaboration.',
 'https://git-scm.com/doc'),

('GitHub', 'GitHub Collaboration Basics',
 'Repositories, pull requests and project collaboration.',
 'https://docs.github.com/en/get-started'),

('SQL', 'SQL Fundamentals',
 'Queries, filtering, joins and relational database concepts.',
 'https://dev.mysql.com/doc/'),

('MySQL', 'MySQL Fundamentals',
 'Relational database administration and SQL basics.',
 'https://dev.mysql.com/doc/'),

('Flask', 'Flask Fundamentals',
 'Routes, templates, forms and database-backed Flask applications.',
 'https://flask.palletsprojects.com/'),

('Python', 'Python Fundamentals',
 'Core Python syntax, data structures and functions.',
 'https://docs.python.org/3/tutorial/'),

('JavaScript', 'JavaScript Fundamentals',
 'Variables, functions, DOM and browser interactions.',
 'https://developer.mozilla.org/en-US/docs/Web/JavaScript'),

('HTML', 'HTML Fundamentals',
 'Semantic HTML and accessible page structure.',
 'https://developer.mozilla.org/en-US/docs/Web/HTML'),

('CSS', 'CSS Fundamentals',
 'Layouts, responsive design and reusable styling.',
 'https://developer.mozilla.org/en-US/docs/Web/CSS'),

('React', 'React Fundamentals',
 'Component-based front-end concepts.',
 'https://react.dev/'),

('Linux', 'Linux Fundamentals',
 'Command line, files, processes and permissions.',
 'https://ubuntu.com/tutorials/command-line-for-beginners'),

('Machine Learning', 'Machine Learning Basics',
 'Core supervised and unsupervised learning concepts.',
 'https://developers.google.com/machine-learning/crash-course'),

('Pandas', 'Pandas Fundamentals',
 'Tabular data manipulation and analysis.',
 'https://pandas.pydata.org/docs/'),

('NumPy', 'NumPy Fundamentals',
 'Numerical computing with arrays.',
 'https://numpy.org/learn/'),

('Excel', 'Excel Fundamentals',
 'Spreadsheets, formulas and data analysis.',
 'https://support.microsoft.com/excel'),

('Power BI', 'Power BI Fundamentals',
 'Data modeling, reports and visualization.',
 'https://learn.microsoft.com/power-bi/');

-- =====================================================
-- DEMO JOBS
-- =====================================================

INSERT INTO jobs
(
    recruiter_id,
    title,
    company,
    location,
    job_type,
    salary,
    experience,
    education_required,
    description,
    deadline
)
VALUES

(
    2,
    'Python Developer',
    'TechNova Solutions',
    'Chennai',
    'Full Time',
    '₹6-9 LPA',
    '0-2 years',
    'B.Tech / B.E / M.Tech / MCA',
    'Build and maintain Python web applications and APIs.',
    '2026-12-31'
),

(
    2,
    'Flask Developer',
    'TechNova Solutions',
    'Coimbatore',
    'Full Time',
    '₹5-8 LPA',
    '0-2 years',
    'B.Tech / B.E / M.Tech / MCA',
    'Develop Flask applications using MySQL and modern web technologies.',
    '2027-01-15'
),

(
    2,
    'Web Developer',
    'TechNova Solutions',
    'Bengaluru',
    'Hybrid',
    '₹4-7 LPA',
    '0-2 years',
    'B.Tech / B.E / M.Tech / MCA',
    'Create responsive web experiences using HTML, CSS and JavaScript.',
    '2026-12-31'
),

(
    2,
    'Data Analyst',
    'TechNova Solutions',
    'Chennai',
    'Full Time',
    '₹5-9 LPA',
    '1-3 years',
    'B.Tech / B.E / M.Tech / MCA',
    'Analyze business data using Python, SQL, Pandas and Power BI.',
    '2027-01-31'
),

(
    2,
    'Backend Developer',
    'TechNova Solutions',
    'Hyderabad',
    'Full Time',
    '₹7-11 LPA',
    '1-3 years',
    'B.Tech / B.E / M.Tech / MCA',
    'Develop scalable backend services with Python, SQL, Git and Docker.',
    '2027-01-20'
);

-- =====================================================
-- JOB SKILLS MAPPING
-- =====================================================

INSERT INTO job_skills (job_id, skill_id)
SELECT 1, id FROM skills
WHERE name IN ('Python', 'Flask', 'MySQL', 'SQL', 'Git');

INSERT INTO job_skills (job_id, skill_id)
SELECT 2, id FROM skills
WHERE name IN ('Python', 'Flask', 'MySQL', 'HTML', 'Git');

INSERT INTO job_skills (job_id, skill_id)
SELECT 3, id FROM skills
WHERE name IN ('HTML', 'CSS', 'JavaScript', 'Git', 'Communication');

INSERT INTO job_skills (job_id, skill_id)
SELECT 4, id FROM skills
WHERE name IN ('Python', 'SQL', 'Pandas', 'Excel', 'Power BI');

INSERT INTO job_skills (job_id, skill_id)
SELECT 5, id FROM skills
WHERE name IN ('Python', 'SQL', 'Git', 'Docker', 'Linux');

-- =====================================================
-- END OF DATABASE SCRIPT
-- =====================================================
