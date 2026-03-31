import client from './client';

export const languageAPI = {
  setLanguage: (language) =>
    client.post('/api/language', { language }).then((r) => r.data),

  getLanguage: () =>
    client.get('/api/language').then((r) => r.data),

  getSupportedLanguages: () =>
    client.get('/api/language/supported').then((r) => r.data),
};
