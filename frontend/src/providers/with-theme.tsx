import { ThemeProvider } from "@/contexts/theme-context";

export const withTheme = (component: () => React.ReactNode) => () => {
  return <ThemeProvider defaultTheme="dark"> {component()} </ThemeProvider>;
};
