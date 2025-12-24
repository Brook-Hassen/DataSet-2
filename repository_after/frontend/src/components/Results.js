import React from 'react';
import { useLocation, useNavigate } from 'react-router-dom';

function Results() {
  const { state } = useLocation();
  const navigate = useNavigate();

  if (!state) {
    return (
      <div style={{ padding: 40 }}>
        <p>No results to show. Please take a quiz first.</p>
        <button onClick={() => navigate('/')}>Back to Quizzes</button>
      </div>
    );
  }

  return (
    <div style={{ padding: 40 }}>
      <h1>Quiz Results</h1>

      <p><strong>Score:</strong> {state.score}%</p>
      <p><strong>Status:</strong> {state.passed ? '✅ Passed' : '❌ Failed'}</p>
      <p><strong>Correct Answers:</strong> {state.correct_count} / {state.total_questions}</p>
      <p><strong>Global Rank:</strong> #{state.global_rank}</p>

      <h3>Updated Quiz Statistics</h3>
      <ul>
        <li>Total Attempts: {state.quiz_stats.total_attempts}</li>
        <li>Average Score: {state.quiz_stats.average_score}%</li>
        <li>Pass Rate: {state.quiz_stats.pass_rate}%</li>
      </ul>

      <button onClick={() => navigate('/')}>Back to Quizzes</button>
    </div>
  );
}

export default Results;
