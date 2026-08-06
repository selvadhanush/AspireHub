import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { DocumentsProvider } from './context/DocumentsContext';
import { AuthProvider } from './context/AuthContext';
import RequireAuth from './components/RequireAuth';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import LearningPage from './pages/LearningPage';
import CopilotPage from './pages/CopilotPage';
import InterviewPage from './pages/InterviewPage';

function App() {
  return (
    <AuthProvider>
      <DocumentsProvider>
        <Router>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route
              element={
                <RequireAuth>
                  <Layout />
                </RequireAuth>
              }
            >
              <Route path="/" element={<LearningPage />} />
              <Route path="/copilot" element={<CopilotPage />} />
              <Route path="/interview" element={<InterviewPage />} />
            </Route>
          </Routes>
        </Router>
      </DocumentsProvider>
    </AuthProvider>
  );
}

export default App;
