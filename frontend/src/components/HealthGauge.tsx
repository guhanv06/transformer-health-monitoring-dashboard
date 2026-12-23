import React from "react";
import { getHealthColor } from "../utils/formatters";

interface HealthGaugeProps {
  score: number | null | undefined;
  category?: string;
  size?: number;
}

export const HealthGauge: React.FC<HealthGaugeProps> = ({ score, category, size = 132 }) => {
  const valid = score !== null && score !== undefined && !Number.isNaN(score);
  const clamped = valid ? Math.max(0, Math.min(100, score)) : 0;
  const strokeWidth = 10;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;
  const color = getHealthColor(valid ? clamped : null);

  return (
    <div className="relative inline-flex flex-col items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="transparent"
          stroke="#e2e8f0"
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="transparent"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={valid ? offset : circumference}
          strokeLinecap="round"
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
        <span className="font-mono text-2xl font-semibold text-slate-900">
          {valid ? Math.round(clamped) : "--"}
        </span>
        <span className="text-[11px] font-medium uppercase tracking-wider text-slate-600">
          {valid ? category || "Score" : "No Data"}
        </span>
      </div>
    </div>
  );
};
