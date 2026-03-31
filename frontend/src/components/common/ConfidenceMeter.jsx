export default function ConfidenceMeter({ value = 0, label = 'Confidence' }) {
  const percent = Math.round(value * 100);
  const color =
    percent >= 80 ? 'bg-green-500' :
    percent >= 60 ? 'bg-yellow-500' :
    percent >= 40 ? 'bg-orange-500' : 'bg-red-500';

  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs text-gray-500">
        <span>{label}</span>
        <span className="font-medium">{percent}%</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div
          className={`h-2 rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${percent}%` }}
        />
      </div>
    </div>
  );
}
