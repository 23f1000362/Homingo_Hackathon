"""Static option lists."""
INTERESTS = ["Mathematics", "Algebra", "Geometry", "Calculus", "Statistics", "Physics", "Chemistry", "Biology", "Botany",
    "Zoology", "Human Anatomy", "Environmental Science", "Astronomy", "Earth Science", "Geography", "History",
    "Indian History", "World History", "Civics", "Political Science", "Economics", "Accountancy", "Business Studies",
    "Commerce", "Finance", "Stock Markets", "Computer Science", "Python", "JavaScript", "Java", "C++", "Web Development",
    "Data Structures", "Algorithms", "Machine Learning", "Artificial Intelligence", "Data Science", "SQL", "Cybersecurity",
    "Electronics", "Robotics", "Mechanical Engineering", "Civil Engineering", "Electrical Engineering", "English Grammar",
    "English Literature", "Creative Writing", "Public Speaking", "Hindi Literature", "Sanskrit", "Urdu", "French", "German",
    "Spanish", "Japanese", "Psychology", "Sociology", "Philosophy", "Law", "Medicine", "NEET Preparation", "JEE Preparation",
    "UPSC Preparation", "CAT Preparation", "GATE Preparation", "SSC Preparation", "Banking Exams", "Music", "Guitar",
    "Piano", "Painting", "Drawing", "Graphic Design", "UI/UX Design", "Photography", "Video Editing", "Film Making",
    "Dance", "Cooking", "Nutrition", "Fitness", "Yoga", "Meditation", "Chess", "Cricket", "Football", "Entrepreneurship",
    "Marketing", "Personal Finance", "Time Management", "Productivity", "Reading", "Journalism", "Architecture",
    "Agriculture", "Space Technology", "Climate Change"]
EDUCATION = ["Not specified", "School (Class 6-8)", "School (Class 9-10)", "School (Class 11-12)", "Diploma",
             "Undergraduate", "Postgraduate", "Doctorate", "Working professional", "Self-learner"]
LEVELS = ["Beginner", "Intermediate", "Advanced"]

# tutor languages: name -> instruction sent to the model
LANG_RULES = {
    "English": "Write in clear, simple English.",
    "Hindi": "Write in Hindi (Devanagari script). Keep key technical terms in English in brackets.",
    "Hinglish": "Write in Hinglish: Hindi in Roman letters mixed with English technical terms.",
    "Tamil": "Write in Tamil (Tamil script). Keep key technical terms in English in brackets.",
    "Telugu": "Write in Telugu (Telugu script). Keep key technical terms in English in brackets.",
    "Bengali": "Write in Bengali (Bengali script). Keep key technical terms in English in brackets.",
    "Marathi": "Write in Marathi (Devanagari script). Keep key technical terms in English in brackets.",
    "Gujarati": "Write in Gujarati (Gujarati script). Keep key technical terms in English in brackets.",
}