import React, { useEffect, useState } from 'react';
import { getQuizzes, startQuiz } from '../services/api';
import { useNavigate } from 'react-router-dom';

function QuizList() {
  const [quizzes, setQuizzes] = useState([]);
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    getQuizzes()
      .then(data => {
        setQuizzes(data);
        setError('');
      })
      .catch((err) => {
        setError('Failed to load quizzes: ' + (err.message || 'Please ensure the backend is running'));
        console.error('Error loading quizzes:', err);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleStart = async (quizId) => {
    try {
      if (!email) {
        setError('Please enter your email');
        return;
      }
      // Basic email validation
      if (!email.includes('@') || !email.includes('.')) {
        setError('Please enter a valid email address');
        return;
      }
      setError('');
      const data = await startQuiz(quizId, email);
      navigate('/quiz', { state: data });
    } catch (err) {
      setError(err.message || 'Failed to start quiz. Please try again.');
      console.error('Error starting quiz:', err);
    }
  };

  return (
    <div style={{ padding: 40, maxWidth: 800, margin: '0 auto' }}>
      <h1 style={{ marginBottom: 30 }}>Developer Skills Quiz</h1>

      <div style={{ marginBottom: 30 }}>
        <input
          type="email"
          placeholder="Enter your email"
          value={email}
          onChange={e => {
            setEmail(e.target.value);
            setError(''); // Clear error when typing
          }}
          onKeyPress={e => {
            if (e.key === 'Enter' && quizzes.length > 0) {
              handleStart(quizzes[0].id);
            }
          }}
          style={{ 
            padding: 12, 
            width: 300, 
            fontSize: 16,
            border: '1px solid #ccc',
            borderRadius: 4
          }}
        />
      </div>

      {error && (
        <div style={{ 
          color: 'red', 
          marginBottom: 20,
          padding: 10,
          backgroundColor: '#ffe6e6',
          borderRadius: 4,
          border: '1px solid #ff9999'
        }}>
          {error}
        </div>
      )}

      {loading && (
        <div style={{ marginTop: 20, color: '#666' }}>
          Loading quizzes...
        </div>
      )}

      {!loading && quizzes.length === 0 && !error && (
        <div style={{ marginTop: 20, color: '#666' }}>
          No quizzes available at the moment.
        </div>
      )}

      {!loading && quizzes.length > 0 && (
        <div style={{ marginTop: 20 }}>
          <h2 style={{ marginBottom: 20 }}>Available Quizzes</h2>
          <ul style={{ listStyle: 'none', padding: 0 }}>
            {quizzes.map(q => (
              <li 
                key={q.id} 
                style={{ 
                  marginBottom: 20,
                  padding: 20,
                  backgroundColor: '#fff',
                  borderRadius: 8,
                  boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
                  border: '1px solid #e0e0e0'
                }}
              >
                <div style={{ marginBottom: 10 }}>
                  <strong style={{ fontSize: 18 }}>{q.title}</strong>
                  <span style={{ 
                    marginLeft: 10, 
                    padding: '4px 8px',
                    backgroundColor: q.difficulty === 'Easy' ? '#d4edda' : q.difficulty === 'Medium' ? '#fff3cd' : '#f8d7da',
                    borderRadius: 4,
                    fontSize: 12
                  }}>
                    {q.difficulty}
                  </span>
                </div>
                <div style={{ color: '#666', marginBottom: 15, fontSize: 14 }}>
                  Attempts: {q.total_attempts} | Avg Score: {q.average_score?.toFixed(1) || 0}% | Pass Rate: {q.pass_rate?.toFixed(1) || 0}%
                </div>
                <button 
                  onClick={() => handleStart(q.id)}
                  disabled={!email}
                  style={{
                    padding: '10px 20px',
                    fontSize: 16,
                    backgroundColor: email ? '#007bff' : '#ccc',
                    color: '#fff',
                    border: 'none',
                    borderRadius: 4,
                    cursor: email ? 'pointer' : 'not-allowed'
                  }}
                >
                  Start Quiz
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export default QuizList;
