from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import os
from datetime import datetime
from models import init_db, get_session_maker, InterviewSession, Answer, VideoInterview
from claude_service import ClaudeService
from tavus_service import TavusService
import json

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key')
CORS(app)

# Initialize database
database_url = os.getenv('DATABASE_URL', 'sqlite:///interview_prep.db')
engine = init_db(database_url)
SessionMaker = get_session_maker(engine)

# Initialize Claude service
claude_service = ClaudeService(api_key=os.getenv('ANTHROPIC_API_KEY'))

# Initialize Tavus service
tavus_api_key = os.getenv('TAVUS_API_KEY')
tavus_service = TavusService(api_key=tavus_api_key) if tavus_api_key else None

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})

@app.route('/api/start-interview', methods=['POST'])
def start_interview():
    """Create a new interview session and generate questions"""
    try:
        data = request.json
        resume = data.get('resume', '').strip()
        job_description = data.get('job_description', '').strip()
        num_questions = data.get('num_questions', 5)

        if not resume or not job_description:
            return jsonify({'error': 'Resume and job description are required'}), 400

        # Generate questions using Claude
        questions = claude_service.generate_interview_questions(
            resume, job_description, num_questions
        )

        # Create interview session
        db_session = SessionMaker()
        try:
            interview = InterviewSession(
                resume=resume,
                job_description=job_description,
                questions_json=json.dumps(questions),
                status='active'
            )
            db_session.add(interview)
            db_session.commit()
            session_id = interview.id
        finally:
            db_session.close()

        return jsonify({
            'session_id': session_id,
            'questions': questions,
            'message': 'Interview session created successfully'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/interview/<int:session_id>', methods=['GET'])
def get_interview(session_id):
    """Get interview session details"""
    db_session = SessionMaker()
    try:
        interview = db_session.query(InterviewSession).filter_by(id=session_id).first()
        if not interview:
            return jsonify({'error': 'Interview session not found'}), 404

        return jsonify({
            'session_id': interview.id,
            'questions': interview.questions,
            'status': interview.status,
            'grade': interview.grade,
            'feedback': json.loads(interview.feedback) if interview.feedback else None,
            'answers_count': len(interview.answers)
        })
    finally:
        db_session.close()

@app.route('/api/answer', methods=['POST'])
def submit_answer():
    """Submit an answer for a question"""
    try:
        data = request.json
        session_id = data.get('session_id')
        question_index = data.get('question_index')
        question = data.get('question')
        answer_text = data.get('answer', '').strip()

        if not all([session_id, question_index is not None, question, answer_text]):
            return jsonify({'error': 'Missing required fields'}), 400

        db_session = SessionMaker()
        try:
            # Verify session exists
            interview = db_session.query(InterviewSession).filter_by(id=session_id).first()
            if not interview:
                return jsonify({'error': 'Interview session not found'}), 404

            if interview.status != 'active':
                return jsonify({'error': 'Interview session is not active'}), 400

            # Check if answer already exists
            existing_answer = db_session.query(Answer).filter_by(
                session_id=session_id,
                question_index=question_index
            ).first()

            if existing_answer:
                # Update existing answer
                existing_answer.answer = answer_text
            else:
                # Create new answer
                answer = Answer(
                    session_id=session_id,
                    question_index=question_index,
                    question=question,
                    answer=answer_text
                )
                db_session.add(answer)

            db_session.commit()

            return jsonify({
                'message': 'Answer submitted successfully',
                'answers_count': len(interview.answers)
            })
        finally:
            db_session.close()

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/complete-interview', methods=['POST'])
def complete_interview():
    """Complete the interview and get grading"""
    try:
        data = request.json
        session_id = data.get('session_id')

        if not session_id:
            return jsonify({'error': 'Session ID is required'}), 400

        db_session = SessionMaker()
        try:
            interview = db_session.query(InterviewSession).filter_by(id=session_id).first()
            if not interview:
                return jsonify({'error': 'Interview session not found'}), 404

            if interview.status == 'completed':
                return jsonify({
                    'message': 'Interview already completed',
                    'grade': interview.grade,
                    'feedback': json.loads(interview.feedback)
                })

            # Get all answers sorted by question index
            answers = db_session.query(Answer).filter_by(session_id=session_id).order_by(Answer.question_index).all()

            if not answers:
                return jsonify({'error': 'No answers submitted'}), 400

            # Prepare answers for grading
            answer_texts = [ans.answer for ans in answers]

            # Grade using Claude
            grading = claude_service.grade_interview(
                interview.questions,
                answer_texts,
                interview.resume,
                interview.job_description
            )

            # Update session
            interview.status = 'completed'
            interview.grade = grading['score']
            interview.feedback = json.dumps(grading)
            db_session.commit()

            return jsonify({
                'message': 'Interview completed successfully',
                'grade': grading['score'],
                'feedback': grading
            })

        finally:
            db_session.close()

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Video Interview Endpoints
@app.route('/api/video-interview/replicas', methods=['GET'])
def list_replicas():
    """Get available Tavus replicas"""
    try:
        if not tavus_service:
            return jsonify({'error': 'Video interview service not configured'}), 503

        replicas = tavus_service.list_replicas()
        return jsonify(replicas)

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/video-interview/start', methods=['POST'])
def start_video_interview():
    """Create a new video interview session with Tavus"""
    try:
        if not tavus_service:
            return jsonify({'error': 'Video interview service not configured. Please add TAVUS_API_KEY to .env'}), 503

        data = request.json
        resume = data.get('resume', '').strip()
        job_description = data.get('job_description', '').strip()

        if not resume or not job_description:
            return jsonify({'error': 'Resume and job description are required'}), 400

        # Create Tavus conversation
        conversation_data = tavus_service.create_conversation(resume, job_description)

        # Store in database
        db_session = SessionMaker()
        try:
            video_interview = VideoInterview(
                resume=resume,
                job_description=job_description,
                conversation_id=conversation_data.get('conversation_id'),
                conversation_url=conversation_data.get('conversation_url'),
                status='active'
            )
            db_session.add(video_interview)
            db_session.commit()

            video_id = video_interview.id

            return jsonify({
                'video_interview_id': video_id,
                'conversation_url': conversation_data.get('conversation_url'),
                'conversation_id': conversation_data.get('conversation_id'),
                'message': 'Video interview session created successfully'
            })
        finally:
            db_session.close()

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/video-interview/<int:video_id>', methods=['GET'])
def get_video_interview(video_id):
    """Get video interview details"""
    db_session = SessionMaker()
    try:
        video_interview = db_session.query(VideoInterview).filter_by(id=video_id).first()
        if not video_interview:
            return jsonify({'error': 'Video interview not found'}), 404

        return jsonify({
            'id': video_interview.id,
            'conversation_id': video_interview.conversation_id,
            'conversation_url': video_interview.conversation_url,
            'status': video_interview.status,
            'recording_url': video_interview.recording_url,
            'transcript': video_interview.transcript,
            'created_at': video_interview.created_at.isoformat() if video_interview.created_at else None,
            'ended_at': video_interview.ended_at.isoformat() if video_interview.ended_at else None
        })
    finally:
        db_session.close()

@app.route('/api/video-interview/<int:video_id>/end', methods=['POST'])
def end_video_interview(video_id):
    """End a video interview and fetch recording/transcript"""
    try:
        if not tavus_service:
            return jsonify({'error': 'Video interview service not configured'}), 503

        db_session = SessionMaker()
        try:
            video_interview = db_session.query(VideoInterview).filter_by(id=video_id).first()
            if not video_interview:
                return jsonify({'error': 'Video interview not found'}), 404

            # End the conversation on Tavus
            tavus_service.end_conversation(video_interview.conversation_id)

            # Try to fetch recording and transcript
            recording_url = tavus_service.get_recording(video_interview.conversation_id)
            transcript = tavus_service.get_transcript(video_interview.conversation_id)

            # Update database
            video_interview.status = 'ended'
            video_interview.ended_at = datetime.utcnow()
            video_interview.recording_url = recording_url
            video_interview.transcript = transcript
            db_session.commit()

            return jsonify({
                'message': 'Video interview ended successfully',
                'recording_url': recording_url,
                'transcript': transcript
            })
        finally:
            db_session.close()

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
