import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { money } from "../lib/format";

export const CHART_COLORS = ["#00A8FF", "#32D5F5", "#20D6A0", "#FFB547", "#7C8CFF", "#FF5C70"];

const tooltipProps = {
  contentStyle: { background: "#0A1828", border: "1px solid #1C3756", borderRadius: 8, color: "#E6EEF8" },
  labelStyle: { color: "#8EA6C1" },
  itemStyle: { color: "#E6EEF8" },
  cursor: { fill: "rgba(0,168,255,0.08)" },
};

const axis = { stroke: "#4F6A88", fontSize: 11, tickLine: false, axisLine: false };

export function PowerBars({ data }: { data: { name: string; alumbrado: number; fuerza: number; trifasica: number }[] }) {
  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
        <CartesianGrid stroke="#1C3756" vertical={false} />
        <XAxis dataKey="name" {...axis} />
        <YAxis {...axis} unit=" kW" />
        <Tooltip {...tooltipProps} formatter={(value: number) => `${value.toLocaleString("es-ES", { maximumFractionDigits: 1 })} kW`} />
        <Legend wrapperStyle={{ fontSize: 12, color: "#8EA6C1" }} iconType="circle" />
        <Bar dataKey="alumbrado" name="Alumbrado" stackId="p" fill="#32D5F5" radius={[0, 0, 0, 0]} />
        <Bar dataKey="fuerza" name="Fuerza 230 V" stackId="p" fill="#00A8FF" />
        <Bar dataKey="trifasica" name="Trifásica 400 V" stackId="p" fill="#20D6A0" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function Donut({ data, height = 220 }: { data: { name: string; value: number }[]; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius="58%" outerRadius="85%" paddingAngle={3} stroke="none">
          {data.map((item, index) => (
            <Cell key={item.name} fill={CHART_COLORS[index % CHART_COLORS.length]} />
          ))}
        </Pie>
        <Tooltip {...tooltipProps} formatter={(value: number) => money(value)} />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function HorizontalBars({
  data,
  unit,
  color = "#00A8FF",
}: {
  data: { name: string; value: number }[];
  unit: string;
  color?: string;
}) {
  return (
    <ResponsiveContainer width="100%" height={Math.max(160, data.length * 38)}>
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, left: 8, bottom: 0 }}>
        <CartesianGrid stroke="#1C3756" horizontal={false} />
        <XAxis type="number" {...axis} />
        <YAxis type="category" dataKey="name" width={110} {...axis} />
        <Tooltip {...tooltipProps} formatter={(value: number) => `${value.toLocaleString("es-ES")} ${unit}`} />
        <Bar dataKey="value" fill={color} radius={[0, 4, 4, 0]} barSize={16} />
      </BarChart>
    </ResponsiveContainer>
  );
}
