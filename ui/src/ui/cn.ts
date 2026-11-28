import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/** The shadcn class helper: conditional classes, with a later Tailwind utility replacing an earlier one. */
export const cn = (...inputs: ClassValue[]): string => twMerge(clsx(inputs));
