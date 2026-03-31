import client from './client';

export const healthAPI = {
  check: () => client.get('/health').then((r) => r.data),
  root: () => client.get('/').then((r) => r.data),
};
