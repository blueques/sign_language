import client from './client';

export const speechAPI = {
  /** Audio file → text */
  speechToText: (audioFile, engine = null) => {
    const formData = new FormData();
    formData.append('audio', audioFile);
    const params = engine ? { engine } : {};
    return client
      .post('/api/speech-to-text', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        params,
        timeout: 120000,
      })
      .then((r) => r.data);
  },

  /** List available STT engines */
  getEngines: () =>
    client.get('/api/speech-to-text/engines').then((r) => r.data),
};
