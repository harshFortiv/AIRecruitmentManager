import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

export default function DashboardChart({ data }: { data: { name: string; value: number }[] }) {
  return (
    <div className="chart-wrap">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, left: -20, bottom: 0 }}>
          <CartesianGrid stroke="#f0eef5" vertical={false} />
          <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#9290a0', fontSize: 9 }} dy={10} interval={0} angle={-18} textAnchor="end" height={48} />
          <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: '#a3a1af', fontSize: 11 }} />
          <Tooltip contentStyle={{ border: '1px solid #eeecf3', borderRadius: 10, boxShadow: '0 8px 22px #32254c12' }} />
          <Bar dataKey="value" name="Applications" fill="#7964e5" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
