import type { ReactNode } from "react";
import "./globals.css";
export const metadata = {
  title: "Document AI",
  description: "Search and ask questions about your PDFs.",
};
export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
