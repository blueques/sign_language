import client from './client';

export const authAPI = {
  register: (data) =>
    client.post('/api/auth/register', data).then((r) => r.data),

  login: (data) =>
    client.post('/api/auth/login', data).then((r) => r.data),

  logout: () =>
    client.post('/api/auth/logout').then((r) => r.data),

  getProfile: () =>
    client.get('/api/auth/me').then((r) => r.data),

  updateProfile: (data) =>
    client.put('/api/auth/me', null, { params: data }).then((r) => r.data),
};
