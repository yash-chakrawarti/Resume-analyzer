 
import os
from io import BytesIO

from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

# Load API key from .env
load_dotenv()

app = Flask(__name__)

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY nahi mili. Apni .env file check karo."
    )

client = genai.Client(api_key=API_KEY)


@app.route("/")
def home():
    return send_from_directory(".", "index.html")


@app.route("/analyze", methods=["POST"])
def analyze_resume():
    try:
        job_role = request.form.get("job_role", "").strip()
        resume_text = request.form.get("resume_text", "").strip()
        resume_file = request.files.get("resume")

        if not job_role:
            return jsonify({
                "error": "Please enter a target job role."
            }), 400

        if resume_file and resume_file.filename:
            if not resume_file.filename.lower().endswith(".pdf"):
                return jsonify({
                    "error": "Please upload a PDF file."
                }), 400

            pdf = PdfReader(BytesIO(resume_file.read()))

            resume_text = "\n".join(
                page.extract_text() or ""
                for page in pdf.pages
            )

        if not resume_text:
            return jsonify({
                "error": "Resume text nahi mila. PDF upload karo ya text paste karo."
            }), 400

        prompt = f"""
You are an AI career assistant.

Analyze this resume for the target job role: {job_role}

Resume:
{resume_text[:15000]}

Give the results in simple English using these headings:

1. Resume Summary
2. Relevant Skills Found
3. Skills to Consider Learning
4. Resume Improvement Suggestions
5. Recommended Projects

Only report skills supported by the resume.
Do not invent qualifications or experience.
Explain that suggestions are guidance, not a hiring guarantee.
"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        return jsonify({
            "job_role": job_role,
            "analysis": response.text or "No analysis was returned."
        })

    except Exception:
        app.logger.exception("Resume analysis failed")

        return jsonify({
            "error": "Analysis failed. Check the VS Code terminal for details."
        }), 500


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
