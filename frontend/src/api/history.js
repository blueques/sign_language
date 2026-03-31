import client from './client';

export const historyAPI = {
  getHistory: (limit = 50, offset = 0, inputType = null) => {
    const params = { limit, offset };
    if (inputType) params.input_type = inputType;
    return client.get('/api/history', { params }).then((r) => r.data);
  },

  getStats: (days = 30) =>
    client.get('/api/history/stats', { params: { days } }).then((r) => r.data),
};
