import client, { API_URL } from './client';

export const ttsAPI = {
  /** Text → audio file URL */
  textToSpeech: (text, language = 'en', speed = 1.0, voice = 'default') =>
    client
      .post('/api/text-to-speech', { text, language, speed, voice })
      .then((r) => r.data),

  /** List available TTS engines */
  getEngines: () =>
    client.get('/api/text-to-speech/engines').then((r) => r.data),

  /** Build full audio URL from relative path */
  getAudioUrl: (relativePath) => `${API_URL}${relativePath}`,
};
