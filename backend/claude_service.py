import anthropic
import os
import json

class ClaudeService:
    def __init__(self, api_key):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = "claude-sonnet-4-5-20250929"

    def generate_interview_questions(self, resume, job_description, num_questions=5):
        """Generate interview questions based on resume and job description"""
        prompt = f"""Based on the following resume and job description, generate {num_questions} relevant interview questions.

Resume:
{resume}

Job Description:
{job_description}

Generate questions that:
1. Test technical skills mentioned in the resume and required by the job
2. Assess experience with relevant technologies
3. Evaluate problem-solving abilities
4. Check cultural fit and soft skills
5. Are specific to the candidate's background

Return ONLY a JSON array of questions in this exact format:
[
  {{"question": "Question 1 text here", "category": "technical"}},
  {{"question": "Question 2 text here", "category": "behavioral"}},
  ...
]

Categories should be: technical, behavioral, experience, or problem-solving."""

        message = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text

        # Extract JSON from response
        try:
            # Try to parse directly
            questions = json.loads(response_text)
        except json.JSONDecodeError:
            # If there's extra text, try to extract JSON
            start = response_text.find('[')
            end = response_text.rfind(']') + 1
            if start != -1 and end != 0:
                questions = json.loads(response_text[start:end])
            else:
                raise ValueError("Could not parse questions from Claude response")

        return questions

    def grade_interview(self, questions, answers, resume, job_description):
        """Grade the interview answers and provide feedback"""
        qa_pairs = []
        for i, (q, a) in enumerate(zip(questions, answers)):
            qa_pairs.append(f"Q{i+1}: {q['question']}\nA{i+1}: {a}")

        qa_text = "\n\n".join(qa_pairs)

        prompt = f"""You are an expert interviewer. Grade this interview performance.

Resume:
{resume}

Job Description:
{job_description}

Interview Questions and Answers:
{qa_text}

Provide a comprehensive evaluation:
1. Overall score (0-100)
2. Detailed feedback for each answer
3. Strengths demonstrated
4. Areas for improvement
5. Overall assessment

Return ONLY a JSON object in this exact format:
{{
  "score": 85,
  "overall_feedback": "Overall assessment text...",
  "question_feedback": [
    {{"question_number": 1, "score": 90, "feedback": "Good answer because..."}},
    {{"question_number": 2, "score": 80, "feedback": "Could improve by..."}}
  ],
  "strengths": ["Strength 1", "Strength 2"],
  "improvements": ["Area 1", "Area 2"]
}}"""

        message = self.client.messages.create(
            model=self.model,
            max_tokens=3000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text

        # Extract JSON from response
        try:
            grading = json.loads(response_text)
        except json.JSONDecodeError:
            start = response_text.find('{')
            end = response_text.rfind('}') + 1
            if start != -1 and end != 0:
                grading = json.loads(response_text[start:end])
            else:
                raise ValueError("Could not parse grading from Claude response")

        return grading

    def grade_video_interview(self, transcript, resume, job_description):
        """Grade a video interview based on the transcript"""
        prompt = f"""You are an expert interviewer. Analyze this video interview transcript and provide feedback.

Resume:
{resume}

Job Description:
{job_description}

Interview Transcript:
{transcript}

Provide a comprehensive evaluation:
1. Overall score out of 10 (decimal allowed, e.g., 7.5)
2. Detailed feedback on the candidate's performance
3. Strengths demonstrated
4. Areas for improvement
5. Specific examples from the transcript

Return ONLY a JSON object in this exact format:
{{
  "score": 7.5,
  "feedback": "Detailed overall assessment...",
  "strengths": ["Strength 1", "Strength 2"],
  "improvements": ["Area 1", "Area 2"],
  "transcript_highlights": ["Notable moment 1", "Notable moment 2"]
}}"""

        message = self.client.messages.create(
            model=self.model,
            max_tokens=3000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        response_text = message.content[0].text

        # Extract JSON from response
        try:
            grading = json.loads(response_text)
        except json.JSONDecodeError:
            start = response_text.find('{')
            end = response_text.rfind('}') + 1
            if start != -1 and end != 0:
                grading = json.loads(response_text[start:end])
            else:
                raise ValueError("Could not parse grading from Claude response")

        return grading
