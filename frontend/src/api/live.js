import client from './client';

export const liveAPI = {
  createRoom: (name = null, maxParticipants = 50) =>
    client
      .post('/api/live/rooms', { name, max_participants: maxParticipants })
      .then((r) => r.data),

  listRooms: () =>
    client.get('/api/live/rooms').then((r) => r.data),

  getRoom: (roomCode) =>
    client.get(`/api/live/rooms/${roomCode}`).then((r) => r.data),

  deleteRoom: (roomCode) =>
    client.delete(`/api/live/rooms/${roomCode}`).then((r) => r.data),

  getStats: () =>
    client.get('/api/live/stats').then((r) => r.data),
};
