"""Database seeding script for Learn2Earn (Gamified & Interactive Edition).

Seeds canonical Data Science/Analytics skills, 28 internships with numeric stipend/duration,
free learning resources, 8 unlockable badges, and a rich demo student account
(demo@learn2earn.com / demo123) with ~3 weeks of quiz history, XP, badges,
activity heatmap entries, saved internships, and roadmap progress.
"""

import argparse
import json
import re
from datetime import datetime, timedelta, timezone

from app import create_app
from app.models import (
    ActivityLog,
    AttemptAnswer,
    Badge,
    Document,
    Internship,
    InternshipSkill,
    Profile,
    Question,
    QuizAttempt,
    Resource,
    RoadmapProgress,
    SavedInternship,
    Skill,
    User,
    UserBadge,
    UserSkill,
    db,
)
from app.services.gamification import evaluate_and_unlock_badges, get_level_info

SKILLS_DATA = [
    ("Python", "Programming"),
    ("SQL", "Databases"),
    ("Pandas", "Data Manipulation"),
    ("NumPy", "Data Manipulation"),
    ("Scikit-learn", "Machine Learning"),
    ("Statistics", "Mathematics"),
    ("Probability", "Mathematics"),
    ("Data Visualization", "Analytics"),
    ("Power BI", "Business Intelligence"),
    ("Tableau", "Business Intelligence"),
    ("Excel", "Analytics"),
    ("Machine Learning", "Machine Learning"),
    ("Deep Learning", "Artificial Intelligence"),
    ("NLP", "Artificial Intelligence"),
    ("TensorFlow", "Artificial Intelligence"),
    ("PyTorch", "Artificial Intelligence"),
    ("Feature Engineering", "Machine Learning"),
    ("A/B Testing", "Experimentation"),
    ("ETL & Data Pipelines", "Data Engineering"),
    ("Apache Spark", "Big Data"),
    ("Git", "Engineering Tools"),
    ("Flask", "Web & APIs"),
    ("HTML5", "Frontend"),
    ("CSS3", "Frontend"),
    ("JavaScript", "Frontend"),
    ("TypeScript", "Frontend"),
    ("React", "Frontend"),
    ("Next.js", "Full Stack"),
    ("Bootstrap", "Frontend"),
    ("Tailwind CSS", "Frontend"),
    ("Node.js", "Backend"),
    ("Express.js", "Backend"),
    ("REST APIs", "Backend"),
    ("MongoDB", "Databases"),
    ("PostgreSQL", "Databases"),
    ("Django", "Backend"),
    ("Docker", "Cloud & DevOps"),
    ("AWS", "Cloud & DevOps"),
    ("CI/CD", "Cloud & DevOps"),
    ("React Native", "Mobile"),
    ("Figma", "UI/UX Design"),
    ("Cybersecurity", "Security"),
    ("LLMs & Prompt Engineering", "Generative AI"),
    ("LangChain", "Generative AI"),
    ("Java", "Software Engineering"),
    ("Spring Boot", "Backend"),
    ("C++", "Systems & Gaming"),
    ("Selenium", "QA & Testing"),
    ("Playwright", "QA & Testing"),
    ("Unity & C#", "Game Development"),
    ("Solidity", "Blockchain & Web3"),
    ("Embedded C & IoT", "Embedded & IoT"),
    ("OpenCV", "Computer Vision"),
    ("Linux", "Cloud & DevOps"),
    ("Kubernetes", "Cloud & DevOps"),
    ("GraphQL", "Backend"),
    ("Redis", "Databases"),
    ("Product Strategy", "Product Management"),
]

BADGES_DATA = [
    ("first_quiz", "First Step", "Completed your very first practice quiz", "bi-flag-fill", 40, "total_quizzes", 1),
    ("three_day_streak", "3-Day Flame", "Studied 3 consecutive days in a row", "bi-fire", 60, "streak_days", 3),
    ("perfect_score", "Perfectionist", "Scored 100% on a quiz attempt", "bi-bullseye", 80, "perfect_score", 100),
    ("five_quizzes", "Quiz Explorer", "Completed 5 or more quizzes", "bi-journal-check", 70, "total_quizzes", 5),
    ("skill_collector", "Skill Collector", "Added 6+ skills to your profile", "bi-tags-fill", 50, "skill_count", 6),
    ("python_pro", "Python Pro", "Answered 4+ Python questions correctly", "bi-filetype-py", 65, "python_correct", 4),
    ("sql_master", "SQL Master", "Answered 5+ SQL questions correctly", "bi-database-fill-check", 75, "sql_correct", 5),
    ("xp_500", "Rising Star", "Earned 500+ total XP on Learn2Earn", "bi-stars", 90, "xp_total", 500),
]

INTERNSHIPS_DATA = [
    {
        "title": "Data Science Intern",
        "company": "Flipkart",
        "domain": "Data Science",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Build demand forecasting and customer segmentation models using Python, Pandas, SQL, and Scikit-learn on e-commerce behavioral datasets.",
        "apply_url": "https://www.flipkartcareers.com/",
        "skills": ["Python", "SQL", "Pandas", "Scikit-learn", "Statistics", "Machine Learning"],
    },
    {
        "title": "Data Analytics Intern",
        "company": "Razorpay",
        "domain": "Data Analytics",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹30,000 / month",
        "duration": "3 Months",
        "description": "Analyze payment funnel conversions, merchant churn, and cohort metrics using SQL, Python, Power BI, and Excel.",
        "apply_url": "https://razorpay.com/jobs/",
        "skills": ["SQL", "Python", "Excel", "Power BI", "Data Visualization", "Statistics"],
    },
    {
        "title": "Business Intelligence Intern",
        "company": "Swiggy",
        "domain": "Business Intelligence",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹28,000 / month",
        "duration": "6 Months",
        "description": "Design executive KPI dashboards in Tableau and Power BI to track delivery fleet efficiency and restaurant SLA trends.",
        "apply_url": "https://careers.swiggy.com/",
        "skills": ["SQL", "Tableau", "Power BI", "Excel", "Data Visualization"],
    },
    {
        "title": "Product Analytics Intern",
        "company": "CRED",
        "domain": "Product Analytics",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹40,000 / month",
        "duration": "6 Months",
        "description": "Run A/B experiments, design retention funnels, and evaluate feature launches using SQL, Python, and statistical hypothesis testing.",
        "apply_url": "https://careers.cred.club/",
        "skills": ["SQL", "Python", "A/B Testing", "Statistics", "Probability", "Pandas"],
    },
    {
        "title": "Machine Learning Intern",
        "company": "PhonePe",
        "domain": "Machine Learning",
        "location": "Pune",
        "work_mode": "Hybrid",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Develop fraud detection pipelines and credit-risk scoring classifiers with Python, Scikit-learn, Feature Engineering, and SQL.",
        "apply_url": "https://www.phonepe.com/careers/",
        "skills": ["Python", "Machine Learning", "Scikit-learn", "Feature Engineering", "SQL", "NumPy"],
    },
    {
        "title": "Junior Data Analyst Intern",
        "company": "Zomato",
        "domain": "Data Analytics",
        "location": "Gurugram",
        "work_mode": "Hybrid",
        "stipend": "₹25,000 / month",
        "duration": "4 Months",
        "description": "Clean restaurant partner datasets, automate weekly reporting with Pandas and Excel, and build regional insight decks.",
        "apply_url": "https://www.zomato.com/careers",
        "skills": ["SQL", "Excel", "Pandas", "Data Visualization", "Python"],
    },
    {
        "title": "Applied NLP Research Intern",
        "company": "Freshworks",
        "domain": "NLP & AI",
        "location": "Chennai",
        "work_mode": "Hybrid",
        "stipend": "₹32,000 / month",
        "duration": "6 Months",
        "description": "Build support ticket intent classification and summarization models using Python, NLP, PyTorch, and Scikit-learn.",
        "apply_url": "https://www.freshworks.com/company/careers/",
        "skills": ["Python", "NLP", "Machine Learning", "PyTorch", "Deep Learning", "Scikit-learn"],
    },
    {
        "title": "Data Science & Analytics Trainee",
        "company": "Fractal Analytics",
        "domain": "Data Science",
        "location": "Mumbai",
        "work_mode": "Hybrid",
        "stipend": "₹27,000 / month",
        "duration": "6 Months",
        "description": "Solve retail pricing optimization and marketing mix modeling problems with Statistics, Python, Pandas, and SQL.",
        "apply_url": "https://fractal.ai/careers/",
        "skills": ["Python", "Statistics", "Probability", "Pandas", "SQL", "Machine Learning"],
    },
    {
        "title": "Decision Science Intern",
        "company": "Mu Sigma",
        "domain": "Data Analytics",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹22,000 / month",
        "duration": "6 Months",
        "description": "Translate ambiguous Fortune-500 business questions into structured analytical frameworks using SQL, Excel, and Python.",
        "apply_url": "https://www.mu-sigma.com/careers",
        "skills": ["SQL", "Excel", "Statistics", "Data Visualization", "Python"],
    },
    {
        "title": "AI & ML Engineering Intern",
        "company": "Tiger Analytics",
        "domain": "Machine Learning",
        "location": "Hyderabad",
        "work_mode": "Hybrid",
        "stipend": "₹30,000 / month",
        "duration": "6 Months",
        "description": "Train scalable predictive models and deploy REST inference services with Python, Scikit-learn, Flask, and Git.",
        "apply_url": "https://www.tigeranalytics.com/careers/",
        "skills": ["Python", "Scikit-learn", "Machine Learning", "Flask", "Git", "Pandas"],
    },
    {
        "title": "Growth Analytics Intern",
        "company": "Meesho",
        "domain": "Product Analytics",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹30,000 / month",
        "duration": "4 Months",
        "description": "Analyze reseller acquisition cohorts and run A/B experiments across Tier-2/3 user journeys using SQL, Python, and Tableau.",
        "apply_url": "https://www.meesho.io/jobs",
        "skills": ["SQL", "Python", "A/B Testing", "Tableau", "Statistics"],
    },
    {
        "title": "Data Engineering Intern",
        "company": "Paytm",
        "domain": "Data Engineering",
        "location": "Noida",
        "work_mode": "Hybrid",
        "stipend": "₹26,000 / month",
        "duration": "6 Months",
        "description": "Build reliable ETL & Data Pipelines, optimize SQL warehouse queries, and process streaming logs with Python and Apache Spark.",
        "apply_url": "https://paytm.com/careers/",
        "skills": ["Python", "SQL", "ETL & Data Pipelines", "Apache Spark", "Git"],
    },
    {
        "title": "Quantitative Data Intern",
        "company": "Zerodha",
        "domain": "Data Science",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Explore retail trading patterns, backtest statistical hypotheses, and build clean Pandas/NumPy research notebooks.",
        "apply_url": "https://zerodha.com/careers/",
        "skills": ["Python", "Pandas", "NumPy", "Statistics", "Probability", "SQL"],
    },
    {
        "title": "Marketing Analytics Intern",
        "company": "Nykaa",
        "domain": "Data Analytics",
        "location": "Mumbai",
        "work_mode": "Hybrid",
        "stipend": "₹22,000 / month",
        "duration": "3 Months",
        "description": "Measure campaign ROI, attribution windows, and repeat-purchase lift using Excel, SQL, Power BI, and Data Visualization.",
        "apply_url": "https://www.nykaa.com/careers",
        "skills": ["Excel", "SQL", "Power BI", "Data Visualization", "Statistics"],
    },
    {
        "title": "Risk Analytics Intern",
        "company": "Groww",
        "domain": "Data Science",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹32,000 / month",
        "duration": "6 Months",
        "description": "Analyze credit behavior, detect anomalous transactions, and craft risk features with SQL, Python, and Feature Engineering.",
        "apply_url": "https://groww.in/careers",
        "skills": ["SQL", "Python", "Pandas", "Feature Engineering", "Statistics", "Scikit-learn"],
    },
    {
        "title": "Supply Chain Analytics Intern",
        "company": "Zepto",
        "domain": "Data Analytics",
        "location": "Mumbai",
        "work_mode": "On-site",
        "stipend": "₹30,000 / month",
        "duration": "3 Months",
        "description": "Optimize dark-store inventory replenishment and SKU stockout alerts using Python, SQL, Pandas, and Power BI.",
        "apply_url": "https://www.zeptonow.com/careers",
        "skills": ["Python", "SQL", "Pandas", "Power BI", "Excel"],
    },
    {
        "title": "Deep Learning Computer Vision Intern",
        "company": "Ola Electric",
        "domain": "Machine Learning",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Train battery-cell defect detection models using PyTorch, TensorFlow, NumPy, and Python.",
        "apply_url": "https://www.olaelectric.com/careers",
        "skills": ["Python", "Deep Learning", "PyTorch", "TensorFlow", "NumPy", "Git"],
    },
    {
        "title": "Data Science Intern (EdTech)",
        "company": "Infosys Springboard",
        "domain": "Data Science",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹18,000 / month",
        "duration": "4 Months",
        "description": "Analyze learner engagement, build course completion predictors, and improve SDG 4 educational outcomes using Python and Scikit-learn.",
        "apply_url": "https://infyspringboard.onwingspan.com/",
        "skills": ["Python", "Pandas", "Scikit-learn", "Data Visualization", "SQL"],
    },
    {
        "title": "Research Analytics Intern",
        "company": "TCS Research",
        "domain": "NLP & AI",
        "location": "Pune",
        "work_mode": "Hybrid",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Experiment with document intelligence, text mining, and transformer fine-tuning using Python, NLP, and TensorFlow.",
        "apply_url": "https://www.tcs.com/careers",
        "skills": ["Python", "NLP", "TensorFlow", "Deep Learning", "Statistics"],
    },
    {
        "title": "Enterprise BI & Analytics Intern",
        "company": "Deloitte India",
        "domain": "Business Intelligence",
        "location": "Hyderabad",
        "work_mode": "Hybrid",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Create interactive financial and operational dashboards in Tableau and Power BI backed by clean SQL data marts.",
        "apply_url": "https://www2.deloitte.com/in/en/careers.html",
        "skills": ["SQL", "Tableau", "Power BI", "Excel", "ETL & Data Pipelines"],
    },
    {
        "title": "Data & AI Consulting Intern",
        "company": "KPMG Data Lab",
        "domain": "Data Science",
        "location": "Gurugram",
        "work_mode": "Hybrid",
        "stipend": "₹24,000 / month",
        "duration": "4 Months",
        "description": "Build anomaly detection and audit analytics workflows using Python, Pandas, SQL, and Scikit-learn.",
        "apply_url": "https://kpmg.com/in/en/home/careers.html",
        "skills": ["Python", "Pandas", "SQL", "Scikit-learn", "Data Visualization"],
    },
    {
        "title": "Forensic Data Analytics Intern",
        "company": "EY India",
        "domain": "Data Analytics",
        "location": "Delhi NCR",
        "work_mode": "Hybrid",
        "stipend": "₹22,000 / month",
        "duration": "4 Months",
        "description": "Query large transactional ledgers in SQL, detect duplicate invoices in Python, and visualize risk hotspots.",
        "apply_url": "https://www.ey.com/en_in/careers",
        "skills": ["SQL", "Python", "Excel", "Data Visualization", "Power BI"],
    },
    {
        "title": "Cloud & Big Data Analytics Intern",
        "company": "Accenture AI",
        "domain": "Data Engineering",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Design batch and streaming ETL & Data Pipelines using Apache Spark, SQL, and Python.",
        "apply_url": "https://www.accenture.com/in-en/careers",
        "skills": ["Apache Spark", "ETL & Data Pipelines", "Python", "SQL", "Git"],
    },
    {
        "title": "API Telemetry & Data Intern",
        "company": "Postman",
        "domain": "Product Analytics",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹40,000 / month",
        "duration": "6 Months",
        "description": "Study developer onboarding funnels, run A/B tests, and query high-volume product telemetry with SQL and Python.",
        "apply_url": "https://www.postman.com/company/careers/",
        "skills": ["SQL", "Python", "A/B Testing", "Pandas", "Statistics", "Data Visualization"],
    },
    {
        "title": "QA & Test Analytics Intern",
        "company": "BrowserStack",
        "domain": "Data Analytics",
        "location": "Mumbai",
        "work_mode": "Remote",
        "stipend": "₹32,000 / month",
        "duration": "6 Months",
        "description": "Analyze device-cloud execution latency and build automated Tableau reliability dashboards with SQL and Python.",
        "apply_url": "https://www.browserstack.com/careers",
        "skills": ["SQL", "Python", "Tableau", "Pandas", "Git"],
    },
    {
        "title": "SaaS Analytics Intern",
        "company": "Zoho Analytics",
        "domain": "Business Intelligence",
        "location": "Chennai",
        "work_mode": "On-site",
        "stipend": "₹20,000 / month",
        "duration": "6 Months",
        "description": "Build customer churn scorecards, SaaS MRR cohorts, and Python data connectors for BI reporting.",
        "apply_url": "https://www.zoho.com/careers/",
        "skills": ["SQL", "Python", "Data Visualization", "Excel", "Statistics"],
    },
    {
        "title": "MLOps & Model Serving Intern",
        "company": "IBM Research India",
        "domain": "Machine Learning",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Package Scikit-learn and PyTorch models behind Flask microservices with reproducible Git workflows.",
        "apply_url": "https://www.ibm.com/in-en/employment/",
        "skills": ["Python", "Flask", "Machine Learning", "Scikit-learn", "PyTorch", "Git"],
    },
    {
        "title": "Civic & Education Data Fellow",
        "company": "NITI Aayog Data Lab (Partner)",
        "domain": "Data Science",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹20,000 / month",
        "duration": "3 Months",
        "description": "Analyze public school literacy and SDG 4 quality education indicators using Pandas, Statistics, and Data Visualization.",
        "apply_url": "https://www.niti.gov.in/career",
        "skills": ["Python", "Pandas", "Statistics", "Data Visualization", "Excel"],
    },
    {
        "title": "Frontend Engineering Intern",
        "company": "Razorpay",
        "domain": "Frontend Development",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Craft accessible payment checkout interfaces and reusable component libraries with React, TypeScript, HTML5, CSS3, and Tailwind CSS.",
        "apply_url": "https://razorpay.com/jobs/",
        "skills": ["React", "TypeScript", "JavaScript", "HTML5", "CSS3", "Git"],
    },
    {
        "title": "Frontend Web Intern",
        "company": "Swiggy",
        "domain": "Frontend Development",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹30,000 / month",
        "duration": "6 Months",
        "description": "Optimize storefront rendering performance, responsive layouts, and interactive menus using JavaScript, React, HTML5, and CSS3.",
        "apply_url": "https://careers.swiggy.com/",
        "skills": ["JavaScript", "React", "HTML5", "CSS3", "Bootstrap", "REST APIs"],
    },
    {
        "title": "UI Engineer Intern (Next.js)",
        "company": "Vercel (Remote Partner)",
        "domain": "Frontend Development",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹40,000 / month",
        "duration": "4 Months",
        "description": "Build fast server-rendered web dashboards and developer portals with Next.js, React, TypeScript, and Tailwind CSS.",
        "apply_url": "https://vercel.com/careers",
        "skills": ["Next.js", "React", "TypeScript", "Tailwind CSS", "HTML5", "Git"],
    },
    {
        "title": "Backend Engineering Intern",
        "company": "CRED",
        "domain": "Backend Development",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹40,000 / month",
        "duration": "6 Months",
        "description": "Design resilient REST APIs, optimize PostgreSQL queries, and build scalable microservices in Node.js, Express.js, and Docker.",
        "apply_url": "https://careers.cred.club/",
        "skills": ["Node.js", "Express.js", "REST APIs", "PostgreSQL", "Docker", "Git"],
    },
    {
        "title": "Python Backend Developer Intern",
        "company": "Postman",
        "domain": "Backend Development",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹38,000 / month",
        "duration": "6 Months",
        "description": "Develop high-throughput API endpoints, webhook processors, and automated test suites using Python, Flask, Django, and PostgreSQL.",
        "apply_url": "https://www.postman.com/company/careers/",
        "skills": ["Python", "Flask", "Django", "REST APIs", "PostgreSQL", "Git"],
    },
    {
        "title": "Backend Node.js Intern",
        "company": "Paytm",
        "domain": "Backend Development",
        "location": "Noida",
        "work_mode": "Hybrid",
        "stipend": "₹28,000 / month",
        "duration": "6 Months",
        "description": "Build merchant settlement services, JWT authentication flows, and MongoDB aggregations with Node.js and Express.js.",
        "apply_url": "https://paytm.com/careers/",
        "skills": ["Node.js", "Express.js", "MongoDB", "REST APIs", "JavaScript", "Cybersecurity"],
    },
    {
        "title": "Full Stack Developer Intern",
        "company": "Zoho Corp",
        "domain": "Full Stack Development",
        "location": "Chennai",
        "work_mode": "On-site",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Deliver end-to-end SaaS modules spanning React frontends, Node.js/Python APIs, and relational SQL schemas.",
        "apply_url": "https://www.zoho.com/careers/",
        "skills": ["React", "Node.js", "JavaScript", "SQL", "HTML5", "CSS3", "REST APIs"],
    },
    {
        "title": "Full Stack MERN Intern",
        "company": "Meesho",
        "domain": "Full Stack Development",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹32,000 / month",
        "duration": "6 Months",
        "description": "Build supplier catalog workflows and real-time order status pages using MongoDB, Express.js, React, and Node.js.",
        "apply_url": "https://www.meesho.io/jobs",
        "skills": ["React", "Node.js", "Express.js", "MongoDB", "JavaScript", "Git"],
    },
    {
        "title": "Full Stack Software Intern",
        "company": "Atlassian India",
        "domain": "Full Stack Development",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹45,000 / month",
        "duration": "6 Months",
        "description": "Collaborate on collaborative issue-tracking UIs in TypeScript & React backed by scalable cloud REST services and Docker.",
        "apply_url": "https://www.atlassian.com/company/careers",
        "skills": ["TypeScript", "React", "Node.js", "REST APIs", "PostgreSQL", "Docker"],
    },
    {
        "title": "Web Development Intern",
        "company": "Zerodha",
        "domain": "Web Development",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹30,000 / month",
        "duration": "4 Months",
        "description": "Enhance investor education portals and lightweight web tools using semantic HTML5, CSS3, JavaScript, Python, and Flask.",
        "apply_url": "https://zerodha.com/careers/",
        "skills": ["HTML5", "CSS3", "JavaScript", "Python", "Flask", "Git"],
    },
    {
        "title": "Web Engineering Intern",
        "company": "Freshworks",
        "domain": "Web Development",
        "location": "Chennai",
        "work_mode": "Hybrid",
        "stipend": "₹28,000 / month",
        "duration": "6 Months",
        "description": "Build responsive customer self-service portals with Bootstrap, Tailwind CSS, JavaScript, and REST APIs.",
        "apply_url": "https://www.freshworks.com/company/careers/",
        "skills": ["HTML5", "CSS3", "JavaScript", "Bootstrap", "Tailwind CSS", "REST APIs"],
    },
    {
        "title": "Full Stack Web & EdTech Intern",
        "company": "Infosys Springboard",
        "domain": "Web Development",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹18,000 / month",
        "duration": "3 Months",
        "description": "Create interactive SDG 4 learning portals using Python, Flask/Django, HTML5, CSS3, JavaScript, and SQL.",
        "apply_url": "https://infyspringboard.onwingspan.com/",
        "skills": ["HTML5", "CSS3", "JavaScript", "Python", "Flask", "SQL"],
    },
    {
        "title": "Mobile App Development Intern",
        "company": "Zepto",
        "domain": "Mobile App Development",
        "location": "Mumbai",
        "work_mode": "Hybrid",
        "stipend": "₹32,000 / month",
        "duration": "6 Months",
        "description": "Ship smooth 10-minute delivery cart animations and offline caching in React Native, TypeScript, and REST APIs.",
        "apply_url": "https://www.zeptonow.com/careers",
        "skills": ["React Native", "JavaScript", "TypeScript", "React", "REST APIs", "Git"],
    },
    {
        "title": "Cloud & DevOps Intern",
        "company": "BrowserStack",
        "domain": "Cloud & DevOps",
        "location": "Mumbai",
        "work_mode": "Remote",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Automate CI/CD build runners, containerize test microservices with Docker, and manage AWS cloud infrastructure.",
        "apply_url": "https://www.browserstack.com/careers",
        "skills": ["Docker", "AWS", "CI/CD", "Git", "Python"],
    },
    {
        "title": "Platform & Cloud Engineering Intern",
        "company": "Flipkart",
        "domain": "Cloud & DevOps",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Support high-scale e-commerce deployments with Docker containers, AWS services, CI/CD automation, and Python scripting.",
        "apply_url": "https://www.flipkartcareers.com/",
        "skills": ["Docker", "AWS", "CI/CD", "Python", "Git"],
    },
    {
        "title": "Application Security Intern",
        "company": "PhonePe",
        "domain": "Cybersecurity",
        "location": "Pune",
        "work_mode": "Hybrid",
        "stipend": "₹32,000 / month",
        "duration": "6 Months",
        "description": "Audit web APIs for OWASP Top 10 flaws, strengthen auth flows, and automate security scanning in CI/CD pipelines.",
        "apply_url": "https://www.phonepe.com/careers/",
        "skills": ["Cybersecurity", "REST APIs", "Python", "Docker", "CI/CD"],
    },
    {
        "title": "UI/UX & Product Design Intern",
        "company": "Nykaa",
        "domain": "UI/UX Design",
        "location": "Mumbai",
        "work_mode": "Hybrid",
        "stipend": "₹24,000 / month",
        "duration": "4 Months",
        "description": "Design mobile-first shopping flows, interactive Figma prototypes, and design-system tokens with HTML5/CSS3 handoff.",
        "apply_url": "https://www.nykaa.com/careers",
        "skills": ["Figma", "HTML5", "CSS3", "Bootstrap", "Tailwind CSS"],
    },
    {
        "title": "Generative AI & LLM Intern",
        "company": "Sarvam AI (Partner)",
        "domain": "Generative AI & LLM Engineering",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹42,000 / month",
        "duration": "6 Months",
        "description": "Build multilingual RAG pipelines, prompt evaluation harnesses, and tool-calling agents using Python, LLMs & Prompt Engineering, LangChain, and REST APIs.",
        "apply_url": "https://www.sarvam.ai/careers",
        "skills": ["Python", "LLMs & Prompt Engineering", "LangChain", "NLP", "REST APIs", "Git"],
    },
    {
        "title": "AI Agent & RAG Developer Intern",
        "company": "Freshworks",
        "domain": "Generative AI & LLM Engineering",
        "location": "Chennai",
        "work_mode": "Hybrid",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Prototype customer-support copilots and grounded Q&A workflows with LLMs & Prompt Engineering, LangChain, Python, and Flask.",
        "apply_url": "https://www.freshworks.com/company/careers/",
        "skills": ["Python", "LLMs & Prompt Engineering", "LangChain", "Flask", "REST APIs"],
    },
    {
        "title": "Software Engineering Intern (Java)",
        "company": "Flipkart",
        "domain": "Software Engineering",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹40,000 / month",
        "duration": "6 Months",
        "description": "Build low-latency order fulfillment services and clean REST endpoints using Java, Spring Boot, Redis, SQL, and Git.",
        "apply_url": "https://www.flipkartcareers.com/",
        "skills": ["Java", "Spring Boot", "SQL", "Redis", "REST APIs", "Git"],
    },
    {
        "title": "Software Development Intern (SDE)",
        "company": "Amazon India (SDE Prep)",
        "domain": "Software Engineering",
        "location": "Hyderabad",
        "work_mode": "Hybrid",
        "stipend": "₹45,000 / month",
        "duration": "6 Months",
        "description": "Design modular backend services, write unit/integration tests, and optimize data structures in Java, C++, Python, and AWS.",
        "apply_url": "https://www.amazon.jobs/",
        "skills": ["Java", "C++", "Python", "AWS", "Git", "REST APIs"],
    },
    {
        "title": "QA & Test Automation Intern",
        "company": "BrowserStack",
        "domain": "QA & Test Automation",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹30,000 / month",
        "duration": "6 Months",
        "description": "Author cross-browser end-to-end test suites using Playwright, Selenium, JavaScript, Python, and CI/CD pipelines.",
        "apply_url": "https://www.browserstack.com/careers",
        "skills": ["Playwright", "Selenium", "JavaScript", "Python", "CI/CD", "Git"],
    },
    {
        "title": "SDET & Quality Engineering Intern",
        "company": "Postman",
        "domain": "QA & Test Automation",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹34,000 / month",
        "duration": "6 Months",
        "description": "Automate API contract tests, UI regression checks with Playwright, and release quality gates in CI/CD.",
        "apply_url": "https://www.postman.com/company/careers/",
        "skills": ["Playwright", "REST APIs", "JavaScript", "CI/CD", "Git"],
    },
    {
        "title": "Game Development Intern (Unity)",
        "company": "Nazara Games Lab",
        "domain": "Game Development",
        "location": "Mumbai",
        "work_mode": "Hybrid",
        "stipend": "₹24,000 / month",
        "duration": "4 Months",
        "description": "Implement 2D/3D gameplay mechanics, physics loops, and interactive UI overlays using Unity & C++, C++, and Git.",
        "apply_url": "https://www.nazara.com/",
        "skills": ["Unity & C#", "C++", "Git", "Figma"],
    },
    {
        "title": "Blockchain & Smart Contract Intern",
        "company": "Polygon Labs (Community)",
        "domain": "Blockchain & Web3",
        "location": "Remote",
        "work_mode": "Remote",
        "stipend": "₹35,000 / month",
        "duration": "4 Months",
        "description": "Write audited EVM smart contracts in Solidity, build dApp frontends in TypeScript & React, and test gas optimizations.",
        "apply_url": "https://polygon.technology/careers",
        "skills": ["Solidity", "JavaScript", "TypeScript", "React", "Cybersecurity", "Git"],
    },
    {
        "title": "Embedded Systems & IoT Intern",
        "company": "Ola Electric",
        "domain": "Embedded Systems & IoT",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹32,000 / month",
        "duration": "6 Months",
        "description": "Develop BMS telemetry firmware, sensor drivers, and Linux edge diagnostics using Embedded C & IoT, C++, Python, and Linux.",
        "apply_url": "https://www.olaelectric.com/careers",
        "skills": ["Embedded C & IoT", "C++", "Linux", "Python", "Git"],
    },
    {
        "title": "Computer Vision & AR/VR Intern",
        "company": "TCS Research",
        "domain": "AR/VR & Computer Vision",
        "location": "Pune",
        "work_mode": "Hybrid",
        "stipend": "₹28,000 / month",
        "duration": "6 Months",
        "description": "Build real-time object tracking and spatial AR pipelines using OpenCV, Python, PyTorch, Deep Learning, and C++.",
        "apply_url": "https://www.tcs.com/careers",
        "skills": ["OpenCV", "Python", "PyTorch", "Deep Learning", "C++"],
    },
    {
        "title": "Site Reliability Engineering (SRE) Intern",
        "company": "CRED",
        "domain": "Site Reliability Engineering (SRE)",
        "location": "Bengaluru",
        "work_mode": "On-site",
        "stipend": "₹40,000 / month",
        "duration": "6 Months",
        "description": "Improve service uptime, automate Kubernetes cluster scaling, and manage Linux observability with Docker, AWS, and Python.",
        "apply_url": "https://careers.cred.club/",
        "skills": ["Kubernetes", "Docker", "Linux", "AWS", "CI/CD", "Python"],
    },
    {
        "title": "Database Administration & Performance Intern",
        "company": "Zoho Corp",
        "domain": "Database Administration",
        "location": "Chennai",
        "work_mode": "On-site",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Tune PostgreSQL query plans, design Redis caching strategies, and automate backup/replication checks on Linux.",
        "apply_url": "https://www.zoho.com/careers/",
        "skills": ["PostgreSQL", "SQL", "Redis", "Linux", "Python"],
    },
    {
        "title": "Associate Product Management Intern",
        "company": "Groww",
        "domain": "Product Management (Tech)",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "stipend": "₹35,000 / month",
        "duration": "6 Months",
        "description": "Write clear PRDs, run A/B experiments, analyze onboarding funnels in SQL, and collaborate with Figma & engineering teams.",
        "apply_url": "https://groww.in/careers",
        "skills": ["Product Strategy", "SQL", "A/B Testing", "Figma", "Data Visualization"],
    },
    {
        "title": "Full Stack Web Intern",
        "company": "TCS Digital Hub",
        "domain": "Full Stack Development",
        "location": "Kolkata",
        "work_mode": "Hybrid",
        "stipend": "₹24,000 / month",
        "duration": "6 Months",
        "description": "Build enterprise React and Node.js dashboards backed by PostgreSQL APIs in Salt Lake Sector V, Kolkata.",
        "apply_url": "https://www.tcs.com/careers",
        "skills": ["React", "Node.js", "PostgreSQL", "HTML5", "CSS3", "Git"],
    },
    {
        "title": "Data Analytics & BI Intern",
        "company": "Adani Digital Labs",
        "domain": "Data Analytics",
        "location": "Ahmedabad",
        "work_mode": "On-site",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Analyze logistics and energy telemetry datasets using SQL, Python, Power BI, and Excel.",
        "apply_url": "https://www.adani.com/careers",
        "skills": ["SQL", "Python", "Power BI", "Excel", "Data Visualization"],
    },
    {
        "title": "Frontend React Developer Intern",
        "company": "CarDekho Tech",
        "domain": "Frontend Development",
        "location": "Jaipur",
        "work_mode": "Hybrid",
        "stipend": "₹22,000 / month",
        "duration": "4 Months",
        "description": "Build fast vehicle comparison UIs with React, Next.js, JavaScript, and Tailwind CSS.",
        "apply_url": "https://www.cardekho.com/careers",
        "skills": ["React", "Next.js", "JavaScript", "Tailwind CSS", "HTML5"],
    },
    {
        "title": "Backend Python & API Intern",
        "company": "Infosys Innovation Center",
        "domain": "Backend Development",
        "location": "Chandigarh",
        "work_mode": "Hybrid",
        "stipend": "₹22,000 / month",
        "duration": "6 Months",
        "description": "Develop scalable REST APIs and microservices using Python, Flask, Django, and PostgreSQL.",
        "apply_url": "https://www.infosys.com/careers/",
        "skills": ["Python", "Flask", "Django", "REST APIs", "PostgreSQL"],
    },
    {
        "title": "Software Engineering Intern",
        "company": "Quark India",
        "domain": "Software Engineering",
        "location": "Mohali",
        "work_mode": "On-site",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Work on SaaS publishing engines using Java, Spring Boot, REST APIs, and Git.",
        "apply_url": "https://www.quark.com/about/careers",
        "skills": ["Java", "Spring Boot", "REST APIs", "SQL", "Git"],
    },
    {
        "title": "Web Development Intern",
        "company": "Impetus Technologies",
        "domain": "Web Development",
        "location": "Indore",
        "work_mode": "Hybrid",
        "stipend": "₹20,000 / month",
        "duration": "4 Months",
        "description": "Build responsive enterprise web portals with HTML5, CSS3, Bootstrap, JavaScript, and React.",
        "apply_url": "https://www.impetus.com/careers/",
        "skills": ["HTML5", "CSS3", "Bootstrap", "JavaScript", "React"],
    },
    {
        "title": "Data Science Trainee Intern",
        "company": "Netlink Analytics",
        "domain": "Data Science",
        "location": "Bhopal",
        "work_mode": "On-site",
        "stipend": "₹18,000 / month",
        "duration": "6 Months",
        "description": "Build predictive classification models with Python, Pandas, Scikit-learn, and Statistics.",
        "apply_url": "https://www.netlink.com/careers/",
        "skills": ["Python", "Pandas", "Scikit-learn", "Statistics", "SQL"],
    },
    {
        "title": "Full Stack Developer Intern",
        "company": "HCLTech Innovation Hub",
        "domain": "Full Stack Development",
        "location": "Lucknow",
        "work_mode": "Hybrid",
        "stipend": "₹20,000 / month",
        "duration": "6 Months",
        "description": "Deliver web applications across React, Node.js, Express.js, and MongoDB.",
        "apply_url": "https://www.hcltech.com/careers",
        "skills": ["React", "Node.js", "Express.js", "MongoDB", "JavaScript"],
    },
    {
        "title": "AI & NLP Research Intern",
        "company": "IIT Kanpur Tech Park (Partner)",
        "domain": "NLP & AI",
        "location": "Kanpur",
        "work_mode": "On-site",
        "stipend": "₹22,000 / month",
        "duration": "3 Months",
        "description": "Research Hindi/English NLP pipelines and LLM summarization using Python, NLP, and PyTorch.",
        "apply_url": "https://siic.iitk.ac.in/",
        "skills": ["Python", "NLP", "PyTorch", "LLMs & Prompt Engineering", "Machine Learning"],
    },
    {
        "title": "Civic Analytics & BI Intern",
        "company": "Smart City Data Lab",
        "domain": "Business Intelligence",
        "location": "Varanasi",
        "work_mode": "On-site",
        "stipend": "₹16,000 / month",
        "duration": "3 Months",
        "description": "Create urban mobility and education dashboards in Power BI, Excel, and SQL.",
        "apply_url": "https://smartcities.gov.in/",
        "skills": ["SQL", "Power BI", "Excel", "Data Visualization"],
    },
    {
        "title": "Python & Web Intern",
        "company": "STPI Innovation Cell",
        "domain": "Web Development",
        "location": "Patna",
        "work_mode": "Hybrid",
        "stipend": "₹15,000 / month",
        "duration": "4 Months",
        "description": "Build citizen-facing EdTech portals using Python, Flask, HTML5, CSS3, and SQL.",
        "apply_url": "https://stpi.in/",
        "skills": ["Python", "Flask", "HTML5", "CSS3", "SQL"],
    },
    {
        "title": "Cloud & DevOps Intern",
        "company": "MECON Digital Systems",
        "domain": "Cloud & DevOps",
        "location": "Ranchi",
        "work_mode": "On-site",
        "stipend": "₹18,000 / month",
        "duration": "6 Months",
        "description": "Containerize internal analytics tools with Docker, Linux, CI/CD, and Git.",
        "apply_url": "https://www.meconlimited.co.in/",
        "skills": ["Docker", "Linux", "CI/CD", "Git", "Python"],
    },
    {
        "title": "Data Engineering & ETL Intern",
        "company": "Tata Steel Digital",
        "domain": "Data Engineering",
        "location": "Jamshedpur",
        "work_mode": "On-site",
        "stipend": "₹24,000 / month",
        "duration": "6 Months",
        "description": "Build plant sensor ETL pipelines with Python, SQL, Apache Spark, and PostgreSQL.",
        "apply_url": "https://www.tatasteel.com/careers/",
        "skills": ["Python", "SQL", "ETL & Data Pipelines", "Apache Spark", "PostgreSQL"],
    },
    {
        "title": "Full Stack Software Intern",
        "company": "Mindfire Solutions",
        "domain": "Full Stack Development",
        "location": "Bhubaneswar",
        "work_mode": "Hybrid",
        "stipend": "₹20,000 / month",
        "duration": "6 Months",
        "description": "Develop SaaS applications using React, TypeScript, Node.js, and PostgreSQL.",
        "apply_url": "https://www.mindfiresolutions.com/careers",
        "skills": ["React", "TypeScript", "Node.js", "PostgreSQL", "Git"],
    },
    {
        "title": "EdTech Data & ML Intern",
        "company": "Northeast Tech Hub",
        "domain": "Machine Learning",
        "location": "Guwahati",
        "work_mode": "Hybrid",
        "stipend": "₹18,000 / month",
        "duration": "4 Months",
        "description": "Analyze regional SDG 4 student outcomes using Python, Pandas, Scikit-learn, and Data Visualization.",
        "apply_url": "https://iitg.ac.in/",
        "skills": ["Python", "Pandas", "Scikit-learn", "Data Visualization", "Statistics"],
    },
    {
        "title": "Mobile & Frontend Intern",
        "company": "IBS Software",
        "domain": "Mobile App Development",
        "location": "Kochi",
        "work_mode": "Hybrid",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Build travel-tech cross-platform interfaces with React Native, React, JavaScript, and REST APIs.",
        "apply_url": "https://www.ibsplc.com/careers",
        "skills": ["React Native", "React", "JavaScript", "REST APIs", "Git"],
    },
    {
        "title": "Backend & Cloud Intern",
        "company": "UST Global (Technopark)",
        "domain": "Backend Development",
        "location": "Thiruvananthapuram",
        "work_mode": "Hybrid",
        "stipend": "₹24,000 / month",
        "duration": "6 Months",
        "description": "Develop Java Spring Boot microservices deployed on AWS and Docker in Technopark, Trivandrum.",
        "apply_url": "https://www.ust.com/en/careers",
        "skills": ["Java", "Spring Boot", "AWS", "Docker", "REST APIs"],
    },
    {
        "title": "QA & Automation Testing Intern",
        "company": "Robert Bosch Tech Center",
        "domain": "QA & Test Automation",
        "location": "Coimbatore",
        "work_mode": "On-site",
        "stipend": "₹22,000 / month",
        "duration": "6 Months",
        "description": "Automate web and embedded test suites with Python, Selenium, Playwright, and CI/CD.",
        "apply_url": "https://www.bosch.in/careers/",
        "skills": ["Python", "Selenium", "Playwright", "CI/CD", "Git"],
    },
    {
        "title": "Cloud Security & DevOps Intern",
        "company": "Wipro Tech Hub",
        "domain": "Cybersecurity",
        "location": "Visakhapatnam",
        "work_mode": "Hybrid",
        "stipend": "₹20,000 / month",
        "duration": "6 Months",
        "description": "Perform OWASP security audits and automate Linux/Docker hardening checks.",
        "apply_url": "https://careers.wipro.com/",
        "skills": ["Cybersecurity", "Linux", "Docker", "Python", "AWS"],
    },
    {
        "title": "Frontend & UI/UX Intern",
        "company": "L&T Technology Services",
        "domain": "UI/UX Design",
        "location": "Mysuru",
        "work_mode": "On-site",
        "stipend": "₹20,000 / month",
        "duration": "6 Months",
        "description": "Design dashboards in Figma and implement responsive components using HTML5, CSS3, and Tailwind CSS.",
        "apply_url": "https://www.ltts.com/careers",
        "skills": ["Figma", "HTML5", "CSS3", "Tailwind CSS", "JavaScript"],
    },
    {
        "title": "Software & Database Intern",
        "company": "Persistent Systems",
        "domain": "Database Administration",
        "location": "Nagpur",
        "work_mode": "Hybrid",
        "stipend": "₹22,000 / month",
        "duration": "6 Months",
        "description": "Optimize PostgreSQL queries, Redis caches, and Python ETL jobs at MIHAN IT Park, Nagpur.",
        "apply_url": "https://www.persistent.com/careers/",
        "skills": ["PostgreSQL", "SQL", "Redis", "Python", "Linux"],
    },
    {
        "title": "Full Stack SaaS Intern",
        "company": "Casepoint India",
        "domain": "Full Stack Development",
        "location": "Surat",
        "work_mode": "On-site",
        "stipend": "₹20,000 / month",
        "duration": "6 Months",
        "description": "Build legal-tech search portals using React, TypeScript, Node.js, and MongoDB.",
        "apply_url": "https://www.casepoint.com/careers/",
        "skills": ["React", "TypeScript", "Node.js", "MongoDB", "REST APIs"],
    },
    {
        "title": "Data Analytics Intern",
        "company": "Civica India",
        "domain": "Data Analytics",
        "location": "Vadodara",
        "work_mode": "Hybrid",
        "stipend": "₹18,000 / month",
        "duration": "6 Months",
        "description": "Analyze public sector datasets using SQL, Excel, Power BI, and Python.",
        "apply_url": "https://www.civica.com/en-in/careers/",
        "skills": ["SQL", "Excel", "Power BI", "Python", "Data Visualization"],
    },
    {
        "title": "Generative AI & Computer Vision Intern",
        "company": "Wadia Digital Labs",
        "domain": "Generative AI & LLM Engineering",
        "location": "Dehradun",
        "work_mode": "Hybrid",
        "stipend": "₹20,000 / month",
        "duration": "4 Months",
        "description": "Build environmental document RAG bots and OpenCV map analysis tools using Python and LangChain.",
        "apply_url": "https://www.startupindia.gov.in/",
        "skills": ["Python", "LLMs & Prompt Engineering", "LangChain", "OpenCV", "Flask"],
    },
    {
        "title": "Web & Mobile Product Intern",
        "company": "91Springboard Partner Startup",
        "domain": "Web Development",
        "location": "Panaji (Goa)",
        "work_mode": "Hybrid",
        "stipend": "₹22,000 / month",
        "duration": "4 Months",
        "description": "Ship tourism-tech web apps in React, Tailwind CSS, Node.js, and Figma.",
        "apply_url": "https://www.startupindia.gov.in/",
        "skills": ["React", "Tailwind CSS", "Node.js", "Figma", "JavaScript"],
    },
    {
        "title": "Software & Cloud Intern",
        "company": "NASSCOM FutureSkills Partner",
        "domain": "Software Engineering",
        "location": "Pan India",
        "work_mode": "Hybrid",
        "stipend": "₹25,000 / month",
        "duration": "6 Months",
        "description": "Flexible Pan India engineering fellowship across Python, Java, React, SQL, and AWS across 25+ Indian tech centers.",
        "apply_url": "https://futureskillsprime.in/",
        "skills": ["Python", "Java", "React", "SQL", "AWS", "Git"],
    },
    {
        "title": "National SDG 4 Data & Full Stack Fellow",
        "company": "Digital India Bhashini Partner",
        "domain": "Full Stack Development",
        "location": "Pan India",
        "work_mode": "Hybrid",
        "stipend": "₹28,000 / month",
        "duration": "6 Months",
        "description": "Build multilingual educational web apps and analytics dashboards with React, Flask, Python, SQL, and Docker across India.",
        "apply_url": "https://www.digitalindia.gov.in/",
        "skills": ["React", "Flask", "Python", "SQL", "Docker", "HTML5"],
    },
]

RESOURCES_DATA = {
    "Python": [
        ("Python for Everybody (Full Course)", "freeCodeCamp", "https://www.freecodecamp.org/learn/scientific-computing-with-python/", "Course", "12 hrs"),
        ("Programming, Data Structures & Algorithms using Python", "NPTEL", "https://nptel.ac.in/courses/106106145", "Course", "8 weeks"),
    ],
    "SQL": [
        ("SQL Tutorial - Full Database Course for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=HXV3zeQKqGY", "Video", "4.5 hrs"),
        ("Intro to SQL & Advanced SQL", "Kaggle Learn", "https://www.kaggle.com/learn/intro-to-sql", "Interactive", "4 hrs"),
    ],
    "Pandas": [
        ("Data Analysis with Python (Pandas & NumPy)", "freeCodeCamp", "https://www.freecodecamp.org/learn/data-analysis-with-python/", "Course", "10 hrs"),
        ("Pandas Hands-On Micro-Course", "Kaggle Learn", "https://www.kaggle.com/learn/pandas", "Interactive", "4 hrs"),
    ],
    "NumPy": [
        ("Complete Python NumPy Tutorial", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=QUT1VHiLmmI", "Video", "1 hr"),
    ],
    "Scikit-learn": [
        ("Machine Learning with Python & Scikit-learn", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=hDKXg-5ZXRE", "Video", "6 hrs"),
        ("Intro to Machine Learning", "Kaggle Learn", "https://www.kaggle.com/learn/intro-to-machine-learning", "Interactive", "3 hrs"),
    ],
    "Statistics": [
        ("StatQuest: Statistics Fundamentals", "YouTube (StatQuest)", "https://www.youtube.com/playlist?list=PLblh5JKOoLUK0FLuzwntyYI10UQFUhsY9", "Playlist", "8 hrs"),
        ("Statistics for Data Science", "NPTEL", "https://nptel.ac.in/courses/111105041", "Course", "8 weeks"),
    ],
    "Probability": [
        ("Probability & Statistics for Data Science", "Khan Academy", "https://www.khanacademy.org/math/statistics-probability", "Course", "Self-paced"),
    ],
    "Data Visualization": [
        ("Data Visualization with Matplotlib & Seaborn", "Kaggle Learn", "https://www.kaggle.com/learn/data-visualization", "Interactive", "4 hrs"),
    ],
    "Power BI": [
        ("Power BI Full Course for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=AGrl-H87pRU", "Video", "3.5 hrs"),
        ("Microsoft Power BI Data Analyst Prep", "Coursera (Audit Free)", "https://www.coursera.org/professional-certificates/microsoft-power-bi-data-analyst", "Course", "Self-paced"),
    ],
    "Tableau": [
        ("Tableau for Data Science Full Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=TPMlZxRRaBQ", "Video", "6 hrs"),
    ],
    "Excel": [
        ("Microsoft Excel for Data Analytics", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=OOWakwpHGtc", "Video", "2.5 hrs"),
    ],
    "Machine Learning": [
        ("Machine Learning Specialization (Audit)", "Coursera (DeepLearning.AI)", "https://www.coursera.org/specializations/machine-learning-introduction", "Course", "Self-paced"),
        ("Introduction to Machine Learning", "NPTEL (IIT Madras)", "https://nptel.ac.in/courses/106106139", "Course", "8 weeks"),
    ],
    "Deep Learning": [
        ("Deep Learning Crash Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=VyWAvY2CF9c", "Video", "4 hrs"),
        ("Intro to Deep Learning", "Kaggle Learn", "https://www.kaggle.com/learn/intro-to-deep-learning", "Interactive", "4 hrs"),
    ],
    "NLP": [
        ("Natural Language Processing with Python", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=X2vAabgKiuM", "Video", "3 hrs"),
        ("Hugging Face NLP Course", "Hugging Face", "https://huggingface.co/learn/nlp-course", "Course", "Self-paced"),
    ],
    "TensorFlow": [
        ("TensorFlow 2.0 Complete Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=tPYj3fFJGjk", "Video", "7 hrs"),
    ],
    "PyTorch": [
        ("PyTorch for Deep Learning & Machine Learning", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=V_xro1bcAuA", "Video", "25 hrs"),
    ],
    "Feature Engineering": [
        ("Feature Engineering Micro-Course", "Kaggle Learn", "https://www.kaggle.com/learn/feature-engineering", "Interactive", "5 hrs"),
    ],
    "A/B Testing": [
        ("A/B Testing & Experimentation Guide", "YouTube (StatQuest & Udacity)", "https://www.youtube.com/watch?v=zFMgpxG-chM", "Video", "2 hrs"),
    ],
    "ETL & Data Pipelines": [
        ("Data Engineering & ETL Fundamentals", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=qWru-b6m030", "Video", "3 hrs"),
    ],
    "Apache Spark": [
        ("PySpark Full Course for Data Engineers", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=_C8kWso4ne4", "Video", "2 hrs"),
    ],
    "Git": [
        ("Git and GitHub for Beginners - Crash Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=RGOj5yH7evk", "Video", "1 hr"),
    ],
    "Flask": [
        ("Flask Web & API Development Tutorial", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=Qr4QMBUPxWo", "Video", "6 hrs"),
    ],
    "HTML5": [
        ("Responsive Web Design (HTML5 & CSS3)", "freeCodeCamp", "https://www.freecodecamp.org/learn/2022/responsive-web-design/", "Interactive", "15 hrs"),
        ("MDN HTML Basics Guide", "MDN Web Docs", "https://developer.mozilla.org/en-US/docs/Learn/HTML", "Docs", "Self-paced"),
    ],
    "CSS3": [
        ("CSS Flexbox & Grid Complete Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=OXGznpKZ_sA", "Video", "11 hrs"),
    ],
    "JavaScript": [
        ("JavaScript Algorithms & Data Structures", "freeCodeCamp", "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures-v8/", "Interactive", "20 hrs"),
        ("Modern JavaScript Guide", "JavaScript.info", "https://javascript.info/", "Course", "Self-paced"),
    ],
    "TypeScript": [
        ("TypeScript Full Course for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=30LWjhZzg50", "Video", "5 hrs"),
    ],
    "React": [
        ("React Official Interactive Tutorial", "React.dev", "https://react.dev/learn", "Interactive", "8 hrs"),
        ("React Course - Beginner's Tutorial", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=bMknfKXIFA8", "Video", "12 hrs"),
    ],
    "Next.js": [
        ("Learn Next.js App Router", "Next.js Official", "https://nextjs.org/learn", "Interactive", "6 hrs"),
    ],
    "Bootstrap": [
        ("Bootstrap 5 Full Crash Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=-qfEOE4vtxE", "Video", "3 hrs"),
    ],
    "Tailwind CSS": [
        ("Tailwind CSS Full Course for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=ft30zcMlFao", "Video", "4 hrs"),
    ],
    "Node.js": [
        ("Node.js and Express.js Full Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=Oe421EPjeBE", "Video", "8 hrs"),
    ],
    "Express.js": [
        ("Back End Development and APIs", "freeCodeCamp", "https://www.freecodecamp.org/learn/back-end-development-and-apis/", "Interactive", "12 hrs"),
    ],
    "REST APIs": [
        ("APIs for Beginners - How to Use & Build REST APIs", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=GZvSYJDk-us", "Video", "2 hrs"),
    ],
    "MongoDB": [
        ("MongoDB University Free Courses", "MongoDB University", "https://learn.mongodb.com/", "Course", "Self-paced"),
    ],
    "PostgreSQL": [
        ("Learn PostgreSQL Tutorial - Full Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=qw--VYLpxG4", "Video", "4 hrs"),
    ],
    "Django": [
        ("Python Django Web Framework Full Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=F5mRW0jo-U4", "Video", "4 hrs"),
    ],
    "Docker": [
        ("Docker Containers & Compose Full Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=fqMOX6JJhGo", "Video", "2 hrs"),
    ],
    "AWS": [
        ("AWS Cloud Practitioner Essentials", "AWS Skill Builder (Free)", "https://explore.skillbuilder.aws/", "Course", "6 hrs"),
    ],
    "CI/CD": [
        ("GitHub Actions & CI/CD Tutorial", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=R8_veQiYBjI", "Video", "1.5 hrs"),
    ],
    "React Native": [
        ("React Native Course for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=0-S5a0eXPoc", "Video", "6 hrs"),
    ],
    "Figma": [
        ("Figma UI Design Tutorial for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=jwCmIBJ8Jtc", "Video", "10 hrs"),
    ],
    "Cybersecurity": [
        ("Cybersecurity & Ethical Hacking Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=3Kq1MIfTWCE", "Video", "15 hrs"),
        ("Information Security & OWASP Labs", "PortSwigger Web Academy", "https://portswigger.net/web-security", "Interactive", "Self-paced"),
    ],
    "LLMs & Prompt Engineering": [
        ("Prompt Engineering & LLMs Guide", "DeepLearning.AI (Free Short Courses)", "https://www.deeplearning.ai/short-courses/", "Course", "2 hrs"),
    ],
    "LangChain": [
        ("LangChain for LLM Application Development", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=lG7Uxts9SXs", "Video", "5 hrs"),
    ],
    "Java": [
        ("Java Programming for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=A74TOX803D0", "Video", "4 hrs"),
    ],
    "Spring Boot": [
        ("Spring Boot Full Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=9SGDpanrc8U", "Video", "2 hrs"),
    ],
    "C++": [
        ("C++ Programming Course - Beginner to Advanced", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=8jLOx1hD3_o", "Video", "31 hrs"),
    ],
    "Selenium": [
        ("Selenium WebDriver Full Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=FRn5J31eAMw", "Video", "3 hrs"),
    ],
    "Playwright": [
        ("Playwright Official Getting Started Docs", "Playwright.dev", "https://playwright.dev/docs/intro", "Docs", "Self-paced"),
    ],
    "Unity & C#": [
        ("Learn Unity & C# Game Development", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=gB1F9G0JXOo", "Video", "7 hrs"),
    ],
    "Solidity": [
        ("Solidity & Smart Contracts Full Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=gyMwXuJrbJQ", "Video", "32 hrs"),
    ],
    "Embedded C & IoT": [
        ("Embedded Systems & C Programming", "NPTEL", "https://nptel.ac.in/courses/106105159", "Course", "8 weeks"),
    ],
    "OpenCV": [
        ("OpenCV Python Computer Vision Course", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=oXlwWbU8l2o", "Video", "3 hrs"),
    ],
    "Linux": [
        ("Introduction to Linux (LFS101)", "Linux Foundation (Free)", "https://training.linuxfoundation.org/training/introduction-to-linux/", "Course", "Self-paced"),
    ],
    "Kubernetes": [
        ("Kubernetes Crash Course for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=X48VuDVv0do", "Video", "4 hrs"),
    ],
    "GraphQL": [
        ("GraphQL Full Course for Beginners", "freeCodeCamp (YouTube)", "https://www.youtube.com/watch?v=ed8SzALpx1Q", "Video", "4 hrs"),
    ],
    "Redis": [
        ("Redis University Free Courses", "Redis University", "https://university.redis.io/", "Course", "Self-paced"),
    ],
    "Product Strategy": [
        ("Product Management Fundamentals", "Coursera (Audit Free)", "https://www.coursera.org/learn/uva-darden-digital-product-management", "Course", "4 weeks"),
    ],
}

DEMO_DOCS = [
    {
        "title": "Python & Pandas Data Wrangling Notes",
        "topic_summary": "Python, Pandas, Data Cleaning",
        "extracted_text": (
            "Pandas is an open-source Python library built on top of NumPy for fast tabular data analysis. "
            "Its two primary data structures are Series (one-dimensional labeled array) and DataFrame (two-dimensional labeled table). "
            "Missing values in a DataFrame are typically represented as NaN and can be inspected with isna() and handled via dropna() or fillna(). "
            "GroupBy operations follow the split-apply-combine pattern to compute group aggregations such as mean, sum, and count. "
            "Vectorized NumPy operations run in compiled C loops and are significantly faster than iterating row by row with iterrows(). "
            "The merge() function joins DataFrames on shared key columns similar to SQL INNER, LEFT, RIGHT, and OUTER joins."
        ),
        "questions": [
            (
                "Which two core data structures form the foundation of the Pandas library?",
                "Tuple and Dictionary",
                "Series and DataFrame",
                "Array and Matrix",
                "List and Set",
                "B",
                "Pandas provides the 1D labeled Series and the 2D labeled DataFrame built on NumPy.",
                "One is 1D labeled and the other is 2D tabular.",
                "Easy",
                "Pandas",
            ),
            (
                "What three-step pattern describes how pandas DataFrame.groupby() works?",
                "Map-Reduce-Filter",
                "Extract-Transform-Load",
                "Split-Apply-Combine",
                "Sort-Merge-Join",
                "C",
                "GroupBy splits data into groups based on keys, applies an aggregation or transformation, and combines the results.",
                "Think about breaking into buckets, computing stats, and merging back.",
                "Medium",
                "Pandas",
            ),
            (
                "Which Pandas method is preferred for combining two DataFrames using SQL-style join keys?",
                "pd.merge()",
                "df.pivot()",
                "df.stack()",
                "df.sample()",
                "A",
                "pd.merge() supports inner, left, right, and outer joins on matching columns or indexes.",
                "It shares its name with combining two datasets on a common key.",
                "Easy",
                "Pandas",
            ),
            (
                "Why are vectorized NumPy/Pandas operations preferred over DataFrame.iterrows()?",
                "They require more memory per row",
                "They execute in compiled C loops and avoid Python loop overhead",
                "They automatically convert strings to integers",
                "They bypass missing value checks",
                "B",
                "Vectorized operations push computation into optimized C routines, making them orders of magnitude faster.",
                "Think about where the loop actually executes—Python vs C.",
                "Medium",
                "Python",
            ),
            (
                "Which pair of methods is commonly used to detect and impute missing NaN values in Pandas?",
                "isna() and fillna()",
                "isnull() and sort_values()",
                "describe() and info()",
                "head() and tail()",
                "A",
                "isna() locates missing entries while fillna() replaces NaNs with a specified value or strategy.",
                "One checks for NA and the other fills NA.",
                "Easy",
                "Pandas",
            ),
        ],
    },
    {
        "title": "SQL & Supervised Machine Learning Essentials",
        "topic_summary": "SQL, Statistics, Machine Learning",
        "extracted_text": (
            "SQL queries use SELECT, FROM, WHERE, GROUP BY, HAVING, and ORDER BY to filter and summarize relational tables. "
            "WHERE filters individual rows before grouping, whereas HAVING filters aggregated groups after GROUP BY. "
            "Window functions such as ROW_NUMBER(), RANK(), and SUM() OVER (...) compute metrics across partitions without collapsing rows. "
            "In supervised machine learning, linear regression predicts continuous numeric targets while logistic regression outputs class probabilities. "
            "Cross-validation splits training data into k folds to estimate generalization performance and reduce overfitting. "
            "Precision measures true positives among predicted positives, while recall measures true positives among all actual positives."
        ),
        "questions": [
            (
                "What is the key difference between the WHERE and HAVING clauses in SQL?",
                "WHERE filters aggregated groups; HAVING filters raw rows",
                "WHERE filters rows before grouping; HAVING filters groups after GROUP BY",
                "HAVING can only be used without SELECT",
                "WHERE supports aggregate functions like SUM() directly",
                "B",
                "SQL evaluates WHERE prior to GROUP BY and evaluates HAVING on the grouped aggregates afterward.",
                "Remember the SQL execution order: raw rows first, groups second.",
                "Medium",
                "SQL",
            ),
            (
                "How do SQL window functions differ from standard GROUP BY aggregations?",
                "Window functions delete duplicate rows",
                "Window functions compute values across partitions while preserving individual rows",
                "Window functions only work on numeric primary keys",
                "Window functions cannot use ORDER BY",
                "B",
                "Functions like ROW_NUMBER() OVER (PARTITION BY ...) retain row-level detail alongside group calculations.",
                "Notice what happens to row count with OVER (...) vs GROUP BY.",
                "Medium",
                "SQL",
            ),
            (
                "Which metric measures the proportion of actual positive instances that a classifier correctly identified?",
                "Precision",
                "Recall",
                "Specificity",
                "Mean Squared Error",
                "B",
                "Recall (sensitivity) equals TP / (TP + FN), capturing how many real positives were found.",
                "It answers: out of all true positives in reality, how many did we catch?",
                "Medium",
                "Machine Learning",
            ),
            (
                "Why is k-fold cross-validation used during model development?",
                "To increase training set size by duplicating rows",
                "To estimate out-of-sample generalization and detect overfitting",
                "To replace feature scaling completely",
                "To convert regression targets into binary labels",
                "B",
                "Evaluating across k rotating validation folds gives a reliable estimate of unseen-data performance.",
                "Think about testing on unseen data folds repeatedly.",
                "Easy",
                "Scikit-learn",
            ),
            (
                "Despite its name, what type of task is Logistic Regression primarily used for?",
                "Unsupervised clustering",
                "Binary or multiclass classification",
                "Dimensionality reduction",
                "SQL query optimization",
                "B",
                "Logistic Regression applies the sigmoid/softmax function to predict class probabilities.",
                "Its output is passed through a sigmoid curve between 0 and 1.",
                "Easy",
                "Statistics",
            ),
        ],
    },
]


def _parse_int_amount(text: str, default: int = 0) -> int:
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else default


def seed_database(reset: bool = False) -> None:
    """Populate database tables with skills, internships, resources, badges, and 3-week demo data."""
    app = create_app()
    with app.app_context():
        if reset:
            db.drop_all()
        db.create_all()

        # 1. Seed Skills
        skill_map = {}
        for name, category in SKILLS_DATA:
            skill = Skill.query.filter_by(name=name).first()
            if not skill:
                skill = Skill(name=name, category=category)
                db.session.add(skill)
                db.session.flush()
            skill_map[name] = skill

        # 2. Seed Badges
        for slug, name, desc, icon, xp_reward, ctype, cval in BADGES_DATA:
            if not Badge.query.filter_by(slug=slug).first():
                db.session.add(
                    Badge(
                        slug=slug,
                        name=name,
                        description=desc,
                        icon=icon,
                        xp_reward=xp_reward,
                        criteria_type=ctype,
                        criteria_value=cval,
                    )
                )
        db.session.flush()

        # 3. Seed Internships (idempotent by title + company)
        existing_internships = {
            (i.title, i.company): i for i in Internship.query.all()
        }
        seeded_internships = list(existing_internships.values())
        for item in INTERNSHIPS_DATA:
            if (item["title"], item["company"]) in existing_internships:
                continue
            internship = Internship(
                title=item["title"],
                company=item["company"],
                domain=item["domain"],
                location=item["location"],
                work_mode=item["work_mode"],
                stipend=item["stipend"],
                stipend_amount=_parse_int_amount(item["stipend"], 25000),
                duration=item["duration"],
                duration_months=_parse_int_amount(item["duration"], 6),
                description=item["description"],
                apply_url=item["apply_url"],
            )
            db.session.add(internship)
            db.session.flush()
            seeded_internships.append(internship)
            for idx, skill_name in enumerate(item["skills"]):
                sk = skill_map.get(skill_name)
                if sk:
                    db.session.add(
                        InternshipSkill(
                            internship_id=internship.id,
                            skill_id=sk.id,
                            importance="required" if idx < 4 else "preferred",
                        )
                    )

        # 4. Seed Free Learning Resources (idempotent by skill_id + title)
        existing_resources = {(r.skill_id, r.title) for r in Resource.query.all()}
        for skill_name, res_list in RESOURCES_DATA.items():
            sk = skill_map.get(skill_name)
            if not sk:
                continue
            for title, provider, url, rtype, duration in res_list:
                if (sk.id, title) in existing_resources:
                    continue
                db.session.add(
                    Resource(
                        skill_id=sk.id,
                        title=title,
                        provider=provider,
                        url=url,
                        resource_type=rtype,
                        duration_hint=duration,
                        is_free=True,
                    )
                )

        # 5. Seed Demo Student Account + 3 Weeks of History, Heatmap, XP, Badges, Saved Roles & Roadmap
        demo_user = User.query.filter_by(email="demo@learn2earn.com").first()
        if not demo_user:
            demo_user = User(email="demo@learn2earn.com", role="student", xp=0, level=1, daily_goal_target=1)
            demo_user.set_password("demo123")
            db.session.add(demo_user)
            db.session.flush()

            profile = Profile(
                user_id=demo_user.id,
                full_name="Aarav Sharma",
                education="B.Tech CSE (Data Science), 3rd Year",
                interests="Predictive modeling, product analytics, interactive dashboards, edtech data",
                career_goal="Data Science & Product Analytics Intern",
                preferred_domain="Data Science",
                preferred_location="Bengaluru",
            )
            db.session.add(profile)

            demo_skills = [
                ("Python", 85),
                ("SQL", 78),
                ("Pandas", 82),
                ("NumPy", 74),
                ("Statistics", 68),
                ("Data Visualization", 72),
                ("Scikit-learn", 64),
                ("Excel", 76),
            ]
            for sname, prof in demo_skills:
                sk = skill_map.get(sname)
                if sk:
                    db.session.add(UserSkill(user_id=demo_user.id, skill_id=sk.id, proficiency_level=prof))

            now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
            seeded_docs = []
            for d_idx, doc_data in enumerate(DEMO_DOCS):
                doc = Document(
                    user_id=demo_user.id,
                    title=doc_data["title"],
                    source_type="text",
                    original_filename=None,
                    extracted_text=doc_data["extracted_text"],
                    word_count=len(doc_data["extracted_text"].split()),
                    topic_summary=doc_data["topic_summary"],
                    created_at=now_utc - timedelta(days=20 - d_idx * 4),
                )
                db.session.add(doc)
                db.session.flush()
                q_objs = []
                for q_tuple in doc_data["questions"]:
                    q = Question(
                        document_id=doc.id,
                        question_text=q_tuple[0],
                        option_a=q_tuple[1],
                        option_b=q_tuple[2],
                        option_c=q_tuple[3],
                        option_d=q_tuple[4],
                        correct_option=q_tuple[5],
                        explanation=q_tuple[6],
                        hint=q_tuple[7],
                        difficulty=q_tuple[8],
                        topic_tag=q_tuple[9],
                    )
                    db.session.add(q)
                    db.session.flush()
                    q_objs.append(q)
                seeded_docs.append((doc, q_objs))

            # ~3 weeks (21 days) of quiz attempts + streak ending today
            attempt_profiles = [
                (0, 20, [True, False, False, True, False], 235),  # 40%
                (1, 17, [True, False, False, True, True], 215),   # 60%
                (0, 14, [True, True, False, False, True], 200),   # 60%
                (1, 11, [True, True, False, True, False], 190),   # 60%
                (0, 8, [True, True, True, False, True], 175),     # 80%
                (1, 4, [True, True, False, True, True], 165),     # 80%
                (0, 3, [True, True, True, True, False], 155),     # 80%
                (1, 2, [True, True, True, True, True], 145),      # 100%
                (0, 1, [True, True, True, True, True], 140),      # 100%
                (1, 0, [True, True, True, False, True], 150),     # 80%
            ]

            total_xp = 0
            for doc_idx, days_ago, correctness_list, duration_sec in attempt_profiles:
                doc, q_objs = seeded_docs[doc_idx]
                correct_count = sum(1 for c in correctness_list if c)
                total_q = len(q_objs)
                score_pct = round((correct_count / total_q) * 100.0, 2)
                xp_earned = 35 + correct_count * 10 + (25 if score_pct >= 80 else 0) + (40 if score_pct >= 100 else 0)
                total_xp += xp_earned

                topic_stats = {}
                for q, is_ok in zip(q_objs, correctness_list):
                    t = q.topic_tag
                    topic_stats.setdefault(t, {"correct": 0, "total": 0})
                    topic_stats[t]["total"] += 1
                    if is_ok:
                        topic_stats[t]["correct"] += 1
                breakdown = {
                    t: round((vals["correct"] / vals["total"]) * 100.0, 1) for t, vals in topic_stats.items()
                }

                att_time = now_utc - timedelta(days=days_ago, hours=2)
                attempt = QuizAttempt(
                    user_id=demo_user.id,
                    document_id=doc.id,
                    title=doc.title,
                    total_questions=total_q,
                    correct_count=correct_count,
                    score_percent=score_pct,
                    time_taken_seconds=duration_sec,
                    topic_breakdown=json.dumps(breakdown),
                    created_at=att_time,
                )
                db.session.add(attempt)
                db.session.flush()

                for q, is_ok in zip(q_objs, correctness_list):
                    wrong_opt = "A" if q.correct_option != "A" else "D"
                    db.session.add(
                        AttemptAnswer(
                            attempt_id=attempt.id,
                            question_id=q.id,
                            selected_option=q.correct_option if is_ok else wrong_opt,
                            is_correct=is_ok,
                            topic_tag=q.topic_tag,
                            created_at=att_time,
                        )
                    )

                db.session.add(
                    ActivityLog(
                        user_id=demo_user.id,
                        activity_date=att_time.date(),
                        activity_type="quiz",
                        xp_earned=xp_earned,
                        quizzes_completed=1,
                    )
                )

            # Extra earlier study activity logs across 12-week window so heatmap looks vibrant
            extra_days = [
                (25, 1, 55), (27, 2, 110), (31, 1, 60), (35, 3, 165),
                (39, 1, 50), (44, 2, 100), (48, 1, 45), (53, 2, 120),
                (60, 1, 55), (67, 2, 95), (74, 1, 60),
            ]
            for days_ago, q_cnt, xp_val in extra_days:
                act_date = (now_utc - timedelta(days=days_ago)).date()
                if not ActivityLog.query.filter_by(user_id=demo_user.id, activity_date=act_date, activity_type="quiz").first():
                    db.session.add(
                        ActivityLog(
                            user_id=demo_user.id,
                            activity_date=act_date,
                            activity_type="quiz",
                            xp_earned=xp_val,
                            quizzes_completed=q_cnt,
                        )
                    )

            demo_user.xp = total_xp
            db.session.flush()
            evaluate_and_unlock_badges(demo_user)
            demo_user.level = get_level_info(demo_user.xp)["level"]

            # Seed 2 saved internships
            for intern in seeded_internships[:2]:
                db.session.add(SavedInternship(user_id=demo_user.id, internship_id=intern.id))

            # Seed initial roadmap progress
            db.session.add(
                RoadmapProgress(
                    user_id=demo_user.id,
                    internship_id=seeded_internships[0].id if seeded_internships else None,
                    stage="Beginner",
                    step_key="foundation_profile",
                    step_label="Complete student profile & core Python/SQL skill tags",
                    is_completed=True,
                )
            )
            db.session.add(
                RoadmapProgress(
                    user_id=demo_user.id,
                    internship_id=seeded_internships[0].id if seeded_internships else None,
                    stage="Beginner",
                    step_key="foundation_quiz",
                    step_label="Score 70%+ on a foundational Data Science or SQL quiz",
                    is_completed=True,
                )
            )

        db.session.commit()
        print("Learn2Earn database seeded successfully.")
        print(
            f"Skills: {Skill.query.count()} | Internships: {Internship.query.count()} | "
            f"Resources: {Resource.query.count()} | Badges: {Badge.query.count()}"
        )
        print("Demo account: demo@learn2earn.com / demo123")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed the Learn2Earn MySQL database.")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate all tables before seeding.")
    args = parser.parse_args()
    seed_database(reset=args.reset)
