interface StatCardProps {
  title: string;
  value: number | string;
  description?: string;
  icon: string;        // emoji ou ícone
  color: 'blue' | 'green' | 'yellow' | 'purple';
}

const colorMap = {
  blue:   { bg: 'bg-blue-50',   text: 'text-blue-700',   icon: 'bg-blue-100' },
  green:  { bg: 'bg-green-50',  text: 'text-green-700',  icon: 'bg-green-100' },
  yellow: { bg: 'bg-yellow-50', text: 'text-yellow-700', icon: 'bg-yellow-100' },
  purple: { bg: 'bg-purple-50', text: 'text-purple-700', icon: 'bg-purple-100' },
};

export function StatCard({ title, value, description, icon, color }: StatCardProps) {
  const c = colorMap[color];
  return (
    <div className={`rounded-xl p-5 ${c.bg} border border-white shadow-sm`}>
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <p className={`mt-1 text-3xl font-bold ${c.text}`}>{value}</p>
          {description && (
            <p className="mt-1 text-xs text-gray-400">{description}</p>
          )}
        </div>
        <div className={`w-12 h-12 rounded-xl ${c.icon} flex items-center justify-center text-2xl`}>
          {icon}
        </div>
      </div>
    </div>
  );
}
