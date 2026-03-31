import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useLanguage } from '../context/LanguageContext';
import { useWebSocket } from '../hooks/useWebSocket';
import { liveAPI } from '../api/live';
import LanguageSelector from '../components/common/LanguageSelector';
import StatusBadge from '../components/common/StatusBadge';
import LoadingSpinner from '../components/common/LoadingSpinner';
import {
  Users, Send, Plus, Copy, LogIn, LogOut,
  MessageSquare, HandMetal, Volume2, Globe,
  Wifi, WifiOff, Trash2, ChevronRight,
} from 'lucide-react';
import toast from 'react-hot-toast';

function RoomLobby({ onJoin, onCreateAndJoin }) {
  const [rooms, setRooms] = useState([]);
  const [roomCode, setRoomCode] = useState('');
  const [newRoomName, setNewRoomName] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadRooms();
  }, []);

  const loadRooms = async () => {
    try {
      const data = await liveAPI.listRooms();
      setRooms(data.rooms || []);
    } catch { /* ignore */ } finally {
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    try {
      const data = await liveAPI.createRoom(newRoomName || undefined);
      toast.success(`Room created: ${data.room_code}`);
      onCreateAndJoin(data.room_code);
    } catch (err) {
      toast.error(err.message || 'Failed to create room');
    }
  };

  const handleJoin = () => {
    if (!roomCode.trim()) {
      toast.error('Enter a room code');
      return;
    }
    onJoin(roomCode.trim().toUpperCase());
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Create Room */}
      <div className="card">
        <h3 className="section-title flex items-center gap-2">
          <Plus className="w-5 h-5 text-primary-600" /> Create New Room
        </h3>
        <div className="flex gap-3">
          <input
            className="input-field flex-1"
            placeholder="Room name (optional)"
            value={newRoomName}
            onChange={(e) => setNewRoomName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleCreate()}
          />
          <button onClick={handleCreate} className="btn-primary flex items-center gap-2">
            <Plus className="w-4 h-4" /> Create
          </button>
        </div>
      </div>

      {/* Join Existing */}
      <div className="card">
        <h3 className="section-title flex items-center gap-2">
          <LogIn className="w-5 h-5 text-green-600" /> Join Room
        </h3>
        <div className="flex gap-3">
          <input
            className="input-field flex-1 uppercase font-mono"
            placeholder="Enter room code"
            value={roomCode}
            onChange={(e) => setRoomCode(e.target.value.toUpperCase())}
            onKeyDown={(e) => e.key === 'Enter' && handleJoin()}
            maxLength={12}
          />
          <button onClick={handleJoin} className="btn-accent flex items-center gap-2">
            <LogIn className="w-4 h-4" /> Join
          </button>
        </div>
      </div>

      {/* Active Rooms */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h3 className="section-title mb-0 flex items-center gap-2">
            <Users className="w-5 h-5 text-purple-600" /> Active Rooms
          </h3>
          <button onClick={loadRooms} className="text-sm text-primary-600 hover:underline">
            Refresh
          </button>
        </div>

        {loading ? (
          <LoadingSpinner size="md" text="Loading rooms..." />
        ) : rooms.length === 0 ? (
          <p className="text-gray-400 text-center py-8">
            No active rooms. Create one to get started!
          </p>
        ) : (
          <div className="space-y-2">
            {rooms.map((room) => (
              <div
                key={room.code}
                className="flex items-center justify-between bg-gray-50 rounded-xl px-4 py-3 hover:bg-gray-100 transition-all cursor-pointer"
                onClick={() => onJoin(room.code)}
              >
                <div>
                  <p className="font-medium text-gray-800">{room.name || room.code}</p>
                  <p className="text-xs text-gray-500">
                    Code: <span className="font-mono">{room.code}</span>
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <StatusBadge
                    status={room.participants > 0 ? 'success' : 'warning'}
                    text={`${room.participants}/${room.max_participants}`}
                  />
                  <ChevronRight className="w-4 h-4 text-gray-400" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function ChatRoom({ roomCode, onLeave }) {
  const { user, token } = useAuth();
  const { language } = useLanguage();
  const [messageInput, setMessageInput] = useState('');
  const messagesEndRef = useRef(null);

  const ws = useWebSocket(roomCode, {
    username: user?.username || 'Guest',
    language,
    token,
    autoConnect: true,
  });

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(scrollToBottom, [ws.messages]);

  const handleSend = () => {
    if (!messageInput.trim()) return;
    ws.sendChat(messageInput.trim());
    setMessageInput('');
  };

  const handleTranslate = (type) => {
    if (!messageInput.trim()) {
      toast.error('Type a message first');
      return;
    }
    ws.requestTranslation(type, messageInput.trim(), language);
    toast.success(`Requested ${type} translation`);
  };

  const copyRoomCode = () => {
    navigator.clipboard.writeText(roomCode);
    toast.success('Room code copied!');
  };

  const handleLeave = () => {
    ws.disconnect();
    onLeave();
  };

  const renderMessage = (msg, i) => {
    const isSystem = msg.type === 'system';
    const isTranslation = msg.type === 'translation';
    const isMe = msg.sender_name === (user?.username || 'Guest');

    if (isSystem) {
      return (
        <div key={i} className="text-center">
          <span className="text-xs text-gray-400 bg-gray-100 rounded-full px-3 py-1">
            {msg.content}
          </span>
        </div>
      );
    }

    if (isTranslation) {
      return (
        <div key={i} className="mx-auto max-w-md bg-purple-50 border border-purple-200 rounded-xl p-3 text-center">
          <p className="text-xs text-purple-600 font-medium mb-1">
            🔄 Translation ({msg.content?.translation_type})
          </p>
          <p className="text-sm text-gray-700">
            "{msg.content?.original}" → {
              typeof msg.content?.translated === 'string'
                ? msg.content.translated
                : JSON.stringify(msg.content?.translated).substring(0, 100) + '...'
            }
          </p>
        </div>
      );
    }

    return (
      <div key={i} className={`flex ${isMe ? 'justify-end' : 'justify-start'}`}>
        <div className={`max-w-[75%] rounded-2xl px-4 py-2.5 ${
          isMe
            ? 'bg-primary-600 text-white rounded-br-md'
            : 'bg-gray-100 text-gray-800 rounded-bl-md'
        }`}>
          {!isMe && (
            <p className={`text-xs font-medium mb-0.5 ${isMe ? 'text-blue-100' : 'text-gray-500'}`}>
              {msg.sender_name}
              {msg.sender_language && (
                <span className="ml-1 opacity-70">({msg.sender_language})</span>
              )}
            </p>
          )}
          <p className="text-sm">{msg.content}</p>
          <p className={`text-xs mt-1 ${isMe ? 'text-blue-200' : 'text-gray-400'}`}>
            {msg.timestamp ? new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}
          </p>
        </div>
      </div>
    );
  };

  return (
    <div className="max-w-4xl mx-auto">
      {/* Room Header */}
      <div className="card-flat mb-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-primary-100 flex items-center justify-center">
              <Users className="w-5 h-5 text-primary-600" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono font-bold text-lg">{roomCode}</span>
                <button onClick={copyRoomCode} className="btn-icon p-1" title="Copy code">
                  <Copy className="w-3.5 h-3.5" />
                </button>
              </div>
              <div className="flex items-center gap-2 text-xs text-gray-500">
                {ws.isConnected ? (
                  <><Wifi className="w-3 h-3 text-green-500" /> Connected</>
                ) : (
                  <><WifiOff className="w-3 h-3 text-red-500" /> Disconnected</>
                )}
                <span>•</span>
                <span>{ws.participants.length} participant{ws.participants.length !== 1 ? 's' : ''}</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <LanguageSelector compact />
            <button onClick={handleLeave} className="btn-danger flex items-center gap-1 text-sm py-2 px-3">
              <LogOut className="w-4 h-4" /> Leave
            </button>
          </div>
        </div>

        {/* Participants */}
        {ws.participants.length > 0 && (
          <div className="flex flex-wrap gap-2 mt-3 pt-3 border-t border-gray-100">
            {ws.participants.map((p, i) => (
              <div key={i} className="flex items-center gap-1.5 bg-gray-50 rounded-full px-3 py-1 text-xs">
                <div className="w-2 h-2 rounded-full bg-green-400" />
                <span className="font-medium">{p.username}</span>
                <span className="text-gray-400">({p.language})</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Messages */}
      <div className="card-flat mb-4" style={{ height: '450px' }}>
        <div className="h-full overflow-y-auto space-y-3 pr-2">
          {ws.messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-gray-400">
              <MessageSquare className="w-12 h-12 mb-3 opacity-30" />
              <p>No messages yet. Start chatting!</p>
            </div>
          ) : (
            ws.messages.map(renderMessage)
          )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Message Input */}
      <div className="card-flat">
        <div className="flex gap-2">
          <input
            className="input-field flex-1"
            placeholder="Type a message..."
            value={messageInput}
            onChange={(e) => setMessageInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
            disabled={!ws.isConnected}
          />
          <button
            onClick={handleSend}
            disabled={!ws.isConnected || !messageInput.trim()}
            className="btn-primary px-4"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>

        {/* Quick Actions */}
        <div className="flex items-center gap-2 mt-3">
          <span className="text-xs text-gray-400">Quick translate:</span>
          <button
            onClick={() => handleTranslate('text_to_sign')}
            disabled={!ws.isConnected}
            className="flex items-center gap-1 text-xs bg-purple-50 text-purple-700 px-2.5 py-1 rounded-lg hover:bg-purple-100 transition-all disabled:opacity-50"
          >
            <HandMetal className="w-3 h-3" /> → Sign
          </button>
          <button
            onClick={() => handleTranslate('text_to_speech')}
            disabled={!ws.isConnected}
            className="flex items-center gap-1 text-xs bg-green-50 text-green-700 px-2.5 py-1 rounded-lg hover:bg-green-100 transition-all disabled:opacity-50"
          >
            <Volume2 className="w-3 h-3" /> → Speech
          </button>
        </div>
      </div>
    </div>
  );
}

export default function LivePage() {
  const { roomCode: paramRoom } = useParams();
  const navigate = useNavigate();
  const [activeRoom, setActiveRoom] = useState(paramRoom || null);

  useEffect(() => {
    if (paramRoom) setActiveRoom(paramRoom);
  }, [paramRoom]);

  const joinRoom = (code) => {
    setActiveRoom(code);
    navigate(`/live/${code}`, { replace: true });
  };

  const leaveRoom = () => {
    setActiveRoom(null);
    navigate('/live', { replace: true });
  };

  return (
    <div className="page-container">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-500 to-violet-500 flex items-center justify-center mx-auto mb-4">
          <Users className="w-8 h-8 text-white" />
        </div>
        <h1 className="page-title">Live Collaboration</h1>
        <p className="page-subtitle">
          {activeRoom
            ? 'Real-time communication with automatic translation'
            : 'Create or join a meeting room for real-time communication'}
        </p>
      </div>

      {activeRoom ? (
        <ChatRoom roomCode={activeRoom} onLeave={leaveRoom} />
      ) : (
        <RoomLobby onJoin={joinRoom} onCreateAndJoin={joinRoom} />
      )}
    </div>
  );
}
