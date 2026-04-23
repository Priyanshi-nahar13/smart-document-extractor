# import os
# import pytesseract
# import cv2
# from flask import Flask, render_template, request
# from pdf2image import convert_from_path
# from docx import Document
# from PIL import Image

# app = Flask(__name__)
# UPLOAD_FOLDER = "uploads"
# app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# # Set Tesseract path (Windows users change path accordingly)
# pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# # OCR for Image
# def extract_text_from_image(image_path):
#     img = cv2.imread(image_path)
#     gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#     text = pytesseract.image_to_string(gray)
#     return text

# # OCR for PDF
# def extract_text_from_pdf(pdf_path):
#     pages = convert_from_path(pdf_path)
#     text = ""
#     for page in pages:
#         text += pytesseract.image_to_string(page)
#     return text

# # Extract text from DOCX
# def extract_text_from_docx(docx_path):
#     doc = Document(docx_path)
#     text = ""
#     for para in doc.paragraphs:
#         text += para.text + "\n"
#     return text

# @app.route("/", methods=["GET", "POST"])
# def index():
#     extracted_text = ""
#     if request.method == "POST":
#         file = request.files["file"]
#         if file:
#             file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
#             file.save(file_path)

#             if file.filename.endswith((".png", ".jpg", ".jpeg")):
#                 extracted_text = extract_text_from_image(file_path)

#             elif file.filename.endswith(".pdf"):
#                 extracted_text = extract_text_from_pdf(file_path)

#             elif file.filename.endswith(".docx"):
#                 extracted_text = extract_text_from_docx(file_path)

#     return render_template("index.html", text=extracted_text)

# if __name__ == "__main__":
#     app.run(debug=True)


# ____________________________________________________________________
# ------------------ UPDATED CODE WITH NEW FEATURES ------------------
# ____________________________________________________________________

import os
import re
import pytesseract
import cv2
from flask import Flask, render_template, request
from pdf2image import convert_from_path
from docx import Document
from PIL import Image
from pptx import Presentation

# NEW
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Ensure uploads folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Initialize Groq
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# ==============================
# EXISTING OCR FUNCTIONS (same)
# ==============================

def extract_text_from_image(image_path):
    img = cv2.imread(image_path)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    text = pytesseract.image_to_string(gray)
    return text

def extract_text_from_pdf(pdf_path):
    pages = convert_from_path(pdf_path)
    text = ""
    for page in pages:
        text += pytesseract.image_to_string(page)
    return text

def extract_text_from_docx(docx_path):
    doc = Document(docx_path)
    text = ""
    for para in doc.paragraphs:
        text += para.text + "\n"
    return text

def extract_text_from_txt(txt_path):
    with open(txt_path, "r", encoding="utf-8") as file:
        return file.read()
    
def extract_text_from_ppt(ppt_path):
    prs = Presentation(ppt_path)
    text = ""
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text += shape.text + "\n"
    return text

# ==============================
# 🔥 NEW FEATURES
# ==============================

# Resume Data Extraction
def extract_resume_data(text):
    data = {}
    # Email
    email = re.findall(r'\S+@\S+', text)
    data["email"] = email[0] if email else "Not found"
    # Phone
    phone = re.findall(r'\b\d{10}\b', text)
    data["phone"] = phone[0] if phone else "Not found"
    # Skills
    skills_list = ["Python", "Java", "C++", "HTML", "CSS", "SQL", "Machine Learning"]
    found_skills = [skill for skill in skills_list if skill.lower() in text.lower()]
    data["skills"] = found_skills

    return data

# AI Summarization
def summarize_text(text):
    try:
        if not text.strip():
            return "No content to summarize."
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {
                    "role": "user",
                    "content": f"Summarize this document in 3-4 lines:\n{text[:3000]}"
                }
            ]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Summary error: {str(e)}"

# Keyword Highlighting
def highlight_keywords(text):
    keywords = ["Python", "Java", "Machine Learning", "AI", "SQL"]

    for word in keywords:
        text = re.sub(f"(?i)({word})", r"<mark>\1</mark>", text)

    return text


# ==============================
# MAIN ROUTE (UPDATED)
# ==============================

@app.route("/", methods=["GET", "POST"])
def index():
    extracted_text = ""
    summary = ""
    structured_data = {}

    if request.method == "POST":
        file = request.files["file"]

        if file:
            file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
            file.save(file_path)

            filename = file.filename.lower()
            if filename.endswith((".png", ".jpg", ".jpeg")):
                extracted_text = extract_text_from_image(file_path)
            elif filename.endswith(".pdf"):
                extracted_text = extract_text_from_pdf(file_path)
            elif filename.endswith(".docx"):
                extracted_text = extract_text_from_docx(file_path)
            elif filename.endswith(".txt"):
                extracted_text = extract_text_from_txt(file_path)
            elif filename.endswith(".pptx"):
                extracted_text = extract_text_from_ppt(file_path)
            else:
                extracted_text = "Unsupported file format"

            # NEW FEATURES APPLY HERE
            structured_data = extract_resume_data(extracted_text)
            summary = summarize_text(extracted_text)
            extracted_text = highlight_keywords(extracted_text)

    return render_template(
        "index.html",
        text=extracted_text,
        summary=summary,
        data=structured_data
    )


if __name__ == "__main__":
    app.run(debug=True)