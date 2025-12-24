import React, { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { getSession, submitQuiz } from '../services/api';

function Quiz() {
  const { state } = useLocation();
  const navigate = useNavigate();

  // Guard: redirect to home if user landed without state (direct URL)
  useEffect(() => {
    if (!state) {
      navigate('/', { replace: true });
    }
  }, [state, navigate]);

  const [questions, setQuestions] = useState(state?.questions || []);
  const [sessionId] = useState(state?.session_id);

  const [current, setCurrent] = useState(0);
  const [answers, setAnswers] = useState({});
  const [timeRemaining, setTimeRemaining] = useState(0);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!sessionId) return;
    const loadSession = async () => {
      try {
        const data = await getSession(sessionId);
        setQuestions(data.questions);
        setTimeRemaining(data.time_remaining);
      } catch (err) {
        setError(err.message);
      }
    };
    loadSession();
  }, [sessionId]);

  useEffect(() => {
    if (!sessionId) return;
    const timer = setInterval(() => {
      setTimeRemaining(t => {
        if (t <= 1) {
          clearInterval(timer);
          handleSubmit();
          return 0;
        }
        return t - 1;
      });
    }, 1000);
    return () => clearInterval(timer);
  }, [sessionId]); // start timer when sessionId exists

  const selectAnswer = (questionId, option) => {
    setAnswers({ ...answers, [questionId]: option });
  };

  const handleSubmit = async () => {
    try {
      const formattedAnswers = questions.map(q => ({
        question_id: q.id,
        selected: answers[q.id]
      }));

      const result = await submitQuiz(sessionId, formattedAnswers);
      navigate('/results', { state: result });
    } catch (err) {
      setError(err.message);
    }
  };

  if (!state || questions.length === 0) {
    return (
      <div style={{ padding: 40 }}>
        <p>Loading quiz…</p>
        {error && <p style={{ color: 'red' }}>{error}</p>}
      </div>
    );
  }

  const q = questions[current];

  return (
    <div style={{ padding: 40 }}>
      <h2>Time Remaining: {Math.floor(timeRemaining / 60)}:{String(timeRemaining % 60).padStart(2, '0')}</h2>

      {error && <p style={{ color: 'red' }}>{error}</p>}

      <h3>Question {current + 1} of 10</h3>
      <p>{q.text}</p>

      {Object.entries(q.options).map(([key, value]) => (
        <div key={key}>
          <label>
            <input
              type="radio"
              name={`q-${q.id}`}
              checked={answers[q.id] === key}
              onChange={() => selectAnswer(q.id, key)}
            />
            {key}: {value}
          </label>
        </div>
      ))}

      <div style={{ marginTop: 20 }}>
        {current > 0 && <button onClick={() => setCurrent(current - 1)}>Previous</button>}
        {current < 9 && <button onClick={() => setCurrent(current + 1)}>Next</button>}
        {current === 9 && <button onClick={handleSubmit}>Submit Quiz</button>}
      </div>
    </div>
  );
}

export default Quiz;
