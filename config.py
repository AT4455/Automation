# Target job titles for your scrapers (LinkedIn, Naukri, Indeed, Wellfound, etc.)
TARGET_ROLES = [
    # AI & ML
    "AI Engineer Fresher",
    "Junior AI Engineer",
    "Machine Learning Engineer Fresher",
    "Generative AI Intern",
    "AI Evaluator",
    # Data Analysis
    "Data Analyst Fresher",
    "Junior Data Analyst",
    "Data Analyst Trainee",
    "Business Intelligence Analyst Fresher",
    # Software Engineering & CS
    "Software Engineer Fresher",
    "Associate Software Engineer",
    "Associate System Engineer",
    "Junior Python Developer",
    "Junior Java Developer",
    "Backend Developer Fresher",
    "SDE Intern"
]

# Core ATS & matching skills grouped by domain (2026 fresher standards)
SKILLS_BY_TRACK = {
    "ai_ml": [
        "Python", "Machine Learning", "Deep Learning", "Generative AI", "LLMs",
        "RAG", "Retrieval-Augmented Generation", "Prompt Engineering", "AI Agents",
        "Gemini API", "LangChain", "Hugging Face", "scikit-learn", "PyTorch",
        "Embeddings", "Vector Databases", "FastAPI", "Data-Centric AI"
    ],
    "data_analysis": [
        "SQL", "PostgreSQL", "MySQL", "Python", "Pandas", "NumPy",
        "Data Cleaning", "Exploratory Data Analysis", "EDA", "Data Quality",
        "Outlier Detection", "Statistics", "Power BI", "Tableau", "Excel",
        "Dashboarding", "ETL"
    ],
    "software_engineering": [
        "Python", "Java", "Data Structures and Algorithms", "DSA", "OOP",
        "SQLAlchemy", "MongoDB", "PostgreSQL", "REST APIs", "WebSockets",
        "Node.js", "HTML", "CSS", "JavaScript", "Git", "GitHub Actions",
        "CI/CD", "DBMS", "Computer Networks"
    ]
}

# Locations & work modes
TARGET_LOCATIONS = ["Chennai", "Bengaluru", "Hyderabad", "Remote", "India"]

# Negative filters to drop senior roles and irrelevant listings
EXCLUDE_TITLE_KEYWORDS = [
    "Senior", "Sr.", "Lead", "Principal", "Staff", "Manager", "Architect",
    "Director", "VP", "5+ years", "3+ years", "4+ years", "Hardware",
    "Embedded", "IoT", "VLSI", "Sales", "BPO", "Telecaller"
]