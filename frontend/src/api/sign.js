import client from './client';

export const signAPI = {
  /** Text → sign language animation data */
  textToSign: (text, language = 'ASL', speed = 1.0) =>
    client
      .post('/api/text-to-sign', {
        text,
        language,
        speed,
        output_format: 'animation_data',
      })
      .then((r) => r.data),

  /** Get supported sign language words */
  getSupportedWords: () =>
    client.get('/api/text-to-sign/supported-words').then((r) => r.data),

  /** Video file → text */
  signToText: (videoFile, language = 'ASL', generateAudio = false) => {
    const formData = new FormData();
    formData.append('video', videoFile);
    return client
      .post('/api/sign-to-text', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        params: { language, generate_audio: generateAudio },
        timeout: 180000,
      })
      .then((r) => r.data);
  },
};
