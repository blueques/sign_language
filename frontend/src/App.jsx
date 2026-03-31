import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { AuthProvider } from './context/AuthContext';
import { LanguageProvider } from './context/LanguageContext';
import Layout from './components/Layout/Layout';

import Home from './pages/Home';
import LoginForm from './components/Auth/LoginForm';
import RegisterForm from './components/Auth/RegisterForm';
import SpeechToTextPage from './pages/SpeechToTextPage';
import TextToSignPage from './pages/TextToSignPage';
import SignToTextPage from './pages/SignToTextPage';
import TextToSpeechPage from './pages/TextToSpeechPage';
import LivePage from './pages/LivePage';
import HistoryPage from './pages/HistoryPage';

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <LanguageProvider>
          <Layout>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/login" element={<LoginForm />} />
              <Route path="/register" element={<RegisterForm />} />
              <Route path="/speech-to-text" element={<SpeechToTextPage />} />
              <Route path="/text-to-sign" element={<TextToSignPage />} />
              <Route path="/sign-to-text" element={<SignToTextPage />} />
              <Route path="/text-to-speech" element={<TextToSpeechPage />} />
              <Route path="/live" element={<LivePage />} />
              <Route path="/live/:roomCode" element={<LivePage />} />
              <Route path="/history" element={<HistoryPage />} />
            </Routes>
          </Layout>
          <Toaster
            position="top-right"
            toastOptions={{
              duration: 4000,
              style: { borderRadius: '12px', background: '#333', color: '#fff' },
            }}
          />
        </LanguageProvider>
      </AuthProvider>
    </BrowserRouter>
  );
}
