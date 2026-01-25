import { clsx, type ClassValue } from "clsx"
import type { JSX } from "react";
import { twMerge } from "tailwind-merge"
import { ENV_CONFIG } from "./env";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

type HOC = (component: () => React.ReactNode) => () => JSX.Element;

export function compose(...hocs: HOC[]): HOC {
  if (hocs.length === 0) {
    return (component) => () => component() as JSX.Element;
  }

  if (hocs.length === 1) {
    return hocs[0];
  }

  return hocs.reduce((a, b) => (component) => a(() => b(component)()));
}

export const buildUrl = (url: string) => {
  if (url.startsWith("/media")) {
    const base = ENV_CONFIG.API_URL.replace(/\/api\/?$/, "");
    return `${base}${url}`
  }
  return `${ENV_CONFIG.API_URL}${url}`
}
