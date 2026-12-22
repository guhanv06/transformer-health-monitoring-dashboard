import React from "react";
import { getConditionBadgeClass } from "../utils/formatters";

interface StatusBadgeProps {
  label: string;
  variant?: string;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, variant, className = "" }) => {
  const cls = getConditionBadgeClass(variant ?? label);
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-wide ${cls} ${className}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label}
    </span>
  );
};
