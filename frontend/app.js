// API Configuration
const API_BASE_URL = 'http://localhost:5000/api';

// State Management
let state = {
    sessionId: null,
    questions: [],
    currentQuestionIndex: 0,
    answers: {}
};

// DOM Elements
const inputSection = document.getElementById('inputSection');
const interviewSection = document.getElementById('interviewSection');
const resultsSection = document.getElementById('resultsSection');
const errorMessage = document.getElementById('errorMessage');

// Input Section Elements
const resumeInput = document.getElementById('resume');
const jobDescriptionInput = document.getElementById('jobDescription');
const numQuestionsSelect = document.getElementById('numQuestions');
const startBtn = document.getElementById('startBtn');
const loadingMessage = document.getElementById('loadingMessage');

// Interview Section Elements
const progressFill = document.getElementById('progressFill');
const currentQuestionSpan = document.getElementById('currentQuestion');
const totalQuestionsSpan = document.getElementById('totalQuestions');
const questionCategory = document.getElementById('questionCategory');
const questionText = document.getElementById('questionText');
const answerInput = document.getElementById('answerInput');
const prevBtn = document.getElementById('prevBtn');
const nextBtn = document.getElementById('nextBtn');
const submitBtn = document.getElementById('submitBtn');

// Results Section Elements
const scoreValue = document.getElementById('scoreValue');
const overallFeedback = document.getElementById('overallFeedback');
const strengthsList = document.getElementById('strengthsList');
const improvementsList = document.getElementById('improvementsList');
const questionFeedback = document.getElementById('questionFeedback');
const restartBtn = document.getElementById('restartBtn');

// File Upload Elements
const fileUploadArea = document.getElementById('fileUploadArea');
const resumeFileInput = document.getElementById('resumeFile');
const fileNameDisplay = document.getElementById('fileName');

// Video Interview Elements
const videoInterviewSection = document.getElementById('videoInterviewSection');
const startVideoBtn = document.getElementById('startVideoBtn');
const videoLoadingMessage = document.getElementById('videoLoadingMessage');
const videoFrame = document.getElementById('videoFrame');
const endVideoBtn = document.getElementById('endVideoBtn');

// Video state
let videoState = {
    videoInterviewId: null,
    conversationId: null
};

// Event Listeners
startBtn.addEventListener('click', startInterview);
startVideoBtn.addEventListener('click', startVideoInterview);
endVideoBtn.addEventListener('click', endVideoInterview);
prevBtn.addEventListener('click', previousQuestion);
nextBtn.addEventListener('click', nextQuestion);
submitBtn.addEventListener('click', submitInterview);
restartBtn.addEventListener('click', restartInterview);

// Save answer when switching questions
answerInput.addEventListener('blur', saveCurrentAnswer);

// File Upload Event Listeners
fileUploadArea.addEventListener('click', () => resumeFileInput.click());
resumeFileInput.addEventListener('change', handleFileSelect);

// Drag and Drop Event Listeners
fileUploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    fileUploadArea.classList.add('drag-over');
});

fileUploadArea.addEventListener('dragleave', () => {
    fileUploadArea.classList.remove('drag-over');
});

fileUploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    fileUploadArea.classList.remove('drag-over');

    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
});

// Helper Functions
function showError(message) {
    errorMessage.textContent = message;
    errorMessage.classList.remove('hidden');
    setTimeout(() => {
        errorMessage.classList.add('hidden');
    }, 5000);
}

// File Upload Functions
function handleFileSelect(event) {
    const file = event.target.files[0];
    if (file) {
        handleFile(file);
    }
}

function handleFile(file) {
    const validTypes = ['text/plain', 'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
    const maxSize = 5 * 1024 * 1024; // 5MB

    if (!validTypes.includes(file.type) && !file.name.match(/\.(txt|pdf|doc|docx)$/i)) {
        showError('Please upload a valid file: TXT, PDF, DOC, or DOCX');
        return;
    }

    if (file.size > maxSize) {
        showError('File size must be less than 5MB');
        return;
    }

    // Show file name
    fileNameDisplay.textContent = `📎 ${file.name}`;
    fileNameDisplay.classList.remove('hidden');

    // Read the file
    const reader = new FileReader();

    reader.onload = function(e) {
        const content = e.target.result;

        if (file.type === 'text/plain' || file.name.endsWith('.txt')) {
            // For text files, directly set the content
            resumeInput.value = content;
        } else if (file.type === 'application/pdf' || file.name.endsWith('.pdf')) {
            // For PDF files, we need to inform the user that they should use a text export
            showError('PDF support is limited. Please copy and paste your resume text, or export your PDF as a text file.');
            // Still attempt to extract any text (though this won't work well for PDFs)
            resumeInput.value = content;
        } else {
            // For DOC/DOCX, inform user to use text format
            showError('DOC/DOCX support is limited. Please copy and paste your resume text, or save as a TXT file.');
            resumeInput.value = content;
        }
    };

    reader.onerror = function() {
        showError('Error reading file. Please try again.');
        fileNameDisplay.classList.add('hidden');
    };

    // Read as text
    reader.readAsText(file);
}

function showSection(section) {
    inputSection.classList.add('hidden');
    interviewSection.classList.add('hidden');
    resultsSection.classList.add('hidden');
    videoInterviewSection.classList.add('hidden');
    section.classList.remove('hidden');
}

async function apiCall(endpoint, method = 'GET', data = null) {
    try {
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json'
            }
        };

        if (data) {
            options.body = JSON.stringify(data);
        }

        const response = await fetch(`${API_BASE_URL}${endpoint}`, options);
        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || 'An error occurred');
        }

        return result;
    } catch (error) {
        throw error;
    }
}

// Main Functions
async function startInterview() {
    const resume = resumeInput.value.trim();
    const jobDescription = jobDescriptionInput.value.trim();
    const numQuestions = parseInt(numQuestionsSelect.value);

    if (!resume || !jobDescription) {
        showError('Please fill in both resume and job description');
        return;
    }

    try {
        startBtn.disabled = true;
        loadingMessage.classList.remove('hidden');

        const result = await apiCall('/start-interview', 'POST', {
            resume,
            job_description: jobDescription,
            num_questions: numQuestions
        });

        state.sessionId = result.session_id;
        state.questions = result.questions;
        state.currentQuestionIndex = 0;
        state.answers = {};

        showSection(interviewSection);
        displayQuestion();

    } catch (error) {
        showError(error.message);
        startBtn.disabled = false;
        loadingMessage.classList.add('hidden');
    }
}

function displayQuestion() {
    const question = state.questions[state.currentQuestionIndex];
    const questionNumber = state.currentQuestionIndex + 1;
    const totalQuestions = state.questions.length;

    // Update progress
    const progress = (questionNumber / totalQuestions) * 100;
    progressFill.style.width = `${progress}%`;
    currentQuestionSpan.textContent = questionNumber;
    totalQuestionsSpan.textContent = totalQuestions;

    // Update question display
    questionCategory.textContent = question.category || 'General';
    questionText.textContent = question.question;

    // Load saved answer if exists
    answerInput.value = state.answers[state.currentQuestionIndex] || '';

    // Update button states
    prevBtn.disabled = state.currentQuestionIndex === 0;

    if (state.currentQuestionIndex === totalQuestions - 1) {
        nextBtn.classList.add('hidden');
        submitBtn.classList.remove('hidden');
    } else {
        nextBtn.classList.remove('hidden');
        submitBtn.classList.add('hidden');
    }

    // Focus on answer input
    answerInput.focus();
}

async function saveCurrentAnswer() {
    const answer = answerInput.value.trim();
    if (!answer) return;

    state.answers[state.currentQuestionIndex] = answer;

    const question = state.questions[state.currentQuestionIndex];

    try {
        await apiCall('/answer', 'POST', {
            session_id: state.sessionId,
            question_index: state.currentQuestionIndex,
            question: question.question,
            answer: answer
        });
    } catch (error) {
        console.error('Error saving answer:', error);
    }
}

async function nextQuestion() {
    const answer = answerInput.value.trim();

    if (!answer) {
        showError('Please provide an answer before continuing');
        return;
    }

    await saveCurrentAnswer();

    if (state.currentQuestionIndex < state.questions.length - 1) {
        state.currentQuestionIndex++;
        displayQuestion();
    }
}

function previousQuestion() {
    if (state.currentQuestionIndex > 0) {
        saveCurrentAnswer();
        state.currentQuestionIndex--;
        displayQuestion();
    }
}

async function submitInterview() {
    const answer = answerInput.value.trim();

    if (!answer) {
        showError('Please provide an answer before submitting');
        return;
    }

    // Save the last answer
    await saveCurrentAnswer();

    // Check if all questions have been answered
    const answeredCount = Object.keys(state.answers).length;
    if (answeredCount < state.questions.length) {
        showError('Please answer all questions before submitting');
        return;
    }

    try {
        submitBtn.disabled = true;
        submitBtn.textContent = 'Grading...';

        const result = await apiCall('/complete-interview', 'POST', {
            session_id: state.sessionId
        });

        displayResults(result.feedback);

    } catch (error) {
        showError(error.message);
        submitBtn.disabled = false;
        submitBtn.textContent = 'Submit Interview';
    }
}

function displayResults(feedback) {
    showSection(resultsSection);

    // Animate score
    animateScore(feedback.score);

    // Display overall feedback
    overallFeedback.textContent = feedback.overall_feedback;

    // Display strengths
    strengthsList.innerHTML = '';
    feedback.strengths.forEach(strength => {
        const li = document.createElement('li');
        li.textContent = strength;
        strengthsList.appendChild(li);
    });

    // Display improvements
    improvementsList.innerHTML = '';
    feedback.improvements.forEach(improvement => {
        const li = document.createElement('li');
        li.textContent = improvement;
        improvementsList.appendChild(li);
    });

    // Display question-by-question feedback
    questionFeedback.innerHTML = '';
    feedback.question_feedback.forEach((item) => {
        const div = document.createElement('div');
        div.className = 'question-feedback-item';
        div.innerHTML = `
            <h4>Question ${item.question_number}
                <span class="question-score">${item.score}/100</span>
            </h4>
            <p><strong>Question:</strong> ${state.questions[item.question_number - 1].question}</p>
            <p><strong>Your Answer:</strong> ${state.answers[item.question_number - 1]}</p>
            <p><strong>Feedback:</strong> ${item.feedback}</p>
        `;
        questionFeedback.appendChild(div);
    });
}

function animateScore(targetScore) {
    let currentScore = 0;
    const duration = 2000; // 2 seconds
    const increment = targetScore / (duration / 16); // 60 FPS

    const timer = setInterval(() => {
        currentScore += increment;
        if (currentScore >= targetScore) {
            currentScore = targetScore;
            clearInterval(timer);
        }
        scoreValue.textContent = Math.round(currentScore);
    }, 16);
}

function restartInterview() {
    // Reset state
    state = {
        sessionId: null,
        questions: [],
        currentQuestionIndex: 0,
        answers: {}
    };

    // Reset inputs
    resumeInput.value = '';
    jobDescriptionInput.value = '';
    answerInput.value = '';
    resumeFileInput.value = '';
    fileNameDisplay.classList.add('hidden');
    startBtn.disabled = false;
    loadingMessage.classList.add('hidden');

    // Show input section
    showSection(inputSection);
}

// Video Interview Functions
async function startVideoInterview() {
    const resume = resumeInput.value.trim();
    const jobDescription = jobDescriptionInput.value.trim();

    if (!resume || !jobDescription) {
        showError('Please fill in both resume and job description before starting video interview');
        return;
    }

    try {
        startVideoBtn.disabled = true;
        videoLoadingMessage.classList.remove('hidden');

        const result = await apiCall('/video-interview/start', 'POST', {
            resume,
            job_description: jobDescription
        });

        videoState.videoInterviewId = result.video_interview_id;
        videoState.conversationId = result.conversation_id;

        // Embed the Tavus conversation URL in an iframe
        if (result.conversation_url) {
            videoFrame.innerHTML = `<iframe src="${result.conversation_url}" allow="camera; microphone"></iframe>`;
        } else {
            showError('Video interview URL not available. Please try again.');
            startVideoBtn.disabled = false;
            videoLoadingMessage.classList.add('hidden');
            return;
        }

        showSection(videoInterviewSection);
        videoLoadingMessage.classList.add('hidden');

    } catch (error) {
        showError(error.message);
        startVideoBtn.disabled = false;
        videoLoadingMessage.classList.add('hidden');
    }
}

async function endVideoInterview() {
    if (!videoState.videoInterviewId) {
        showError('No active video interview session');
        return;
    }

    try {
        endVideoBtn.disabled = true;
        endVideoBtn.textContent = 'Ending...';

        await apiCall(`/video-interview/${videoState.videoInterviewId}/end`, 'POST');

        // Clear video frame
        videoFrame.innerHTML = '<p style="color: #b0b0b0; text-align: center; padding: 100px;">Video interview ended. Thank you for your time!</p>';

        // Reset state
        videoState = {
            videoInterviewId: null,
            conversationId: null
        };

        // Show restart button after a delay
        setTimeout(() => {
            showSection(inputSection);
            startVideoBtn.disabled = false;
            endVideoBtn.disabled = false;
            endVideoBtn.textContent = 'End Interview';
        }, 3000);

    } catch (error) {
        showError(error.message);
        endVideoBtn.disabled = false;
        endVideoBtn.textContent = 'End Interview';
    }
}

// Check API health on load
window.addEventListener('load', async () => {
    try {
        await apiCall('/health');
        console.log('API is healthy');
    } catch (error) {
        console.error('API connection failed:', error);
        showError('Unable to connect to the server. Please ensure the backend is running.');
    }
});
