const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000/api';

async function handleResponse(response) {
  let data;
  try {
    data = await response.json();
  } catch (e) {
    throw new Error(`Invalid response from server: ${response.status} ${response.statusText}`);
  }
  if (!response.ok) {
    throw new Error(data.error || `HTTP ${response.status}: ${response.statusText}`);
  }
  return data;
}

export const getQuizzes = async () => {
  try {
    const response = await fetch(`${API_BASE_URL}/quizzes`);
    return handleResponse(response);
  } catch (err) {
    if (err instanceof TypeError && err.message.includes('fetch')) {
      throw new Error('Cannot connect to backend. Please ensure the backend is running on http://localhost:5000');
    }
    throw err;
  }
};

export const startQuiz = async (quizId, userEmail) => {
  const response = await fetch(`${API_BASE_URL}/quiz/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      quiz_id: quizId,
      user_email: userEmail
    })
  });
  return handleResponse(response);
};

export const getSession = async (sessionId) => {
  const response = await fetch(`${API_BASE_URL}/quiz/session/${sessionId}`);
  return handleResponse(response);
};

export const submitQuiz = async (sessionId, answers) => {
  const response = await fetch(`${API_BASE_URL}/quiz/submit`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      answers
    })
  });
  return handleResponse(response);
};
