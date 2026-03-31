import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { historyAPI } from '../api/history';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ConfidenceMeter from '../components/common/ConfidenceMeter';
import {
  History, BarChart3, Mic, HandMetal, Video, Volume2,
  Clock, Filter, ChevronLeft, ChevronRight, TrendingUp,
  Zap, LogIn,
} from 'lucide-react';
import { Link } from 'react-router-dom';

const typeIcons = {
  speech: Mic,
  text: HandMetal,
  sign_video: Video,
  sign_animation: HandMetal,
};

const typeColors = {
  speech: 'bg-blue-100 text-blue-600',
  text: 'bg-purple-100 text-purple-600',
  sign_video: 'bg-orange-100 text-orange-600',
  sign_animation: 'bg-pink-100 text-pink-600',
};

function StatsCards({ stats }) {
  if (!stats) return null;

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
      <div className="card text-center">
        <Zap className="w-6 h-6 mx-auto mb-2 text-yellow-500" />
        <p className="text-2xl font-bold text-gray-800">{stats.total_translations}</p>
        <p className="text-xs text-gray-500">Total Translations</p>
      </div>
      <div className="card text-center">
        <TrendingUp className="w-6 h-6 mx-auto mb-2 text-green-500" />
        <p className="text-2xl font-bold text-gray-800">
          {(stats.average_confidence * 100).toFixed(0)}%
        </p>
        <p className="text-xs text-gray-500">Avg Confidence</p>
      </div>
      <div className="card text-center">
        <Clock className="w-6 h-6 mx-auto mb-2 text-blue-500" />
        <p className="text-2xl font-bold text-gray-800">
          {stats.average_processing_time_ms?.toFixed(0)}ms
        </p>
        <p className="text-xs text-gray-500">Avg Processing</p>
      </div>
      <div className="card text-center">
        <BarChart3 className="w-6 h-6 mx-auto mb-2 text-purple-500" />
        <p className="text-2xl font-bold text-gray-800">
          {Object.keys(stats.by_type || {}).length}
        </p>
        <p className="text-xs text-gray-500">Translation Types</p>
      </div>
    </div>
  );
}

export default function HistoryPage() {
  const { isAuthenticated } = useAuth();
  const [history, setHistory] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState(null);
  const [page, setPage] = useState(0);
  const [tab, setTab] = useState('history');
  const limit = 20;

  useEffect(() => {
    if (isAuthenticated) loadData();
  }, [isAuthenticated, filter, page]);

  const loadData = async () => {
    setLoading(true);
    try {
      const [histData, statsData] = await Promise.all([
        historyAPI.getHistory(limit, page * limit, filter),
        historyAPI.getStats(30),
      ]);
      setHistory(histData);
      setStats(statsData);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  if (!isAuthenticated) {
    return (
      <div className="page-container">
        <div className="max-w-md mx-auto text-center py-20">
          <History className="w-16 h-16 mx-auto mb-4 text-gray-300" />
          <h2 className="text-xl font-bold text-gray-800 mb-2">Login Required</h2>
          <p className="text-gray-500 mb-6">
            Sign in to view your translation history and analytics.
          </p>
          <Link to="/login" className="btn-primary inline-flex items-center gap-2">
            <LogIn className="w-4 h-4" /> Sign In
          </Link>
        </div>
      </div>
    );
  }

  const filters = [
    { value: null, label: 'All' },
    { value: 'speech', label: 'Speech' },
    { value: 'text', label: 'Text' },
    { value: 'sign_video', label: 'Sign Video' },
  ];

  return (
    <div className="page-container">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-amber-500 to-orange-500 flex items-center justify-center mx-auto mb-4">
            <History className="w-8 h-8 text-white" />
          </div>
          <h1 className="page-title">Translation History</h1>
          <p className="page-subtitle">
            View your past translations and analytics
          </p>
        </div>

        {/* Tabs */}
        <div className="flex justify-center mb-6">
          <div className="flex rounded-lg border border-gray-300 overflow-hidden">
            <button
              onClick={() => setTab('history')}
              className={`flex items-center gap-2 px-5 py-2.5 text-sm font-medium transition-all ${
                tab === 'history' ? 'bg-primary-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'
              }`}
            >
              <History className="w-4 h-4" /> History
            </button>
            <button
              onClick={() => setTab('stats')}
              className={`flex items-center gap-2 px-5 py-2.5 text-sm font-medium transition-all ${
                tab === 'stats' ? 'bg-primary-600 text-white' : 'bg-white text-gray-600 hover:bg-gray-50'
              }`}
            >
              <BarChart3 className="w-4 h-4" /> Analytics
            </button>
          </div>
        </div>

        {loading ? (
          <div className="card py-12">
            <LoadingSpinner size="lg" text="Loading history..." />
          </div>
        ) : (
          <>
            {/* Stats Tab */}
            {tab === 'stats' && (
              <div className="animate-fade-in">
                <StatsCards stats={stats} />

                {/* Type Breakdown */}
                {stats?.by_type && Object.keys(stats.by_type).length > 0 && (
                  <div className="card">
                    <h3 className="section-title">Translation Breakdown</h3>
                    <div className="space-y-3">
                      {Object.entries(stats.by_type).map(([type, count]) => {
                        const maxCount = Math.max(...Object.values(stats.by_type));
                        const pct = maxCount > 0 ? (count / maxCount) * 100 : 0;
                        return (
                          <div key={type} className="space-y-1">
                            <div className="flex justify-between text-sm">
                              <span className="text-gray-600">{type.replace(/_/g, ' → ')}</span>
                              <span className="font-medium">{count}</span>
                            </div>
                            <div className="w-full bg-gray-100 rounded-full h-2.5">
                              <div
                                className="h-2.5 rounded-full bg-primary-500 transition-all duration-700"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* History Tab */}
            {tab === 'history' && (
              <div className="animate-fade-in">
                {/* Filters */}
                <div className="flex items-center gap-2 mb-4">
                  <Filter className="w-4 h-4 text-gray-400" />
                  {filters.map((f) => (
                    <button
                      key={f.label}
                      onClick={() => { setFilter(f.value); setPage(0); }}
                      className={`px-3 py-1.5 rounded-full text-xs font-medium transition-all ${
                        filter === f.value
                          ? 'bg-primary-600 text-white'
                          : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                      }`}
                    >
                      {f.label}
                    </button>
                  ))}
                </div>

                {/* History List */}
                {history.length === 0 ? (
                  <div className="card text-center py-12 text-gray-400">
                    <History className="w-12 h-12 mx-auto mb-3 opacity-30" />
                    <p className="font-medium">No translations yet</p>
                    <p className="text-sm mt-1">Your translation history will appear here</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {history.map((item) => {
                      const InIcon = typeIcons[item.input_type] || Zap;
                      const OutIcon = typeIcons[item.output_type] || Zap;
                      return (
                        <div key={item.id} className="card-flat hover:shadow-md transition-all">
                          <div className="flex items-start gap-4">
                            {/* Type Icons */}
                            <div className="flex items-center gap-1.5 pt-1">
                              <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${typeColors[item.input_type] || 'bg-gray-100 text-gray-600'}`}>
                                <InIcon className="w-4 h-4" />
                              </div>
                              <ChevronRight className="w-3 h-3 text-gray-300" />
                              <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${typeColors[item.output_type] || 'bg-gray-100 text-gray-600'}`}>
                                <OutIcon className="w-4 h-4" />
                              </div>
                            </div>

                            {/* Content */}
                            <div className="flex-1 min-w-0">
                              <div className="flex items-center gap-2 mb-1">
                                <span className="badge-blue">{item.language}</span>
                                <span className="text-xs text-gray-400">
                                  {new Date(item.created_at).toLocaleString()}
                                </span>
                              </div>
                              {item.input_data && (
                                <p className="text-sm text-gray-700 truncate">
                                  <span className="text-gray-400">In:</span> {item.input_data}
                                </p>
                              )}
                              {item.output_data && (
                                <p className="text-sm text-gray-600 truncate">
                                  <span className="text-gray-400">Out:</span> {item.output_data}
                                </p>
                              )}
                            </div>

                            {/* Metrics */}
                            <div className="text-right shrink-0">
                              {item.confidence != null && (
                                <div className="w-20">
                                  <ConfidenceMeter value={item.confidence} label="" />
                                </div>
                              )}
                              {item.processing_time_ms && (
                                <p className="text-xs text-gray-400 mt-1">
                                  {item.processing_time_ms.toFixed(0)}ms
                                </p>
                              )}
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}

                {/* Pagination */}
                {history.length > 0 && (
                  <div className="flex items-center justify-center gap-3 mt-6">
                    <button
                      onClick={() => setPage((p) => Math.max(0, p - 1))}
                      disabled={page === 0}
                      className="btn-secondary flex items-center gap-1 text-sm py-2 px-3"
                    >
                      <ChevronLeft className="w-4 h-4" /> Prev
                    </button>
                    <span className="text-sm text-gray-500">Page {page + 1}</span>
                    <button
                      onClick={() => setPage((p) => p + 1)}
                      disabled={history.length < limit}
                      className="btn-secondary flex items-center gap-1 text-sm py-2 px-3"
                    >
                      Next <ChevronRight className="w-4 h-4" />
                    </button>
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
